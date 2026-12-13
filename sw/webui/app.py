#!/usr/bin/env python3
"""Reloader Auto-Dump V6 — Hardware Commissioning & Diagnostics WebUI.

Talks to:
  - Klipper host (/tmp/klippy_uds) for SKR Mini E3 V3.0 steppers, TMC2209 UART,
    Hall-effect & endstops, 12V FAN0 LED output, push buttons, and STM32 MCU temp.
  - Waveshare 16-Ch PCA9685 Servo HAT (I2C bus 1, 0x40) via smbus2 for MG995 servos.
  - Raspberry Pi system telemetry (psutil, vcgencmd, /proc/net/wireless).
"""
from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import threading
import time
from typing import Any

from flask import Flask, jsonify, render_template, request
import psutil

try:
    import smbus2
except ImportError:
    smbus2 = None  # type: ignore

KLIPPER_SOCKET = os.environ.get("KLIPPER_SOCKET", "/tmp/klippy_uds")
PCA9685_BUS = 1
PCA9685_ADDR = 0x40
PCA9685_FREQ_HZ = 50

# Stepper metadata matching sw/printer.cfg
STEPPERS: dict[str, dict[str, Any]] = {
    "carousel": {
        "label": "Carousel (Motor 5)",
        "port": "SKR XM (far-left)",
        "motor": "0.9° NEMA 14 Pancake",
        "native_unit": "deg",
        "full_steps_per_rev": 400,
        "rotation_distance": 360.0,
        "default_speed": 60.0,
        "default_accel": 180.0,
        "max_current": 0.50,
        "has_endstop": True,
        "endstop_label": "X-STOP (PC0 Hall)",
        "presets_native": [5, 15, 30, 90, 360],
        "presets_steps": [1, 10, 33, 100, 400],
    },
    "y_reach": {
        "label": "Y-Reach Carriage (Motor 1)",
        "port": "SKR YM (2nd)",
        "motor": "1.8° NEMA 17 + GT2 20T",
        "native_unit": "mm",
        "full_steps_per_rev": 200,
        "rotation_distance": 40.0,
        "default_speed": 40.0,
        "default_accel": 200.0,
        "max_current": 1.00,
        "has_endstop": True,
        "endstop_label": "Y-STOP (PC1)",
        "presets_native": [1, 5, 10, 25, 50],
        "presets_steps": [1, 5, 25, 100, 200],
    },
    "cover_lift": {
        "label": "Cover Lifter (Motor 2)",
        "port": "SKR ZAM (3rd)",
        "motor": "1.8° NEMA 17 + T8x8 Leadscrew",
        "native_unit": "mm",
        "full_steps_per_rev": 200,
        "rotation_distance": 8.0,
        "default_speed": 10.0,
        "default_accel": 80.0,
        "max_current": 1.00,
        "has_endstop": True,
        "endstop_label": "Z-STOP (PC2)",
        "presets_native": [0.5, 1, 5, 10, 25],
        "presets_steps": [1, 10, 25, 100, 200],
    },
    "pan_dump": {
        "label": "Pan Dump (Motor 4)",
        "port": "SKR EM (far-right)",
        "motor": "0.9° NEMA 14 Pancake",
        "native_unit": "deg",
        "full_steps_per_rev": 400,
        "rotation_distance": 360.0,
        "default_speed": 90.0,
        "default_accel": 240.0,
        "max_current": 0.50,
        "has_endstop": False,
        "endstop_label": None,
        "presets_native": [5, 15, 45, 90, 170],
        "presets_steps": [1, 10, 50, 100, 189],
    },
}

SERVOS: dict[int, dict[str, Any]] = {
    0: {"label": "Pan Short-Lift (Motor 3)", "port": "HAT CH 0", "model": "MG995 Rack & Pinion", "min_us": 500, "max_us": 2500},
    1: {"label": "Case Elevator (Motor 6)", "port": "HAT CH 1", "model": "MG995 Cam Plunger", "min_us": 500, "max_us": 2500},
    2: {"label": "Spare Servo A", "port": "HAT CH 2", "model": "PCA9685 Spare", "min_us": 500, "max_us": 2500},
    3: {"label": "Spare Servo B", "port": "HAT CH 3", "model": "PCA9685 Spare", "min_us": 500, "max_us": 2500},
}


# ---------------------------------------------------------------------------
# Klipper Unix Domain Socket Client
# ---------------------------------------------------------------------------
class KlipperClient:
    def __init__(self, sock_path: str = KLIPPER_SOCKET):
        self.sock_path = sock_path
        self._lock = threading.Lock()
        self._req_id = 0
        self.busy = False

    def _send(self, sock: socket.socket, method: str, params: dict | None = None) -> int:
        self._req_id += 1
        req = {"id": self._req_id, "method": method, "params": params or {}}
        sock.sendall((json.dumps(req) + "\x03").encode("utf-8"))
        return self._req_id

    def call(self, method: str, params: dict | None = None, timeout: float = 5.0) -> dict:
        with self._lock:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(timeout)
                s.connect(self.sock_path)
                req_id = self._send(s, method, params)
                buf = b""
                while True:
                    chunk = s.recv(4096)
                    if not chunk:
                        raise RuntimeError("Klipper socket closed")
                    buf += chunk
                    while b"\x03" in buf:
                        raw, buf = buf.split(b"\x03", 1)
                        msg = json.loads(raw.decode("utf-8"))
                        if msg.get("id") == req_id:
                            return msg

    def gcode(self, script: str, timeout: float = 30.0) -> tuple[dict, list[str]]:
        outputs: list[str] = []
        with self._lock:
            self.busy = True
            try:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                    s.settimeout(timeout)
                    s.connect(self.sock_path)
                    self._send(
                        s,
                        "gcode/subscribe_output",
                        {"response_template": {"event": "gcode_output"}},
                    )
                    cmd_id = self._send(s, "gcode/script", {"script": script})
                    buf = b""
                    while True:
                        chunk = s.recv(4096)
                        if not chunk:
                            raise RuntimeError("Klipper socket closed")
                        buf += chunk
                        while b"\x03" in buf:
                            raw, buf = buf.split(b"\x03", 1)
                            msg = json.loads(raw.decode("utf-8"))
                            if msg.get("event") == "gcode_output":
                                outputs.append(msg.get("params", {}).get("response", ""))
                            elif msg.get("id") == cmd_id:
                                return msg, outputs
            finally:
                self.busy = False


# ---------------------------------------------------------------------------
# PCA9685 16-Channel PWM Servo Controller (I2C 0x40)
# ---------------------------------------------------------------------------
class PCA9685Controller:
    MODE1 = 0x00
    MODE2 = 0x01
    PRESCALE = 0xFE
    LED0_ON_L = 0x06

    def __init__(self, bus_num: int = PCA9685_BUS, addr: int = PCA9685_ADDR, freq_hz: int = PCA9685_FREQ_HZ):
        self.bus_num = bus_num
        self.addr = addr
        self.freq_hz = freq_hz
        self._lock = threading.Lock()
        self.available = False
        self.error: str | None = None
        self.bus = None
        self.state: dict[int, dict[str, Any]] = {
            ch: {"active": False, "angle": 90.0, "pulse_us": 1500.0}
            for ch in SERVOS
        }
        self._init_hw()

    def _init_hw(self) -> None:
        if smbus2 is None:
            self.error = "smbus2 not installed"
            return
        try:
            self.bus = smbus2.SMBus(self.bus_num)
            old = self.bus.read_byte_data(self.addr, self.MODE1)
            prescale = int(round(25_000_000.0 / (4096.0 * self.freq_hz) - 1.0))
            self.bus.write_byte_data(self.addr, self.MODE1, (old & 0x7F) | 0x10)  # SLEEP
            self.bus.write_byte_data(self.addr, self.PRESCALE, prescale)
            self.bus.write_byte_data(self.addr, self.MODE1, old & 0x7F)  # WAKE
            time.sleep(0.005)
            self.bus.write_byte_data(self.addr, self.MODE1, (old & 0x7F) | 0x80)  # RESTART
            self.bus.write_byte_data(self.addr, self.MODE2, 0x04)  # OUTDRV totem-pole
            self.available = True
            self.error = None
        except Exception as exc:
            self.available = False
            self.error = str(exc)

    def _ensure_ready(self) -> None:
        if not self.available:
            self._init_hw()
        if not self.available:
            raise RuntimeError(f"PCA9685 not available at I2C 0x{self.addr:02X}: {self.error}")

    def set_pulse_us(self, ch: int, pulse_us: float) -> dict[str, Any]:
        if ch not in SERVOS:
            raise ValueError(f"Invalid servo channel {ch}")
        cfg = SERVOS[ch]
        min_us, max_us = cfg["min_us"], cfg["max_us"]
        pulse_us = max(float(min_us), min(float(max_us), float(pulse_us)))
        angle = (pulse_us - min_us) / (max_us - min_us) * 180.0
        period_us = 1_000_000.0 / self.freq_hz
        ticks = int(round(pulse_us / period_us * 4096.0))
        ticks = max(1, min(4095, ticks))
        with self._lock:
            self._ensure_ready()
            base = self.LED0_ON_L + 4 * ch
            self.bus.write_byte_data(self.addr, base + 0, 0)
            self.bus.write_byte_data(self.addr, base + 1, 0)
            self.bus.write_byte_data(self.addr, base + 2, ticks & 0xFF)
            self.bus.write_byte_data(self.addr, base + 3, (ticks >> 8) & 0x0F)
            self.state[ch] = {
                "active": True,
                "angle": round(angle, 2),
                "pulse_us": round(pulse_us, 1),
                "ticks": ticks,
            }
            return dict(self.state[ch])

    def set_angle(self, ch: int, angle: float) -> dict[str, Any]:
        cfg = SERVOS[ch]
        angle = max(0.0, min(180.0, float(angle)))
        pulse_us = cfg["min_us"] + (angle / 180.0) * (cfg["max_us"] - cfg["min_us"])
        return self.set_pulse_us(ch, pulse_us)

    def off(self, ch: int) -> dict[str, Any]:
        if ch not in SERVOS:
            raise ValueError(f"Invalid servo channel {ch}")
        with self._lock:
            self._ensure_ready()
            base = self.LED0_ON_L + 4 * ch
            self.bus.write_byte_data(self.addr, base + 0, 0)
            self.bus.write_byte_data(self.addr, base + 1, 0)
            self.bus.write_byte_data(self.addr, base + 2, 0)
            self.bus.write_byte_data(self.addr, base + 3, 0x10)  # FULL_OFF bit
            self.state[ch]["active"] = False
            return dict(self.state[ch])

    def all_off(self) -> None:
        if not self.available:
            return
        for ch in SERVOS:
            try:
                self.off(ch)
            except Exception:
                pass

    def snapshot(self) -> dict[str, Any]:
        return {
            "available": self.available,
            "bus": self.bus_num,
            "address": f"0x{self.addr:02X}",
            "freq_hz": self.freq_hz,
            "error": self.error,
            "channels": {
                str(ch): {**SERVOS[ch], **self.state[ch], "ch": ch}
                for ch in SERVOS
            },
        }


# ---------------------------------------------------------------------------
# App State & Helpers
# ---------------------------------------------------------------------------
app = Flask(__name__)
klipper = KlipperClient()
pca = PCA9685Controller()

# Tracked positions, cached endstops, button press counts, last TMC dumps
state_lock = threading.Lock()
stepper_pos_native: dict[str, float] = {k: 0.0 for k in STEPPERS}
last_tmc_dump: dict[str, dict[str, Any]] = {}
cached_endstops: dict[str, str] = {}
cached_endstops_ts: float = 0.0
button_press_counts: dict[str, int] = {"pwr_det": 0, "ps_on": 0}
button_prev_state: dict[str, str] = {"pwr_det": "RELEASED", "ps_on": "RELEASED"}
auto_poll_endstops: bool = True


def parse_endstops(lines: list[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    joined = " ".join(lines)
    # Example: "manual_stepper carousel:open manual_stepper y_reach:TRIGGERED ..."
    for m in re.finditer(r"manual_stepper\s+(\w+):(\w+)", joined):
        result[m.group(1)] = m.group(2)
    return result


def parse_tmc_dump(lines: list[str]) -> dict[str, Any]:
    parsed: dict[str, Any] = {"raw": "\n".join(lines), "ts": time.time(), "fields": {}}
    for line in lines:
        clean = line.lstrip("/ ").strip()
        for m in re.finditer(r"([a-zA-Z0-9_]+)=([^\s]+)", clean):
            parsed["fields"][m.group(1)] = m.group(2)
    # Helpful power / wiring diagnostic derived from TMC2209 registers
    f = parsed["fields"]
    warnings: list[str] = []
    if f.get("pwm_ofs_auto") == "255":
        warnings.append("pwm_ofs_auto=255 (100% duty — check 12V POWER input or stepper coil continuity!)")
    for flag, msg in [
        ("otpw", "Over-temperature pre-warning (>120°C)"),
        ("ot", "Over-temperature shutdown!"),
        ("s2ga", "Short to GND on Coil A"),
        ("s2gb", "Short to GND on Coil B"),
        ("ola", "Open load on Coil A"),
        ("olb", "Open load on Coil B"),
        ("uv_cp", "Charge-pump undervoltage (check 12V POWER!)"),
    ]:
        if f.get(flag) == "1":
            warnings.append(msg)
    parsed["warnings"] = warnings
    return parsed


def estimate_tmc2209_rms_ma(cs_actual: int | None, vsense: int = 1, r_sense: float = 0.11) -> int | None:
    if cs_actual is None:
        return None
    vref = 0.180 if vsense else 0.325
    i_rms = ((cs_actual + 1) / 32.0) * (vref / (r_sense + 0.02)) / (2.0 ** 0.5)
    return int(round(i_rms * 1000.0))


def read_pi_diagnostics() -> dict[str, Any]:
    cpu_per_core = psutil.cpu_percent(interval=None, percpu=True)
    cpu_total = round(sum(cpu_per_core) / max(len(cpu_per_core), 1), 1)
    freq = psutil.cpu_freq()
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    load1, load5, load15 = os.getloadavg()
    uptime_s = int(time.time() - psutil.boot_time())

    # CPU temperature
    cpu_temp_c: float | None = None
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            cpu_temp_c = round(int(f.read().strip()) / 1000.0, 1)
    except Exception:
        pass

    # Pi 5V power / throttling flags via vcgencmd
    throttle_raw = None
    throttle_flags: dict[str, bool] = {}
    try:
        out = subprocess.check_output(["vcgencmd", "get_throttled"], text=True, timeout=1.5).strip()
        m = re.search(r"0x([0-9a-fA-F]+)", out)
        if m:
            val = int(m.group(1), 16)
            throttle_raw = f"0x{val:x}"
            throttle_flags = {
                "under_voltage_now": bool(val & (1 << 0)),
                "freq_capped_now": bool(val & (1 << 1)),
                "throttled_now": bool(val & (1 << 2)),
                "soft_temp_limit_now": bool(val & (1 << 3)),
                "under_voltage_occurred": bool(val & (1 << 16)),
                "freq_capped_occurred": bool(val & (1 << 17)),
                "throttled_occurred": bool(val & (1 << 18)),
                "soft_temp_limit_occurred": bool(val & (1 << 19)),
            }
    except Exception:
        pass

    # Wi-Fi signal strength from /proc/net/wireless
    wifi: dict[str, Any] = {}
    try:
        with open("/proc/net/wireless") as f:
            for line in f.readlines()[2:]:
                parts = line.split()
                if len(parts) >= 4:
                    iface = parts[0].rstrip(":")
                    link = float(parts[2].rstrip("."))
                    level = float(parts[3].rstrip("."))
                    wifi = {"iface": iface, "link_quality": int(link), "signal_dbm": int(level)}
                    break
    except Exception:
        pass

    # Primary LAN IP
    ip_addr = "unknown"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.168.1.1", 80))
            ip_addr = s.getsockname()[0]
    except Exception:
        pass

    return {
        "hostname": socket.gethostname(),
        "ip": ip_addr,
        "uptime_s": uptime_s,
        "cpu_percent": cpu_total,
        "cpu_per_core": [round(x, 1) for x in cpu_per_core],
        "cpu_freq_mhz": round(freq.current, 0) if freq else None,
        "cpu_temp_c": cpu_temp_c,
        "load_avg": [round(load1, 2), round(load5, 2), round(load15, 2)],
        "mem_used_mb": round(vm.used / (1024 * 1024), 0),
        "mem_total_mb": round(vm.total / (1024 * 1024), 0),
        "mem_percent": round(vm.percent, 1),
        "disk_used_gb": round(disk.used / (1024 ** 3), 1),
        "disk_total_gb": round(disk.total / (1024 ** 3), 1),
        "disk_percent": round(disk.percent, 1),
        "wifi": wifi,
        "throttle_raw": throttle_raw,
        "throttle": throttle_flags,
    }


def poll_endstops_once() -> dict[str, str]:
    global cached_endstops, cached_endstops_ts
    res, out = klipper.gcode("QUERY_ENDSTOPS", timeout=4.0)
    if "error" not in res:
        parsed = parse_endstops(out)
        if parsed:
            with state_lock:
                cached_endstops = parsed
                cached_endstops_ts = time.time()
    return dict(cached_endstops)


def endstop_poller_loop() -> None:
    """Background poller so the Hall-effect sensor updates live (~2 Hz) when idle."""
    # Prime psutil cpu_percent
    psutil.cpu_percent(interval=None, percpu=True)
    while True:
        time.sleep(0.55)
        if not auto_poll_endstops or klipper.busy:
            continue
        try:
            info = klipper.call("info", timeout=1.5)
            if info.get("result", {}).get("state") == "ready":
                poll_endstops_once()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html", steppers=STEPPERS, servos=SERVOS)


@app.route("/api/telemetry")
def api_telemetry():
    pi_diag = read_pi_diagnostics()
    klipper_diag: dict[str, Any] = {"connected": False, "state": "disconnected", "error": None}

    try:
        info = klipper.call("info", timeout=2.0).get("result", {})
        klipper_diag["connected"] = True
        klipper_diag["state"] = info.get("state", "unknown")
        klipper_diag["state_message"] = info.get("state_message", "")
        klipper_diag["software_version"] = info.get("software_version", "")

        objs: dict[str, Any] = {
            "mcu": None,
            "temperature_sensor skr_mcu": None,
            "output_pin button_led": None,
            "gcode_button push_button_pwr_det": None,
            "gcode_button push_button_ps_on": None,
            "stepper_enable": None,
        }
        for name in STEPPERS:
            objs[f"tmc2209 manual_stepper {name}"] = None

        q = klipper.call("objects/query", {"objects": objs}, timeout=2.0)
        st = q.get("result", {}).get("status", {})

        mcu = st.get("mcu", {})
        mcu_temp = st.get("temperature_sensor skr_mcu", {})
        led_val = st.get("output_pin button_led", {}).get("value", 0.0)
        btn_pwr = st.get("gcode_button push_button_pwr_det", {}).get("state", "UNKNOWN")
        btn_ps = st.get("gcode_button push_button_ps_on", {}).get("state", "UNKNOWN")

        with state_lock:
            for key, cur in [("pwr_det", btn_pwr), ("ps_on", btn_ps)]:
                if cur == "PRESSED" and button_prev_state[key] != "PRESSED":
                    button_press_counts[key] += 1
                button_prev_state[key] = cur
            press_counts = dict(button_press_counts)
            endstops_snap = dict(cached_endstops)
            endstops_age = round(time.time() - cached_endstops_ts, 1) if cached_endstops_ts else None
            pos_snap = dict(stepper_pos_native)
            dumps_snap = dict(last_tmc_dump)

        en_map = st.get("stepper_enable", {}).get("steppers", {})
        steppers_live: dict[str, Any] = {}
        for name, cfg in STEPPERS.items():
            tmc_obj = st.get(f"tmc2209 manual_stepper {name}", {})
            drv = tmc_obj.get("drv_status") or {}
            cs_actual = drv.get("cs_actual")
            dump_info = dumps_snap.get(name)
            if cs_actual is None and dump_info:
                try:
                    cs_actual = int(dump_info["fields"].get("cs_actual"))
                except Exception:
                    cs_actual = None
            steps_per_native = cfg["full_steps_per_rev"] / cfg["rotation_distance"]
            pos_native = round(pos_snap[name], 3)
            steppers_live[name] = {
                **cfg,
                "enabled": bool(en_map.get(f"manual_stepper {name}", False)),
                "pos_native": pos_native,
                "pos_steps": int(round(pos_native * steps_per_native)),
                "run_current": round(tmc_obj.get("run_current") or 0.0, 3),
                "hold_current": round(tmc_obj.get("hold_current") or 0.0, 3),
                "drv_status": drv,
                "est_coil_ma": estimate_tmc2209_rms_ma(cs_actual),
                "endstop": endstops_snap.get(name),
                "last_dump": dump_info,
            }

        klipper_diag.update({
            "mcu_version": mcu.get("mcu_version"),
            "mcu_chip": (mcu.get("mcu_constants") or {}).get("MCU"),
            "mcu_clock_hz": (mcu.get("mcu_constants") or {}).get("CLOCK_FREQ"),
            "mcu_stats": mcu.get("last_stats") or {},
            "mcu_temp_c": mcu_temp.get("temperature"),
            "mcu_temp_min_c": mcu_temp.get("measured_min_temp"),
            "mcu_temp_max_c": mcu_temp.get("measured_max_temp"),
            "button_led": round(float(led_val), 3),
            "buttons": {
                "pwr_det": {"pin": "PC12 (PWR-DET)", "state": btn_pwr, "presses": press_counts["pwr_det"]},
                "ps_on": {"pin": "PC13 (PS-ON)", "state": btn_ps, "presses": press_counts["ps_on"]},
            },
            "endstops": endstops_snap,
            "endstops_age_s": endstops_age,
            "auto_poll_endstops": auto_poll_endstops,
            "steppers": steppers_live,
        })
    except Exception as exc:
        klipper_diag["error"] = str(exc)

    return jsonify({
        "ts": time.time(),
        "pi": pi_diag,
        "klipper": klipper_diag,
        "pca9685": pca.snapshot(),
    })


@app.route("/api/stepper/<name>/move", methods=["POST"])
def api_stepper_move(name: str):
    if name not in STEPPERS:
        return jsonify({"ok": False, "error": f"Unknown stepper {name}"}), 404
    cfg = STEPPERS[name]
    data = request.get_json(force=True, silent=True) or {}
    amount = abs(float(data.get("amount", 10)))
    direction = 1 if int(data.get("direction", 1)) >= 0 else -1
    unit = data.get("unit", "native")
    speed = max(0.5, float(data.get("speed", cfg["default_speed"])))
    accel = max(1.0, float(data.get("accel", cfg["default_accel"])))

    if unit == "steps":
        delta_native = direction * amount * (cfg["rotation_distance"] / cfg["full_steps_per_rev"])
        delta_steps = direction * amount
    else:
        delta_native = direction * amount
        delta_steps = direction * amount * (cfg["full_steps_per_rev"] / cfg["rotation_distance"])

    script = (
        f"MANUAL_STEPPER STEPPER={name} ENABLE=1\n"
        f"MANUAL_STEPPER STEPPER={name} SET_POSITION=0\n"
        f"MANUAL_STEPPER STEPPER={name} MOVE={delta_native:.4f} SPEED={speed:.2f} ACCEL={accel:.2f} SYNC=1"
    )
    try:
        res, out = klipper.gcode(script, timeout=45.0)
        if "error" in res:
            return jsonify({"ok": False, "error": res["error"], "output": out}), 400
        with state_lock:
            stepper_pos_native[name] += delta_native
            new_pos = round(stepper_pos_native[name], 3)
        return jsonify({
            "ok": True,
            "delta_native": round(delta_native, 4),
            "delta_steps": round(delta_steps, 1),
            "pos_native": new_pos,
            "output": out,
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/stepper/<name>/enable", methods=["POST"])
def api_stepper_enable(name: str):
    if name not in STEPPERS:
        return jsonify({"ok": False, "error": f"Unknown stepper {name}"}), 404
    data = request.get_json(force=True, silent=True) or {}
    en = 1 if data.get("enable", False) else 0
    try:
        res, out = klipper.gcode(f"MANUAL_STEPPER STEPPER={name} ENABLE={en}")
        if "error" in res:
            return jsonify({"ok": False, "error": res["error"], "output": out}), 400
        return jsonify({"ok": True, "enabled": bool(en), "output": out})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/stepper/<name>/home", methods=["POST"])
def api_stepper_home(name: str):
    if name not in STEPPERS:
        return jsonify({"ok": False, "error": f"Unknown stepper {name}"}), 404
    cfg = STEPPERS[name]
    if not cfg["has_endstop"]:
        return jsonify({"ok": False, "error": f"{name} has no endstop configured"}), 400
    data = request.get_json(force=True, silent=True) or {}
    direction = 1 if int(data.get("direction", 1)) >= 0 else -1
    max_dist = abs(float(data.get("max_dist", 370.0 if cfg["native_unit"] == "deg" else 150.0)))
    speed = max(1.0, float(data.get("speed", cfg["default_speed"] * 0.6)))
    script = (
        f"MANUAL_STEPPER STEPPER={name} ENABLE=1\n"
        f"MANUAL_STEPPER STEPPER={name} SET_POSITION=0\n"
        f"MANUAL_STEPPER STEPPER={name} MOVE={direction * max_dist:.2f} SPEED={speed:.2f} STOP_ON_ENDSTOP=1 SYNC=1\n"
        f"MANUAL_STEPPER STEPPER={name} SET_POSITION=0"
    )
    try:
        res, out = klipper.gcode(script, timeout=45.0)
        if "error" in res:
            return jsonify({"ok": False, "error": res["error"], "output": out}), 400
        with state_lock:
            stepper_pos_native[name] = 0.0
        poll_endstops_once()
        return jsonify({"ok": True, "output": out})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/stepper/<name>/zero", methods=["POST"])
def api_stepper_zero(name: str):
    if name not in STEPPERS:
        return jsonify({"ok": False, "error": f"Unknown stepper {name}"}), 404
    with state_lock:
        stepper_pos_native[name] = 0.0
    try:
        klipper.gcode(f"MANUAL_STEPPER STEPPER={name} SET_POSITION=0")
    except Exception:
        pass
    return jsonify({"ok": True, "pos_native": 0.0})


@app.route("/api/stepper/<name>/current", methods=["POST"])
def api_stepper_current(name: str):
    if name not in STEPPERS:
        return jsonify({"ok": False, "error": f"Unknown stepper {name}"}), 404
    cfg = STEPPERS[name]
    data = request.get_json(force=True, silent=True) or {}
    run_c = max(0.10, min(cfg["max_current"], float(data.get("run_current", 0.40))))
    hold_c = data.get("hold_current")
    cmd = f"SET_TMC_CURRENT STEPPER={name} CURRENT={run_c:.3f}"
    if hold_c is not None:
        hold_c = max(0.05, min(run_c, float(hold_c)))
        cmd += f" HOLDCURRENT={hold_c:.3f}"
    try:
        res, out = klipper.gcode(cmd)
        if "error" in res:
            return jsonify({"ok": False, "error": res["error"], "output": out}), 400
        return jsonify({"ok": True, "run_current": run_c, "output": out})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/stepper/<name>/dump_tmc", methods=["POST"])
def api_stepper_dump_tmc(name: str):
    if name not in STEPPERS:
        return jsonify({"ok": False, "error": f"Unknown stepper {name}"}), 404
    try:
        res, out = klipper.gcode(f"DUMP_TMC STEPPER={name}")
        if "error" in res:
            return jsonify({"ok": False, "error": res["error"], "output": out}), 400
        parsed = parse_tmc_dump(out)
        with state_lock:
            last_tmc_dump[name] = parsed
        return jsonify({"ok": True, **parsed})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/servo/<int:ch>/move", methods=["POST"])
def api_servo_move(ch: int):
    if ch not in SERVOS:
        return jsonify({"ok": False, "error": f"Unknown servo channel {ch}"}), 404
    data = request.get_json(force=True, silent=True) or {}
    try:
        if "pulse_us" in data:
            st = pca.set_pulse_us(ch, float(data["pulse_us"]))
        elif "delta_us" in data:
            cur_us = pca.state[ch]["pulse_us"]
            st = pca.set_pulse_us(ch, cur_us + float(data["delta_us"]))
        elif "angle" in data:
            st = pca.set_angle(ch, float(data["angle"]))
        elif "delta_deg" in data:
            cur_ang = pca.state[ch]["angle"]
            st = pca.set_angle(ch, cur_ang + float(data["delta_deg"]))
        else:
            return jsonify({"ok": False, "error": "Provide angle, delta_deg, pulse_us, or delta_us"}), 400
        return jsonify({"ok": True, "ch": ch, **st})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/servo/<int:ch>/off", methods=["POST"])
def api_servo_off(ch: int):
    if ch not in SERVOS:
        return jsonify({"ok": False, "error": f"Unknown servo channel {ch}"}), 404
    try:
        st = pca.off(ch)
        return jsonify({"ok": True, "ch": ch, **st})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/led", methods=["POST"])
def api_led():
    data = request.get_json(force=True, silent=True) or {}
    val = max(0.0, min(1.0, float(data.get("value", 0.0))))
    try:
        res, out = klipper.gcode(f"SET_PIN PIN=button_led VALUE={val:.3f}")
        if "error" in res:
            return jsonify({"ok": False, "error": res["error"], "output": out}), 400
        return jsonify({"ok": True, "value": val, "output": out})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/endstops/refresh", methods=["POST"])
def api_endstops_refresh():
    try:
        e = poll_endstops_once()
        return jsonify({"ok": True, "endstops": e})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/endstops/autopoll", methods=["POST"])
def api_endstops_autopoll():
    global auto_poll_endstops
    data = request.get_json(force=True, silent=True) or {}
    auto_poll_endstops = bool(data.get("enabled", True))
    return jsonify({"ok": True, "auto_poll_endstops": auto_poll_endstops})


@app.route("/api/emergency_stop", methods=["POST"])
def api_emergency_stop():
    pca.all_off()
    errors: list[str] = []
    try:
        script = "\n".join(f"MANUAL_STEPPER STEPPER={n} ENABLE=0" for n in STEPPERS)
        script += "\nSET_PIN PIN=button_led VALUE=0"
        res, _ = klipper.gcode(script, timeout=5.0)
        if "error" in res:
            errors.append(str(res["error"]))
    except Exception as exc:
        errors.append(str(exc))
    return jsonify({"ok": len(errors) == 0, "errors": errors})


@app.route("/api/klipper/restart", methods=["POST"])
def api_klipper_restart():
    data = request.get_json(force=True, silent=True) or {}
    cmd = "FIRMWARE_RESTART" if data.get("firmware", True) else "RESTART"
    try:
        res, out = klipper.gcode(cmd, timeout=10.0)
        return jsonify({"ok": "error" not in res, "cmd": cmd, "result": res, "output": out})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/gcode", methods=["POST"])
def api_gcode():
    data = request.get_json(force=True, silent=True) or {}
    script = str(data.get("script", "")).strip()
    if not script:
        return jsonify({"ok": False, "error": "Empty command"}), 400
    try:
        res, out = klipper.gcode(script, timeout=30.0)
        return jsonify({"ok": "error" not in res, "result": res, "output": out})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


if __name__ == "__main__":
    t = threading.Thread(target=endstop_poller_loop, daemon=True)
    t.start()
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port, threaded=True, use_reloader=False)

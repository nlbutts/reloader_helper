#!/usr/bin/env python3
"""Simple CLI client for Klipper's Unix domain API socket (/tmp/klippy_uds)."""
import argparse
import json
import socket
import sys

SOCKET_PATH = "/tmp/klippy_uds"


class KlipperClient:
    def __init__(self, sock_path: str = SOCKET_PATH, timeout: float = 30.0):
        self.sock_path = sock_path
        self.timeout = timeout
        self._req_id = 0

    def _send(self, sock: socket.socket, method: str, params: dict | None = None) -> int:
        self._req_id += 1
        req = {"id": self._req_id, "method": method, "params": params or {}}
        sock.sendall((json.dumps(req) + "\x03").encode("utf-8"))
        return self._req_id

    def call(self, method: str, params: dict | None = None) -> dict:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(self.timeout)
            s.connect(self.sock_path)
            req_id = self._send(s, method, params)
            buf = b""
            while True:
                chunk = s.recv(4096)
                if not chunk:
                    raise RuntimeError("Klipper socket closed unexpectedly")
                buf += chunk
                while b"\x03" in buf:
                    raw, buf = buf.split(b"\x03", 1)
                    msg = json.loads(raw.decode("utf-8"))
                    if msg.get("id") == req_id:
                        return msg

    def gcode(self, script: str) -> tuple[dict, list[str]]:
        """Run G-code and capture all console response lines."""
        outputs: list[str] = []
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(self.timeout)
            s.connect(self.sock_path)
            sub_id = self._send(
                s,
                "gcode/subscribe_output",
                {"response_template": {"event": "gcode_output"}},
            )
            cmd_id = self._send(s, "gcode/script", {"script": script})
            buf = b""
            while True:
                chunk = s.recv(4096)
                if not chunk:
                    raise RuntimeError("Klipper socket closed unexpectedly")
                buf += chunk
                while b"\x03" in buf:
                    raw, buf = buf.split(b"\x03", 1)
                    msg = json.loads(raw.decode("utf-8"))
                    if msg.get("event") == "gcode_output":
                        outputs.append(msg.get("params", {}).get("response", ""))
                    elif msg.get("id") == cmd_id:
                        return msg, outputs


def main():
    p = argparse.ArgumentParser(description="Auto-Dump V6 Klipper Control CLI")
    p.add_argument("--socket", default=SOCKET_PATH, help="Klippy UDS socket path")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show Klipper & MCU connection status")
    sub.add_parser("endstops", help="Query endstops (including Carousel Hall sensor)")

    p_gc = sub.add_parser("gcode", help="Run raw G-code command(s)")
    p_gc.add_argument("script", help="G-code string")

    p_cm = sub.add_parser("carousel-move", help="Move carousel by relative degrees (30 = 1 station)")
    p_cm.add_argument("degrees", type=float, help="Degrees to rotate (can be negative)")
    p_cm.add_argument("--speed", type=float, default=60.0, help="Speed in deg/s (default: 60)")
    p_cm.add_argument("--accel", type=float, default=120.0, help="Accel in deg/s^2 (default: 120)")

    p_ch = sub.add_parser("carousel-home", help="Home carousel to Hall sensor (X-STOP / PC0)")
    p_ch.add_argument("--speed", type=float, default=45.0, help="Homing speed in deg/s (default: 45)")
    p_ch.add_argument("--max-deg", type=float, default=370.0, help="Max search degrees (default: 370)")

    sub.add_parser("carousel-disable", help="Disable carousel stepper coil power")

    p_tmc = sub.add_parser("tmc", help="Dump TMC2209 UART driver registers")
    p_tmc.add_argument("stepper", nargs="?", default="carousel", help="carousel|y_reach|cover_lift|pan_dump")

    args = p.parse_args()
    client = KlipperClient(args.socket)

    if args.cmd == "status":
        info = client.call("info")
        print(json.dumps(info, indent=2))
        q = client.call("objects/query", {"objects": {"mcu": None, "webhooks": None}})
        print(json.dumps(q, indent=2))
    elif args.cmd == "endstops":
        res, out = client.gcode("QUERY_ENDSTOPS")
        for line in out:
            print(line)
        if "error" in res:
            print(json.dumps(res, indent=2), file=sys.stderr)
            sys.exit(1)
    elif args.cmd == "gcode":
        res, out = client.gcode(args.script)
        for line in out:
            print(line)
        if "error" in res:
            print(json.dumps(res, indent=2), file=sys.stderr)
            sys.exit(1)
    elif args.cmd == "carousel-move":
        script = (
            f"MANUAL_STEPPER STEPPER=carousel ENABLE=1\n"
            f"MANUAL_STEPPER STEPPER=carousel SET_POSITION=0\n"
            f"MANUAL_STEPPER STEPPER=carousel MOVE={args.degrees} SPEED={args.speed} ACCEL={args.accel} SYNC=1"
        )
        res, out = client.gcode(script)
        for line in out:
            print(line)
        if "error" in res:
            print(json.dumps(res, indent=2), file=sys.stderr)
            sys.exit(1)
        print(f"OK: moved carousel {args.degrees:+.1f} deg")
    elif args.cmd == "carousel-home":
        script = (
            f"MANUAL_STEPPER STEPPER=carousel ENABLE=1\n"
            f"MANUAL_STEPPER STEPPER=carousel SET_POSITION=0\n"
            f"MANUAL_STEPPER STEPPER=carousel MOVE={args.max_deg} SPEED={args.speed} STOP_ON_ENDSTOP=1 SYNC=1\n"
            f"MANUAL_STEPPER STEPPER=carousel SET_POSITION=0"
        )
        res, out = client.gcode(script)
        for line in out:
            print(line)
        if "error" in res:
            print(json.dumps(res, indent=2), file=sys.stderr)
            sys.exit(1)
        print("OK: carousel homed and zeroed")
    elif args.cmd == "carousel-disable":
        res, out = client.gcode("MANUAL_STEPPER STEPPER=carousel ENABLE=0")
        for line in out:
            print(line)
        if "error" in res:
            print(json.dumps(res, indent=2), file=sys.stderr)
            sys.exit(1)
        print("OK: carousel disabled")
    elif args.cmd == "tmc":
        res, out = client.gcode(f"DUMP_TMC STEPPER={args.stepper}")
        for line in out:
            print(line)
        if "error" in res:
            print(json.dumps(res, indent=2), file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

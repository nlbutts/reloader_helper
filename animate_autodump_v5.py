"""Animate the complete ChargeMaster Auto-Dump V5.2 cycle (Start Button + 12-Pos Dual-Caliber
Carousel + Universal Ø9.0 mm Case Elevator + VHB Cover Lift + MG90S Pan Lift + Flat NEMA 14 3:1
170° Funnel Dump) in FreeCAD.

Usage in FreeCAD Python console:
    import animate_autodump_v5 as anim5
    anim5.play_live(loops=1, fps=20)
"""

import importlib.util
import json
import math
import os
import re
import time
import FreeCAD as App
import FreeCADGui as Gui

V = App.Vector

Y_TRAVEL = 193.0
COVER_STROKE = 75.0
LIFT_STROKE = 8.5
PAN_CONTACT_Z = 2.5
DUMP_ANGLE = 170.0
CASE_LIFT = 14.0


def _load_v5():
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("v5", os.path.join(here, "build_autodump_v5.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ease(t):
    t = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def build_v5_keyframes(fps=18):
    """Return list of dicts representing every frame in the 12-stage Auto-Dump V5.2 cycle."""
    frames = []

    def add(label, dur, fn):
        n = max(2, int(round(dur * fps)))
        for i in range(n):
            u = ease(i / float(n - 1)) if n > 1 else 1.0
            d = fn(u)
            d["label"] = label
            frames.append(d)

    def st(cov=0.0, y=-Y_TRAVEL, lift=0.0, dump=0.0, carry=False,
           car=0.0, clift=0.0, active=0, btn=0.0, charged=()):
        return {
            "cov_z": cov, "y_off": y, "z_lift": lift, "dump_deg": dump,
            "carry": carry, "car_deg": car, "case_lift": clift,
            "active_case": active, "btn_press": btn, "charged": list(charged),
        }

    # 1. Idle -> Operator presses illuminated Green Cycle-Start Button
    add("1/12  Press Green Cycle-Start Button", 0.70,
        lambda u: st(car=-30.0, clift=0.0, active=0, btn=3.2 * math.sin(math.pi * u)))

    # 2. Rotate 4:1 NEMA 14 carousel +30° to index 6.5mm Creedmoor Case #01 under funnel
    add("2/12  Rotate 4:1 Carousel (+30°) → Case #01", 0.85,
        lambda u: st(car=-30.0 * (1.0 - u), clift=0.0, active=0))

    # 3. Raise active case +14 mm via tucked MG90S + universal Ø9.0 mm plunger (10.8 mm inside nozzle!)
    add("3/12  MG90S Elevator (+14 mm Into ESD Nozzle)", 0.65,
        lambda u: st(car=0.0, clift=CASE_LIFT * u, active=0))

    # 4. Lift VHB-bonded clear draft cover +75 mm via NEMA 17 rack-and-pinion
    add("4/12  NEMA 17 Cover Lift (+75 mm via VHB)", 0.80,
        lambda u: st(cov=COVER_STROKE * u, car=0.0, clift=CASE_LIFT, active=0))

    # 5. Advance Y-Reach (+193 mm on uncut B0BK4JMM2K rods) to insert C-jaw fork under pan
    add("5/12  Advance Y-Reach Fork Under Scale Pan", 0.95,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * (1.0 - u), car=0.0, clift=CASE_LIFT, active=0))

    # 6. Short-Lift +8.5 mm off scale platen via MG90S 4.25 mm Scotch-yoke cam
    add("6/12  MG90S Pan Lift (+8.5 mm Off Platen)", 0.50,
        lambda u: st(cov=COVER_STROKE, y=0.0, lift=LIFT_STROKE * u,
                     carry=(LIFT_STROKE * u) >= PAN_CONTACT_Z, car=0.0, clift=CASE_LIFT, active=0))

    # 7. Retract pan straight out over flared ESD drop-funnel
    add("7/12  Retract Loaded Pan Over ESD Funnel", 1.05,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * u, lift=LIFT_STROKE,
                     carry=True, car=0.0, clift=CASE_LIFT, active=0))

    # 8a. Invert pan 170° smoothly via flat 0.9° NEMA 14 + 3:1 (12T→36T) spur gears
    add("8/12  NEMA 14 3:1 Dump (170° Pour Into Case)", 0.65,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL, lift=LIFT_STROKE, dump=DUMP_ANGLE * u,
                     carry=True, car=0.0, clift=CASE_LIFT, active=0))

    # 8b. Dwell pouring smokeless powder into sealed brass case
    add("8/12  Dwell — Powder Filling Sealed Case", 0.75,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL, lift=LIFT_STROKE, dump=DUMP_ANGLE,
                     carry=True, car=0.0, clift=CASE_LIFT, active=0, charged=(0,) if u > 0.4 else ()))

    # 8c. Return pan upright to 0.0° level rest-stop
    add("9/12  Return Pan Level (0.0°) & Back to Scale", 0.55,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL, lift=LIFT_STROKE, dump=DUMP_ANGLE * (1.0 - u),
                     carry=True, car=0.0, clift=CASE_LIFT, active=0, charged=(0,)))

    # 9a. Carry empty pan rearward over scale platen
    add("9/12  Return Pan Level (0.0°) & Back to Scale", 0.95,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * (1.0 - u), lift=LIFT_STROKE,
                     carry=True, car=0.0, clift=CASE_LIFT, active=0, charged=(0,)))

    # 9b. Lower pan gently onto load cell
    add("9/12  MG90S Lower Pan Gently on Load Cell", 0.45,
        lambda u: st(cov=COVER_STROKE, y=0.0, lift=LIFT_STROKE * (1.0 - u),
                     carry=(LIFT_STROKE * (1.0 - u)) >= PAN_CONTACT_Z,
                     car=0.0, clift=CASE_LIFT, active=0, charged=(0,)))

    # 9c. Withdraw fork cleanly to park
    add("10/12 Withdraw Fork & Close VHB Draft Cover", 0.85,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * u, car=0.0, clift=CASE_LIFT, active=0, charged=(0,)))

    # 10. Close clear draft cover onto ChargeMaster deck
    add("10/12 Withdraw Fork & Close VHB Draft Cover", 0.75,
        lambda u: st(cov=COVER_STROKE * (1.0 - u), car=0.0, clift=CASE_LIFT, active=0, charged=(0,)))

    # 11a. Lower charged brass case -14 mm clear of Z=86 funnel nozzle!
    add("11/12 Lower Charged Case (-14 mm Clear)", 0.65,
        lambda u: st(car=0.0, clift=CASE_LIFT * (1.0 - u), active=0, charged=(0,)))

    # 11b. Rotate carousel +30° -> advances charged Case #01 & indexes Case #02!
    add("11/12 Rotate 4:1 Carousel (+30°) → Case #02", 0.85,
        lambda u: st(car=30.0 * u, clift=0.0, active=1, charged=(0,)))

    # 12. Raise next empty brass case (#02) +14 mm into ESD funnel!
    add("12/12 Raise Case #02 Into Nozzle — Ready!", 0.75,
        lambda u: st(car=30.0, clift=CASE_LIFT * u, active=1, charged=(0,)))

    # Final brief dwell
    add("12/12 Case #02 Seated — Ready for Next Charge", 0.50,
        lambda u: st(car=30.0, clift=CASE_LIFT, active=1, charged=(0,)))

    return frames


def ensure_doc():
    doc_name = "ChargeMaster_AutoDump_V5"
    if doc_name in App.listDocuments():
        doc = App.getDocument(doc_name)
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        doc = App.openDocument(os.path.join(here, "ChargeMaster_AutoDump_V5.FCStd"))
    App.setActiveDocument(doc.Name)
    return doc


def _apply_frame(doc, v5_mod, d):
    v5_mod.apply_v5_state(
        doc,
        cov_z=d["cov_z"], y_off=d["y_off"], z_lift=d["z_lift"], dump_deg=d["dump_deg"],
        carry=d["carry"], car_deg=d["car_deg"], case_lift=d["case_lift"],
        active_case_idx=d["active_case"], btn_press=d["btn_press"],
    )
    # Visually highlight charged brass cases slightly deeper gold
    charged_set = set(d.get("charged", ()))
    for k in range(12):
        c = doc.getObject(f"Brass_Case_{k:02d}")
        if c and c.ViewObject:
            c.ViewObject.ShapeColor = (0.35, 0.78, 0.42) if k in charged_set else (0.85, 0.68, 0.22)


def setup_hero_camera(doc, v5_mod):
    view = Gui.ActiveDocument.ActiveView
    v5_mod.apply_v5_state(doc, cov_z=COVER_STROKE, y_off=-Y_TRAVEL / 2.0, z_lift=LIFT_STROKE,
                          dump_deg=0.0, carry=False, car_deg=0.0, case_lift=CASE_LIFT, active_case_idx=0)
    view.viewIsometric()
    view.fitAll()
    cam_str = view.getCamera()
    cam_str = re.sub(r"height\s+([0-9.eE+-]+)", lambda m: f"height {float(m.group(1)) * 1.14:.4f}", cam_str, count=1)
    # Prevent Coin3D near-plane clipping on foreground carousel / start pod
    cam_str = re.sub(r"nearDistance\s+[0-9.eE+-]+", "nearDistance 1.0", cam_str)
    cam_str = re.sub(r"farDistance\s+[0-9.eE+-]+", "farDistance 8000.0", cam_str)
    view.setCamera(cam_str)
    Gui.updateGui()
    return view


def render_chunk(out_dir, start_idx=0, end_idx=None, width=1280, height=720, fps=18, init_cam=False):
    """Render a slice [start_idx:end_idx] of frames cleanly without blocking."""
    os.makedirs(out_dir, exist_ok=True)
    v5_mod = _load_v5()
    doc = ensure_doc()
    frames = build_v5_keyframes(fps=fps)
    if init_cam:
        setup_hero_camera(doc, v5_mod)
    view = Gui.ActiveDocument.ActiveView

    if end_idx is None or end_idx > len(frames):
        end_idx = len(frames)

    for idx in range(start_idx, end_idx):
        _apply_frame(doc, v5_mod, frames[idx])
        Gui.updateGui()
        fname = os.path.join(out_dir, f"frame_{idx:04d}.png")
        view.saveImage(fname, width, height, "White")

    meta = []
    for idx, d in enumerate(frames):
        item = dict(d)
        item["idx"] = idx
        item["file"] = os.path.join(out_dir, f"frame_{idx:04d}.png")
        meta.append(item)
    with open(os.path.join(out_dir, "frames_meta.json"), "w") as f:
        json.dump(meta, f, indent=2)

    return start_idx, end_idx, len(frames)


def play_live(loops=1, fps=20):
    v5_mod = _load_v5()
    doc = ensure_doc()
    setup_hero_camera(doc, v5_mod)
    frames = build_v5_keyframes(fps=fps)
    dt = 1.0 / float(fps)
    for _ in range(loops):
        for d in frames:
            t0 = time.time()
            _apply_frame(doc, v5_mod, d)
            Gui.updateGui()
            rem = dt - (time.time() - t0)
            if rem > 0:
                time.sleep(rem)


if __name__ == "__main__":
    play_live(loops=1, fps=20)

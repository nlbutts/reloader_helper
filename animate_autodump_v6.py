"""Animate the complete ChargeMaster Auto-Dump V6 cycle (STARELO 12 mm B09BKW2QDR Switch +
12-Pos Dual-Caliber Carousel + Universal Ø9.0 mm Elevator into Real Lyman Aluminum Funnel +
Compact +60 mm VHB Cover Lift + MG90S Pan Lift + Flat NEMA 14 3:1 170° Pour) in FreeCAD.

Usage in FreeCAD Python console:
    import animate_autodump_v6 as anim6
    anim6.play_live(loops=1, fps=20)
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
COVER_STROKE = 60.0
LIFT_STROKE = 8.5
PAN_CONTACT_Z = 2.5
DUMP_ANGLE = 170.0
CASE_LIFT_65 = 9.0   # 6.5mm Creedmoor seats 5.8 mm inside Lyman .25/6.5mm orange insert!


def _load_v6():
    here = os.path.dirname(os.path.abspath(__file__))
    spec = importlib.util.spec_from_file_location("v6", os.path.join(here, "build_autodump_v6.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ease(t):
    t = max(0.0, min(1.0, t))
    return 0.5 - 0.5 * math.cos(math.pi * t)


def build_v6_keyframes(fps=18):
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

    # 1. Press STARELO 12 mm Blue-LED Switch
    add("1/12  Press 12 mm Blue-LED Start Switch", 0.70,
        lambda u: st(car=-30.0, clift=0.0, active=0, btn=1.8 * math.sin(math.pi * u)))
    # 2. Rotate 4:1 NEMA 14 carousel +30° -> index Case #01
    add("2/12  Rotate 4:1 Carousel (+30°) → Case #01", 0.85,
        lambda u: st(car=-30.0 * (1.0 - u), clift=0.0, active=0))
    # 3. Raise 6.5 CM Case #01 +9.0 mm into Lyman .25/6.5mm orange anodized insert!
    add("3/12  MG90S Elevator (+9 mm Into Lyman Insert)", 0.65,
        lambda u: st(car=0.0, clift=CASE_LIFT_65 * u, active=0))
    # 4. Lift VHB clear cover +60 mm via compact 148 mm NEMA 17 column
    add("4/12  Compact NEMA 17 Cover Lift (+60 mm VHB)", 0.75,
        lambda u: st(cov=COVER_STROKE * u, car=0.0, clift=CASE_LIFT_65, active=0))
    # 5. Advance Y-Reach fork under real 88 mm RCBS double-spout pan
    add("5/12  Advance Y-Reach Fork Under RCBS Pan", 0.95,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * (1.0 - u), car=0.0, clift=CASE_LIFT_65, active=0))
    # 6. MG90S Pan Short-Lift (+8.5 mm off load cell)
    add("6/12  MG90S Pan Lift (+8.5 mm Off Platen)", 0.50,
        lambda u: st(cov=COVER_STROKE, y=0.0, lift=LIFT_STROKE * u,
                     carry=(LIFT_STROKE * u) >= PAN_CONTACT_Z, car=0.0, clift=CASE_LIFT_65, active=0))
    # 7. Retract loaded pan over Lyman machined aluminum funnel
    add("7/12  Retract Pan Over Lyman Aluminum Funnel", 1.05,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * u, lift=LIFT_STROKE,
                     carry=True, car=0.0, clift=CASE_LIFT_65, active=0))
    # 8a. 170° smooth dump via flat 0.9° NEMA 14 + 3:1 gears
    add("8/12  NEMA 14 3:1 Dump (170° Into Lyman Funnel)", 0.65,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL, lift=LIFT_STROKE, dump=DUMP_ANGLE * u,
                     carry=True, car=0.0, clift=CASE_LIFT_65, active=0))
    # 8b. Dwell pouring powder
    add("8/12  Dwell — Powder Filling Sealed Case", 0.75,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL, lift=LIFT_STROKE, dump=DUMP_ANGLE,
                     carry=True, car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,) if u > 0.4 else ()))
    # 9a-c. Return pan level, carry back to scale, set gently on load cell
    add("9/12  Return Pan Level (0.0°) & Back to Scale", 0.55,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL, lift=LIFT_STROKE, dump=DUMP_ANGLE * (1.0 - u),
                     carry=True, car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,)))
    add("9/12  Return Pan Level (0.0°) & Back to Scale", 0.95,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * (1.0 - u), lift=LIFT_STROKE,
                     carry=True, car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,)))
    add("9/12  MG90S Lower Pan Gently on Load Cell", 0.45,
        lambda u: st(cov=COVER_STROKE, y=0.0, lift=LIFT_STROKE * (1.0 - u),
                     carry=(LIFT_STROKE * (1.0 - u)) >= PAN_CONTACT_Z,
                     car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,)))
    # 10. Withdraw fork & close VHB cover
    add("10/12 Withdraw Fork & Close VHB Draft Cover", 0.85,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * u, car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,)))
    add("10/12 Withdraw Fork & Close VHB Draft Cover", 0.70,
        lambda u: st(cov=COVER_STROKE * (1.0 - u), car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,)))
    # 11. Lower charged Case #01 clear of Lyman insert & rotate carousel +30° -> Case #02
    add("11/12 Lower Charged Case (-9 mm Clear)", 0.60,
        lambda u: st(car=0.0, clift=CASE_LIFT_65 * (1.0 - u), active=0, charged=(0,)))
    add("11/12 Rotate 4:1 Carousel (+30°) → Case #02", 0.85,
        lambda u: st(car=30.0 * u, clift=0.0, active=1, charged=(0,)))
    # 12. Raise Case #02 into Lyman insert
    add("12/12 Raise Case #02 Into Lyman Insert — Ready!", 0.70,
        lambda u: st(car=30.0, clift=CASE_LIFT_65 * u, active=1, charged=(0,)))
    add("12/12 Case #02 Seated — Ready for Next Charge", 0.50,
        lambda u: st(car=30.0, clift=CASE_LIFT_65, active=1, charged=(0,)))
    return frames


def ensure_doc():
    doc_name = "ChargeMaster_AutoDump_V6"
    if doc_name in App.listDocuments():
        doc = App.getDocument(doc_name)
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        doc = App.openDocument(os.path.join(here, "ChargeMaster_AutoDump_V6.FCStd"))
    App.setActiveDocument(doc.Name)
    return doc


def _apply_frame(doc, v6_mod, d):
    v6_mod.apply_v6_state(
        doc,
        cov_z=d["cov_z"], y_off=d["y_off"], z_lift=d["z_lift"], dump_deg=d["dump_deg"],
        carry=d["carry"], car_deg=d["car_deg"], case_lift=d["case_lift"],
        active_case_idx=d["active_case"], btn_press=d["btn_press"],
    )
    charged_set = set(d.get("charged", ()))
    for k in range(12):
        c = doc.getObject(f"Brass_Case_{k:02d}")
        if c and c.ViewObject:
            c.ViewObject.ShapeColor = (0.35, 0.78, 0.42) if k in charged_set else (0.85, 0.68, 0.22)


def setup_hero_camera(doc, v6_mod):
    view = Gui.ActiveDocument.ActiveView
    v6_mod.apply_v6_state(doc, cov_z=COVER_STROKE, y_off=-Y_TRAVEL / 2.0, z_lift=LIFT_STROKE,
                          dump_deg=0.0, carry=False, car_deg=0.0, case_lift=CASE_LIFT_65, active_case_idx=0)
    view.viewIsometric()
    view.fitAll()
    cam_str = view.getCamera()
    cam_str = re.sub(r"height\s+([0-9.eE+-]+)", lambda m: f"height {float(m.group(1)) * 1.12:.4f}", cam_str, count=1)
    cam_str = re.sub(r"nearDistance\s+[0-9.eE+-]+", "nearDistance 1.0", cam_str)
    cam_str = re.sub(r"farDistance\s+[0-9.eE+-]+", "farDistance 8000.0", cam_str)
    view.setCamera(cam_str)
    Gui.updateGui()
    return view


def render_chunk(out_dir, start_idx=0, end_idx=None, width=1280, height=720, fps=18, init_cam=False):
    os.makedirs(out_dir, exist_ok=True)
    v6_mod = _load_v6()
    doc = ensure_doc()
    frames = build_v6_keyframes(fps=fps)
    if init_cam:
        setup_hero_camera(doc, v6_mod)
    view = Gui.ActiveDocument.ActiveView

    if end_idx is None or end_idx > len(frames):
        end_idx = len(frames)

    for idx in range(start_idx, end_idx):
        _apply_frame(doc, v6_mod, frames[idx])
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
    v6_mod = _load_v6()
    doc = ensure_doc()
    setup_hero_camera(doc, v6_mod)
    frames = build_v6_keyframes(fps=fps)
    dt = 1.0 / float(fps)
    for _ in range(loops):
        for d in frames:
            t0 = time.time()
            _apply_frame(doc, v6_mod, d)
            Gui.updateGui()
            rem = dt - (time.time() - t0)
            if rem > 0:
                time.sleep(rem)


if __name__ == "__main__":
    play_live(loops=1, fps=20)

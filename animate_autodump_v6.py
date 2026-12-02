"""Animate the complete ChargeMaster Auto-Dump V6.5 cycle (STARELO 12 mm B09BKW2QDR Enable/Disable Switch +
12-Pos Direct-Drive 6-Spoke Carousel + MG995 Elevator into Real Lyman Aluminum Funnel +
True 14T Involute Rack-and-Pinion +60 mm VHB Cover Lift + MG995 +5.5/+14 mm Pan Lift +
Straight Horizontal Direct-Drive NEMA 14 170° Captive Pour) in FreeCAD.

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
LIFT_PICKUP = 5.5    # Clears platen (+5.5 mm) AND stays +5.68 mm below CM_Dispense_Tube!
LIFT_DUMP = 14.0     # Full 7.0 mm MG995 cam lift clears Lyman aluminum funnel 0..170°!
PAN_CONTACT_Z = 2.0
DUMP_ANGLE = 170.0
CASE_LIFT_65 = 8.0   # 6.5mm Creedmoor seats 5.8 mm inside Lyman .25/6.5mm orange insert!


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

    # 1. Press STARELO 12 mm Blue-LED Enable/Disable Switch
    add("1/12  Press 12 mm Enable/Disable Switch", 0.65,
        lambda u: st(car=-30.0, clift=0.0, active=0, btn=1.8 * math.sin(math.pi * u)))
    # 2. Rotate 1:1 Direct-Drive NEMA 14 6-spoke carousel +30° -> index Case #01
    add("2/12  Direct-Drive 6-Spoke Carousel (+30°) → Case #01", 0.80,
        lambda u: st(car=-30.0 * (1.0 - u), clift=0.0, active=0))
    # 3. Raise 6.5 CM Case #01 +8.0 mm into Lyman .25/6.5mm orange anodized insert via MG995!
    add("3/12  MG995 Elevator (+8 mm Into Lyman Insert)", 0.60,
        lambda u: st(car=0.0, clift=CASE_LIFT_65 * u, active=0))
    # 4. Lift VHB clear cover +60 mm via true 14T involute rack-and-pinion NEMA 17 column
    add("4/12  14T Rack & Pinion Cover Lift (+60 mm VHB)", 0.75,
        lambda u: st(cov=COVER_STROKE * u, car=0.0, clift=CASE_LIFT_65, active=0))
    # 5. Advance captive pan cradle under real 88 mm RCBS double-spout pan
    add("5/12  Advance Captive Pan Cradle Under RCBS Pan", 0.90,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * (1.0 - u), car=0.0, clift=CASE_LIFT_65, active=0))
    # 6. MG995 Short-Lift (+5.5 mm off load cell — clears platen AND dispense tube!)
    add("6/12  MG995 Short-Lift (+5.5 mm Clears Platen & Tube)", 0.50,
        lambda u: st(cov=COVER_STROKE, y=0.0, lift=LIFT_PICKUP * u,
                     carry=(LIFT_PICKUP * u) >= PAN_CONTACT_Z, car=0.0, clift=CASE_LIFT_65, active=0))
    # 7. Retract loaded pan & ramp MG995 lift +5.5 -> +14.0 mm once clear of dispense tube!
    add("7/12  Retract & Lift (+14 mm Over Lyman Funnel)", 1.05,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * u,
                     lift=LIFT_PICKUP + (LIFT_DUMP - LIFT_PICKUP) * max(0.0, min(1.0, (u - 0.35) / 0.55)),
                     carry=True, car=0.0, clift=CASE_LIFT_65, active=0))
    # 8a. 170° smooth pour via straight horizontal 1:1 Direct-Drive NEMA 14!
    add("8/12  Direct-Drive NEMA 14 Pour (170° Captive Lock)", 0.65,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL, lift=LIFT_DUMP, dump=DUMP_ANGLE * u,
                     carry=True, car=0.0, clift=CASE_LIFT_65, active=0))
    # 8b. Dwell pouring powder
    add("8/12  Dwell — Powder Filling Sealed 6.5 CM Case", 0.70,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL, lift=LIFT_DUMP, dump=DUMP_ANGLE,
                     carry=True, car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,) if u > 0.4 else ()))
    # 9a-c. Return pan level, lower to +5.5 mm on approach to scale, set gently on load cell
    add("9/12  Return Pan Level (0.0°) & Carry to Scale", 0.55,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL, lift=LIFT_DUMP, dump=DUMP_ANGLE * (1.0 - u),
                     carry=True, car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,)))
    add("9/12  Return Pan Level (0.0°) & Carry to Scale", 0.95,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * (1.0 - u),
                     lift=LIFT_DUMP - (LIFT_DUMP - LIFT_PICKUP) * max(0.0, min(1.0, (u - 0.10) / 0.50)),
                     carry=True, car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,)))
    add("9/12  MG995 Lower Pan Gently on Load Cell", 0.45,
        lambda u: st(cov=COVER_STROKE, y=0.0, lift=LIFT_PICKUP * (1.0 - u),
                     carry=(LIFT_PICKUP * (1.0 - u)) >= PAN_CONTACT_Z,
                     car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,)))
    # 10. Withdraw cradle & close VHB cover
    add("10/12 Withdraw Cradle & Close VHB Draft Cover", 0.85,
        lambda u: st(cov=COVER_STROKE, y=-Y_TRAVEL * u, car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,)))
    add("10/12 Withdraw Cradle & Close VHB Draft Cover", 0.70,
        lambda u: st(cov=COVER_STROKE * (1.0 - u), car=0.0, clift=CASE_LIFT_65, active=0, charged=(0,)))
    # 11. Lower charged Case #01 clear of Lyman insert & rotate direct-drive carousel +30° -> Case #02
    add("11/12 Lower Charged Case (-8 mm Clear)", 0.55,
        lambda u: st(car=0.0, clift=CASE_LIFT_65 * (1.0 - u), active=0, charged=(0,)))
    add("11/12 Direct-Drive Carousel (+30°) → Case #02", 0.80,
        lambda u: st(car=30.0 * u, clift=0.0, active=1, charged=(0,)))
    # 12. Raise Case #02 into Lyman insert
    add("12/12 Raise Case #02 Into Lyman Insert — Ready!", 0.65,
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
    view.setAnimationEnabled(False)
    view.setCameraType("Orthographic")
    v6_mod.apply_v6_state(doc, cov_z=COVER_STROKE, y_off=-Y_TRAVEL / 2.0, z_lift=LIFT_DUMP,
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

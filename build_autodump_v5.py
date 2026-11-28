"""Generate ChargeMaster_AutoDump_V5.FCStd — Final MG90S + 4-Stepper Redesign
(Raspberry Pi 4/5 + Waveshare PCA9685 HAT + BTT SKR Mini E3 V3.0 + 2x NEMA 17 + 2x 0.9 deg NEMA 14 Round + 2x MG90S).

Key V5 Upgrades:
  1. ONLY MG90S Servos Used (Zero DS3218 / MG995 / MG996R required!):
     - Motor 3 (8.5 mm Pan Short-Lift): MG90S (HAT CH 0, 4.25 mm self-locking cam, 26x margin)
     - Motor 6 (+14 mm Case Elevator):  MG90S (HAT CH 1, 7.0 mm self-locking cam tucked inside 24 mm deck, 70x margin!)
  2. Flat 0.9 deg NEMA 14 Round Stepper for 170 deg Powder Dump (Motor 4 -> SKR EM):
     - Mounted flat on Short_Lift_Block with a 3D-printed 3:1 spur gear drive (12T -> 36T, 24 mm center distance)
       + 608ZZ fork hub bearing -> 7.65 Ncm output torque (8.3x margin!), 19,200 usteps/rev, whisper-quiet pouring!
     - Integrated printed 0.0 deg hard level rest-stop enables sensorless homing via SKR E0-DIAG (zero carriage switches!).
  3. Minimal / Zero Endstop Architecture:
     - M1 (YM), M2 (ZAM), M4 (EM): Built-in TMC2209 StallGuard4 sensorless homing (Y-DIAG, Z-DIAG, E0-DIAG jumpers!)
     - M3 & M6 (MG90S Servos): Absolute internal feedback (no endstops!)
     - M5 (Carousel XM): Optional 1x A3144 Hall Sensor on 3-pin E0-STOP (+5V/GND/PC15) + molded manual zero-index arrow!
  4. Physical 3D Wire Routing & Cable Channels (Group 08):
     - Integrated riser cable slots, strain-relief clips, moving Y-carriage flexible braided harness loop, and rear
       150 mm slide-out tray service loops modeled in 3D for collision verification!
"""

import importlib.util
import math
import os
import FreeCAD as App
import Part

try:
    import FreeCADGui as Gui
    HAS_GUI = App.GuiUp
except Exception:
    HAS_GUI = False

V = App.Vector

V5_PARAMS = {
    "Base_XMin":           -36.0,
    "Base_XMax":           196.0,   # 232 x 236 mm front + rear Bambu P1S tiles (<=256!)
    "Base_YMin":          -196.0,
    "Base_YMax":           276.0,
    "Base_Thickness":       10.0,
    "CM_Elevation_Z":      145.0,
    "Cover_Lift_Stroke":    75.0,
    "Dump_Center_Y":       -72.0,
    "Pick_Center_Y":       121.0,
    "Y_Travel":            193.0,
    "Pan_Lift_Stroke":       8.5,
    "Tine_L_X":             30.0,
    "Tine_R_X":             97.0,
    "Tine_Width":            6.0,
    "Tine_Thick":            3.0,
    "Tine_Insert_Top_Z":   213.0,
    "Fork_Pivot_Z":        218.0,
    "Dump_Angle_Deg":      170.0,
    "Funnel_Mouth_Z":      144.0,
    "Funnel_Mouth_OD":      96.0,
    "Funnel_Spout_Z":       86.0,   # Raised +2 mm -> 3.23 mm clear for 6.5 CM (48.77 mm) & 6.7 mm seal for .223 (44.70 mm)!
    "Carousel_Center_X":    63.5,
    "Carousel_Center_Y":  -120.0,
    "Carousel_Pitch_R":     48.0,
    "Carousel_OD":         122.0,
    "Carousel_Deck_Z":      34.0,
    "Carousel_Wheel_H":     26.0,
    "Case_Height_65CM":     48.77,  # Exact SAAMI 6.5mm Creedmoor length (lowered Z=82.77, raised Z=96.77 -> 10.8 mm in nozzle!)
    "Case_Height_223":      44.70,  # Exact SAAMI .223 Remington length (lowered Z=78.70, raised Z=92.70 -> 6.7 mm in nozzle!)
    "Case_Lift_Stroke":     14.0,
    "Plunger_OD":            9.0,   # Universal Ø9.0 mm plunger fits BOTH Ø12.6 mm (6.5 CM) AND Ø10.2 mm (.223) pockets!
    "Carousel_Stations":    12,
    "Start_Btn_X":         -12.0,
    "Start_Btn_Y":        -166.0,
}

# Colors
COL_BASE_PLATE  = (0.72, 0.75, 0.78)
COL_PRINT_ORG   = (0.86, 0.44, 0.14)
COL_PRINT_SLATE = (0.28, 0.32, 0.38)
COL_PRINT_BLUE  = (0.18, 0.44, 0.78)
COL_CAROUSEL    = (0.15, 0.38, 0.68)
COL_DECK_DARK   = (0.22, 0.26, 0.31)
COL_VHB_RED     = (0.85, 0.12, 0.12)
COL_STEEL       = (0.78, 0.80, 0.84)
COL_SERVO_BLUE  = (0.12, 0.42, 0.78)   # Signature MG90S translucent/metallic blue!
COL_STEPPER_BLK = (0.11, 0.12, 0.14)
COL_STEPPER_ALU = (0.76, 0.78, 0.81)
COL_FUNNEL_ESD  = (0.22, 0.24, 0.27)
COL_BRASS_CASE  = (0.86, 0.71, 0.24)
COL_START_GREEN = (0.16, 0.82, 0.34)
COL_ESTOP_RED   = (0.88, 0.14, 0.14)
# Wire harness colors (for clear 3D routing visualization)
COL_WIRE_PWR    = (0.86, 0.16, 0.16)   # Red 12 V / E-Stop bus
COL_WIRE_STEP   = (0.12, 0.62, 0.56)   # Teal 4-wire stepper harnesses
COL_WIRE_SERVO  = (0.94, 0.55, 0.10)   # Orange braided Y-carriage flexible loom
COL_WIRE_SENS   = (0.62, 0.20, 0.72)   # Purple Start Pod & Hall sensor cable


def _load_cm_module():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "build_chargemaster_link.py")
    spec = importlib.util.spec_from_file_location("build_chargemaster_link", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_mg90s_shape(pos, rot_deg=(0, 0, 0)):
    """Exact MG90S micro metal-gear servo: 22.8 x 12.2 x 28.5 mm body, 32.2 mm ears, shaft at top."""
    body = Part.makeBox(22.8, 12.2, 22.5, V(-11.4, -6.1, 0.0))
    ears = Part.makeBox(32.2, 12.2, 2.5, V(-16.1, -6.1, 16.0))
    gear_cap = Part.makeCylinder(5.8, 4.0, V(-5.4, 0.0, 22.5))
    shaft = Part.makeCylinder(2.4, 4.0, V(-5.4, 0.0, 26.5))
    shp = body.fuse(ears).fuse(gear_cap).fuse(shaft).removeSplitter()
    rx, ry, rz = rot_deg
    r = App.Rotation(rz, ry, rx)
    shp.Placement = App.Placement(pos, r)
    return shp


def make_nema17_shape(face_center, shaft_dir, body_len=38.0, shaft_len=23.5):
    w = 42.3
    body = Part.makeBox(w, w, body_len, V(-w / 2.0, -w / 2.0, -body_len))
    pilot = Part.makeCylinder(11.0, 2.0, V(0, 0, 0), V(0, 0, 1))
    shaft = Part.makeCylinder(2.5, shaft_len, V(0, 0, 0), V(0, 0, 1))
    shp = body.fuse(pilot).fuse(shaft).removeSplitter()
    rot = App.Rotation(V(0, 0, 1), shaft_dir)
    shp.Placement = App.Placement(face_center, rot)
    return shp


def make_nema14_round_shape(face_center, shaft_dir, ear_angle_deg=0.0, body_len=14.95, shaft_len=15.0):
    body = Part.makeCylinder(18.0, body_len, V(0, 0, -body_len), V(0, 0, 1))
    ears = Part.makeBox(43.84, 10.0, 3.5, V(-21.92, -5.0, -3.5))
    ears = ears.fuse(Part.makeCylinder(5.0, 3.5, V(-21.92, 0.0, -3.5)))
    ears = ears.fuse(Part.makeCylinder(5.0, 3.5, V(21.92, 0.0, -3.5)))
    ears = ears.cut(Part.makeCylinder(1.6, 5.0, V(-21.92, 0.0, -4.0)))
    ears = ears.cut(Part.makeCylinder(1.6, 5.0, V(21.92, 0.0, -4.0)))
    pilot = Part.makeCylinder(11.0, 1.5, V(0, 0, 0), V(0, 0, 1))
    shaft = Part.makeCylinder(2.5, shaft_len, V(0, 0, 0), V(0, 0, 1))
    shp = body.fuse(ears).fuse(pilot).fuse(shaft).removeSplitter()
    rot = App.Rotation(V(0, 0, 1), shaft_dir)
    if abs(ear_angle_deg) > 1e-6:
        rot = rot.multiply(App.Rotation(V(0, 0, 1), ear_angle_deg))
    shp.Placement = App.Placement(face_center, rot)
    return shp


def make_spur_gear_visual(center, axis_dir, pitch_r, teeth, thick, bore_r=2.6, rot_deg=0.0):
    g = Part.makeCylinder(pitch_r - 0.6, thick, V(0, 0, 0), V(0, 0, 1))
    for k in range(teeth):
        a = k * 2.0 * math.pi / float(teeth)
        tx = (pitch_r + 0.15) * math.cos(a)
        ty = (pitch_r + 0.15) * math.sin(a)
        g = g.fuse(Part.makeCylinder(max(0.75, 0.45 * (2.0 * math.pi * pitch_r / teeth) * 0.55), thick, V(tx, ty, 0), V(0, 0, 1)))
    if bore_r > 0:
        g = g.cut(Part.makeCylinder(bore_r, thick + 2.0, V(0, 0, -1.0), V(0, 0, 1)))
    rot = App.Rotation(V(0, 0, 1), axis_dir)
    if abs(rot_deg) > 1e-6:
        rot = rot.multiply(App.Rotation(V(0, 0, 1), rot_deg))
    g.Placement = App.Placement(center, rot)
    return g


def make_wire_pipe(pts, radius=2.2):
    """Smooth rounded-corner 3D cable harness pipe through a list of App.Vector points."""
    segs = []
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        dv = p1 - p0
        L = dv.Length
        if L > 0.5:
            segs.append(Part.makeCylinder(radius, L, p0, dv))
        if i > 0:
            segs.append(Part.makeSphere(radius, p0))
    return Part.makeCompound(segs)


def make_brass_case_shape(x, y, z0, caliber="65cm"):
    """True-SAAMI bottleneck brass case: '65cm' (48.77 mm, Ø12.01 rim, Ø7.49 neck) or '223' (44.70 mm, Ø9.60 rim, Ø6.43 neck)."""
    if caliber == "223":
        h, r_rim, r_grv, r_b0, r_b1, r_nk, r_bore = 44.70, 4.80, 4.15, 4.75, 4.50, 3.22, 2.84
        shld_h, nk_h = 4.0, 5.2
    else:  # 6.5mm Creedmoor SAAMI
        h, r_rim, r_grv, r_b0, r_b1, r_nk, r_bore = 48.77, 6.00, 5.15, 5.95, 5.75, 3.75, 3.32
        shld_h, nk_h = 4.6, 6.8
    rim = Part.makeCylinder(r_rim, 1.4, V(x, y, z0))
    groove = Part.makeCylinder(r_grv, 1.9, V(x, y, z0 + 1.4))
    body_h = h - 3.3 - shld_h - nk_h
    body = Part.makeCone(r_b0, r_b1, body_h, V(x, y, z0 + 3.3))
    shld = Part.makeCone(r_b1, r_nk, shld_h, V(x, y, z0 + 3.3 + body_h))
    neck = Part.makeCylinder(r_nk, nk_h, V(x, y, z0 + h - nk_h))
    bore = Part.makeCylinder(r_bore, 14.0, V(x, y, z0 + h - 13.0))
    return rim.fuse(groove).fuse(body).fuse(shld).fuse(neck).cut(bore).removeSplitter()


def build_v5_assembly(save_path=None):
    P = V5_PARAMS
    Z_CM = P["CM_Elevation_Z"]
    CX = 63.5
    Y_CX = 170.0
    PICK_Y = P["Pick_Center_Y"]
    DUMP_Y = P["Dump_Center_Y"]
    CAR_X = P["Carousel_Center_X"]
    CAR_Y = P["Carousel_Center_Y"]
    CAR_R = P["Carousel_Pitch_R"]
    DECK_Z = P["Carousel_Deck_Z"]

    cm_mod = _load_cm_module()
    cm_doc = cm_mod.build_model(save_path=None)

    doc_name = "ChargeMaster_AutoDump_V5"
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    App.setActiveDocument(doc_name)

    sheet = doc.addObject("Spreadsheet::Sheet", "Design_Params_V5")
    sheet.Label = "V5 MG90S + 4-Stepper Parameters (mm)"
    sheet.set("A1", "Parameter")
    sheet.set("B1", "Value")
    for idx, (k, val) in enumerate(P.items(), start=2):
        sheet.set(f"A{idx}", k)
        sheet.set(f"B{idx}", str(val))

    root = doc.addObject("App::Part", "AutoDump_V5")
    root.Label = "ChargeMaster Auto-Dump V5 (MG90S + 4-Stepper + Wire Routing)"

    def add_part(parent, name, label, shape, color, transparency=0):
        obj = doc.addObject("Part::Feature", name)
        obj.Label = label
        obj.Shape = shape
        parent.addObject(obj)
        if HAS_GUI and obj.ViewObject:
            obj.ViewObject.ShapeColor = color
            obj.ViewObject.Transparency = transparency
            obj.ViewObject.DisplayMode = "Flat Lines"
        return obj

    # -------------------------------------------------------------------------
    # 00. ELEVATED RCBS CHARGEMASTER LINK
    # -------------------------------------------------------------------------
    grp_cm = doc.addObject("App::Part", "Stock_ChargeMaster")
    grp_cm.Label = "00 RCBS ChargeMaster Link (Elevated)"
    grp_cm.Placement = App.Placement(V(0, 0, Z_CM), App.Rotation())
    root.addObject(grp_cm)

    draft_cover_shape = None
    pan_shape = None
    for o in cm_doc.Objects:
        if o.TypeId != "Part::Feature":
            continue
        col = o.ViewObject.ShapeColor[:3] if (HAS_GUI and o.ViewObject) else (0.5, 0.5, 0.5)
        tr = o.ViewObject.Transparency if (HAS_GUI and o.ViewObject) else 0
        if o.Name == "Draft_Cover":
            draft_cover_shape = o.Shape.copy()
            continue
        if o.Name == "Powder_Pan":
            pan_shape = o.Shape.copy()
            add_part(grp_cm, "CM_Powder_Pan_OnScale", "Powder Pan (On Scale)", o.Shape.copy(), col, tr)
            continue
        add_part(grp_cm, f"CM_{o.Name}", o.Label, o.Shape.copy(), col, tr)

    App.closeDocument(cm_doc.Name)
    App.setActiveDocument(doc_name)

    # -------------------------------------------------------------------------
    # 01. 2-PIECE 3D-PRINTED BASE PLATE & ELEVATED RISER (With Molded Wire Channels!)
    # -------------------------------------------------------------------------
    grp_base = doc.addObject("App::Part", "Base_And_Riser")
    grp_base.Label = "01 Printed Base Tiles & Riser Stand"
    root.addObject(grp_base)

    bw = P["Base_XMax"] - P["Base_XMin"]  # 232 x 236 mm per tile (<= 256 P1S bed!)
    base_f = Part.makeBox(bw, 236.0, P["Base_Thickness"], V(P["Base_XMin"], P["Base_YMin"], 0.0))
    # Shallow 4 mm cable raceway channels molded into Base_Tile_Front top surface (Start Pod & Carousel -> Riser Bay!)
    base_f = base_f.cut(Part.makeBox(10.0, 154.0, 4.5, V(-10.0, -145.0, 6.0)))    # Left channel: Start/E-Stop -> Front Arch
    base_f = base_f.cut(Part.makeBox(52.0, 10.0, 4.5, V(-10.0, -4.0, 6.0)))       # Turn inward into Riser Bay!
    base_f = base_f.cut(Part.makeBox(16.0, 56.0, 4.5, V(CX - 8.0, -56.0, 6.0)))   # Center channel: Carousel M5/M6 -> Front Arch
    base_r = Part.makeBox(bw, 236.0, P["Base_Thickness"], V(P["Base_XMin"], 40.0, 0.0))
    add_part(grp_base, "Base_Tile_Front", "Printed Base Tile Front (232x236x10, Wire Channels)", base_f, COL_BASE_PLATE)
    add_part(grp_base, "Base_Tile_Rear", "Printed Base Tile Rear (232x236x10)", base_r, (0.67, 0.70, 0.73))

    riser_h = Z_CM - P["Base_Thickness"]
    riser_outer = Part.makeBox(135.0, 275.0, riser_h, V(-4.0, -4.0, P["Base_Thickness"]))
    riser_inner = Part.makeBox(111.0, 251.0, riser_h - 12.0, V(8.0, 8.0, P["Base_Thickness"] - 1.0))
    riser = riser_outer.cut(riser_inner)
    riser = riser.cut(Part.makeBox(150.0, 175.0, 96.0, V(-10.0, 46.0, P["Base_Thickness"] + 12.0)))
    riser = riser.cut(Part.makeBox(84.0, 30.0, 96.0, V(21.5, -10.0, P["Base_Thickness"] + 12.0)))
    # Full-height rear drawer slot (Z = 10..118 mm)
    riser = riser.cut(Part.makeBox(111.0, 30.0, 108.0, V(8.0, 250.0, P["Base_Thickness"] - 0.5)))
    for fx, fy in [(18.0, 22.0), (109.0, 22.0), (20.0, 236.0), (107.0, 236.0)]:
        riser = riser.cut(Part.makeCylinder(11.0, 4.5, V(fx, fy, Z_CM - 3.5)))
    riser = riser.fuse(Part.makeBox(4.0, 260.0, 4.0, V(-4.0, 6.0, Z_CM)))
    riser = riser.fuse(Part.makeBox(4.0, 260.0, 4.0, V(127.0, 6.0, Z_CM)))
    riser = riser.fuse(Part.makeBox(135.0, 4.0, 4.0, V(-4.0, 267.0, Z_CM)))

    # Left wing (with vertical cable channel cut for Motor 2 NEMA 17 harness!)
    left_wing = Part.makeBox(30.0, 52.0, riser_h, V(-34.0, 99.0, P["Base_Thickness"])).cut(
        Part.makeBox(40.0, 30.0, 96.0, V(-38.0, 110.0, P["Base_Thickness"] + 12.0))
    )
    # Right rail deck (326 mm long: Y = -138..+188 -> drops stock UNCUT 300 mm rods & leadscrew straight in!)
    # Deck top at Z = 146.0 mm so SK8 (20 mm center) puts shafts at Z = 166.0 mm!
    # Molded 5.0 mm KP08 riser pads (Z = 146..151 mm) put KP08 (15 mm center) at exact coaxial Z = 166.0 mm!
    right_top = Part.makeBox(80.0, 326.0, 14.0, V(134.0, -138.0, 132.0))
    kp_pad_f = Part.makeBox(58.0, 16.0, 5.0, V(141.0, -136.0, 146.0))
    kp_pad_r = Part.makeBox(58.0, 16.0, 5.0, V(141.0, 150.0, 146.0))
    pier_f = Part.makeBox(56.0, 22.0, 122.0, V(138.0, -134.0, P["Base_Thickness"]))
    pier_m = Part.makeBox(56.0, 24.0, 122.0, V(138.0, 6.0, P["Base_Thickness"]))
    pier_r = Part.makeBox(56.0, 24.0, 122.0, V(138.0, 160.0, P["Base_Thickness"]))
    tie_web = Part.makeBox(8.0, 184.0, 122.0, V(130.5, 0.0, P["Base_Thickness"])).cut(
        Part.makeBox(14.0, 120.0, 70.0, V(128.0, 32.0, 35.0))
    )
    riser = riser.fuse(left_wing).fuse(right_top).fuse(kp_pad_f).fuse(kp_pad_r).fuse(pier_f).fuse(pier_m).fuse(pier_r).fuse(tie_web).removeSplitter()
    add_part(grp_base, "Riser_Stand", "3D-Printed Elevated Riser Stand (Wire Pass-Throughs)", riser, COL_PRINT_SLATE)

    # -------------------------------------------------------------------------
    # 02. VHB COVER LIFTER — MOTOR 2: STEPPERONLINE NEMA 17 (SKR ZAM + Z-DIAG Sensorless!)
    # -------------------------------------------------------------------------
    grp_cov_fix = doc.addObject("App::Part", "Cover_Lifter_Fixed")
    grp_cov_fix.Label = "02a Cover Lifter Column & NEMA 17 (Motor 2, Sensorless)"
    root.addObject(grp_cov_fix)

    col_back = Part.makeBox(12.0, 32.0, 209.0, V(-34.0, 109.0, Z_CM))
    col_rail = Part.makeBox(8.0, 16.0, 204.0, V(-22.0, 117.0, Z_CM + 2.0))
    col_bot = Part.makeBox(26.0, 36.0, 10.0, V(-34.0, 107.0, Z_CM))
    col_top = Part.makeBox(26.0, 36.0, 10.0, V(-34.0, 107.0, 344.0))
    # Rigid bottom hard-stop bumper at Z = 200..208 mm for StallGuard4 Z-DIAG sensorless homing!
    col_stop = Part.makeBox(14.0, 20.0, 8.0, V(-22.0, 115.0, 200.0))
    n17_flange = Part.makeBox(12.0, 48.0, 48.0, V(-34.0, 125.0 - 24.0, 252.0 - 24.0))
    n17_flange = n17_flange.cut(Part.makeCylinder(11.5, 16.0, V(-36.0, 125.0, 252.0), V(1, 0, 0)))
    add_part(grp_cov_fix, "Cover_Lifter_Column", "Cover Lifter Column (NEMA 17 + Hard Stop)",
             col_back.fuse(col_rail).fuse(col_bot).fuse(col_top).fuse(col_stop).fuse(n17_flange).removeSplitter(), COL_PRINT_ORG)

    cov_n17 = make_nema17_shape(V(-34.3, 125.0, 252.0), V(1, 0, 0), body_len=38.0, shaft_len=23.5)
    add_part(grp_cov_fix, "Cover_Lift_NEMA17", "Motor 2: NEMA 17 Cover Lifter (SKR ZAM)", cov_n17, COL_STEPPER_BLK)

    pinion = make_spur_gear_visual(V(-21.5, 125.0, 252.0), V(1, 0, 0), pitch_r=12.0, teeth=16, thick=8.0, bore_r=2.6)
    add_part(grp_cov_fix, "Cover_Lift_Pinion", "Cover Lifter Pinion (Ø24 mm 16T)", pinion, COL_PRINT_BLUE)

    grp_cov_mov = doc.addObject("App::Part", "Cover_Lifter_Moving")
    grp_cov_mov.Label = "02b VHB Cover Carriage + Clear Cover"
    root.addObject(grp_cov_mov)

    c_car = Part.makeBox(14.0, 34.0, 36.0, V(-22.0, 108.0, 208.0))
    c_rack = Part.makeBox(7.0, 8.0, 102.0, V(-21.0, 137.5, 208.0))
    c_rack_tie = Part.makeBox(7.0, 10.0, 14.0, V(-21.0, 130.0, 218.0))
    c_arm = Part.makeBox(21.5, 22.0, 10.0, V(-8.0, 114.0, 221.0))
    c_pad = Part.makeBox(3.5, 36.0, 28.0, V(10.0, 107.0, 212.0))
    c_lip = Part.makeBox(4.5, 24.0, 2.5, V(10.0, 113.0, 209.5))
    add_part(grp_cov_mov, "Cover_VHB_Carriage", "VHB Cover Lifter Carriage",
             c_car.fuse(c_rack).fuse(c_rack_tie).fuse(c_arm).fuse(c_pad).fuse(c_lip), COL_PRINT_ORG)

    vhb_tape = Part.makeBox(1.5, 32.0, 24.0, V(13.5, 109.0, 214.0))
    add_part(grp_cov_mov, "VHB_Tape_Pad", "3M VHB Foam Tape (32x24x1.5)", vhb_tape, COL_VHB_RED)

    if draft_cover_shape is not None:
        cov_elev = draft_cover_shape.copy()
        cov_elev.translate(V(0, 0, Z_CM))
        add_part(grp_cov_mov, "CM_Draft_Cover", "Clear Curved Draft Cover (VHB-Bonded)", cov_elev, (0.86, 0.93, 0.96), transparency=78)

    # -------------------------------------------------------------------------
    # 03. Y-REACH LINEAR AXIS — NUIBBYED B0BK4JMM2K 16-PC 300 mm KIT (ZERO ROD CUTTING!)
    #     - 4x SK8 aluminum shaft supports (20 mm center height on Z=146 deck -> Z=166.0!)
    #     - 2x KP08 pillow blocks (15 mm center height on Z=151 riser pads -> Z=166.0!)
    #     - 2x Ø8x300 mm rods (44 mm spacing: X=148 & X=192) + T8x300 leadscrew (X=170)
    #     - 1x included 5->8 mm flex coupler + STEPPERONLINE NEMA 17 (SKR YM)
    # -------------------------------------------------------------------------
    Y_CX = 170.0
    ROD_XL, ROD_XR = Y_CX - 22.0, Y_CX + 22.0  # 148.0 & 192.0 mm (clean 10 mm gap between SCS8UU blocks!)
    grp_y_fix = doc.addObject("App::Part", "Y_Axis_Fixed")
    grp_y_fix.Label = "03 Y-Reach Linear Axis (B0BK4JMM2K 300mm Kit + NEMA 17)"
    root.addObject(grp_y_fix)

    def make_sk8(cx, cy, z0=146.0):
        base = Part.makeBox(42.0, 14.0, 6.0, V(cx - 21.0, cy - 7.0, z0))
        tower = Part.makeBox(20.0, 14.0, 32.8, V(cx - 10.0, cy - 7.0, z0))
        return base.fuse(tower).cut(Part.makeCylinder(4.1, 18.0, V(cx, cy - 9.0, z0 + 20.0), V(0, 1, 0))).removeSplitter()

    def make_kp08(cx, cy, z0=151.0):
        base = Part.makeBox(55.0, 13.0, 6.0, V(cx - 27.5, cy - 6.5, z0))
        ring = Part.makeCylinder(13.5, 13.0, V(cx, cy - 6.5, z0 + 15.0), V(0, 1, 0))
        return base.fuse(ring).cut(Part.makeCylinder(4.1, 18.0, V(cx, cy - 9.0, z0 + 15.0), V(0, 1, 0))).removeSplitter()

    sk8s = [make_sk8(ROD_XL, -108.0), make_sk8(ROD_XR, -108.0), make_sk8(ROD_XL, 176.0), make_sk8(ROD_XR, 176.0)]
    add_part(grp_y_fix, "SK8_Shaft_Supports", "4x SK8 Aluminum Rod Supports (B0BK4JMM2K)", Part.makeCompound(sk8s), COL_STEPPER_ALU)

    kp08s = [make_kp08(Y_CX, -128.0), make_kp08(Y_CX, 158.0)]
    add_part(grp_y_fix, "KP08_Pillow_Blocks", "2x KP08 Leadscrew Bearings (B0BK4JMM2K)", Part.makeCompound(kp08s), (0.62, 0.65, 0.68))

    # Printed Rear NEMA 17 Standoff Bracket bolted behind SK8_Rear (Y = 186..196 -> 3 mm clear of SK8_Rear!)
    n17_brkt = Part.makeBox(52.0, 10.0, 48.0, V(Y_CX - 26.0, 186.0, 142.0)).cut(
               Part.makeCylinder(11.5, 16.0, V(Y_CX, 184.0, 166.0), V(0, 1, 0)))
    n17_foot = Part.makeBox(52.0, 10.0, 6.0, V(Y_CX - 26.0, 184.0, 146.0))
    add_part(grp_y_fix, "Y_NEMA17_Bracket", "Printed NEMA 17 Rear Bracket (M5 Through-Bolt)", n17_brkt.fuse(n17_foot).removeSplitter(), COL_PRINT_ORG)

    yr_l = Part.makeCylinder(4.0, 300.0, V(ROD_XL, -116.0, 166.0), V(0, 1, 0))
    yr_r = Part.makeCylinder(4.0, 300.0, V(ROD_XR, -116.0, 166.0), V(0, 1, 0))
    add_part(grp_y_fix, "Y_Linear_Rods", "2x Ø8x300 mm Linear Rods (Uncut!)", Part.makeCompound([yr_l, yr_r]), COL_STEEL)
    add_part(grp_y_fix, "Y_Leadscrew", "T8x300 mm Leadscrew (Uncut!)", Part.makeCylinder(4.0, 300.0, V(Y_CX, -134.0, 166.0), V(0, 1, 0)), COL_STEEL)
    add_part(grp_y_fix, "Y_Coupler", "5mm->8mm Flex Coupler (Included)", Part.makeCylinder(9.5, 25.0, V(Y_CX, 165.0, 166.0), V(0, 1, 0)), COL_STEPPER_ALU)

    y_n17 = make_nema17_shape(V(Y_CX, 196.5, 166.0), V(0, -1, 0), body_len=38.0, shaft_len=23.5)
    add_part(grp_y_fix, "Y_Motor_NEMA17", "Motor 1: NEMA 17 Y-Reach (SKR YM, Brushless)", y_n17, COL_STEPPER_BLK)

    # -------------------------------------------------------------------------
    # 04. Y-CARRIAGE + MG90S SHORT-LIFT (M3) + FLAT NEMA 14 3:1 GEARED DUMP (M4 -> SKR EM)!
    #     - Short_Lift_Block holds a 608ZZ fork shaft bearing at (Y=PICK_Y, Z=218)
    #     - Motor 4 (YEJMKJ 0.9 deg NEMA 14 Round, Ø36x15 mm!) mounts flat on the outboard +X face
    #       of Short_Lift_Block at (Y=PICK_Y, Z=218+24=242 mm) -> 24.0 mm exact 3:1 center distance!
    #     - 12T Pinion (R=6) on NEMA 14 shaft drives 36T Bull Gear (R=18) on Fork Shaft -> 7.65 Ncm (8.3x margin)!
    #     - Integrated hard level rest-stop on Short_Lift_Block enables sensorless E0-DIAG homing (zero carriage switches!)
    # -------------------------------------------------------------------------
    grp_y_mov = doc.addObject("App::Part", "Y_Carriage_Group")
    grp_y_mov.Label = "04a Y-Carriage & MG90S Short-Lift (Motor 3)"
    root.addObject(grp_y_mov)

    # 2x SCS8UU Aluminum Pillow-Block Bearings (1 per Ø8 rod, 30 mm bearing length, 8x built-in M4 threads! 2 spares left!)
    # Compact 34 mm carriage length clears SK8 & KP08 by 15+ mm at BOTH ends of the 193 mm stroke with UNCUT 300 mm rods!
    def make_scs8uu(cx, cy, cz=166.0):
        b = Part.makeBox(34.0, 30.0, 22.0, V(cx - 17.0, cy - 15.0, cz - 11.0))
        return b.cut(Part.makeCylinder(4.2, 34.0, V(cx, cy - 17.0, cz), V(0, 1, 0)))

    scs_blocks = [make_scs8uu(ROD_XL, PICK_Y), make_scs8uu(ROD_XR, PICK_Y)]
    add_part(grp_y_mov, "SCS8UU_Bearings", "2x SCS8UU Aluminum Linear Blocks (2 spares from kit!)", Part.makeCompound(scs_blocks), COL_STEPPER_ALU)

    # Printed Top Carriage Plate bolted straight down into all 8 M4 threads of the 2x SCS8UU blocks (Z = 177..185 mm)!
    # Front vertical apron at Y = PICK_Y - 22..-16 holds the included Brass T8 Flanged Nut (4x M3 + hex nuts)!
    yc_plate = Part.makeBox(78.0, 36.0, 8.0, V(Y_CX - 39.0, PICK_Y - 18.0, 177.0))
    yc_apron = Part.makeBox(28.0, 6.0, 24.0, V(Y_CX - 14.0, PICK_Y - 24.0, 155.0)).cut(
               Part.makeCylinder(5.5, 10.0, V(Y_CX, PICK_Y - 26.0, 166.0), V(0, 1, 0)))
    lf_back = Part.makeBox(8.0, 36.0, 56.0, V(Y_CX + 13.0, PICK_Y - 18.0, 185.0))
    add_part(grp_y_mov, "Y_Carriage", "Y-Carriage Plate (Bolts to 2x SCS8UU + T8 Brass Nut)", yc_plate.fuse(yc_apron).fuse(lf_back).removeSplitter(), COL_PRINT_ORG)

    # Included Brass T8 Flanged Nut bolted to front apron (4x M3 through-bolts + hex nuts, clear of SCS8UU by 2 mm!)
    t8_flange = Part.makeCylinder(11.0, 3.5, V(Y_CX, PICK_Y - 27.5, 166.0), V(0, 1, 0))
    t8_barrel = Part.makeCylinder(5.1, 8.0, V(Y_CX, PICK_Y - 24.0, 166.0), V(0, 1, 0))
    add_part(grp_y_mov, "T8_Brass_Nut", "Brass T8 Flanged Leadscrew Nut (B0BK4JMM2K)",
             t8_flange.fuse(t8_barrel).cut(Part.makeCylinder(4.1, 20.0, V(Y_CX, PICK_Y - 30.0, 166.0), V(0, 1, 0))), COL_BRASS_CASE)

    # Motor 3: MG90S Micro Metal Servo (14 g, HAT CH 0) mounted horizontally in lower Y-Carriage pocket (cam drives Z=206 slot!)
    m3_mg90s = make_mg90s_shape(V(Y_CX - 6.0, PICK_Y - 12.0, 196.0), rot_deg=(-90, 0, 0))
    add_part(grp_y_mov, "Short_Lift_MG90S", "Motor 3: MG90S Short-Lift Servo (HAT CH0)", m3_mg90s, COL_SERVO_BLUE)

    grp_lift = doc.addObject("App::Part", "Short_Lift_Moving")
    grp_lift.Label = "04b Short-Lift Block & NEMA 14 3:1 Dump Drive (Motor 4)"
    grp_y_mov.addObject(grp_lift)

    # Short_Lift_Block: lower 608ZZ fork bearing housing (Z=206..234) + slim 6 mm upper flange (X=158..164, Z=228..264)
    # so Motor 4 (YEJMKJ 0.9 deg NEMA 14 Round) bolts cleanly to +X face (X=164.2..179.2) with ZERO overlap!
    sl_lower = Part.makeBox(22.0, 48.0, 26.0, V(Y_CX - 10.0, PICK_Y - 24.0, 206.0))
    # Clear outboard circular pocket above Z=223.5 so the Ø36 NEMA 14 round body sits 100% collision-free!
    sl_lower = sl_lower.cut(Part.makeCylinder(19.0, 20.0, V(Y_CX - 4.0, PICK_Y, P["Fork_Pivot_Z"] + 24.0), V(1, 0, 0)))
    sl_flange = Part.makeBox(6.0, 52.0, 38.0, V(Y_CX - 10.0, PICK_Y - 26.0, 228.0))
    sl_main = sl_lower.fuse(sl_flange)
    sl_main = sl_main.cut(Part.makeCylinder(11.0, 12.0, V(Y_CX - 12.0, PICK_Y, P["Fork_Pivot_Z"]), V(1, 0, 0)))
    sl_main = sl_main.cut(Part.makeCylinder(5.0, 28.0, V(Y_CX - 12.0, PICK_Y, P["Fork_Pivot_Z"]), V(1, 0, 0)))
    sl_main = sl_main.cut(Part.makeCylinder(11.5, 16.0, V(Y_CX - 12.0, PICK_Y, P["Fork_Pivot_Z"] + 24.0), V(1, 0, 0)))
    # Rigid 0.0 deg hard level rest-stop ledge projecting inward under fork drive_arm (for E0-DIAG sensorless homing!)
    sl_stop = Part.makeBox(18.0, 10.0, 6.0, V(Y_CX - 28.0, PICK_Y - 28.0, P["Fork_Pivot_Z"] - 12.5))
    add_part(grp_lift, "Short_Lift_Block", "Short-Lift Block (608ZZ + NEMA 14 3:1 Mount + 0° Stop)",
             sl_main.fuse(sl_stop).removeSplitter(), COL_PRINT_ORG)

    # Motor 4: YEJMKJ 0.9 deg NEMA 14 Round Pancake mounted flat on +X face of upper flange (face X=164.2, body 164.2..179.2)!
    dump_n14 = make_nema14_round_shape(V(Y_CX - 3.8, PICK_Y, P["Fork_Pivot_Z"] + 24.0), V(-1, 0, 0),
                                       ear_angle_deg=90.0, body_len=14.95, shaft_len=15.0)
    add_part(grp_lift, "Dump_Motor_NEMA14", "Motor 4: 0.9 deg NEMA 14 Round Dump (SKR EM, 3:1)", dump_n14, COL_STEPPER_BLK)
    # 12T Pinion (R=5.7) mounted cleanly on Motor 4 shaft (X = 150.5..156.5) inside its own rotor part!
    grp_pin12 = doc.addObject("App::Part", "Dump_Pinion_Group")
    grp_pin12.Label = "04d Dump 12T Drive Pinion"
    grp_lift.addObject(grp_pin12)
    dump_pin12 = make_spur_gear_visual(V(Y_CX - 17.5, PICK_Y, P["Fork_Pivot_Z"] + 24.0), V(1, 0, 0),
                                       pitch_r=5.7, teeth=12, thick=6.0, bore_r=2.6, rot_deg=15.0)
    add_part(grp_pin12, "Dump_Gear_12T", "Dump Drive Pinion (12T mod 1.0)", dump_pin12, COL_PRINT_BLUE)

    # Rotating Fork Group (includes integral 36T Bull Gear at X = 150.5..156.5 + Ø8 shaft through 608ZZ!)
    grp_fork = doc.addObject("App::Part", "Fork_Rotor_Group")
    grp_fork.Label = "04c Two-Tine C-Jaw Fork + 36T Dump Gear"
    grp_lift.addObject(grp_fork)

    tine_l_x, tine_r_x, tw, tt = P["Tine_L_X"], P["Tine_R_X"], P["Tine_Width"], P["Tine_Thick"]
    t_z1 = P["Tine_Insert_Top_Z"]
    t_z0 = t_z1 - tt
    bar_y0, bar_y1, tine_y1 = 76.0, 83.0, 146.0
    hub_x = Y_CX - 33.0  # 135.0 mm
    fork_shaft = Part.makeCylinder(4.0, 44.0, V(hub_x, PICK_Y, P["Fork_Pivot_Z"]), V(1, 0, 0))
    dump_bull36 = make_spur_gear_visual(V(Y_CX - 17.5, PICK_Y, P["Fork_Pivot_Z"]), V(1, 0, 0),
                                        pitch_r=17.6, teeth=36, thick=6.0, bore_r=0.0)
    hub = Part.makeCylinder(8.0, 6.0, V(hub_x, PICK_Y, P["Fork_Pivot_Z"]), V(1, 0, 0))
    drive_arm = Part.makeBox(6.0, (PICK_Y + 6.0) - bar_y0, 12.0, V(hub_x, bar_y0, P["Fork_Pivot_Z"] - 6.0))
    cheek_r = Part.makeBox(6.0, bar_y1 - bar_y0, (P["Fork_Pivot_Z"] + 6.0) - t_z0, V(hub_x, bar_y0, t_z0))
    crossbar = Part.makeBox((hub_x + 6.0) - (tine_l_x - tw / 2.0), bar_y1 - bar_y0, 7.0, V(tine_l_x - tw / 2.0, bar_y0, t_z0))
    tine_l = Part.makeBox(tw, tine_y1 - bar_y0, tt, V(tine_l_x - tw / 2.0, bar_y0, t_z0))
    tine_r = Part.makeBox(tw, tine_y1 - bar_y0, tt, V(tine_r_x - tw / 2.0, bar_y0, t_z0))
    ret_z0 = 229.0
    post_l = Part.makeBox(tw, 6.0, ret_z0 + 3.0 - t_z0, V(tine_l_x - tw / 2.0, bar_y0, t_z0))
    post_r = Part.makeBox(tw, 6.0, ret_z0 + 3.0 - t_z0, V(tine_r_x - tw / 2.0, bar_y0, t_z0))
    finger_l = Part.makeBox(tw, 46.0, 3.0, V(tine_l_x - tw / 2.0, bar_y0, ret_z0))
    finger_r = Part.makeBox(tw, 46.0, 3.0, V(tine_r_x - tw / 2.0, bar_y0, ret_z0))
    fork_solid = (hub.fuse(fork_shaft).fuse(dump_bull36).fuse(drive_arm).fuse(cheek_r)
                  .fuse(crossbar).fuse(tine_l).fuse(tine_r).fuse(post_l).fuse(post_r)
                  .fuse(finger_l).fuse(finger_r).removeSplitter())
    add_part(grp_fork, "Pan_Fork", "Two-Tine C-Jaw Fork + Integral 36T Gear (3:1)", fork_solid, COL_PRINT_BLUE)

    if pan_shape is not None:
        pan_carried = pan_shape.copy()
        pan_carried.translate(V(0, 0, Z_CM - 2.5))
        add_part(grp_fork, "Carried_Powder_Pan", "Powder Pan (Carried in Fork)", pan_carried, (0.85, 0.87, 0.89))

    # -------------------------------------------------------------------------
    # 05a. ESD FUNNEL & CANTILEVER RISER MOUNT (Spout at Z = 84 mm!)
    # -------------------------------------------------------------------------
    grp_funnel = doc.addObject("App::Part", "Funnel_Station")
    grp_funnel.Label = "05a ESD Powder Funnel & Mount"
    root.addObject(grp_funnel)

    f_r_top = P["Funnel_Mouth_OD"] / 2.0
    f_z_top = P["Funnel_Mouth_Z"]
    f_z_neck = 99.0   # Taper zone Z = 86..99 mm -> catches 6.5 CM (Z=96.77, Ø7.49) & .223 (Z=92.70, Ø6.43)!
    f_z_bot = P["Funnel_Spout_Z"]
    f_cone_out = Part.makeCone(9.0, f_r_top, f_z_top - f_z_neck, V(CX, DUMP_Y, f_z_neck), V(0, 0, 1))
    f_cone_in  = Part.makeCone(4.3, f_r_top - 2.4, f_z_top - f_z_neck + 2.0, V(CX, DUMP_Y, f_z_neck - 1.0), V(0, 0, 1))
    f_noz_out = Part.makeCone(8.2, 9.0, f_z_neck - f_z_bot + 1.0, V(CX, DUMP_Y, f_z_bot), V(0, 0, 1))
    # Flared drop nozzle ID tapers Ø12.0 mm at Z=86 -> Ø8.4 mm at Z=99 (self-centers BOTH 6.5 CM & .223 necks!)
    f_noz_in  = Part.makeCone(6.0, 4.2, f_z_neck - f_z_bot + 1.5, V(CX, DUMP_Y, f_z_bot - 0.5), V(0, 0, 1))
    funnel = f_cone_out.fuse(f_noz_out).cut(f_cone_in).cut(f_noz_in).removeSplitter()
    add_part(grp_funnel, "Dump_Funnel", "ESD Powder Funnel (Universal 6.5CM / .223 Flared Nozzle)", funnel, COL_FUNNEL_ESD)

    f_collar = Part.makeCylinder(51.0, 10.0, V(CX, DUMP_Y, 132.0)).cut(Part.makeCylinder(42.5, 14.0, V(CX, DUMP_Y, 130.0)))
    f_arm = Part.makeBox(26.0, (-4.0) - (DUMP_Y + 42.5), 10.0, V(CX - 13.0, DUMP_Y + 42.5, 132.0))
    f_flange = Part.makeBox(56.0, 8.0, 26.0, V(CX - 28.0, -12.0, 122.0))
    add_part(grp_funnel, "Funnel_Mount_Arm", "Riser-Mounted Funnel Holder",
             f_collar.fuse(f_arm).fuse(f_flange).cut(f_cone_out).removeSplitter(), COL_PRINT_ORG)

    # -------------------------------------------------------------------------
    # 05b. ROTARY CAROUSEL HOUSING:
    #      - Motor 5 (Carousel): Flat 0.9 deg NEMA 14 Round (SKR XM) + 4:1 (12T->48T) Gear Train!
    #      - Motor 6 (Case Elevator): Tiny MG90S Servo (HAT CH 1) tucked 100% INSIDE the 24 mm rear lobe!
    #        (ZERO motor sticking out behind wheel, 70x torque margin, ZERO endstop needed!)
    # -------------------------------------------------------------------------
    grp_car_fix = doc.addObject("App::Part", "Rotary_Carousel_Base")
    grp_car_fix.Label = "05b Carousel Housing, NEMA 14 (M5) & MG90S Elevator (M6)"
    root.addObject(grp_car_fix)

    deck_outer = Part.makeCylinder(64.0, DECK_Z - P["Base_Thickness"], V(CAR_X, CAR_Y, P["Base_Thickness"]))
    deck_cav = Part.makeCylinder(54.0, 21.0, V(CAR_X, CAR_Y, P["Base_Thickness"] - 0.5))
    # Compact rear lobe (Y = -88..-52, X = 42..110) housing Plunger + MG90S Servo + 7.0 mm eccentric cam cleanly under Z=34!
    elev_lobe = Part.makeBox(68.0, 36.0, DECK_Z - P["Base_Thickness"], V(CX - 20.0, DUMP_Y - 16.0, P["Base_Thickness"]))
    elev_cav = Part.makeBox(58.0, 28.0, 21.0, V(CX - 15.0, DUMP_Y - 12.0, P["Base_Thickness"] - 0.5))
    housing = deck_outer.fuse(elev_lobe).cut(deck_cav).cut(elev_cav)
    housing = housing.cut(Part.makeCylinder(11.0, 14.0, V(CAR_X, CAR_Y, DECK_Z - 10.0)))   # 608ZZ hub bore
    housing = housing.cut(Part.makeCylinder(4.9, 16.0, V(CX, DUMP_Y, DECK_Z - 10.0)))       # Universal Ø9.8 mm plunger bore!
    housing = housing.cut(Part.makeCylinder(4.0, 6.0, V(CAR_X - 30.0, CAR_Y, 29.0)))        # M5 shaft tip relief
    # Rear wire exit arch facing directly toward Riser front arch!
    housing = housing.cut(Part.makeBox(20.0, 16.0, 14.0, V(CX - 10.0, DUMP_Y + 12.0, P["Base_Thickness"] + 1.0)))
    add_part(grp_car_fix, "Carousel_Slide_Housing", "Slide Deck, 4:1 NEMA 14 & MG90S Elevator Housing", housing.removeSplitter(), COL_DECK_DARK)

    # Motor 5: YEJMKJ 0.9 deg NEMA 14 Round Pancake tucked flat inside Z=10.5..25.5 at X=CAR_X-30
    m5_x, m5_y = CAR_X - 30.0, CAR_Y
    car_n14 = make_nema14_round_shape(V(m5_x, m5_y, 25.4), V(0, 0, 1), ear_angle_deg=90.0, body_len=14.95, shaft_len=6.5)
    add_part(grp_car_fix, "Carousel_Motor_NEMA14", "Motor 5: 0.9 deg NEMA 14 Round Carousel (SKR XM)", car_n14, COL_STEPPER_BLK)

    pin12 = make_spur_gear_visual(V(m5_x, m5_y, 25.8), V(0, 0, 1), pitch_r=5.7, teeth=12, thick=3.6, bore_r=2.6, rot_deg=15.0)
    bull48 = make_spur_gear_visual(V(CAR_X, CAR_Y, 25.8), V(0, 0, 1), pitch_r=23.5, teeth=48, thick=3.6, bore_r=4.1)
    car_shaft = Part.makeCylinder(4.0, 34.0, V(CAR_X, CAR_Y, 22.0))
    add_part(grp_car_fix, "Carousel_Gear_12T", "Carousel Drive Pinion (12T mod 1.0)", pin12, COL_PRINT_BLUE)
    add_part(grp_car_fix, "Carousel_Gear_48T", "Carousel Bull Gear (48T, 4:1 -> 10.2 Ncm)", bull48.fuse(car_shaft), COL_PRINT_ORG)

    # Motor 6: MG90S Servo mounted horizontally inside the rear cavity aiming +Y at the Station-0 plunger yoke!
    m6_mg90s = make_mg90s_shape(V(CX + 13.0, DUMP_Y - 31.5, 18.2), rot_deg=(-90, 0, 0))
    add_part(grp_car_fix, "Case_Elevator_MG90S", "Motor 6: MG90S Case Elevator Servo (HAT CH1, 70x Margin!)", m6_mg90s, COL_SERVO_BLUE)

    # HiLetgo 3144E (B01NBE2XIR) Hall Effect Magnetic Sensor Module (18.5 x 15 x 4 mm PCB, 1x M3 hole, VCC/GND/DO)
    hall_pcb = Part.makeBox(15.0, 18.5, 3.0, V(CX - 7.5, DUMP_Y - 19.0, 26.8))
    add_part(grp_car_fix, "Carousel_Hall_Sensor", "HiLetgo 3144E Hall Sensor Module (B01NBE2XIR)", hall_pcb, (0.08, 0.36, 0.72))

    # -------------------------------------------------------------------------
    # 05c. DUAL-CALIBER QUICK-SWAP CAROUSEL WHEELS:
    #      - Primary (Visible): Carousel_Wheel_65CM (12x Ø12.6 mm pockets for 6.5mm Creedmoor / .308)
    #      - Alternate (Hidden by default, toggle or export STL!): Carousel_Wheel_223Rem (12x Ø10.2 mm pockets for .223/5.56)
    #        + Drop-In .223 Adapter Sleeve (Ø12.5 OD / Ø10.2 ID x 26 mm)
    # -------------------------------------------------------------------------
    def build_carousel_wheel_solid(pocket_r):
        w_z0 = DECK_Z + 0.4
        w_h = P["Carousel_Wheel_H"]
        w = Part.makeCylinder(P["Carousel_OD"] / 2.0, w_h, V(CAR_X, CAR_Y, w_z0))
        ring_cut = Part.makeCylinder(34.0, 18.0, V(CAR_X, CAR_Y, w_z0 + 8.0)).cut(
                   Part.makeCylinder(16.0, 20.0, V(CAR_X, CAR_Y, w_z0 + 7.0)))
        w = w.cut(ring_cut)
        w = w.cut(Part.makeCylinder(4.1, w_h + 2.0, V(CAR_X, CAR_Y, w_z0 - 1.0)))
        holes = []
        for k in range(P["Carousel_Stations"]):
            ang = math.radians(k * 30.0)
            px = CAR_X + CAR_R * math.sin(ang)
            py = CAR_Y + CAR_R * math.cos(ang)
            holes.append(Part.makeCylinder(pocket_r, w_h + 4.0, V(px, py, w_z0 - 2.0)))
            holes.append(Part.makeCone(pocket_r, pocket_r + 1.1, 2.5, V(px, py, w_z0 + w_h - 2.3)))
        return w.cut(Part.makeCompound(holes))

    grp_wheel = doc.addObject("App::Part", "Carousel_Wheel_Group")
    grp_wheel.Label = "05c 12-Station Carousel (6.5mm Creedmoor — Ø12.6 mm Pockets)"
    root.addObject(grp_wheel)

    add_part(grp_wheel, "Carousel_Wheel", "Carousel Wheel — 6.5mm Creedmoor (Ø12.6 Pockets)",
             build_carousel_wheel_solid(6.3), COL_CAROUSEL)
    for k in range(P["Carousel_Stations"]):
        ang = math.radians(k * 30.0)
        px = CAR_X + CAR_R * math.sin(ang)
        py = CAR_Y + CAR_R * math.cos(ang)
        c_shape = make_brass_case_shape(px, py, DECK_Z, caliber="65cm")
        add_part(grp_wheel, f"Brass_Case_{k:02d}", f"6.5 Creedmoor Case #{k+1:02d}", c_shape, COL_BRASS_CASE)

    # Alternate .223 Remington Wheel + Drop-In Sleeve (Hidden by default so user can toggle or export STL directly!)
    grp_w223 = doc.addObject("App::Part", "Carousel_Wheel_223_Alt")
    grp_w223.Label = "05e Alt Carousel Wheel & Sleeve (.223 Rem — Ø10.2 mm Pockets)"
    root.addObject(grp_w223)
    add_part(grp_w223, "Carousel_Wheel_223Rem", "Carousel Wheel — .223 Remington (Ø10.2 Pockets)",
             build_carousel_wheel_solid(5.1), (0.14, 0.56, 0.42))
    sleeve_223 = Part.makeCylinder(6.25, P["Carousel_Wheel_H"], V(CX, DUMP_Y, DECK_Z + 0.4)).cut(
                 Part.makeCylinder(5.10, P["Carousel_Wheel_H"] + 2.0, V(CX, DUMP_Y, DECK_Z - 0.6)))
    add_part(grp_w223, "Carousel_223_Adapter_Sleeve", "Drop-In .223 Sleeve (12.5 OD / 10.2 ID, Print 12x)",
             sleeve_223, COL_PRINT_ORG)
    for k in range(P["Carousel_Stations"]):
        ang = math.radians(k * 30.0)
        px = CAR_X + CAR_R * math.sin(ang)
        py = CAR_Y + CAR_R * math.cos(ang)
        dz_223 = P["Case_Lift_Stroke"] if k == 0 else 0.0
        add_part(grp_w223, f"Brass_223_Case_{k:02d}", f".223 Rem Case #{k+1:02d}",
                 make_brass_case_shape(px, py, DECK_Z + dz_223, caliber="223"), (0.90, 0.78, 0.30))
    if HAS_GUI and grp_w223.ViewObject:
        grp_w223.ViewObject.Visibility = False

    # -------------------------------------------------------------------------
    # 05d. UNIVERSAL MOVING CASE ELEVATOR PLUNGER (Ø9.0 mm -> Fits BOTH 6.5 CM & .223!)
    # -------------------------------------------------------------------------
    grp_elev = doc.addObject("App::Part", "Case_Elevator_Moving")
    grp_elev.Label = "05d Universal Case Elevator Plunger (Ø9.0 mm)"
    root.addObject(grp_elev)

    plunger_head = Part.makeCylinder(P["Plunger_OD"] / 2.0, 23.0, V(CX, DUMP_Y, DECK_Z - 23.0))
    plunger_yoke = Part.makeBox(22.0, 6.0, 5.0, V(CX - 5.0, DUMP_Y + 0.5, DECK_Z - 23.0))
    add_part(grp_elev, "Elevator_Plunger", "Universal Case Elevator Plunger (Ø9.0 mm, 6.5CM + .223)",
             plunger_head.fuse(plunger_yoke).removeSplitter(), COL_PRINT_ORG)

    # -------------------------------------------------------------------------
    # 06. OPERATOR START-BUTTON & E-STOP CONSOLE POD
    # -------------------------------------------------------------------------
    grp_btn = doc.addObject("App::Part", "Start_Button_Pod")
    grp_btn.Label = "06 Cycle-Start Button & E-Stop Pod"
    root.addObject(grp_btn)

    pod = Part.makeBox(44.0, 54.0, 22.0, V(-34.0, -194.0, P["Base_Thickness"]))
    cut_pts = [V(-40, -198, 22), V(-40, -140, 32), V(-40, -140, 50), V(-40, -198, 50), V(-40, -198, 22)]
    pod = pod.cut(Part.Face(Part.makePolygon(cut_pts)).extrude(V(60, 0, 0)))
    btn_x, btn_y = P["Start_Btn_X"], P["Start_Btn_Y"]
    btn_z_top = 22.0 + ((btn_y - (-198.0)) / 58.0) * 10.0
    bezel = Part.makeCylinder(13.0, 6.0, V(btn_x, btn_y, btn_z_top - 2.0))
    pod = pod.fuse(bezel).removeSplitter()
    add_part(grp_btn, "Control_Pod_Body", "Angled Operator Control Pod", pod, COL_DECK_DARK)

    start_cap = Part.makeCylinder(10.5, 7.0, V(btn_x, btn_y, btn_z_top + 1.0))
    add_part(grp_btn, "Start_Push_Button", "Illuminated Green Cycle-Start Button", start_cap, COL_START_GREEN)

    estop_stem = Part.makeCylinder(5.0, 8.0, V(-22.0, -148.0, 29.0))
    estop_cap = Part.makeCylinder(11.0, 6.0, V(-22.0, -148.0, 35.0))
    add_part(grp_btn, "EStop_Button", "Latching NC E-Stop Button (Red)", estop_stem.fuse(estop_cap), COL_ESTOP_RED)

    # -------------------------------------------------------------------------
    # 07. INTEGRATED SLIDE-OUT ELECTRONICS TRAY (SKR Mini E3 V3.0 + RPi + Waveshare HAT)
    # -------------------------------------------------------------------------
    grp_elec = doc.addObject("App::Part", "Electronics_Bay_Group")
    grp_elec.Label = "07 Slide-Out Electronics Tray (SKR Mini E3 V3.0 + RPi + HAT)"
    root.addObject(grp_elec)

    COL_PCB_SKR  = (0.12, 0.13, 0.15)
    COL_HEATSINK = (0.72, 0.14, 0.18)
    COL_PCB_RPI  = (0.10, 0.48, 0.24)
    COL_PCB_HAT  = (0.08, 0.28, 0.62)
    COL_JST_WHT  = (0.93, 0.93, 0.90)
    COL_TERM_GRN = (0.14, 0.62, 0.28)
    COL_TRAY     = (0.36, 0.42, 0.48)

    tray_x0, tray_y0, tray_z0 = 9.5, 12.0, 10.5
    tray_w, tray_l, tray_h = 108.0, 242.0, 5.0
    stand_h = 7.0
    pcb_z0 = tray_z0 + tray_h + stand_h  # Z = 22.5 mm

    tray = Part.makeBox(tray_w, tray_l, tray_h, V(tray_x0, tray_y0, tray_z0))
    tray = tray.fuse(Part.makeBox(44.0, 10.0, 14.0, V(CX - 22.0, tray_y0 + tray_l - 2.0, tray_z0)))
    tray = tray.fuse(Part.makeBox(3.0, tray_l, 8.0, V(tray_x0, tray_y0, tray_z0)))
    tray = tray.fuse(Part.makeBox(3.0, tray_l, 8.0, V(tray_x0 + tray_w - 3.0, tray_y0, tray_z0)))

    skr_u, skr_v = 103.75, 70.25
    skr_x0 = CX - skr_v / 2.0
    skr_y0 = 20.0
    skr_holes_uv = [(23.39, 67.03), (85.55, 67.23), (5.53, 32.05), (37.34, 29.41), (101.22, 2.56)]
    for u, v in skr_holes_uv:
        hx, hy = skr_x0 + v, skr_y0 + u
        boss = Part.makeCylinder(3.6, stand_h, V(hx, hy, tray_z0 + tray_h)).cut(
               Part.makeCylinder(1.6, stand_h + 2.0, V(hx, hy, tray_z0 + tray_h - 1.0)))
        tray = tray.fuse(boss)

    pi_w, pi_l = 56.0, 85.0
    pi_x0 = CX - pi_w / 2.0
    pi_y0 = 162.0
    pi_holes = [
        (pi_x0 + 3.5, pi_y0 + 3.5), (pi_x0 + 52.5, pi_y0 + 3.5),
        (pi_x0 + 3.5, pi_y0 + 61.5), (pi_x0 + 52.5, pi_y0 + 61.5),
    ]
    for hx, hy in pi_holes:
        boss = Part.makeCylinder(3.2, stand_h, V(hx, hy, tray_z0 + tray_h)).cut(
               Part.makeCylinder(1.3, stand_h + 2.0, V(hx, hy, tray_z0 + tray_h - 1.0)))
        tray = tray.fuse(boss)

    add_part(grp_elec, "Electronics_Tray", "Slide-Out Electronics Tray (108x242, SKR+RPi)", tray.removeSplitter(), COL_TRAY)

    skr_pcb = Part.makeBox(skr_v, skr_u, 1.6, V(skr_x0, skr_y0, pcb_z0))
    for u, v in skr_holes_uv:
        skr_pcb = skr_pcb.cut(Part.makeCylinder(1.65, 4.0, V(skr_x0 + v, skr_y0 + u, pcb_z0 - 1.0)))
    add_part(grp_elec, "SKR_Mini_E3_PCB", "BTT SKR Mini E3 V3.0 (103.75x70.25)", skr_pcb, COL_PCB_SKR)

    sz1 = pcb_z0 + 1.6
    add_part(grp_elec, "SKR_TMC2209_Heatsink", "4x TMC2209 UART Heatsink",
             Part.makeBox(14.0, 74.0, 12.0, V(skr_x0 + 46.0, skr_y0 + 8.0, sz1)), COL_HEATSINK)

    skr_hdrs = []
    for u_pos in [10.0, 32.0, 46.0, 60.0, 74.0]:
        skr_hdrs.append(Part.makeBox(6.0, 11.0, 7.5, V(skr_x0 + 62.5, skr_y0 + u_pos - 5.5, sz1)))
    for u_pos in [44.0, 54.0, 63.0, 72.0, 81.0]:
        skr_hdrs.append(Part.makeBox(6.0, 7.5, 7.0, V(skr_x0 + 2.0, skr_y0 + u_pos - 3.5, sz1)))
    skr_hdrs.append(Part.makeBox(8.5, 6.0, 3.5, V(skr_x0 + 40.0, skr_y0 + 98.0, sz1)))
    skr_hdrs.append(Part.makeBox(14.0, 12.0, 2.5, V(skr_x0 + 53.5, skr_y0 + 92.0, sz1)))
    add_part(grp_elec, "SKR_Headers", "SKR Stepper (XM/YM/ZAM/ZBM/EM) & Stop Headers", Part.makeCompound(skr_hdrs), COL_JST_WHT)
    add_part(grp_elec, "SKR_Power_Terms", "SKR DCIN 12V & Heater Terminals",
             Part.makeBox(12.0, 34.0, 10.5, V(skr_x0 + 1.5, skr_y0 + 4.0, sz1)), COL_TERM_GRN)

    add_part(grp_elec, "RaspberryPi_PCB", "Raspberry Pi 4/5 (56x85)", Part.makeBox(pi_w, pi_l, 1.6, V(pi_x0, pi_y0, pcb_z0)), COL_PCB_RPI)
    pi_ports = [
        Part.makeBox(15.5, 21.0, 13.5, V(pi_x0 + 2.5, pi_y0 + pi_l - 19.0, sz1)),
        Part.makeBox(13.5, 17.5, 15.5, V(pi_x0 + 21.0, pi_y0 + pi_l - 15.5, sz1)),
        Part.makeBox(13.5, 17.5, 15.5, V(pi_x0 + 39.0, pi_y0 + pi_l - 15.5, sz1)),
        Part.makeBox(15.0, 15.0, 2.5, V(pi_x0 + 20.0, pi_y0 + 24.0, sz1)),
    ]
    add_part(grp_elec, "RaspberryPi_Ports", "Raspberry Pi USB/Ethernet Ports", Part.makeCompound(pi_ports), COL_STEEL)
    add_part(grp_elec, "RaspberryPi_GPIO", "40-Pin GPIO Stack Header", Part.makeBox(5.2, 51.0, 11.0, V(pi_x0 + 50.0, pi_y0 + 8.0, sz1)), COL_STEPPER_BLK)

    hat_z0 = pcb_z0 + 18.0
    add_part(grp_elec, "Waveshare_HAT_PCB", "Waveshare 16-Ch PCA9685 Servo HAT", Part.makeBox(56.0, 65.0, 1.6, V(pi_x0, pi_y0 + 1.0, hat_z0)), COL_PCB_HAT)
    add_part(grp_elec, "Waveshare_Servo_Headers", "PWM Servo Headers (CH0-CH1 MG90S)", Part.makeBox(42.0, 18.0, 8.5, V(pi_x0 + 4.0, pi_y0 + 8.0, hat_z0 + 1.6)), COL_STEPPER_BLK)
    add_part(grp_elec, "Waveshare_VIN_Term", "Waveshare HAT 12V VIN Terminal", Part.makeBox(11.0, 9.0, 10.5, V(pi_x0 + 4.0, pi_y0 + 52.0, hat_z0 + 1.6)), COL_TERM_GRN)

    # -------------------------------------------------------------------------
    # 08. 3D PHYSICAL WIRE ROUTING & CABLE HARNESSES (Electronics Tray -> All 6 Actuators & Pod!)
    # -------------------------------------------------------------------------
    grp_wire = doc.addObject("App::Part", "Wire_Routing_Harnesses")
    grp_wire.Label = "08 3D Wire Routing & Cable Harnesses"
    root.addObject(grp_wire)

    # Route 1 (Teal): Motor 1 (Y-Reach NEMA 17) -> down rear pier -> into Riser Bay -> SKR YM (+X edge)
    w_m1 = make_wire_pipe([
        V(Y_CX, 200.0, 144.0), V(Y_CX, 190.0, 95.0), V(132.0, 130.0, 65.0),
        V(105.0, 110.0, 42.0), V(100.0, 52.0, 32.0), V(94.0, 52.0, 31.0),
    ], radius=2.2)
    add_part(grp_wire, "Harness_M1_Y_NEMA17", "Route 1: Motor 1 NEMA 17 -> SKR YM (450 mm)", w_m1, COL_WIRE_STEP)

    # Route 2 (Teal): Motor 2 (VHB Cover NEMA 17) -> down Left Wing channel -> inside Riser -> SKR ZAM
    w_m2 = make_wire_pipe([
        V(-52.0, 125.0, 230.0), V(-38.0, 125.0, 150.0), V(-18.0, 125.0, 85.0),
        V(18.0, 125.0, 68.0), V(104.0, 92.0, 56.0), V(94.0, 66.0, 31.0),
    ], radius=2.2)
    add_part(grp_wire, "Harness_M2_Cover_NEMA17", "Route 2: Motor 2 NEMA 17 -> SKR ZAM (580 mm)", w_m2, COL_WIRE_STEP)

    # Route 3 (Orange Flexible Braided Loom!): Moving Y-Carriage (Motor 3 MG90S + Motor 4 NEMA 14) -> flexible service loop -> Riser Bay
    # Splits inside Riser: Motor 4 4-wire -> SKR EM; Motor 3 3-wire -> Waveshare HAT CH 0!
    w_car = make_wire_pipe([
        V(Y_CX + 10.0, -72.0, 225.0), V(Y_CX + 22.0, -45.0, 195.0), V(Y_CX + 20.0, 30.0, 120.0),
        V(136.0, 60.0, 75.0), V(108.0, 86.0, 48.0), V(94.0, 94.0, 31.0),
    ], radius=3.0)
    w_m3_hat = make_wire_pipe([
        V(108.0, 86.0, 48.0), V(104.0, 172.0, 52.0), V(82.0, 178.0, 50.0),
    ], radius=1.8)
    add_part(grp_wire, "Harness_M3M4_Carriage_Loom", "Route 3: Moving Carriage Braided Loom (M4->SKR EM, M3->HAT CH0, 750 mm)",
             Part.makeCompound([w_car, w_m3_hat]), COL_WIRE_SERVO)

    # Route 4 (Teal + Purple): Carousel Motor 5 (SKR XM), Motor 6 MG90S (HAT CH 1) & Optional Hall (SKR E0-STOP)
    # Exits rear arch of Carousel_Slide_Housing -> Base_Tile_Front center channel -> Front Riser Arch -> SKR & HAT!
    w_m5 = make_wire_pipe([
        V(m5_x, m5_y + 18.0, 18.0), V(CX, -60.0, 16.0), V(CX, -6.0, 12.0),
        V(CX, 16.0, 24.0), V(100.0, 30.0, 30.0), V(94.0, 30.0, 31.0),
    ], radius=2.0)
    w_m6 = make_wire_pipe([
        V(CX + 22.0, DUMP_Y + 6.0, 18.0), V(CX + 6.0, -48.0, 14.0), V(CX + 6.0, 10.0, 14.0),
        V(104.0, 22.0, 48.0), V(104.0, 180.0, 52.0), V(76.0, 180.0, 50.0),
    ], radius=1.8)
    add_part(grp_wire, "Harness_M5M6_Carousel", "Route 4: Carousel M5->SKR XM & M6 MG90S->HAT CH1 (320 / 480 mm)",
             Part.makeCompound([w_m5, w_m6]), COL_WIRE_STEP)

    # Route 5 (Red + Purple): Front-Left Start Pod & Red NC E-Stop -> Base_Tile_Front left raceway -> Riser Front Arch -> SKR DCIN, HAT VIN & Pi GPIO!
    w_pod_pwr = make_wire_pipe([
        V(-22.0, -148.0, 18.0), V(-6.0, -140.0, 10.5), V(-6.0, -2.0, 10.5),
        V(24.0, -2.0, 14.0), V(24.0, 32.0, 30.0), V(32.0, 34.0, 32.0),
    ], radius=2.2)
    w_pod_btn = make_wire_pipe([
        V(-12.0, -166.0, 16.0), V(-4.0, -140.0, 10.5), V(-4.0, 4.0, 10.5),
        V(20.0, 16.0, 32.0), V(20.0, 185.0, 42.0), V(85.0, 192.0, 35.0),
    ], radius=1.7)
    add_part(grp_wire, "Harness_EStop_12V_Bus", "Route 5a: Red NC E-Stop Switched 12 V Bus (Base Left Channel -> SKR DCIN & HAT VIN)", w_pod_pwr, COL_WIRE_PWR)
    add_part(grp_wire, "Harness_StartBtn_GPIO", "Route 5b: Green Start Button + LED (Base Left Channel -> Pi GPIO 17/27)", w_pod_btn, COL_WIRE_SENS)

    # Route 6 (Short internal tray jumper): Pi USB-A -> SKR Micro-USB
    w_usb = make_wire_pipe([
        V(74.0, 162.0, 32.0), V(74.0, 142.0, 32.0), V(68.0, 124.0, 27.0),
    ], radius=2.0)
    add_part(grp_wire, "Harness_Pi_SKR_USB", "Route 6: 150 mm Pi USB-A -> SKR Micro-USB Interconnect", w_usb, COL_WIRE_SENS)

    # Apply initial ready pose (Case 0 raised +14 mm into funnel, Y parked at dump)
    apply_v5_state(doc, cov_z=0.0, y_off=-P["Y_Travel"], z_lift=0.0, dump_deg=0.0,
                   carry=False, car_deg=0.0, case_lift=P["Case_Lift_Stroke"],
                   active_case_idx=0, btn_press=0.0)
    doc.recompute()

    if save_path:
        doc.saveAs(save_path)

    if HAS_GUI:
        try:
            Gui.ActiveDocument.ActiveView.viewIsometric()
            Gui.ActiveDocument.ActiveView.fitAll()
        except Exception:
            pass

    return doc


def apply_v5_state(doc, cov_z=0.0, y_off=-193.0, z_lift=0.0, dump_deg=0.0,
                   carry=False, car_deg=0.0, case_lift=0.0, active_case_idx=0,
                   btn_press=0.0):
    P = V5_PARAMS
    cov_mov = doc.getObject("Cover_Lifter_Moving")
    pinion = doc.getObject("Cover_Lift_Pinion")
    y_mov = doc.getObject("Y_Carriage_Group")
    lift_mov = doc.getObject("Short_Lift_Moving")
    fork_rot = doc.getObject("Fork_Rotor_Group")
    dump_p12 = doc.getObject("Dump_Pinion_Group")
    pan_scale = doc.getObject("CM_Powder_Pan_OnScale")
    pan_carry = doc.getObject("Carried_Powder_Pan")
    wheel_grp = doc.getObject("Carousel_Wheel_Group")
    elev_grp = doc.getObject("Case_Elevator_Moving")
    start_btn = doc.getObject("Start_Push_Button")

    cov_mov.Placement = App.Placement(V(0, 0, cov_z), App.Rotation())
    if pinion:
        pc = V(-21.5, 125.0, 252.0)
        R_pin = App.Rotation(V(1, 0, 0), math.degrees(cov_z / 12.0))
        pinion.Placement = App.Placement(pc - R_pin.multVec(pc), R_pin)

    y_mov.Placement = App.Placement(V(0, y_off, 0), App.Rotation())
    lift_mov.Placement = App.Placement(V(0, 0, z_lift), App.Rotation())
    pivot = V(63.5, P["Pick_Center_Y"], P["Fork_Pivot_Z"])
    R_fork = App.Rotation(V(1, 0, 0), -dump_deg)
    fork_rot.Placement = App.Placement(pivot - R_fork.multVec(pivot), R_fork)
    if dump_p12:
        pc_d = V(170.0 - 17.5, P["Pick_Center_Y"], P["Fork_Pivot_Z"] + 24.0)
        R_d = App.Rotation(V(1, 0, 0), 3.0 * dump_deg)
        dump_p12.Placement = App.Placement(pc_d - R_d.multVec(pc_d), R_d)

    if pan_scale and pan_carry and HAS_GUI:
        pan_scale.ViewObject.Visibility = not carry
        pan_carry.ViewObject.Visibility = carry

    car_c = V(P["Carousel_Center_X"], P["Carousel_Center_Y"], 0.0)
    R_car = App.Rotation(V(0, 0, 1), car_deg)
    wheel_grp.Placement = App.Placement(car_c - R_car.multVec(car_c), R_car)
    elev_grp.Placement = App.Placement(V(0, 0, case_lift), App.Rotation())

    for k in range(P["Carousel_Stations"]):
        c_obj = doc.getObject(f"Brass_Case_{k:02d}")
        if c_obj:
            dz = case_lift if (k == active_case_idx) else 0.0
            c_obj.Placement = App.Placement(V(0, 0, dz), App.Rotation())

    if start_btn:
        start_btn.Placement = App.Placement(V(0, 0, -btn_press), App.Rotation())


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "ChargeMaster_AutoDump_V5.FCStd")
    build_v5_assembly(save_path=out)
    print("Saved:", out)

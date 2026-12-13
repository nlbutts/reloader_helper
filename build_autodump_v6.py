"""Build the ChargeMaster Auto-Dump V6 (Ultra-Low-Profile Desk-Skeleton Edition) CAD Assembly.

Key V6 Upgrades (calibrated directly from user's Digi-Key ruler photos in pics/ & Amazon specs):
  1. NO SOLID BASE PLATES -> Lightweight 6 mm tall 2-piece Desk Alignment Skeleton (Desk = Z=0.0!)
     locks exact XY spacing of Cradle, Rail Frame, Carousel, and Control Pod using ~65 g PETG.
  2. MINIMIZED VERTICAL HEIGHT (-53 to -60 mm shorter everywhere!):
     - Carousel_Slide_Housing sits directly on desk (Z = 0..24 mm, Deck Z = 24.0 mm)
     - ChargeMaster Link Cradle only 92 mm tall (down from 141 mm; SKR+RPi tray still slides underneath!)
     - Right Rail Frame only 92 mm tall (Z = 0..92 mm; shafts at Z = 112 mm, down from 166 mm!)
     - Cover Lifter Column only 152 mm tall (down from 209 mm; +60 mm VHB lift clears pan cleanly!)
  3. REAL LYMAN MACHINED ALUMINUM FUNNEL + ANODIZED ORANGE CALIBER INSERTS (from pics/):
     - Measured Ø58.8 mm mouth, 58 mm aluminum cone+stem, 27x22x8.5 mm embossed Lyman handle tab,
       + Ø22.9x7.5 mm orange anodized `.25/6.5mm` & `.22` inserts (total 65.5 mm, Z = 76.0..141.5 mm).
     - Quick-lift printed Funnel_Cradle_Arm locks the Lyman handle tab -> zero ESD-PETG funnel needed!
  4. REAL MEASURED RCBS STAINLESS DOUBLE-SPOUT PAN (from pics/):
     - 88.0 mm spout-to-spout, Ø49.4 mm bowl, Ø34.7 mm base, 17.5 mm tall, top-rim 11.3x25.5 mm tab.
     - Updated C-jaw Pan_Fork (58 mm inner tine span) cradles +/-X spout wings cleanly outside Ø53.5 platen!
  5. UPDATED START POD FOR STARELO B09BKW2QDR (12 mm M12x0.75 Blue-LED Switch, Ø13.8 bezel, 25 mm depth)
     paired with 22 mm Red NC E-Stop mushroom button.
  6. RETAINS ALL USER HARDWARE: ONLY 2x MG90S Servos + 2x STEPPERONLINE NEMA 17 + 2x YEJMKJ 0.9 deg
     NEMA 14 Round + BTT SKR Mini E3 V3.0 + RPi/Waveshare HAT + NUIBBYED B0BK4JMM2K uncut 300 mm kit
     + HiLetgo 3144E Hall Sensor + ZERO heat-set inserts + Dual-Caliber 6.5mm Creedmoor & .223 Rem!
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

# =============================================================================
# Parametric Architecture (mm) — Desk Surface = Z = 0.0!
# =============================================================================
V6_PARAMS = {
    # Desk-level low-profile elevation
    "Desk_Z":               0.0,
    "Skeleton_H":           6.0,    # Thin 6 mm desk alignment skeleton (NO solid base slab!)
    "CM_Elevation_Z":      78.0,    # Ultra-low ChargeMaster Link cradle (was 145 mm -> -67 mm!)
    "Center_X":            63.5,
    "Pick_Center_Y":      115.0,    # Ruler-measured front edge to ChargeMaster platen center (~4.53 in!)
    "Dump_Center_Y":      -72.0,    # 187 mm stroke fits uncut B0BK4JMM2K 300 mm rods cleanly
    "Y_Travel":           187.0,
    # Compact VHB Cover Lifter (Real m=1.5 14T Involute Pinion + 20T Rack + Captive Dovetail + 4x M4 Base Bolts!)
    "Cover_Lift_Stroke":   60.0,    # Clears lifted pan + fork by >19 mm (column 158 mm long, prints flat 100% support-free!)
    "Cover_Column_H":     158.0,
    # Pan Short-Lift & Fork (for real 88x60.5x17.5 mm RCBS pan on platen Z = 78 + 64 = 142.0 mm)
    "Short_Lift_Stroke":   14.0,    # 7.0 mm MG995 cam: +5.5 mm at scale (clears dispense tube), +14 mm at dump (clears funnel 0..170°!)
    "Fork_Pivot_Z":       168.0,    # Straight horizontal from NEMA 14 into Pan_Fork (ZERO drop strut!)
    "Dump_Angle_Deg":     170.0,
    # Raised Right Linear Rail Desk Frame (B0BK4JMM2K uncut 300 mm kit; M4 heat-set inserts ONLY!)
    "Rail_Deck_Top_Z":    112.0,    # Raised +34 mm so Y_Carriage sits right at pan height -> ultra-simple low-profile carriage!
    "Rail_Shaft_Z":       132.0,    # SK8 (20 mm) -> shafts at Z = 132.0; KP08 on 5 mm pads -> 132.0; SCS8UU top = 143.0 mm!
    # Real Lyman Aluminum Funnel + Orange Caliber Inserts (measured from pics/)
    "Lyman_Mouth_OD":      58.8,
    "Lyman_Stem_OD":       20.6,
    "Lyman_Body_H":        58.0,    # Cone (45 mm) + cylindrical collar (13 mm)
    "Lyman_Insert_OD":     22.9,    # Knurled orange anodized `.25/6.5mm` & `.22` insert OD
    "Lyman_Insert_H":       7.5,    # Protrusion below aluminum stem -> total 65.5 mm
    "Funnel_Bottom_Z":     76.0,    # Bottom face of orange insert (top mouth = 76.0 + 65.5 = 141.5 mm!)
    # Desk-level Direct-Drive Dual-Caliber 12-Station Rotary Carousel (ZERO GEARS! MG995 + Real Bolt Holes!)
    "Carousel_Deck_Z":     23.0,    # Top of housing at Z=23.0 mm (fits full-size MG995 on its side!); wheel Z=23.4..49.4
    "Carousel_Brass_Z":    25.0,    # Brass rests on 1.6 mm wheel floor (ZERO sliding friction; +2.23 mm clear under funnel!)
    "Carousel_Center_X":   63.5,
    "Carousel_Center_Y": -130.0,
    "Carousel_Radius":     58.0,    # Station 0 directly under Dump_Center_Y = -72.0!
    "Carousel_Stations":     12,
    "Carousel_OD":        138.0,
    "Carousel_Wheel_H":    26.0,    # Z = 23.4 .. 49.4 mm (incl. 1.6 mm integral bottom floor)
    "Plunger_OD":           7.2,    # Universal Ø7.2 mm plunger fits BOTH Ø9.8 (6.5CM) & Ø8.0 (.223) floor holes!
    "Case_Lift_65CM":       8.0,    # Raises 6.5 CM (73.77 -> 81.77 mm) = 5.8 mm inside .25/6.5mm Lyman insert!
    "Case_Lift_223":       12.0,    # Raises .223  (69.70 -> 81.70 mm) = 5.7 mm inside .22 Lyman insert!
    # Front-Left Compact Enable/Disable Pod (ONLY STARELO B09BKW2QDR 12 mm Blue-LED Switch; NO E-Stop!)
    "Start_Btn_X":        -20.0,
    "Start_Btn_Y":       -176.0,
    "Start_Btn_Hole_D":    12.2,    # Exact M12x0.75 panel cutout for STARELO B09BKW2QDR!
    "Start_Btn_Bezel_D":   13.8,
}

# Colors
COL_SKELETON    = (0.64, 0.68, 0.72)
COL_PRINT_SLATE = (0.28, 0.33, 0.38)
COL_PRINT_ORG   = (0.86, 0.43, 0.14)
COL_PRINT_BLUE  = (0.16, 0.44, 0.72)
COL_STEEL       = (0.76, 0.79, 0.83)
COL_ALU_SILVER  = (0.82, 0.85, 0.88)
COL_BRASS_NUT   = (0.82, 0.66, 0.22)
COL_LYMAN_ORG   = (0.88, 0.40, 0.06)
COL_STEPPER_BLK = (0.14, 0.15, 0.17)
COL_SERVO_BLUE  = (0.14, 0.46, 0.82)
COL_VHB_RED     = (0.78, 0.18, 0.18)
COL_CAROUSEL    = (0.14, 0.40, 0.66)
COL_BRASS_CASE  = (0.85, 0.68, 0.22)
COL_DECK_DARK   = (0.20, 0.22, 0.25)
COL_BTN_BLUE    = (0.15, 0.62, 0.98)
COL_ESTOP_RED   = (0.86, 0.14, 0.14)
COL_PCB_BLACK   = (0.10, 0.11, 0.13)
COL_PCB_GREEN   = (0.10, 0.46, 0.24)
COL_PCB_BLUE    = (0.10, 0.28, 0.62)
COL_WIRE_STEP   = (0.10, 0.52, 0.56)
COL_WIRE_SERVO  = (0.88, 0.48, 0.12)
COL_WIRE_PWR    = (0.82, 0.16, 0.16)
COL_WIRE_SENS   = (0.50, 0.24, 0.68)


def _load_cm_module():
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "build_chargemaster_link.py")
    spec = importlib.util.spec_from_file_location("build_chargemaster_link", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_mg90s_shape(pos, rot_deg=(0, 0, 0)):
    """Exact MG90S micro metal-gear servo: 22.8x12.2x22.5 body, 32.2 mm ears (2x Ø2.2 holes @ 27.5 mm)."""
    body = Part.makeBox(22.8, 12.2, 22.5, V(-11.4, -6.1, 0.0))
    ears = Part.makeBox(32.2, 12.2, 2.5, V(-16.1, -6.1, 16.0))
    ears = ears.cut(Part.makeCylinder(1.1, 4.0, V(-13.75, 0.0, 15.2)))
    ears = ears.cut(Part.makeCylinder(1.1, 4.0, V(+13.75, 0.0, 15.2)))
    gear_cap = Part.makeCylinder(5.8, 4.0, V(-5.4, 0.0, 22.5))
    shaft = Part.makeCylinder(2.4, 4.0, V(-5.4, 0.0, 26.5))
    shp = body.fuse(ears).fuse(gear_cap).fuse(shaft).removeSplitter()
    rx, ry, rz = rot_deg
    shp.Placement = App.Placement(pos, App.Rotation(rz, ry, rx))
    return shp


def make_mg995_shape(pos, rot_deg=(0, 0, 0)):
    """Exact TowerPro MG995 full-size metal-gear servo: 40.7x20.0x37.0 body, 54.0 mm ears (4x Ø4.2 holes @ 49.5x10 mm), 25T spline."""
    body = Part.makeBox(40.7, 20.0, 37.0, V(-20.35, -10.0, 0.0))
    ears = Part.makeBox(54.0, 20.0, 2.5, V(-27.0, -10.0, 26.8))
    for ex in (-24.75, +24.75):
        for ey in (-5.0, +5.0):
            ears = ears.cut(Part.makeCylinder(2.1, 4.0, V(ex, ey, 26.0)))
    # 25T Futaba-standard output shaft offset +10.35 mm from center (10.0 mm from +X case edge)
    gear_boss = Part.makeCylinder(6.0, 2.0, V(+10.35, 0.0, 37.0))
    spline = Part.makeCylinder(2.95, 3.9, V(+10.35, 0.0, 39.0))
    shp = body.fuse(ears).fuse(gear_boss).fuse(spline).removeSplitter()
    rx, ry, rz = rot_deg
    shp.Placement = App.Placement(pos, App.Rotation(rz, ry, rx))
    return shp


def make_hex_prism(flat_to_flat, depth, origin, axis_dir):
    """Regular hexagonal prism for captive M3 hex-nut pockets (flat faces perpendicular to X)."""
    r_circ = flat_to_flat / math.sqrt(3.0)
    pts = []
    for i in range(6):
        ang = math.radians(i * 60.0 + 30.0)  # +30 deg puts vertical flats at +/-X = +/-flat_to_flat/2!
        pts.append(V(r_circ * math.cos(ang), r_circ * math.sin(ang), 0.0))
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    prism = face.extrude(V(0, 0, depth))
    rot = App.Rotation(V(0, 0, 1), axis_dir)
    prism.Placement = App.Placement(origin, rot)
    return prism


def make_hiletgo_3144e_shape(mag_x, mag_y, pcb_z_top, m2_x_offset=9.5, m2_y_spacing=11.1):
    """Exact caliper-measured 15.11 x 19.11 x 1.6 mm 3144E Hall sensor PCB (B01NBE2XIR) w/ 2x M2 holes.
    - 2x M2 mounting holes spaced 11.1 mm center-to-center across the 15.11 mm width (±5.55 mm in Y),
      positioned 9.5 mm from the black TO-92 3144E sensor tip center along +X!
    - Black TO-92 3144E sensor tip sits at (mag_x, mag_y, pcb_z_top + 4.2) inside the thin-ceiling pocket!
    Returns (pcb_shape, chip_and_hdr_shape) for multi-color FreeCAD visualization.
    """
    pcb_len = 19.11
    pcb_wid = 15.11
    pcb_x0 = mag_x + 3.5               # 3.5 mm lead span from TO-92 sensor center to PCB front edge
    pcb_y0 = mag_y - 0.5 * pcb_wid     # Centered on mag_y
    m2_x   = mag_x + m2_x_offset       # 9.5 mm from sensor tip center
    pcb = Part.makeBox(pcb_len, pcb_wid, 1.6, V(pcb_x0, pcb_y0, pcb_z_top - 1.6))
    for dy_m2 in (-0.5 * m2_y_spacing, +0.5 * m2_y_spacing):
        pcb = pcb.cut(Part.makeCylinder(1.1, 4.0, V(m2_x, mag_y + dy_m2, pcb_z_top - 3.0)))

    # Onboard components (component-side DOWN, Z < pcb_z_top - 1.6): LED, resistor, 3-pin 2.54 mm male header extending +X
    hdr_blk = Part.makeBox(2.5, 7.62, 2.5, V(pcb_x0 + pcb_len, mag_y - 3.81, pcb_z_top - 1.6 - 2.5))
    pins = [Part.makeBox(6.0, 0.65, 0.65, V(pcb_x0 + pcb_len + 2.5, mag_y - 2.54 + i * 2.54 - 0.325, pcb_z_top - 3.2))
            for i in range(3)]

    # Black TO-92 A3144E Hall sensor IC gently angled (~20° upward, easy bend!) into open top deck window (Z = pcb_z_top+1.1 .. pcb_z_top+2.6)!
    ic_head = Part.makeBox(4.1, 3.0, 1.5, V(mag_x - 2.05, mag_y - 1.5, pcb_z_top + 1.1))
    leads = []
    for dy_l in (-1.27, 0.0, +1.27):
        leads.append(Part.makeBox(3.5, 0.5, 0.5, V(mag_x, mag_y + dy_l - 0.25, pcb_z_top - 0.8)))
        leads.append(Part.makeBox(0.5, 0.5, 2.2, V(mag_x - 0.25, mag_y + dy_l - 0.25, pcb_z_top - 0.8)))
    comp = Part.makeCompound([hdr_blk, ic_head] + pins + leads)
    return pcb, comp


def make_dovetail_prism(base_pt, out_dir, z0, height, neck_w, head_w, depth, clear=0.0, root_ext=1.2, z_pad=0.0):
    """Vertical (Z-extruded) 100% support-free sliding dovetail tongue (clear=0) or socket cutter (clear>0)."""
    u = V(out_dir.x, out_dir.y, 0.0)
    u.normalize()
    t = V(-u.y, u.x, 0.0)
    c = clear
    nw = neck_w + 2.0 * c
    hw = head_w + 2.0 * c
    dp = depth + c
    re = root_ext if c == 0.0 else max(1.0, root_ext)
    z_start = z0 - z_pad
    h_tot = height + 2.0 * z_pad
    bp = V(base_pt.x, base_pt.y, z_start)
    pts = [
        bp - u * re - t * (nw * 0.5),
        bp - t * (nw * 0.5),
        bp + u * dp - t * (hw * 0.5),
        bp + u * dp + t * (hw * 0.5),
        bp + t * (nw * 0.5),
        bp - u * re + t * (nw * 0.5),
    ]
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(V(0, 0, h_tot))


def make_snap_clip_features(mod_wall_pt, into_mod_dir, tan_dir,
                            z0=0.0, h=6.0, gap=0.25, L=15.0, t=2.0,
                            engage=0.85, bead_w=6.0, clear=0.20,
                            z_bot=2.4, z_top=5.6):
    """100% support-free PLA XY-plane cantilever snap-clip (1.1% peak strain!) + matching 45° V-groove cutter.
    - mod_wall_pt: point on mating module outer wall near snap tip.
    - into_mod_dir: unit XY vector pointing from skeleton/host INTO mating module.
    - tan_dir: unit XY vector pointing from cantilever root -> free tip.
    Returns (host_add, host_cut, mod_cut):
      - host_add: 45° diamond snap bead fused onto host cantilever tip.
      - host_cut: back relief slot + free-tip release slit cut into host to form the L=15 mm, t=2.0 mm PLA cantilever.
      - mod_cut: matching 45° recessed V-groove cut into mating module wall (+clear on every face).
    """
    u = V(into_mod_dir.x, into_mod_dir.y, 0.0)
    u.normalize()
    tv = V(tan_dir.x, tan_dir.y, 0.0)
    tv.normalize()
    skel_face = V(mod_wall_pt.x, mod_wall_pt.y, 0.0) - u * gap

    def _extrude_vbead(face_xy, depth_val, zb, zt, t_start, t_end, root_back=1.0):
        # 45-degree diamond/trapezoidal profile in (u, Z), extruded along tv!
        ramp = min(depth_val, 0.45 * (zt - zb))
        p_xy0 = face_xy + tv * t_start
        prof = [
            V(p_xy0.x - u.x * root_back, p_xy0.y - u.y * root_back, zb),
            V(p_xy0.x,                   p_xy0.y,                   zb),
            V(p_xy0.x + u.x * depth_val, p_xy0.y + u.y * depth_val, zb + ramp),
            V(p_xy0.x + u.x * depth_val, p_xy0.y + u.y * depth_val, zt - ramp),
            V(p_xy0.x,                   p_xy0.y,                   zt),
            V(p_xy0.x - u.x * root_back, p_xy0.y - u.y * root_back, zt),
        ]
        prof.append(prof[0])
        return Part.Face(Part.makePolygon(prof)).extrude(tv * (t_end - t_start))

    # 1. Snap bead fused onto free tip of cantilever (tan = -bead_w/2 .. +bead_w/2 -> centered near free tip!)
    tip_end = bead_w * 0.5 + 1.0          # Free tip at +4.0 mm
    root_start = tip_end - L              # Root at -11.0 mm (full L = 15.0 mm cantilever!)
    host_add = _extrude_vbead(skel_face, gap + engage, z_bot, z_top, -bead_w * 0.5, +bead_w * 0.5, root_back=1.2)

    # 2. Relief slot behind cantilever (width 1.6 mm at -u*(t..t+1.6)) + free-tip release slit (1.6 mm wide)!
    def _rect_box(u0, u1, t0, t1, zs, zh):
        pts = [
            skel_face + u * u0 + tv * t0 + V(0, 0, zs),
            skel_face + u * u1 + tv * t0 + V(0, 0, zs),
            skel_face + u * u1 + tv * t1 + V(0, 0, zs),
            skel_face + u * u0 + tv * t1 + V(0, 0, zs),
        ]
        pts.append(pts[0])
        return Part.Face(Part.makePolygon(pts)).extrude(V(0, 0, zh))

    back_slot = _rect_box(-(t + 1.6), -t, root_start, tip_end + 1.6, z0 - 0.5, h + 1.0)
    tip_slit  = _rect_box(-(t + 1.6), +0.6, tip_end, tip_end + 1.6, z0 - 0.5, h + 1.0)
    host_cut  = back_slot.fuse(tip_slit)

    # 3. Matching 45° recessed V-groove cut into mating module wall (starts at mod_wall_pt, +clear on all faces!)
    mod_pt0 = V(mod_wall_pt.x, mod_wall_pt.y, 0.0)
    mod_cut = _extrude_vbead(mod_pt0, engage + clear, z_bot - clear, z_top + clear,
                             -(bead_w * 0.5 + clear + 0.15), +(bead_w * 0.5 + clear + 0.15),
                             root_back=max(1.2, gap + 0.5))
    return host_add, host_cut, mod_cut


def make_nema17_shape(face_center, shaft_dir, body_len=38.0, shaft_len=23.5, d_flat_dir=None):
    w = 42.3
    body = Part.makeBox(w, w, body_len, V(-w / 2.0, -w / 2.0, -body_len))
    pilot = Part.makeCylinder(11.0, 2.0, V(0, 0, 0), V(0, 0, 1))
    shaft = Part.makeCylinder(2.5, shaft_len, V(0, 0, 0), V(0, 0, 1))
    if d_flat_dir is not None:
        # Real STEPPERONLINE 17HE15-1504S 0.5 mm D-shaft flat (2.0 mm from axis, along local -X when shaft_dir=+X -> maps to +Z!)
        shaft = shaft.cut(Part.makeBox(2.0, 8.0, shaft_len - 2.0, V(-4.0, -4.0, 3.0)))
    shp = body.fuse(pilot).fuse(shaft).removeSplitter()
    shp.Placement = App.Placement(face_center, App.Rotation(V(0, 0, 1), shaft_dir))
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
    # True 4.5 mm D-cut flat on the Ø5.0 mm shaft (0.5 mm flat cut on +X side)
    shaft = shaft.cut(Part.makeBox(2.0, 8.0, shaft_len + 2.0, V(2.0, -4.0, 1.5)))
    shp = body.fuse(ears).fuse(pilot).fuse(shaft).removeSplitter()
    rot = App.Rotation(V(0, 0, 1), shaft_dir)
    if abs(ear_angle_deg) > 1e-6:
        rot = rot.multiply(App.Rotation(V(0, 0, 1), ear_angle_deg))
    shp.Placement = App.Placement(face_center, rot)
    return shp


def make_involute_pinion_x(module_m=1.5, teeth=14, face_w=8.0, hub_w=5.5, hub_r=7.8,
                           alpha_deg=20.0, flank_clear=0.10, bore_r=2.60, d_flat=2.15):
    """True 20° involute spur pinion extruded along +X (gear X=0..face_w, D-hub X=face_w..face_w+hub_w).
    Built in local coords around origin (0,0,0) with tooth #0 pointing straight along +Y so rotating
    +deg around +X rolls +Y teeth straight UP (+Z) in exact 1:1 lockstep with a +Y vertical rack!
    Includes keyed Ø5.20 mm D-shaft bore and radial Ø4.2 mm M3 heat-set set-screw bore in the hub.
    """
    alpha = math.radians(alpha_deg)
    r_p = 0.5 * module_m * teeth
    r_b = r_p * math.cos(alpha)
    r_a = r_p + 1.0 * module_m
    r_f = r_p - 1.25 * module_m
    inv_a = math.tan(alpha) - alpha
    half_ang_p = (math.pi / (2.0 * teeth)) - (flank_clear / r_p)
    half_ang_b = half_ang_p + inv_a

    def involute_theta(r):
        if r <= r_b:
            return half_ang_b
        phi = math.acos(min(1.0, r_b / r))
        return half_ang_b - (math.tan(phi) - phi)

    n_steps = 6
    r_start = max(r_b, r_f)
    r_vals = [r_start + (r_a - r_start) * i / float(n_steps) for i in range(n_steps + 1)]
    pts = []
    for k in range(teeth):
        c_ang = k * 2.0 * math.pi / float(teeth)
        # Root fillet start (right side of previous valley)
        ang_r0 = c_ang - involute_theta(r_start) - 0.03
        pts.append(V(0.0, r_f * math.cos(ang_r0), r_f * math.sin(ang_r0)))
        # Right flank rising r_start -> r_a
        for r in r_vals:
            a = c_ang - involute_theta(r)
            pts.append(V(0.0, r * math.cos(a), r * math.sin(a)))
        # Left flank descending r_a -> r_start
        for r in reversed(r_vals):
            a = c_ang + involute_theta(r)
            pts.append(V(0.0, r * math.cos(a), r * math.sin(a)))
        # Root fillet end
        ang_l0 = c_ang + involute_theta(r_start) + 0.03
        pts.append(V(0.0, r_f * math.cos(ang_l0), r_f * math.sin(ang_l0)))
    pts.append(pts[0])
    gear_face = Part.Face(Part.makePolygon(pts))
    gear = gear_face.extrude(V(face_w, 0, 0))
    hub  = Part.makeCylinder(hub_r, hub_w, V(face_w, 0, 0), V(1, 0, 0))
    shp  = gear.fuse(hub)
    # Keyed D-shaft bore (Ø5.20 mm, D-flat on +Z at Z = +d_flat) through gear + hub
    d_bore = Part.makeCylinder(bore_r, face_w + hub_w + 2.0, V(-1.0, 0, 0), V(1, 0, 0)).cut(
             Part.makeBox(face_w + hub_w + 4.0, 8.0, 4.0, V(-2.0, -4.0, d_flat)))
    shp = shp.cut(d_bore)
    # Radial M3 heat-set insert set-screw bore (Ø4.2 mm) pressing onto the +Z D-flat!
    shp = shp.cut(Part.makeCylinder(2.1, hub_r + 2.0, V(face_w + hub_w * 0.5, 0.0, d_flat - 0.2), V(0, 0, 1)))
    return shp.removeSplitter()


def make_involute_pinion_y_mg995(module_m=1.5, teeth=12, face_w=8.0, alpha_deg=20.0, flank_clear=0.10):
    """True 20° involute spur pinion in XZ plane extruded along -Y (Y = 0..-face_w) for MG995 25T spline!
    Tooth #0 points straight along -X so rotating +deg around +Y rolls -X teeth straight UP (+Z) in exact
    1:1 lockstep with a -X-side vertical rack (90° rotation = +14.1 mm vertical lift at 12T m=1.5!).
    Features Ø6.10 x 3.8 mm 25T spline socket on +Y back face + center Ø3.3 mm M3 screw hole w/ front counterbore.
    """
    alpha = math.radians(alpha_deg)
    r_p = 0.5 * module_m * teeth
    r_b = r_p * math.cos(alpha)
    r_a = r_p + 1.0 * module_m
    r_f = r_p - 1.25 * module_m
    inv_a = math.tan(alpha) - alpha
    half_ang_p = (math.pi / (2.0 * teeth)) - (flank_clear / r_p)
    half_ang_b = half_ang_p + inv_a

    def involute_theta(r):
        if r <= r_b:
            return half_ang_b
        phi = math.acos(min(1.0, r_b / r))
        return half_ang_b - (math.tan(phi) - phi)

    n_steps = 6
    r_start = max(r_b, r_f)
    r_vals = [r_start + (r_a - r_start) * i / float(n_steps) for i in range(n_steps + 1)]
    pts = []
    for k in range(teeth):
        c_ang = math.pi + k * 2.0 * math.pi / float(teeth)   # k=0 points straight along -X!
        ang_r0 = c_ang - involute_theta(r_start) - 0.03
        pts.append(V(r_f * math.cos(ang_r0), 0.0, r_f * math.sin(ang_r0)))
        for r in r_vals:
            a = c_ang - involute_theta(r)
            pts.append(V(r * math.cos(a), 0.0, r * math.sin(a)))
        for r in reversed(r_vals):
            a = c_ang + involute_theta(r)
            pts.append(V(r * math.cos(a), 0.0, r * math.sin(a)))
        ang_l0 = c_ang + involute_theta(r_start) + 0.03
        pts.append(V(r_f * math.cos(ang_l0), 0.0, r_f * math.sin(ang_l0)))
    pts.append(pts[0])
    gear_face = Part.Face(Part.makePolygon(pts))
    shp = gear_face.extrude(V(0.0, -face_w, 0.0))
    # MG995 25T spline socket on +Y rear face (Y = -3.8..+0.1) + M3 through-hole + front SHCS counterbore!
    shp = shp.cut(Part.makeCylinder(3.05, 3.9, V(0, 0.1, 0), V(0, -1, 0)))
    shp = shp.cut(Part.makeCylinder(1.65, face_w + 2.0, V(0, 1.0, 0), V(0, -1, 0)))
    shp = shp.cut(Part.makeCylinder(3.0,  2.6, V(0, -face_w + 2.5, 0), V(0, -1, 0)))
    return shp.removeSplitter()


def make_rack_profile_y(y0, face_w, x_pitch, x_back, z_centers, module_m=1.5, alpha_deg=20.0, flank_clear=0.10):
    """True 20° vertical rack teeth facing +X (tip at x_pitch + m, root at x_pitch - 1.25*m, spine to x_back < x_pitch).
    Extruded along +Y from y0 .. y0 + face_w. Meshes cleanly with make_involute_pinion_y_mg995!
    """
    pitch = math.pi * module_m
    tan_a = math.tan(math.radians(alpha_deg))
    add_h = 1.0 * module_m
    ded_h = 1.25 * module_m
    half_p = 0.25 * pitch - flank_clear
    half_tip = max(0.25, half_p - add_h * tan_a)
    half_root = min(0.48 * pitch, half_p + ded_h * tan_a)

    x_tip  = x_pitch + add_h
    x_root = x_pitch - ded_h
    z_bot  = z_centers[0] - 0.5 * pitch
    z_top  = z_centers[-1] + 0.5 * pitch

    pts = [V(x_back, y0, z_bot), V(x_root, y0, z_bot)]
    for zc in z_centers:
        pts.append(V(x_root, y0, zc - half_root))
        pts.append(V(x_tip,  y0, zc - half_tip))
        pts.append(V(x_tip,  y0, zc + half_tip))
        pts.append(V(x_root, y0, zc + half_root))
    pts.append(V(x_root, y0, z_top))
    pts.append(V(x_back, y0, z_top))
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(V(0.0, face_w, 0.0))


def make_rack_profile_x(x0, face_w, y_pitch, y_back, z_centers, module_m=1.5, alpha_deg=20.0, flank_clear=0.10):
    """True 20° vertical rack teeth facing -Y (tip at y_pitch - m, root at y_pitch + 1.25*m, spine to y_back).
    Extruded along +X from x0 .. x0 + face_w. Meshes cleanly with make_involute_pinion_x!
    """
    p = math.pi * module_m
    a = 1.0 * module_m
    d = 1.25 * module_m
    tan_a = math.tan(math.radians(alpha_deg))
    hw_p = 0.25 * p - flank_clear
    hw_tip = max(0.35, hw_p - a * tan_a)
    hw_root = min(0.49 * p, hw_p + d * tan_a)
    y_tip  = y_pitch - a
    y_root = y_pitch + d
    z_min = min(z_centers) - 0.5 * p
    z_max = max(z_centers) + 0.5 * p
    pts = [V(x0, y_back, z_min), V(x0, y_root, z_min)]
    for zc in sorted(z_centers):
        pts.append(V(x0, y_root, zc - hw_root))
        pts.append(V(x0, y_tip,  zc - hw_tip))
        pts.append(V(x0, y_tip,  zc + hw_tip))
        pts.append(V(x0, y_root, zc + hw_root))
    pts.append(V(x0, y_root, z_max))
    pts.append(V(x0, y_back, z_max))
    pts.append(pts[0])
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(V(face_w, 0, 0))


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


def make_wire_pipe(pts, radius=2.0):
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
    """True-SAAMI brass rifle case: 6.5mm Creedmoor (48.77 mm) or .223 Remington (44.70 mm)."""
    if caliber == "223":
        base = Part.makeCylinder(4.80, 3.0, V(x, y, z0))
        body = Part.makeCone(4.76, 4.50, 32.5, V(x, y, z0 + 3.0))
        shld = Part.makeCone(4.50, 3.22, 4.0, V(x, y, z0 + 35.5))
        neck = Part.makeCylinder(3.22, 5.20, V(x, y, z0 + 39.5))
        bore = Part.makeCylinder(2.85, 11.0, V(x, y, z0 + 34.5))
    else:
        base = Part.makeCylinder(6.00, 3.5, V(x, y, z0))
        body = Part.makeCone(5.96, 5.86, 35.0, V(x, y, z0 + 3.5))
        shld = Part.makeCone(5.86, 3.75, 4.0, V(x, y, z0 + 38.5))
        neck = Part.makeCylinder(3.75, 6.27, V(x, y, z0 + 42.5))
        bore = Part.makeCylinder(3.36, 11.0, V(x, y, z0 + 38.5))
    return base.fuse(body).fuse(shld).fuse(neck).cut(bore)


def make_lyman_aluminum_funnel(cx, cy, z_insert_bot):
    """Accurate machined aluminum Lyman Precision Powder Funnel measured from pics/."""
    z_stem0 = z_insert_bot + V6_PARAMS["Lyman_Insert_H"]   # 83.5 mm
    z_cone0 = z_stem0 + 13.0                               # 96.5 mm
    z_top   = z_cone0 + 45.0                               # 141.5 mm

    stem_out = Part.makeCylinder(10.3, 13.5, V(cx, cy, z_stem0))
    cone_out = Part.makeCone(10.3, 29.4, 45.0, V(cx, cy, z_cone0))
    stem_in  = Part.makeCylinder(8.0, 16.0, V(cx, cy, z_stem0 - 1.0))
    cone_in  = Part.makeCone(6.5, 27.4, 46.0, V(cx, cy, z_cone0 - 0.5))

    # Embossed `Lyman` side handle tab pointing +Y toward Riser_Cradle_Front!
    tab_box = Part.makeBox(22.0, 34.0, 8.5, V(cx - 11.0, cy + 20.0, z_top - 10.0))
    tab_tip = Part.makeCylinder(11.0, 8.5, V(cx, cy + 54.0, z_top - 10.0))
    funnel = stem_out.fuse(cone_out).fuse(tab_box).fuse(tab_tip).cut(stem_in).cut(cone_in).removeSplitter()
    return funnel


def make_lyman_orange_insert(cx, cy, z_insert_bot, caliber="65cm"):
    """Knurled orange anodized Lyman caliber insert (Ø22.9 x 7.5 mm + stepped case pocket)."""
    h_vis = V6_PARAMS["Lyman_Insert_H"]
    ring = Part.makeCylinder(11.45, h_vis, V(cx, cy, z_insert_bot))
    boss = Part.makeCylinder(7.9, 6.0, V(cx, cy, z_insert_bot + h_vis))
    # Inner stepped pocket: wide lead-in chamfer + precision caliber seat (~5.8 mm deep) + powder drop bore
    if caliber == "223":
        r_lead, r_neck, r_drop = 4.6, 3.45, 2.75
    else:
        r_lead, r_neck, r_drop = 5.5, 4.05, 3.25
    lead_cut = Part.makeCone(r_lead, r_neck, 2.0, V(cx, cy, z_insert_bot - 0.1))
    seat_cut = Part.makeCylinder(r_neck, 4.2, V(cx, cy, z_insert_bot + 1.8))
    drop_cut = Part.makeCylinder(r_drop, h_vis + 8.0, V(cx, cy, z_insert_bot - 0.5))
    return ring.fuse(boss).cut(lead_cut).cut(seat_cut).cut(drop_cut).removeSplitter()


def build_v6_assembly(save_path=None):
    P = V6_PARAMS
    Z_CM = P["CM_Elevation_Z"]
    CX = P["Center_X"]
    PICK_Y = P["Pick_Center_Y"]
    DUMP_Y = P["Dump_Center_Y"]
    CAR_X, CAR_Y, CAR_R = P["Carousel_Center_X"], P["Carousel_Center_Y"], P["Carousel_Radius"]
    DECK_Z = P["Carousel_Deck_Z"]
    SKEL_H = P["Skeleton_H"]
    RAIL_Z = P["Rail_Deck_Top_Z"]
    SHAFT_Z = P["Rail_Shaft_Z"]

    doc_name = "ChargeMaster_AutoDump_V6"
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)

    def add_part(parent, name, label, shape, color, transparency=0):
        obj = doc.addObject("Part::Feature", name)
        obj.Label = label
        obj.Shape = shape
        parent.addObject(obj)
        if HAS_GUI and obj.ViewObject:
            obj.ViewObject.ShapeColor = color
            obj.ViewObject.Transparency = transparency
        return obj

    root = doc.addObject("App::Part", "AutoDump_V6_Assembly")
    root.Label = "ChargeMaster Auto-Dump V6 (Low-Profile Desk-Skeleton + Lyman Funnel)"

    # -------------------------------------------------------------------------
    # 00. IMPORT STOCK RCBS CHARGEMASTER LINK (With Ruler-Measured 88x60.5x17.5 Pan!)
    # -------------------------------------------------------------------------
    cm_mod = _load_cm_module()
    cm_doc = cm_mod.build_model(save_path=None)

    grp_cm = doc.addObject("App::Part", "Stock_ChargeMaster")
    grp_cm.Label = "00 Stock RCBS ChargeMaster Link (Ruler-Verified, Elevated Z=78 mm)"
    CM_X_OFF = CX - cm_mod.PARAMS["Center_X"]  # -0.5 mm centers 128.0 mm unit on CX = 63.5!
    grp_cm.Placement = App.Placement(V(CM_X_OFF, 0, Z_CM), App.Rotation())
    root.addObject(grp_cm)

    draft_cover_shape = None
    pan_shape = None
    for o in cm_doc.Objects:
        if not o.isDerivedFrom("Part::Feature"):
            continue
        col = o.ViewObject.ShapeColor[:3] if (HAS_GUI and o.ViewObject) else (0.5, 0.5, 0.5)
        tr = o.ViewObject.Transparency if (HAS_GUI and o.ViewObject) else 0
        if o.Name == "Draft_Cover":
            draft_cover_shape = o.Shape.copy()
            draft_cover_shape.translate(V(CM_X_OFF, 0, 0))
            continue
        if o.Name == "Powder_Pan":
            pan_shape = o.Shape.copy()
            pan_shape.translate(V(CM_X_OFF, 0, 0))
            add_part(grp_cm, "CM_Powder_Pan_OnScale", "RCBS Stainless Pan (On Scale)", o.Shape.copy(), col, tr)
            continue
        add_part(grp_cm, f"CM_{o.Name}", o.Label, o.Shape.copy(), col, tr)

    App.closeDocument(cm_doc.Name)
    App.setActiveDocument(doc_name)

    # -------------------------------------------------------------------------
    # 01. SNAP-TOGETHER 6 mm DESK ALIGNMENT SKELETON & INTERLOCKING CRADLE MODULES!
    #     - Desk_Skeleton_Front <-> Rear: 3x sliding dovetails + 2x PLA cantilever snap-clips!
    #     - All 4 Cradle Modules: Interlocking vertical dovetails + top-deck snap-clips!
    #     - Every desk-resting module (Cradles, Carousel, Start Pod): Positive 45° V-bead PLA snap-clips!
    # -------------------------------------------------------------------------
    grp_base = doc.addObject("App::Part", "Desk_Skeleton_And_Cradle")
    grp_base.Label = "01 Snap-Together Desk Skeleton (6 mm) & Interlocking Cradle (78 mm)"
    root.addObject(grp_base)

    # 1a. Desk_Skeleton_Front (Y = -192..40 mm, +8 mm dovetails -> 248 mm total <= 256 mm P1S bed!)
    sf_left  = Part.makeBox(12.0, 232.0, SKEL_H, V(-34.0, -192.0, 0.0))
    sf_right = Part.makeBox(12.0, 186.0, SKEL_H, V(194.0, -146.0, 0.0))
    sf_front = Part.makeBox(105.0, 12.0, SKEL_H, V(-34.0, -192.0, 0.0))
    sf_mid1  = Part.makeBox(240.0, 12.0, SKEL_H, V(-34.0, -146.0, 0.0))
    sf_mid2  = Part.makeBox(240.0, 12.0, SKEL_H, V(-34.0, -16.0, 0.0))
    sf_join  = Part.makeBox(240.0, 12.0, SKEL_H, V(-34.0, 28.0, 0.0))
    sf_ring  = Part.makeCylinder(71.0, SKEL_H, V(CAR_X, CAR_Y, 0.0))
    # Solid Start-Pod wrap gussets (+X & +Y faces) + Carousel ±X snap-clip ear pads (R=74 mm local)
    sf_pod_r = Part.makeBox(11.0, 34.0, SKEL_H, V(-6.0, -192.0, 0.0))        # X = -6..+5 (+2 mm clear of carousel ring!)
    sf_pod_b = Part.makeBox(39.0, 16.0, SKEL_H, V(-34.0, -160.0, 0.0))       # Ties pod rear straight into sf_mid1!
    sf_car_ears = Part.makeBox(149.0, 24.0, SKEL_H, V(CAR_X - 74.5, CAR_Y - 12.0, 0.0))  # Thick ±X ring ears for snap-clips!
    skel_f = sf_left.fuse(sf_right).fuse(sf_front).fuse(sf_mid1).fuse(sf_mid2).fuse(sf_join).fuse(sf_ring)
    skel_f = skel_f.fuse(sf_pod_r).fuse(sf_pod_b).fuse(sf_car_ears)

    # Keyed 0.25 mm slip-fit cutouts for Carousel (+ rear MG995 bulkhead lobe), Compact Switch Pod, Riser Front, Rail Piers!
    skel_f = skel_f.cut(Part.makeCylinder(64.25, SKEL_H + 2.0, V(CAR_X, CAR_Y, -1.0)))
    skel_f = skel_f.cut(Part.makeBox(65.0, 33.5, SKEL_H + 2.0, V(31.75, -88.25, -1.0)))
    skel_f = skel_f.cut(Part.makeBox(28.5, 32.5, SKEL_H + 2.0, V(-34.25, -192.25, -1.0)))    # Compact 28x32 Switch Pod!
    skel_f = skel_f.cut(Part.makeBox(135.5, 50.0, SKEL_H + 2.0, V(-4.25, -4.25, -1.0)))      # Riser Front walls + open tray
    skel_f = skel_f.cut(Part.makeBox(8.5, 50.0, SKEL_H + 2.0, V(130.25, -0.25, -1.0)))       # Tie web
    skel_f = skel_f.cut(Part.makeBox(56.5, 22.5, SKEL_H + 2.0, V(137.75, -134.25, -1.0)))    # Front Rail Pier
    skel_f = skel_f.cut(Part.makeBox(56.5, 24.5, SKEL_H + 2.0, V(137.75, 5.75, -1.0)))       # Mid Rail Pier

    # 1b. Open-Rear Desk Skeleton Left & Right Rails (removed +Y rear cross-bar behind Y=196!)
    #     - Desk_Skeleton_Rear_Left  : 35.8 x 144.9 x 6.0 mm (locks Joint 1 left + Left VHB Wing + Cradle Rear left wall!)
    #     - Desk_Skeleton_Rear_Right : 74.8 x 156.9 x 6.0 mm (locks Joint 1 right + Rear Rail Pier on 3 sides!)
    #     - 100% backward-compatible with Desk_Skeleton_Front (Joint 1 @ Y=40 unchanged) & all 4 Cradle modules!
    #     - Bonus: leaves the rear Electronics_Tray drawer bay 100% unobstructed on the desk!
    srl_outer = Part.makeBox(6.0,   144.0, SKEL_H, V(-40.0,  40.0,  0.0))   # Continuous outer spine wrapping Left VHB Wing
    srl_left  = Part.makeBox(12.0,  144.0, SKEL_H, V(-34.0,  40.0,  0.0))   # Main left rail (Y=40..184)
    srl_join  = Part.makeBox(35.75,  12.0, SKEL_H, V(-40.0,  40.0,  0.0))   # Joint 1 left mating beam (X=-40..-4.25)
    srl_wpad  = Part.makeBox(29.75,  12.0, SKEL_H, V(-34.0,  86.75, 0.0))   # Snap-clip bar in front of Left VHB Wing (5c)
    srl_lpad  = Part.makeBox(17.75,  30.0, SKEL_H, V(-22.0, 154.0,  0.0))   # Anchors Riser_Cradle_Rear left snap-clip (5d)
    skel_rl = srl_outer.fuse(srl_left).fuse(srl_join).fuse(srl_wpad).fuse(srl_lpad)
    skel_rl = skel_rl.cut(Part.makeBox(135.5, 236.0, SKEL_H + 2.0, V(-4.25,  35.25, -1.0)))  # Riser Rear clearance
    skel_rl = skel_rl.cut(Part.makeBox(30.5,   52.5, SKEL_H + 2.0, V(-34.25, 98.75, -1.0)))  # Left VHB Wing cutout

    srr_right = Part.makeBox(12.0,  156.0, SKEL_H, V(194.0,   40.0,  0.0))  # Flush right rail (X=194..206, Y=40..196)
    srr_join  = Part.makeBox(67.25,  12.0, SKEL_H, V(138.75,  40.0,  0.0))  # Joint 1 right mating beam (X=138.75..206)
    srr_fstop = Part.makeBox(67.25,  11.75, SKEL_H, V(138.75, 148.0, 0.0))  # Front stop immediately ahead of pier_r (Y=148..159.75)
    srr_rtie  = Part.makeBox(74.75,  11.75, SKEL_H, V(131.25, 184.25, 0.0)) # Rear stop behind pier_r & tie_web (X=131.25..206)
    skel_rr = srr_right.fuse(srr_join).fuse(srr_fstop).fuse(srr_rtie)
    skel_rr = skel_rr.cut(Part.makeBox(135.5, 236.0,  SKEL_H + 2.0, V(-4.25,   35.25, -1.0)))  # Riser Rear clearance
    skel_rr = skel_rr.cut(Part.makeBox(8.5,   148.25, SKEL_H + 2.0, V(130.25,  36.0,  -1.0)))  # Tie web (ends at Y=184.0 + 0.25)
    skel_rr = skel_rr.cut(Part.makeBox(56.5,   24.5,  SKEL_H + 2.0, V(137.75, 159.75, -1.0)))  # Rear Rail Pier pocket

    # Joint 1: Desk_Skeleton_Front <-> Desk_Skeleton_Rear_Left/Right (3x sliding dovetails @ Y=40 + 2x PLA click-snap clips!)
    for dt_x in (-14.0, 152.0, 192.0):
        skel_f = skel_f.fuse(make_dovetail_prism(V(dt_x, 40.0, 0.0), V(0, 1, 0), 0.0, SKEL_H, 7.2, 10.8, 7.5, clear=0.0))
        dt_cut = make_dovetail_prism(V(dt_x, 40.0, 0.0), V(0, 1, 0), 0.0, SKEL_H, 7.2, 10.8, 7.5, clear=0.20, z_pad=0.5)
        if dt_x < 0.0:
            skel_rl = skel_rl.cut(dt_cut)
        else:
            skel_rr = skel_rr.cut(dt_cut)
    # 2x Vertical click-snap clips locking Front <-> Rear Left/Right in Z at X=-27.5 (root @ -36.0) and X=172.0!
    for sx_j, tdir_j in [(-27.5, V(1, 0, 0)), (172.0, V(1, 0, 0))]:
        ha, hc, mc = make_snap_clip_features(V(sx_j, 40.0, 0.0), V(0, -1, 0), tdir_j, gap=0.0, L=12.0, t=1.8, bead_w=5.0)
        if sx_j < 0.0:
            skel_rl = skel_rl.fuse(ha).cut(hc)
        else:
            skel_rr = skel_rr.fuse(ha).cut(hc)
        skel_f = skel_f.cut(mc)

    # Ultra-Low ChargeMaster Link Cradle (ONLY 78 mm tall! Sits directly on desk Z = 0..78 mm!)
    riser_h = Z_CM
    riser_outer = Part.makeBox(135.0, 275.0, riser_h, V(-4.0, -4.0, 0.0))
    riser_inner = Part.makeBox(111.0, 251.0, riser_h - 10.0, V(8.0, 8.0, -1.0))
    riser = riser_outer.cut(riser_inner)
    # Side airflow & cable windows (Z = 10..55 mm) + PLA-skeletonized top deck windows (eliminates 111 mm flat overhang!)
    riser = riser.cut(Part.makeBox(150.0, 175.0, 45.0, V(-10.0, 46.0, 10.0)))
    riser = riser.cut(Part.makeBox(84.0, 30.0, 45.0, V(21.5, -10.0, 10.0)))
    # Open top-deck chimney windows between ruler-measured 200x106 mm foot pads & Joint-2 cross-beam!
    riser = riser.cut(Part.makeBox(107.0,  92.0, 20.0, V(10.0,  46.0, 62.0)))   # Front bay window (Y=46..138, clears feet @ 30 & Joint2 @ 152!)
    riser = riser.cut(Part.makeBox(107.0,  48.0, 20.0, V(10.0, 166.0, 62.0)))   # Rear bay window (Y=166..214, clears Joint2 @ 152 & feet @ 230!)
    riser = riser.cut(Part.makeBox( 69.0,  36.0, 20.0, V(29.0,  10.0, 62.0)))   # Between front feet (X=29..98, clears feet @ 10.5 & 116.5!)
    riser = riser.cut(Part.makeBox( 69.0,  42.0, 20.0, V(29.0, 214.0, 62.0)))   # Between rear feet (X=29..98, clears rear lip @ 259.5!)
    # Front-left wall lightening window (Y=16..38, Z=12..52)
    riser = riser.cut(Part.makeBox(20.0, 22.0, 40.0, V(-8.0, 16.0, 12.0)))
    # Full-height rear electronics drawer slot (Z = 0..60 mm -> clears 40 mm RPi+HAT by 20 mm!)
    riser = riser.cut(Part.makeBox(111.0, 30.0, 60.0, V(8.0, 250.0, -0.5)))
    # Perimeter retaining lips (2.5 mm thick -> 130.0 mm inner gap for 128.0 mm ChargeMaster; rear stop @ Y=259.5 for 258 mm base!)
    riser = riser.fuse(Part.makeBox(2.5, 258.0, 4.0, V(-4.0, 6.0, Z_CM)))
    riser = riser.fuse(Part.makeBox(2.5, 258.0, 4.0, V(128.5, 6.0, Z_CM)))
    riser = riser.fuse(Part.makeBox(135.0, 4.0, 4.0, V(-4.0, 259.5, Z_CM)))
    # Exact ruler-measured 200.0 x 106.0 mm raised foot-locating rings (Ø22 mm ID / Ø27 mm OD, Z=78..81.5)
    # Feet sit DEAD ON Z = 78.0 mm so Platen_Top_Z = 78.0 + 64.0 = 142.0 mm with ZERO vertical drop error!
    for fx, fy in [(CX - 53.0, 30.0), (CX + 53.0, 30.0), (CX - 53.0, 230.0), (CX + 53.0, 230.0)]:
        ring = Part.makeCylinder(13.5, 3.5, V(fx, fy, Z_CM)).cut(Part.makeCylinder(11.0, 5.0, V(fx, fy, Z_CM - 0.5)))
        riser = riser.fuse(ring)
        riser = riser.cut(Part.makeCylinder(11.0, 5.0, V(fx, fy, Z_CM + 0.05)))

    # Compact Left VHB Wing (Z = 0..78 mm, hollow lightweight core up to Z=66 -> 12 mm solid deck w/ open window for M4 through-bolts + nuts!)
    left_wing = Part.makeBox(30.0, 52.0, riser_h, V(-34.0, 99.0, 0.0)).cut(
        Part.makeBox(40.0, 37.0, 57.0, V(-38.0, 106.5, 9.0))
    ).cut(
        Part.makeBox(18.0, 37.0, 67.0, V(-28.0, 106.5, -1.0))
    )

    # Raised & Skeletonized Right Rail Desk Frame (Z = 0..112 mm -> hollow truss piers + aligned deck windows + 45° arch braces!)
    # Motor 1 (Y-Axis NEMA 17 + Bracket) moved to FRONT (Y=-170..-142) to 100% clear ChargeMaster right-side powder drain spout!
    # ALL 16x M4 mounting holes are FULL Ø4.4 mm THROUGH-HOLES with wide-open underside nut/wrench access!
    ROD_XL, ROD_XR, SCREW_X = 155.0, 199.0, 177.0
    right_top = Part.makeBox(88.0, 354.0, 12.0, V(134.0, -170.0, RAIL_Z - 12.0))   # X=134..222, Y=-170..184, Z=100..112
    # Trim unused right cantilever overhang (X=198..222) in the two empty mid-spans (keeps full 88 mm at front/rear hardware & Joint 3!)
    for ty0, tlen in [(-96.0, 100.0), (32.0, 100.0)]:
        right_top = right_top.cut(Part.makeBox(26.0, tlen, 16.0, V(198.0, ty0, RAIL_Z - 14.0)))
    # Skeletonize right_top deck strictly inside X=147..186 so BOTH X=134..147 & X=186..198 solid rails sit DIRECTLY over the piers & 45° braces!
    # Solid 12 mm cross-ribs centered at Y=-53 (Y=-59..-47) and Y=+95 (Y=+89..+101) directly receive the 45° arch brace apexes!
    for wy0, wlen in [(-94.0, 35.0), (-47.0, 49.0), (34.0, 55.0), (101.0, 31.0)]:
        right_top = right_top.cut(Part.makeBox(39.0, wlen, 16.0, V(147.0, wy0, RAIL_Z - 14.0)))
    kp_pad_f  = Part.makeBox(58.0, 16.0, 5.0, V(SCREW_X - 29.0, -131.5, RAIL_Z))   # Y=-131.5..-115.5 (KP08 @ -123.5)
    kp_pad_r  = Part.makeBox(58.0, 16.0, 5.0, V(SCREW_X - 29.0,  153.5, RAIL_Z))   # Y=+153.5..+169.5 (KP08 @ +161.5)

    def _pointed_win_y(x0, x1, y0, ylen, z0, z_peak):
        """Support-free 45°-peaked window extruded along +Y (zero flat ceiling overhang!)."""
        xm = 0.5 * (x0 + x1)
        shoulder = z_peak - 0.5 * (x1 - x0)
        pts = [V(x0, y0, z0), V(x1, y0, z0), V(x1, y0, shoulder), V(xm, y0, z_peak), V(x0, y0, shoulder), V(x0, y0, z0)]
        return Part.Face(Part.makePolygon(pts)).extrude(V(0, ylen, 0))

    # Skeletonized Front & Rear Piers (hollow core + 45°-peaked truss windows + open Z=78..100 nut bay under KP08 @ X=156!)
    pier_f = Part.makeBox(56.0, 22.0, RAIL_Z - 12.0, V(138.0, -134.0, 0.0))
    pier_f = pier_f.cut(Part.makeBox(38.0, 10.0, 94.0, V(147.0, -128.0, -1.0)))
    pier_f = pier_f.cut(_pointed_win_y(148.0, 184.0, -138.0, 30.0, 14.0, 52.0))
    pier_f = pier_f.cut(_pointed_win_y(148.0, 184.0, -138.0, 30.0, 56.0, 94.0))
    # Open underside M4 nut/wrench pocket right below front KP08 left (156) & right (198) bolts:
    pier_f = pier_f.cut(Part.makeBox(16.0, 30.0, 22.5, V(148.0, -138.0, 78.0)))
    pier_f = pier_f.cut(Part.makeBox(3.0,  16.0, 19.0, V(192.5, -131.5, 81.5)))

    # Skeletonized Middle Pier (preserves solid X=144..160 & 174..190 around Joint-3 dovetails @ X=152,182; center truss slot!)
    pier_m = Part.makeBox(56.0, 24.0, RAIL_Z - 12.0, V(138.0, 6.0, 0.0))
    pier_m = pier_m.cut(_pointed_win_y(160.0, 174.0, 2.0, 32.0, 12.0, 92.0))

    pier_r = Part.makeBox(56.0, 24.0, RAIL_Z - 12.0, V(138.0, 160.0, 0.0))
    pier_r = pier_r.cut(Part.makeBox(38.0, 12.0, 94.0, V(147.0, 166.0, -1.0)))
    pier_r = pier_r.cut(_pointed_win_y(148.0, 184.0, 156.0, 32.0, 14.0, 52.0))
    pier_r = pier_r.cut(_pointed_win_y(148.0, 184.0, 156.0, 32.0, 56.0, 94.0))
    # Open underside M4 nut/wrench pocket right below rear KP08 left (156) & right (198) bolts:
    pier_r = pier_r.cut(Part.makeBox(16.0, 32.0, 22.5, V(148.0, 156.0, 78.0)))
    pier_r = pier_r.cut(Part.makeBox(3.0,  16.0, 19.0, V(192.5, 153.5, 81.5)))

    # Support-free 45° diagonal arch braces landing 100% SOLIDLY into BOTH longitudinal rails (X=139..145 & 187..193)
    # AND the center cross-ribs (Y=-59..-47 & Y=+89..+101), plus 2x 45° front motor-deck gussets (clear of X=146 & 208 bolts!)
    def _diag_strut_x(x0, w, y_lo, z_lo, y_hi, z_hi, t=9.0):
        s_dir = 1.0 if y_hi > y_lo else -1.0
        pts = [
            V(x0, y_lo, z_lo),
            V(x0, y_lo, z_lo + t),
            V(x0, y_hi - s_dir * t, z_hi + 2.0),
            V(x0, y_hi, z_hi + 2.0),
            V(x0, y_hi, z_hi),
            V(x0, y_lo, z_lo),
        ]
        return Part.Face(Part.makePolygon(pts)).extrude(V(w, 0, 0))

    braces = []
    for bx_s in (139.0, 187.0):
        # Front span (pier_f Y=-112 -> cross-rib Y=-53 -> pier_m Y=+6)
        braces.append(_diag_strut_x(bx_s, 6.0, -112.0, 41.0, -53.0, 100.0))
        braces.append(_diag_strut_x(bx_s, 6.0,    6.0, 41.0, -53.0, 100.0))
        # Rear span (pier_m Y=+30 -> cross-rib Y=+95 -> pier_r Y=+160)
        braces.append(_diag_strut_x(bx_s, 6.0,   30.0, 35.0,  95.0, 100.0))
        braces.append(_diag_strut_x(bx_s, 6.0,  160.0, 35.0,  95.0, 100.0))
    # 2x 45° support-free front motor-deck cantilever gussets (X=164..170 & 184..190 -> 100% clear of X=146 & 208 M4 ear nuts!)
    for bx_fg in (164.0, 184.0):
        fg_pts = [V(bx_fg, -134.0, 66.0), V(bx_fg, -134.0, 101.0), V(bx_fg, -168.0, 101.0), V(bx_fg, -168.0, 99.0), V(bx_fg, -134.0, 66.0)]
        braces.append(Part.Face(Part.makePolygon(fg_pts)).extrude(V(6.0, 0, 0)))

    tie_web   = Part.makeBox(8.0, 184.0, 66.0, V(130.5, 0.0, 0.0)).cut(
        Part.makeBox(14.0, 120.0, 42.0, V(128.0, 32.0, 14.0))
    )
    # Full-height mid-tie backing columns on Right_Rail_Frame_R (Y=78..84 & Y=100..106, Z=0..100) framing the Y=92 dovetail sockets!
    # Supports mid_tie_boss_top directly from the bed (Z=0) up to the top deck cross-rib (Z=100) — ZERO floating overhangs!
    mid_tie_boss_bot = Part.makeBox(11.0, 28.0, 14.0, V(134.0, 78.0, 0.0))
    mid_tie_boss_top = Part.makeBox(11.0, 28.0, 12.0, V(134.0, 78.0, 54.0))
    mid_tie_post_f   = Part.makeBox(11.0,  6.0, 100.0, V(134.0, 78.0, 0.0))
    mid_tie_post_r   = Part.makeBox(11.0,  6.0, 100.0, V(134.0, 100.0, 0.0))
    cradle_full = riser.fuse(left_wing).fuse(right_top).fuse(kp_pad_f).fuse(kp_pad_r).fuse(pier_f).fuse(pier_m).fuse(pier_r).fuse(tie_web)
    for br in braces:
        cradle_full = cradle_full.fuse(br)
    cradle_full = cradle_full.fuse(mid_tie_boss_bot).fuse(mid_tie_boss_top).fuse(mid_tie_post_f).fuse(mid_tie_post_r)

    # Cut 24x REAL Ø4.4 mm M4 THROUGH-HOLES (M4 bolts + hex nuts with open underside/rear wrench access — ZERO blocked blind holes!):
    # - 8x M4 through-holes for 4x SK8 shaft supports (rx ± 16 mm @ Y=-106.5 & +143.5)
    rail_holes = []
    for sk_y in (-106.5, 143.5):
        for rx in (ROD_XL, ROD_XR):
            for dx_sk in (-16.0, +16.0):
                rail_holes.append(Part.makeCylinder(2.2, 18.0, V(rx + dx_sk, sk_y, RAIL_Z - 14.0)))
    # - 4x M4 through-holes for 2x KP08 pillow blocks (SCREW_X ± 21 mm @ Y=-123.5 & +161.5; exits into open pier nut bay!)
    for kp_y in (-123.5, 161.5):
        for dx_kp in (-21.0, +21.0):
            rail_holes.append(Part.makeCylinder(2.2, 22.0, V(SCREW_X + dx_kp, kp_y, RAIL_Z - 14.0)))
    # - 4x M4 through-holes for FRONT Y_NEMA17_Bracket wide side ears (X=146,208 @ Y=-161,-149; 100% open air underneath!)
    for bx_n in (146.0, 208.0):
        for by_n in (-161.0, -149.0):
            rail_holes.append(Part.makeCylinder(2.2, 18.0, V(bx_n, by_n, RAIL_Z - 14.0)))
    # - 4x M4 FULL THROUGH-HOLES straight through Riser_Cradle_Front front header (Y = -5..+13) for Funnel_Cradle_Arm!
    for fx_m4 in (CX - 25.0, CX + 25.0):
        for fz_m4 in (61.5, 72.0):
            rail_holes.append(Part.makeCylinder(2.2, 18.0, V(fx_m4, -5.0, fz_m4), V(0, 1, 0)))
    # - 4x M4 FULL THROUGH-HOLES through Riser_Cradle_Front Left Wing top deck (Z = 64..80) for Cover_Lifter_Column!
    for lx_m4 in (-19.5, -9.5):
        for ly_m4 in (112.0, 138.0):
            rail_holes.append(Part.makeCylinder(2.2, 16.0, V(lx_m4, ly_m4, Z_CM - 14.0)))
    cradle_full = cradle_full.cut(Part.makeCompound(rail_holes)).removeSplitter()

    # Keep the 4 Bambu P1S printable cradle modules cleanly separated right inside the CAD!
    c_main_f = cradle_full.common(Part.makeBox(174.0, 165.0, 140.0, V(-40.0, -13.0, -1.0)))
    c_main_r = cradle_full.common(Part.makeBox(174.0, 130.0, 140.0, V(-40.0, 152.0, -1.0)))
    c_rail_f = cradle_full.common(Part.makeBox(95.0, 198.0, 140.0, V(134.0, -180.0, -1.0)))
    c_rail_r = cradle_full.common(Part.makeBox(95.0, 180.0, 140.0, V(134.0, 18.0, -1.0)))

    # Joint 2: Riser_Cradle_Front <-> Riser_Cradle_Rear (at Y = 152.0 mm -> 4x wall dovetails + 1x center top-deck dovetail + snap-clip!)
    for dx_w, z0_w, h_w in [(2.0, 0.0, 10.0), (125.0, 0.0, 10.0), (2.0, 55.0, 23.0), (125.0, 55.0, 23.0)]:
        c_main_f = c_main_f.fuse(make_dovetail_prism(V(dx_w, 152.0, 0.0), V(0, 1, 0), z0_w, h_w, 5.4, 8.2, 7.0, clear=0.0))
        c_main_r = c_main_r.cut(make_dovetail_prism(V(dx_w, 152.0, 0.0), V(0, 1, 0), z0_w, h_w, 5.4, 8.2, 7.0, clear=0.20, z_pad=0.3))
    # Center top-deck dovetail (X=63.5, Z=68..78) + adjacent PLA cantilever click-snap (X=42.0, Z=68..78)!
    c_main_f = c_main_f.fuse(make_dovetail_prism(V(63.5, 152.0, 0.0), V(0, 1, 0), 68.0, 10.0, 10.0, 14.5, 8.0, clear=0.0))
    c_main_r = c_main_r.cut(make_dovetail_prism(V(63.5, 152.0, 0.0), V(0, 1, 0), 68.0, 10.0, 10.0, 14.5, 8.0, clear=0.20, z_pad=0.5))
    ha, hc, mc = make_snap_clip_features(V(42.0, 152.0, 0.0), V(0, -1, 0), V(-1, 0, 0),
                                         z0=68.0, h=10.0, gap=0.0, L=15.0, t=2.0, engage=0.85, bead_w=6.0,
                                         z_bot=70.5, z_top=75.5)
    c_main_r = c_main_r.fuse(ha).cut(hc)
    c_main_f = c_main_f.cut(mc)

    # Joint 3: Right_Rail_Frame_F <-> Right_Rail_Frame_R (at Y = 18.0 mm -> 2x full-height dovetails + top-deck snap-clip!)
    for dx_r in (152.0, 182.0):
        c_rail_f = c_rail_f.fuse(make_dovetail_prism(V(dx_r, 18.0, 0.0), V(0, 1, 0), 0.0, RAIL_Z, 7.6, 11.4, 8.0, clear=0.0))
        c_rail_r = c_rail_r.cut(make_dovetail_prism(V(dx_r, 18.0, 0.0), V(0, 1, 0), 0.0, RAIL_Z, 7.6, 11.4, 8.0, clear=0.20, z_pad=0.5))
    ha, hc, mc = make_snap_clip_features(V(204.0, 18.0, 0.0), V(0, -1, 0), V(1, 0, 0),
                                         z0=RAIL_Z - 12.0, h=12.0, gap=0.0, L=14.0, t=2.0, engage=0.85, bead_w=5.5,
                                         z_bot=RAIL_Z - 8.5, z_top=RAIL_Z - 3.5)
    c_rail_r = c_rail_r.fuse(ha).cut(hc)
    c_rail_f = c_rail_f.cut(mc)

    # Joint 4: Riser_Cradle_Front/Rear <-> Right_Rail_Frame_F/R (at X = 134.0 mm -> 3x heavy tie-web dovetails!)
    #   - Front tie (Y = 11.0, Z = 0..66): Riser_Cradle_Front -> Right_Rail_Frame_F
    c_main_f = c_main_f.fuse(make_dovetail_prism(V(134.0, 11.0, 0.0), V(1, 0, 0), 0.0, 66.0, 6.4, 9.6, 7.0, clear=0.0))
    c_rail_f = c_rail_f.cut(make_dovetail_prism(V(134.0, 11.0, 0.0), V(1, 0, 0), 0.0, 66.0, 6.4, 9.6, 7.0, clear=0.20, z_pad=0.5))
    #   - Mid tie (Y = 92.0, Z = 0..14 & Z = 54..66): Riser_Cradle_Front -> Right_Rail_Frame_R
    for z0_m, h_m in [(0.0, 14.0), (54.0, 12.0)]:
        c_main_f = c_main_f.fuse(make_dovetail_prism(V(134.0, 92.0, 0.0), V(1, 0, 0), z0_m, h_m, 7.0, 10.6, 6.5, clear=0.0))
        c_rail_r = c_rail_r.cut(make_dovetail_prism(V(134.0, 92.0, 0.0), V(1, 0, 0), z0_m, h_m, 7.0, 10.6, 6.5, clear=0.20, z_pad=0.4))
    #   - Rear tie (Y = 172.0, Z = 0..66): Riser_Cradle_Rear -> Right_Rail_Frame_R
    c_main_r = c_main_r.fuse(make_dovetail_prism(V(134.0, 172.0, 0.0), V(1, 0, 0), 0.0, 66.0, 7.4, 11.2, 7.0, clear=0.0))
    c_rail_r = c_rail_r.cut(make_dovetail_prism(V(134.0, 172.0, 0.0), V(1, 0, 0), 0.0, 66.0, 7.4, 11.2, 7.0, clear=0.20, z_pad=0.5))

    # Joint 5: Desk_Skeleton_Front/Rear <-> ALL 4 Cradle Modules (7x PLA 45° V-bead cantilever snap-clips!)
    #   5a. Desk_Skeleton_Front -> Riser_Cradle_Front (2x clips on front face Y = -4.0 at X=28 & X=99)
    for cx_s, tdir in [(28.0, V(-1, 0, 0)), (99.0, V(1, 0, 0))]:
        ha, hc, mc = make_snap_clip_features(V(cx_s, -4.0, 0.0), V(0, 1, 0), tdir, gap=0.25)
        skel_f = skel_f.fuse(ha).cut(hc)
        c_main_f = c_main_f.cut(mc)
    #   5b. Desk_Skeleton_Front -> Right_Rail_Frame_F (front pier Y=-134.0 at X=166 & right face X=194.0 at Y=-123)
    ha, hc, mc = make_snap_clip_features(V(166.0, -134.0, 0.0), V(0, 1, 0), V(1, 0, 0), gap=0.25)
    skel_f = skel_f.fuse(ha).cut(hc)
    c_rail_f = c_rail_f.cut(mc)
    ha, hc, mc = make_snap_clip_features(V(194.0, -123.0, 0.0), V(-1, 0, 0), V(0, 1, 0), gap=0.25)
    skel_f = skel_f.fuse(ha).cut(hc)
    c_rail_f = c_rail_f.cut(mc)
    #   5c. Desk_Skeleton_Rear_Left -> Riser_Cradle_Front Left Wing (front face Y=99.0 at X=-19.0)
    ha, hc, mc = make_snap_clip_features(V(-19.0, 99.0, 0.0), V(0, 1, 0), V(1, 0, 0), gap=0.25)
    skel_rl = skel_rl.fuse(ha).cut(hc)
    c_main_f = c_main_f.cut(mc)
    #   5d. Desk_Skeleton_Rear_Left -> Riser_Cradle_Rear (left wall X=-4.0 at Y=173; open rear bay for Electronics_Tray!)
    ha, hc, mc = make_snap_clip_features(V(-4.0, 173.0, 0.0), V(1, 0, 0), V(0, 1, 0), gap=0.25)
    skel_rl = skel_rl.fuse(ha).cut(hc)
    c_main_r = c_main_r.cut(mc)
    #   5e. Desk_Skeleton_Rear_Right -> Right_Rail_Frame_R (rear pier right face X=194.0 at Y=172)
    ha, hc, mc = make_snap_clip_features(V(194.0, 172.0, 0.0), V(-1, 0, 0), V(0, 1, 0), gap=0.25)
    skel_rr = skel_rr.fuse(ha).cut(hc)
    c_rail_r = c_rail_r.cut(mc)

    # Joint 6: Electronics_Tray <-> Riser_Cradle_Front & Riser_Cradle_Rear (4x vertical sliding dovetail wedges @ Y=60 & Y=205, Z=0..10!)
    #   Sockets open directly into the Z=10..55 side airflow windows -> 100% support-free, drop-in vertical lock!
    for y_tr in (60.0,):
        c_main_f = c_main_f.cut(make_dovetail_prism(V(8.0,   y_tr, 0.0), V(-1, 0, 0), 0.0, 10.0, 5.4, 8.2, 5.5, clear=0.20, z_pad=0.5))
        c_main_f = c_main_f.cut(make_dovetail_prism(V(119.0, y_tr, 0.0), V( 1, 0, 0), 0.0, 10.0, 5.4, 8.2, 5.5, clear=0.20, z_pad=0.5))
    for y_tr in (205.0,):
        c_main_r = c_main_r.cut(make_dovetail_prism(V(8.0,   y_tr, 0.0), V(-1, 0, 0), 0.0, 10.0, 5.4, 8.2, 5.5, clear=0.20, z_pad=0.5))
        c_main_r = c_main_r.cut(make_dovetail_prism(V(119.0, y_tr, 0.0), V( 1, 0, 0), 0.0, 10.0, 5.4, 8.2, 5.5, clear=0.20, z_pad=0.5))

    # Note: Desk_Skeleton_Front also receives snap-clips for Carousel_Slide_Housing & Control_Pod_Body below,
    # so we register Desk_Skeleton_Front AFTER those clips are fused/cut!
    add_part(grp_base, "Desk_Skeleton_Rear_Left",  "Snap-Together Desk Skeleton Rear Left (6 mm, Dovetail + Clips)", skel_rl.removeSplitter(), (0.69, 0.72, 0.75))
    add_part(grp_base, "Desk_Skeleton_Rear_Right", "Snap-Together Desk Skeleton Rear Right (6 mm, Dovetails + Clips)", skel_rr.removeSplitter(), (0.69, 0.72, 0.75))
    add_part(grp_base, "Riser_Cradle_Front",   "Interlocking Cradle Front + Left Wing (78 mm, M4 Thru-Bolts + Dovetails)", c_main_f.removeSplitter(), COL_PRINT_SLATE)
    add_part(grp_base, "Riser_Cradle_Rear",    "Interlocking Cradle Rear + Drawer Slot (78 mm, Dovetails + Clips)", c_main_r.removeSplitter(), (0.32, 0.37, 0.42))
    add_part(grp_base, "Right_Rail_Frame_F",   "Interlocking Right Rail Frame Front (112 mm, Front Motor, M4 Thru-Bolts)", c_rail_f.removeSplitter(), (0.30, 0.35, 0.40))
    add_part(grp_base, "Right_Rail_Frame_R",   "Interlocking Right Rail Frame Rear (112 mm, Clear Drain Spout, M4 Thru-Bolts)", c_rail_r.removeSplitter(), (0.34, 0.39, 0.44))

    # -------------------------------------------------------------------------
    # 02. TRUE RACK-AND-PINION + CAPTIVE DOVETAIL COVER LIFTER (100% FUNCTIONAL & SUPPORT-FREE!)
    #     - Bolted to Riser_Cradle_Front Left Wing via 4x counterbored M4 bolts into M4 heat-set inserts!
    #     - Motor 2: STEPPERONLINE NEMA 17 (SKR ZAM + Z-DIAG) bolted via 4x counterbored M3 holes (31x31 mm)!
    #     - Real m=1.5 mm 14T 20° involute pinion (keyed D-hub + M3 set-screw insert) meshing w/ real 20T vertical rack!
    #     - Front 45° captive dovetail rail + rear rack-backup guide wall (ZERO tooth skip, ZERO binding, 0.30 mm clearance!)
    # -------------------------------------------------------------------------
    grp_cov_fix = doc.addObject("App::Part", "Cover_Lifter_Fixed")
    grp_cov_fix.Label = "02a Cover Lifter Column (4x M4 Base + 4x M3 NEMA17 + Real 14T Pinion)"
    root.addObject(grp_cov_fix)

    col_h = P["Cover_Column_H"]      # 158.0 mm (Z = 78.0 .. 236.0 mm)
    COV_MOT_Y = 125.0                # Centered on Left Wing (Y=99..151)
    COV_MOT_Z = Z_CM + 88.0          # 166.0 mm (pinion shaft centerline!)
    COV_MOD   = 1.5                  # True module 1.5 mm 20° involute gear/rack
    COV_TEETH = 14                   # PCD = 21.0 mm, R_p = 10.5 mm, OD = 24.0 mm (Y=113..137)
    COV_RP    = 0.5 * COV_MOD * COV_TEETH  # 10.5 mm
    COV_PITCH = math.pi * COV_MOD    # 4.71239 mm

    # 1. Cover_Lifter_Column (prints 100% support-free laid flat on X = -34.0 face!)
    #    - 30 x 52 x 8 mm base foot (X=-34..-4, Y=99..151, Z=78..86) w/ 4x WIDE-OPEN M4 through-holes @ X=-19.5/-9.5, Y=112/138!
    col_foot  = Part.makeBox(30.0, 52.0, 8.0, V(-34.0, 99.0, Z_CM))
    #    - Lower waist (Z=86..106, Y=99..149, X=-34..-26) leaves 100% open vertical hex-key clearance for all 4x M4 base bolts!
    col_waist = Part.makeBox(8.0, 50.0, 22.0, V(-34.0, 99.0, Z_CM + 8.0))
    #    - Main vertical spine & NEMA 17 flange (X=-34..-26, Y=99..149, Z=106..236)
    col_spine = Part.makeBox(8.0, 50.0, col_h - 28.0, V(-34.0, 99.0, Z_CM + 28.0))
    #    - Front 45° captive dovetail guide rail shifted forward to Y=99.0..105.0 (+1.5 mm clear of ALL 4 NEMA 17 M3 bolt heads @ Y=109.5!)
    dv_prof = [
        V(-26.5, 100.3, Z_CM + 28.0),
        V(-19.0, 100.3, Z_CM + 28.0),
        V(-16.0,  99.0, Z_CM + 28.0),
        V(-13.0,  99.0, Z_CM + 28.0),
        V(-13.0, 105.0, Z_CM + 28.0),
        V(-16.0, 105.0, Z_CM + 28.0),
        V(-19.0, 103.7, Z_CM + 28.0),
        V(-26.5, 103.7, Z_CM + 28.0),
        V(-26.5, 100.3, Z_CM + 28.0),
    ]
    col_dv_rail = Part.Face(Part.makePolygon(dv_prof)).extrude(V(0, 0, col_h - 30.0))
    #    - Rear rack-backup guide wall (X=-26..-13, Y=144.0..149.0, Z=106..234 -> traps rack back @ 143.65, ZERO tooth skip!)
    col_rear_wall = Part.makeBox(13.0, 5.0, col_h - 30.0, V(-26.0, 144.0, Z_CM + 28.0))
    #    - Bottom StallGuard homing stop bumper (Z=86..90.4, Y=142.5..148.0 -> stops rack bottom @ 90.6, clears Y=138 M4 bolts!)
    col_bot_stop  = Part.makeBox(13.0, 5.5, 4.4, V(-26.0, 142.5, Z_CM + 8.0))
    col_shp = col_foot.fuse(col_waist).fuse(col_spine).fuse(col_dv_rail).fuse(col_rear_wall).fuse(col_bot_stop)
    #    - Cut Ø23.0 mm NEMA 17 pilot bore + 4x REAL counterbored M3 holes (31x31 mm @ Y=125±15.5, Z=166±15.5 -> 100% OPEN from +X!)
    col_shp = col_shp.cut(Part.makeCylinder(11.5, 14.0, V(-36.0, COV_MOT_Y, COV_MOT_Z), V(1, 0, 0)))
    for dy_17 in (-15.5, +15.5):
        for dz_17 in (-15.5, +15.5):
            col_shp = col_shp.cut(Part.makeCylinder(1.7, 14.0, V(-36.0, COV_MOT_Y + dy_17, COV_MOT_Z + dz_17), V(1, 0, 0)))
            col_shp = col_shp.cut(Part.makeCylinder(3.1,  3.5, V(-29.0, COV_MOT_Y + dy_17, COV_MOT_Z + dz_17), V(1, 0, 0)))
    #    - Cut 4x REAL counterbored M4 base mounting through-holes @ X=-19.5/-9.5, Y=112/138 (100% clear top & bottom!)
    for lx_m4 in (-19.5, -9.5):
        for ly_m4 in (112.0, 138.0):
            col_shp = col_shp.cut(Part.makeCylinder(2.2, 12.0, V(lx_m4, ly_m4, Z_CM - 1.0)))
            col_shp = col_shp.cut(Part.makeCylinder(4.0,  3.5, V(lx_m4, ly_m4, Z_CM + 5.5)))
    #    - Skeletonize upper & lower non-motor back spine windows (clear of NEMA 17 M3 holes & rails -> saves PLA + zero overhangs!)
    col_shp = col_shp.cut(Part.makeBox(14.0, 20.0, 28.0, V(-36.0, 115.0, 112.0)))
    col_shp = col_shp.cut(Part.makeBox(14.0, 20.0, 30.0, V(-36.0, 115.0, 196.0)))
    add_part(grp_cov_fix, "Cover_Lifter_Column", "Cover Lifter Column (4x M4 Base Thru, 4x Open M3 NEMA17, Captive Dovetail)",
             col_shp.removeSplitter(), COL_PRINT_ORG)

    # 2. Motor 2: STEPPERONLINE NEMA 17 mounted flush on X = -34.0 mm (body X=-72..-34, D-shaft X=-34..-10.5!)
    cov_n17 = make_nema17_shape(V(-34.0, COV_MOT_Y, COV_MOT_Z), V(1, 0, 0), body_len=38.0, shaft_len=23.5, d_flat_dir="+Z")
    add_part(grp_cov_fix, "Cover_Lift_NEMA17", "Motor 2: NEMA 17 Cover Lifter (SKR ZAM, 4x M3 Bolted)", cov_n17, COL_STEPPER_BLK)

    # 3. True 20° Involute 14T Pinion (m=1.5 mm, PCD=21.0 mm, X=-24.0..-16.0, D-hub X=-16.0..-10.5 w/ M3 set-screw insert!)
    pinion_local = make_involute_pinion_x(module_m=COV_MOD, teeth=COV_TEETH, face_w=8.0, hub_w=5.5,
                                          hub_r=7.8, alpha_deg=20.0, flank_clear=0.10)
    pinion_obj = add_part(grp_cov_fix, "Cover_Lift_Pinion", "True 20° Involute Pinion (14T m=1.5, Keyed D-Hub + M3 Insert)",
                          pinion_local, COL_PRINT_BLUE)
    pinion_obj.Placement = App.Placement(V(-24.0, COV_MOT_Y, COV_MOT_Z), App.Rotation())

    # 4. Cover_VHB_Carriage: Real 20-Tooth Vertical Rack + Captive Dovetail Shoe + Side Bridge + VHB Cover Pad!
    #    - Prints 100% support-free laid flat on X = -24.0 (rack teeth lie flat in XY print plane!)
    grp_cov_mov = doc.addObject("App::Part", "Cover_Lifter_Moving")
    grp_cov_mov.Label = "02b VHB Cover Carriage (Real 20T Rack + Captive Dovetail) + Clear Cover"
    root.addObject(grp_cov_mov)

    #    4a. Real 20-tooth vertical rack (m=1.5 mm, X=-24.0..-16.0, Y_pitch=135.75 [+0.25 backlash], back Y=143.65!)
    #        Z centers placed at COV_MOT_Z + (k - 15.5)*pitch (Z=92.9..182.5 -> +16.5 mm above & 73 mm below at cov_z=0!)
    rack_y_pitch = COV_MOT_Y + COV_RP + 0.25   # 135.75 mm
    rack_z_list  = [COV_MOT_Z + (k - 15.5) * COV_PITCH for k in range(20)]
    c_rack = make_rack_profile_x(x0=-24.0, face_w=8.0, y_pitch=rack_y_pitch, y_back=143.65,
                                 z_centers=rack_z_list, module_m=COV_MOD, alpha_deg=20.0, flank_clear=0.10)
    #    4b. Front captive dovetail shoe wrapping shifted dovetail rail (Y=99..105) w/ 0.30 mm clearance on every face!
    #        Spans Z=112..178 mm (66 mm bearing length -> >2:1 anti-bind ratio!), X=-24.0..-9.5, Y=96.5..107.5 (+5.5 mm clear of pinion!)
    shoe_z0, shoe_h = 112.0, 66.0
    shoe_outer = Part.makeBox(14.5, 11.0, shoe_h, V(-24.0, 96.5, shoe_z0))
    #        Cut matching dovetail pocket (+0.30 mm clearance around col_dv_rail!)
    dv_cut = [
        V(-25.0, 100.0, shoe_z0 - 1.0),
        V(-19.1, 100.0, shoe_z0 - 1.0),
        V(-16.1,  98.7, shoe_z0 - 1.0),
        V(-12.7,  98.7, shoe_z0 - 1.0),
        V(-12.7, 105.3, shoe_z0 - 1.0),
        V(-16.1, 105.3, shoe_z0 - 1.0),
        V(-19.1, 104.0, shoe_z0 - 1.0),
        V(-25.0, 104.0, shoe_z0 - 1.0),
        V(-25.0, 100.0, shoe_z0 - 1.0),
    ]
    c_shoe = shoe_outer.cut(Part.Face(Part.makePolygon(dv_cut)).extrude(V(0, 0, shoe_h + 2.0)))
    #    4c. Rear rack-to-bridge tie wall (X=-16.0..-9.5, Y=138.8..143.65, Z=136..178 -> +1.8 mm clear of pinion tips @ 137.0!)
    c_rack_ext = Part.makeBox(6.5, 4.85, 42.0, V(-16.0, 138.8, 136.0))
    #    4d. Side bridge plate clearing pinion hub & NEMA 17 shaft tip (X=-9.5..-3.5 -> +1.0 mm clear of shaft @ -10.5!)
    c_bridge = Part.makeBox(6.0, 47.15, 42.0, V(-9.5, 96.5, 136.0))
    #    4e. VHB cover arm with 45° support-free flare out to 36 x 28 mm VHB pad (X=+10.0..+13.5, Y=107..143, Z=145..173)
    c_z0 = Z_CM + 63.0  # 141.0 mm (exact match to CM_Draft_Cover flat left side wall!)
    arm_w0 = Part.makePolygon([
        V(-3.5, 114.0, c_z0 + 11.0), V(-3.5, 136.0, c_z0 + 11.0),
        V(-3.5, 136.0, c_z0 + 25.0), V(-3.5, 114.0, c_z0 + 25.0), V(-3.5, 114.0, c_z0 + 11.0)
    ])
    arm_w1 = Part.makePolygon([
        V(10.0, 107.0, c_z0 + 4.0), V(10.0, 143.0, c_z0 + 4.0),
        V(10.0, 143.0, c_z0 + 32.0), V(10.0, 107.0, c_z0 + 32.0), V(10.0, 107.0, c_z0 + 4.0)
    ])
    c_arm = Part.makeLoft([arm_w0, arm_w1], True, True)
    c_pad = Part.makeBox(3.5, 36.0, 28.0, V(10.0, 107.0, c_z0 + 4.0))
    c_lip = Part.makeBox(4.5, 24.0,  2.5, V(10.0, 113.0, c_z0 + 1.5))
    c_car_full = c_rack.fuse(c_shoe).fuse(c_rack_ext).fuse(c_bridge).fuse(c_arm).fuse(c_pad).fuse(c_lip).removeSplitter()
    add_part(grp_cov_mov, "Cover_VHB_Carriage", "VHB Cover Carriage (Real 20T Rack + Captive Dovetail Shoe)",
             c_car_full, COL_PRINT_ORG)

    vhb_tape = Part.makeBox(1.5, 32.0, 24.0, V(13.5, 109.0, c_z0 + 6.0))
    add_part(grp_cov_mov, "VHB_Tape_Pad", "3M VHB Foam Tape (32x24x1.5)", vhb_tape, COL_VHB_RED)

    if draft_cover_shape is not None:
        cov_elev = draft_cover_shape.copy()
        cov_elev.translate(V(0, 0, Z_CM))
        add_part(grp_cov_mov, "CM_Draft_Cover", "Clear Curved Draft Cover (VHB-Bonded)", cov_elev, (0.86, 0.93, 0.96), transparency=78)

    # -------------------------------------------------------------------------
    # 03. Y-REACH LINEAR AXIS — NUIBBYED B0BK4JMM2K 16-PC 300 mm KIT (Z = 98.0 mm!)
    #     Zero SK8/KP08 overlap; 12x M5 + 4x M4 heat-set insert mounting holes on Right_Rail_Frame!
    # -------------------------------------------------------------------------
    grp_y_fix = doc.addObject("App::Part", "Y_Axis_Fixed")
    grp_y_fix.Label = "03a Y-Axis Fixed (B0BK4JMM2K 300 mm Kit, Real M5/M4/M3 Bolt Holes)"
    root.addObject(grp_y_fix)

    ROD_Y0 = -132.0
    ROD_LEN = 300.0
    ROD_Y1 = ROD_Y0 + ROD_LEN  # +168.0

    def make_sk8_shape(rx, ry, z_deck):
        foot = Part.makeBox(42.0, 14.0, 6.0, V(rx - 21.0, ry - 7.0, z_deck))
        tower = Part.makeBox(20.0, 14.0, 26.8, V(rx - 10.0, ry - 7.0, z_deck + 6.0))
        top_r = Part.makeCylinder(10.0, 14.0, V(rx, ry - 7.0, z_deck + 22.8), V(0, 1, 0))
        blk = foot.fuse(tower).fuse(top_r).removeSplitter()
        blk = blk.cut(Part.makeCylinder(4.1, 18.0, V(rx, ry - 9.0, z_deck + 20.0), V(0, 1, 0)))
        blk = blk.cut(Part.makeBox(2.0, 16.0, 14.0, V(rx - 1.0, ry - 8.0, z_deck + 20.0)))
        for sx in [-16.0, 16.0]:
            blk = blk.cut(Part.makeCylinder(2.75, 10.0, V(rx + sx, ry, z_deck - 1.0)))
        return blk

    def make_kp08_shape(sx, sy, z_pad_top):
        foot = Part.makeBox(55.0, 13.0, 5.0, V(sx - 27.5, sy - 6.5, z_pad_top))
        ring = Part.makeCylinder(13.5, 13.0, V(sx, sy - 6.5, z_pad_top + 15.0), V(0, 1, 0))
        neck = Part.makeBox(24.0, 13.0, 15.0, V(sx - 12.0, sy - 6.5, z_pad_top))
        blk = foot.fuse(neck).fuse(ring).removeSplitter()
        blk = blk.cut(Part.makeCylinder(4.1, 17.0, V(sx, sy - 8.5, z_pad_top + 15.0), V(0, 1, 0)))
        for bx in [-21.0, 21.0]:
            blk = blk.cut(Part.makeCylinder(2.6, 8.0, V(sx + bx, sy, z_pad_top - 1.0)))
        return blk

    sk8_shapes = [
        make_sk8_shape(ROD_XL, -106.5, RAIL_Z),
        make_sk8_shape(ROD_XR, -106.5, RAIL_Z),
        make_sk8_shape(ROD_XL,  143.5, RAIL_Z),
        make_sk8_shape(ROD_XR,  143.5, RAIL_Z),
    ]
    add_part(grp_y_fix, "SK8_Shaft_Supports", "4x SK8 Aluminum Rod Supports (M4 Through-Bolts + Nuts)",
             Part.makeCompound(sk8_shapes), COL_ALU_SILVER)

    kp08_shapes = [
        make_kp08_shape(SCREW_X, -123.5, RAIL_Z + 5.0),
        make_kp08_shape(SCREW_X,  161.5, RAIL_Z + 5.0),
    ]
    add_part(grp_y_fix, "KP08_Pillow_Blocks", "2x KP08 Leadscrew Bearings (M4 Through-Bolts + Nuts)",
             Part.makeCompound(kp08_shapes), COL_ALU_SILVER)

    # FRONT Wide-Eared NEMA 17 Bracket (Y=-168..-142 -> 100% clear of ChargeMaster right-side drain spout!)
    # Bolt Motor 1 into the open +Y face first (4x M3 — ZERO base blocking bottom 2 M3 bolts!),
    # then drop 4x M4 through-bolts straight down through the wide side ears (X=146,208; Y=-161,-149) into open air underneath!
    n17_wall  = Part.makeBox(46.0, 8.0, 44.0, V(SCREW_X - 23.0, -168.0, RAIL_Z))     # X=154..200, Y=-168..-160, Z=112..156
    n17_ear_l = Part.makeBox(16.0, 26.0, 6.0, V(138.0, -168.0, RAIL_Z))              # Left open ear (X=138..154, Y=-168..-142)
    n17_ear_r = Part.makeBox(16.0, 26.0, 6.0, V(200.0, -168.0, RAIL_Z))              # Right open ear (X=200..216, Y=-168..-142)
    # 2x 45° outer-edge stiffening gussets right at X=152..156 & 198..202 (clear of X=146/208 M4 heads & X=161.5/192.5 M3 heads!)
    g_pts_l = [V(153.5, -160.0, RAIL_Z + 6.0), V(153.5, -142.0, RAIL_Z + 6.0), V(153.5, -160.0, RAIL_Z + 24.0), V(153.5, -160.0, RAIL_Z + 6.0)]
    g_pts_r = [V(197.5, -160.0, RAIL_Z + 6.0), V(197.5, -142.0, RAIL_Z + 6.0), V(197.5, -160.0, RAIL_Z + 24.0), V(197.5, -160.0, RAIL_Z + 6.0)]
    n17_gus_l = Part.Face(Part.makePolygon(g_pts_l)).extrude(V(3.0, 0, 0))           # X=153.5..156.5 (+5 mm from M3, +7.5 mm from M4!)
    n17_gus_r = Part.Face(Part.makePolygon(g_pts_r)).extrude(V(3.0, 0, 0))           # X=197.5..200.5 (+5 mm from M3, +7.5 mm from M4!)
    n17_brkt = n17_wall.fuse(n17_ear_l).fuse(n17_ear_r).fuse(n17_gus_l).fuse(n17_gus_r)
    # Center Ø23.0 mm NEMA 17 pilot bore + 4x Ø3.4 mm M3 through-holes (31x31 mm @ Z=132±15.5, 100% OPEN on +Y face!)
    n17_brkt = n17_brkt.cut(Part.makeCylinder(11.5, 16.0, V(SCREW_X, -172.0, SHAFT_Z), V(0, 1, 0)))
    for dx_17 in (-15.5, +15.5):
        for dz_17 in (-15.5, +15.5):
            n17_brkt = n17_brkt.cut(Part.makeCylinder(1.7, 16.0, V(SCREW_X + dx_17, -172.0, SHAFT_Z + dz_17), V(0, 1, 0)))
    # 4x Ø4.4 mm M4 side-ear through-holes (100% open top-down hex-key & underside nut access!)
    for bx_n in (146.0, 208.0):
        for by_n in (-161.0, -149.0):
            n17_brkt = n17_brkt.cut(Part.makeCylinder(2.2, 14.0, V(bx_n, by_n, RAIL_Z - 2.0)))
    add_part(grp_y_fix, "Y_NEMA17_Bracket", "Front Wide-Ear NEMA 17 Bracket (4x Open M3 + 4x Open M4 Thru)",
             n17_brkt.removeSplitter(), COL_PRINT_ORG)

    rods = Part.makeCompound([
        Part.makeCylinder(4.0, ROD_LEN, V(ROD_XL, ROD_Y0, SHAFT_Z), V(0, 1, 0)),
        Part.makeCylinder(4.0, ROD_LEN, V(ROD_XR, ROD_Y0, SHAFT_Z), V(0, 1, 0)),
    ])
    add_part(grp_y_fix, "Y_Linear_Rods", "2x Ø8x300 mm Linear Rods (Uncut!)", rods, COL_STEEL)

    # Uncut 300 mm T8 leadscrew shifted forward to Y=-137..+163 -> engages rear KP08 (@ 161.5) & front coupler!
    leadscrew = Part.makeCylinder(4.0, ROD_LEN, V(SCREW_X, -137.0, SHAFT_Z), V(0, 1, 0))
    add_part(grp_y_fix, "Y_Leadscrew", "T8x300 mm Leadscrew (Uncut!)", leadscrew, COL_STEEL)

    coupler = Part.makeCylinder(9.5, 25.0, V(SCREW_X, -156.5, SHAFT_Z), V(0, 1, 0))
    add_part(grp_y_fix, "Y_Coupler", "5mm->8mm Flex Coupler (Front Drive)", coupler, COL_ALU_SILVER)

    y_n17 = make_nema17_shape(V(SCREW_X, -168.0, SHAFT_Z), V(0, 1, 0), body_len=38.0, shaft_len=23.5)
    add_part(grp_y_fix, "Y_Motor_NEMA17", "Motor 1: Front NEMA 17 Y-Reach (SKR YM, 4x M3 Bolted)", y_n17, COL_STEPPER_BLK)

    # -------------------------------------------------------------------------
    # 04. DROP-IN MG995 RACK-AND-PINION + CAPTIVE 45° DOVETAIL Y-CARRIAGE & SHORT-LIFT!
    #     - ALL 8x SCS8UU M4 bolts, 4x T8 nut M3 thru-bolts, 4x MG995 M3 thru-bolts & pinion M3 screw are 100% OPEN!
    #     - True m=1.5 mm 12T 20° involute pinion (PCD=18 mm, R_p=9 mm) on MG995 25T spline meshes w/ 10T vertical rack
    #       guided by a 50.5 mm vertical 45° captive dovetail rail (90° servo travel = +14.1 mm rock-solid lift!).
    #     - Drop-in 4-step assembly: bolt Y_Carriage -> bolt MG995 + pinion -> bolt NEMA 14 -> slide slider straight down!
    #     - 100% SUPPORT-FREE printing: Y_Carriage flat on +Y rear face; Short_Lift_Block flat on +Y rack face (crisp XY teeth!)
    # -------------------------------------------------------------------------
    grp_y_mov = doc.addObject("App::Part", "Y_Carriage_Group")
    grp_y_mov.Label = "04a Drop-In Y-Carriage (2x SCS8UU + MG995 Rack-and-Pinion + 45° Dovetail)"
    root.addObject(grp_y_mov)

    def make_scs8uu_shape(rx, ry, z_ctr):
        blk = Part.makeBox(34.0, 30.0, 22.0, V(rx - 17.0, ry - 15.0, z_ctr - 11.0))
        blk = blk.cut(Part.makeCylinder(4.1, 34.0, V(rx, ry - 17.0, z_ctr), V(0, 1, 0)))
        for sx_m4 in (-9.0, +9.0):
            for sy_m4 in (-12.0, +12.0):
                blk = blk.cut(Part.makeCylinder(2.0, 9.0, V(rx + sx_m4, ry + sy_m4, z_ctr + 3.0)))
        return blk

    scs_shapes = [
        make_scs8uu_shape(ROD_XL, PICK_Y, SHAFT_Z),
        make_scs8uu_shape(ROD_XR, PICK_Y, SHAFT_Z),
    ]
    add_part(grp_y_mov, "SCS8UU_Bearings", "2x SCS8UU Aluminum Linear Blocks (8x M4 Bolted)",
             Part.makeCompound(scs_shapes), COL_ALU_SILVER)

    # Exact MG995 Rack-and-Pinion + 45° Captive Dovetail coordinates (relative to PICK_Y = 115.0):
    SL_MOD, SL_TEETH = 1.5, 12
    SL_RP    = 0.5 * SL_MOD * SL_TEETH            # 9.0 mm (90° = +14.14 mm lift!)
    SL_PITCH = math.pi * SL_MOD                   # 4.71239 mm
    MG3_X    = 205.0                              # MG995 centered at X=205.0; spline at -X -> X_pinion = 194.65!
    SL_PIN_X = MG3_X - 10.35                      # 194.65 mm
    SL_PIN_Z = 177.5                              # Symmetric rack mesh across 0..+14.0 mm lift!
    MG3_BULK_Y0 = PICK_Y + 32.0                   # 147.0 mm
    MG3_BULK_Y1 = PICK_Y + 38.0                   # 153.0 mm (SINGLE FLAT BED FACE for 100% support-free print!)
    MG3_Y_BASE  = MG3_BULK_Y1 + 29.3              # 182.3 mm (ears press flat on +Y face Y=153.0; nose points -Y!)
    SL_PIN_Y1   = PICK_Y + 28.0                   # 143.0 mm (+Y rear face of 8 mm pinion & Short_Lift_Block!)
    SL_PIN_Y0   = SL_PIN_Y1 - 8.0                 # 135.0 mm (-Y front face of 8 mm pinion!)

    # 1. Flat SCS8UU sled plate (X=136..218, Y=98..135.5 -> +1.0 mm clear of Rear SK8 @ 136.5, ALL 8 M4 bolts open to sky!)
    y_top_plate = Part.makeBox(82.0, 37.5, 6.0, V(136.0, PICK_Y - 17.0, SHAFT_Z + 11.0))  # Z = 143.0..149.0
    # 2. Full-width rear shelf ABOVE Rear SK8/KP08 (Z=146.0..149.5 on left, Z=146.0..152.5 on right -> 100% flat on Y=153 bed!)
    #    w/ 45° self-supporting underside transition ramp from Y=132.5 (Z=143) -> Y=135.5 (Z=146), strictly ahead of SK8 @ 136.5!
    y_rear_ext_l = Part.makeBox(99.0, 21.5, 3.5, V(136.0, PICK_Y + 16.5, 146.0))         # X=136..235, Z=146.0..149.5 (full width!)
    y_rear_ext_r = Part.makeBox(71.0, 21.5, 6.5, V(164.0, PICK_Y + 16.5, 146.0))         # X=164..235, Z=146.0..152.5 (stiff tower base)
    y_ramp_pts   = [V(136.0, PICK_Y + 17.5, 143.0), V(136.0, PICK_Y + 17.5, 149.0),
                    V(136.0, PICK_Y + 20.5, 149.0), V(136.0, PICK_Y + 20.5, 146.0), V(136.0, PICK_Y + 17.5, 143.0)]
    y_rear_ramp  = Part.Face(Part.makePolygon(y_ramp_pts)).extrude(V(82.0, 0, 0))
    # 3. T8 Nut Apron flush on Y=153.0 rear face (X=166..188 -> +1.0 mm clear inside Rear SK8 towers 165..189, Z=121..149!)
    y_nut_apron = Part.makeBox(22.0, 7.5, 28.0, V(SCREW_X - 11.0, MG3_BULK_Y1 - 7.5, 121.0))
    # 4. Rear MG995 Vertical Bulkhead flush on Y=153.0 rear face (X=165..235, Y=147..153, Z=152.5..203.0)
    y_mg_bulk   = Part.makeBox(70.0, 6.0, 50.5, V(165.0, MG3_BULK_Y0, 152.5))
    # 5. Integral Vertical 45° Captive Dovetail Guide Rail (X=166.5..175.5, Y=134.5..147.0, Z=152.5..203.0!)
    #    Extrudes straight UP along -Y from y_mg_bulk (Y=147.0) w/ 45° self-supporting flanks -> 100% support-free!
    ydv_prof = [
        V(168.5, MG3_BULK_Y0 + 0.5, 152.5),
        V(168.5, MG3_BULK_Y0 - 5.5, 152.5),
        V(166.5, MG3_BULK_Y0 - 7.5, 152.5),
        V(166.5, MG3_BULK_Y0 - 12.5, 152.5),
        V(175.5, MG3_BULK_Y0 - 12.5, 152.5),
        V(175.5, MG3_BULK_Y0 - 7.5, 152.5),
        V(173.5, MG3_BULK_Y0 - 5.5, 152.5),
        V(173.5, MG3_BULK_Y0 + 0.5, 152.5),
        V(168.5, MG3_BULK_Y0 + 0.5, 152.5),
    ]
    y_dv_rail = Part.Face(Part.makePolygon(ydv_prof)).extrude(V(0, 0, 50.5))
    y_car = y_top_plate.fuse(y_rear_ext_l).fuse(y_rear_ext_r).fuse(y_rear_ramp).fuse(y_nut_apron).fuse(y_mg_bulk).fuse(y_dv_rail)

    # Cut 8x REAL M4 SCS8UU through-holes (Ø4.4 mm, 100% open to sky!)
    for rx in (ROD_XL, ROD_XR):
        for sx_m4 in (-9.0, +9.0):
            for sy_m4 in (-12.0, +12.0):
                y_car = y_car.cut(Part.makeCylinder(2.2, 14.0, V(rx + sx_m4, PICK_Y + sy_m4, SHAFT_Z + 9.0)))
    # Cut T8 brass nut barrel bore (Ø10.6 mm) + 4x M3 FULL THROUGH-HOLES (Ø3.4 mm @ Ø16 mm BCD, ±45° -> M3 bolts + nuts!)
    y_car = y_car.cut(Part.makeCylinder(5.3, 14.0, V(SCREW_X, MG3_BULK_Y1 - 10.0, SHAFT_Z), V(0, 1, 0)))
    for ang_n in (45.0, 135.0, 225.0, 315.0):
        nx = SCREW_X + 8.0 * math.cos(math.radians(ang_n))
        nz = SHAFT_Z + 8.0 * math.sin(math.radians(ang_n))
        y_car = y_car.cut(Part.makeCylinder(1.7, 14.0, V(nx, MG3_BULK_Y1 - 10.0, nz), V(0, 1, 0)))
    # Cut MG995 pass-through window (41.4 x 20.6 mm) + 4x M3 FULL THROUGH-HOLES (Ø3.4 mm @ 49.5x10 mm -> M3 bolts + nuts!)
    y_car = y_car.cut(Part.makeBox(41.4, 12.0, 20.6, V(MG3_X - 20.7, MG3_BULK_Y0 - 3.0, SL_PIN_Z - 10.3)))
    for dx_srv in (-24.75, +24.75):
        for dz_srv in (-5.0, +5.0):
            y_car = y_car.cut(Part.makeCylinder(1.7, 14.0, V(MG3_X + dx_srv, MG3_BULK_Y0 - 4.0, SL_PIN_Z + dz_srv), V(0, 1, 0)))
    add_part(grp_y_mov, "Y_Carriage", "Drop-In Y-Carriage (8x Open M4 SCS8UU, MG995 Bulkhead, 45° Dovetail)",
             y_car.removeSplitter(), COL_PRINT_ORG)

    # T8 Brass Nut bolted flush to front (-Y) face of y_nut_apron (Y=142.0..145.5 flange, barrel through to Y=153.5 -> clear of KP08 @ 155!)
    t8_flange = Part.makeCylinder(11.0, 3.5, V(SCREW_X, MG3_BULK_Y1 - 11.0, SHAFT_Z), V(0, 1, 0))
    t8_body   = Part.makeCylinder(5.1, 11.5, V(SCREW_X, MG3_BULK_Y1 - 11.0, SHAFT_Z), V(0, 1, 0))
    t8_nut    = t8_flange.fuse(t8_body).cut(Part.makeCylinder(4.0, 16.0, V(SCREW_X, MG3_BULK_Y1 - 12.5, SHAFT_Z), V(0, 1, 0)))
    for ang_n in (45.0, 135.0, 225.0, 315.0):
        nx = SCREW_X + 8.0 * math.cos(math.radians(ang_n))
        nz = SHAFT_Z + 8.0 * math.sin(math.radians(ang_n))
        t8_nut = t8_nut.cut(Part.makeCylinder(1.75, 6.0, V(nx, MG3_BULK_Y1 - 12.0, nz), V(0, 1, 0)))
    add_part(grp_y_mov, "T8_Brass_Nut", "Brass T8 Flanged Leadscrew Nut (4x M3 Thru-Bolted)", t8_nut, COL_BRASS_NUT)

    # Motor 3: Full-Size MG995 Short-Lift Servo (rot=(-90,0,180) -> nose points -Y, spline on -X @ X=194.65, Z=177.5!)
    m3_mg995 = make_mg995_shape(V(MG3_X, MG3_Y_BASE, SL_PIN_Z), rot_deg=(-90, 0, 180))
    add_part(grp_y_mov, "Short_Lift_MG995", "Motor 3: MG995 Rack-and-Pinion Short-Lift Servo (HAT CH0, 4x M3)", m3_mg995, COL_SERVO_BLUE)

    # Real 3D m=1.5 mm 12T 20° Involute Pinion (PCD=18.0 mm, R_p=9.0 mm, 25T spline + front M3 screw!)
    sl_pin_local = make_involute_pinion_y_mg995(module_m=SL_MOD, teeth=SL_TEETH, face_w=8.0, alpha_deg=20.0, flank_clear=0.10)
    sl_pin_obj = add_part(grp_y_mov, "Short_Lift_Pinion", "True 20° Involute MG995 Pinion (12T m=1.5, 25T Spline + M3)",
                          sl_pin_local, COL_PRINT_BLUE)
    sl_pin_obj.Placement = App.Placement(V(SL_PIN_X, SL_PIN_Y1, SL_PIN_Z), App.Rotation())

    # 04b. Drop-In Short-Lift Slider (Captive 45° Dovetail Shoe + 10T Vertical Rack + Direct-Drive NEMA 14 Flange!)
    #      Prints 100% FLAT & SUPPORT-FREE on its Y = 143.0 rear face (razor-sharp XY-plane involute rack teeth!)
    grp_lift = doc.addObject("App::Part", "Short_Lift_Moving")
    grp_lift.Label = "04b Drop-In Rack-and-Pinion Short-Lift Slider & Straight Direct-Drive NEMA 14"
    grp_y_mov.addObject(grp_lift)

    PIV_Z = P["Fork_Pivot_Z"]   # 168.0 mm (DEAD STRAIGHT HORIZONTAL into Pan_Fork!)
    N14_FACE_X = 140.0          # NEMA 14 sits cleanly left of Y_Carriage (body X=140..154.95, shaft X=125..140!)

    # 1. Real 10-tooth vertical rack (m=1.5 mm, Y=135..143, X_pitch=185.40 [+0.25 backlash], Z=153.94..201.06 -> meshes 0..+14 mm!)
    sl_rack_x_pitch = SL_PIN_X - SL_RP - 0.25      # 185.40 mm
    sl_rack_z_list  = [SL_PIN_Z + (k - 4.5) * SL_PITCH for k in range(10)]
    sl_rack = make_rack_profile_y(y0=SL_PIN_Y0, face_w=8.0, x_pitch=sl_rack_x_pitch, x_back=178.0,
                                  z_centers=sl_rack_z_list, module_m=SL_MOD, alpha_deg=20.0, flank_clear=0.10)
    # 2. Captive 45° dovetail shoe wrapping y_dv_rail w/ 0.30 mm uniform clearance on every face (Z=153.9..201.1, 47.2 mm bearing!)
    sh_z0, sh_h = 153.9, 47.2
    sh_outer = Part.makeBox(16.0, 11.5, sh_h, V(163.0, SL_PIN_Y1 - 11.5, sh_z0))   # X=163..179, Y=131.5..143.0
    sh_dv_cut = [
        V(168.2, MG3_BULK_Y0 + 1.0, sh_z0 - 1.0),
        V(168.2, MG3_BULK_Y0 - 5.2, sh_z0 - 1.0),
        V(166.2, MG3_BULK_Y0 - 7.2, sh_z0 - 1.0),
        V(166.2, MG3_BULK_Y0 - 12.8, sh_z0 - 1.0),
        V(175.8, MG3_BULK_Y0 - 12.8, sh_z0 - 1.0),
        V(175.8, MG3_BULK_Y0 - 7.2, sh_z0 - 1.0),
        V(173.8, MG3_BULK_Y0 - 5.2, sh_z0 - 1.0),
        V(173.8, MG3_BULK_Y0 + 1.0, sh_z0 - 1.0),
        V(168.2, MG3_BULK_Y0 + 1.0, sh_z0 - 1.0),
    ]
    dv_pocket_tool = Part.Face(Part.makePolygon(sh_dv_cut)).extrude(V(0, 0, sh_h + 2.0))
    # 3. Rigid Top Bridge ABOVE NEMA 14 body (Z=187.0..195.0, Y=131.5..143.0 flush on bed!) + 45° inner gusset (X=156..163)
    sl_bridge = Part.makeBox(30.5, 11.5, 8.0, V(N14_FACE_X - 4.5, SL_PIN_Y1 - 11.5, 187.0))  # X=135.5..166.0 -> joins sl_shoe cleanly!
    sl_gus_pts = [V(156.0, SL_PIN_Y1 - 11.5, 187.0), V(163.5, SL_PIN_Y1 - 11.5, 187.0),
                  V(163.5, SL_PIN_Y1 - 11.5, 179.5), V(156.0, SL_PIN_Y1 - 11.5, 187.0)]
    sl_gus = Part.Face(Part.makePolygon(sl_gus_pts)).extrude(V(0, 11.5, 0))
    # 4. Vertical Direct-Drive NEMA 14 flange (4.5 mm thick @ X=135.5..140.0, Y=87.0..143.0 FLUSH ON BED, Z=151.0..195.0 -> +1.5 mm clear!)
    sl_n14_fl = Part.makeBox(4.5, 56.0, 44.0, V(N14_FACE_X - 4.5, PICK_Y - 28.0, 151.0))
    sl_blk = sl_rack.fuse(sh_outer).fuse(sl_bridge).fuse(sl_gus).fuse(sl_n14_fl).cut(dv_pocket_tool)
    # Cut NEMA 14 center Ø23.0 mm pilot bore + 2x REAL counterbored M3 holes @ exact 43.84 mm spacing (Y = PICK_Y ± 21.92)!
    sl_blk = sl_blk.cut(Part.makeCylinder(11.5, 10.0, V(N14_FACE_X - 7.0, PICK_Y, PIV_Z), V(1, 0, 0)))
    for dy_14 in (-21.92, +21.92):
        sl_blk = sl_blk.cut(Part.makeCylinder(1.7, 10.0, V(N14_FACE_X - 7.0, PICK_Y + dy_14, PIV_Z), V(1, 0, 0)))
        sl_blk = sl_blk.cut(Part.makeCylinder(3.1, 3.0,  V(N14_FACE_X - 5.2, PICK_Y + dy_14, PIV_Z), V(1, 0, 0)))
    add_part(grp_lift, "Short_Lift_Block", "Drop-In Rack-and-Pinion Lift Slider + Direct-Drive NEMA 14 Flange",
             sl_blk.removeSplitter(), COL_PRINT_ORG)

    # Motor 4: YEJMKJ 0.9 deg NEMA 14 Round Pancake — 1:1 DIRECT DRIVE right beside the pan (X=140..154.95)!
    m4_n14 = make_nema14_round_shape(V(N14_FACE_X, PICK_Y, PIV_Z), V(-1, 0, 0), ear_angle_deg=90.0, body_len=14.95, shaft_len=15.0)
    add_part(grp_lift, "Dump_Motor_NEMA14", "Motor 4: Straight Direct-Drive 0.9° NEMA 14 (SKR EM, 2x M3 @ 43.84)",
             m4_n14, COL_STEPPER_BLK)

    # 04c. Direct-Drive Captive C-Channel Pan Cradle — STRAIGHT HORIZONTAL ARM (ZERO DROP STRUT!)
    grp_fork = doc.addObject("App::Part", "Fork_Rotor_Group")
    grp_fork.Label = "04c Direct-Drive Captive Pan Cradle (Straight D-Hub + Bolt-On Top Retainer)"
    grp_lift.addObject(grp_fork)

    # 1. Stubby Direct-Drive D-Shaft Hub (X = 124.5..134.5, +1.0 mm clear of Short_Lift_Block @ 135.5!)
    #    Connects STRAIGHT HORIZONTALLY across 12 mm into right cheek (X=108.5..113.0) — ZERO drop strut!
    tine_z0 = Z_CM + 65.0          # 143.0 mm (+1.0 mm above platen @ 142.0!)
    ret_z0  = Z_CM + 83.2          # 161.2 mm (+1.7 mm above pan top rim @ 159.5!)
    cheek_h = ret_z0 - tine_z0     # 18.2 mm
    y_crad0, y_crad1 = PICK_Y - 26.0, PICK_Y + 15.0   # 95.0 .. 136.0 mm
    y_front_bar      = PICK_Y - 39.5                   # 81.5 .. 84.5 mm (+0.5 mm clear of pan thumb tab tip @ 85.0!)

    hub_cyl  = Part.makeCylinder(11.0, 10.0, V(124.5, PICK_Y, PIV_Z), V(1, 0, 0))
    # Straight horizontal tie stub from hub (X=124.5) straight into right cheek outer wall (X=108.5..113.0)!
    beam_r   = Part.makeBox(18.0, 10.0, 12.0, V(CX + 45.0, PICK_Y - 5.0, ret_z0 - 1.0))  # Z = 160.2..172.2 (straddles PIV_Z=168!)
    cheek_l  = Part.makeBox(4.5, y_crad1 - y_crad0, cheek_h, V(CX - 49.5, y_crad0, tine_z0))
    cheek_r  = Part.makeBox(4.5, y_crad1 - y_crad0, cheek_h, V(CX + 45.0, y_crad0, tine_z0))
    ext_l    = Part.makeBox(4.5, y_crad0 - y_front_bar + 2.0, ret_z0 - 155.0, V(CX - 49.5, y_front_bar, 155.0))
    ext_r    = Part.makeBox(4.5, y_crad0 - y_front_bar + 2.0, ret_z0 - 155.0, V(CX + 45.0, y_front_bar, 155.0))
    shelf_l  = Part.makeBox(16.0, y_crad1 - y_crad0, 3.5, V(CX - 45.5, y_crad0, tine_z0))
    shelf_r  = Part.makeBox(16.0, y_crad1 - y_crad0, 3.5, V(CX + 29.5, y_crad0, tine_z0))
    crossbar = Part.makeBox(99.0, 3.0, ret_z0 - 155.0, V(CX - 49.5, y_front_bar, 155.0))
    tab_bot  = Part.makeBox(30.0, 6.5, 2.5, V(CX - 15.0, y_front_bar + 3.0, 155.0))
    pan_fork = hub_cyl.fuse(beam_r).fuse(cheek_l).fuse(cheek_r).fuse(ext_l).fuse(ext_r).fuse(shelf_l).fuse(shelf_r).fuse(crossbar).fuse(tab_bot)
    # Cut keyed Direct-Drive D-shaft bore (Ø5.20 mm, D-flat on +Y at PICK_Y + 2.15 mm!) + M3 heat-set insert set-screw bore!
    d_hub_bore = Part.makeCylinder(2.60, 12.0, V(124.0, PICK_Y, PIV_Z), V(1, 0, 0)).cut(
                 Part.makeBox(14.0, 4.0, 8.0, V(123.0, PICK_Y + 2.15, PIV_Z - 4.0)))
    pan_fork = pan_fork.cut(d_hub_bore)
    pan_fork = pan_fork.cut(Part.makeCylinder(2.1, 10.0, V(129.5, PICK_Y + 2.2, PIV_Z), V(0, 1, 0)))
    # Cut 4x M3 heat-set insert bores (Ø4.2 x 6.0 mm) in top of Left & Right cheeks (Z = 155.2..161.2) for Top Retainer!
    ret_bolt_xy = [
        (CX - 47.25, y_crad0 + 4.5), (CX - 47.25, y_crad1 - 4.5),
        (CX + 47.25, y_crad0 + 4.5), (CX + 47.25, y_crad1 - 4.5),
    ]
    for rx_b, ry_b in ret_bolt_xy:
        pan_fork = pan_fork.cut(Part.makeCylinder(2.1, 6.5, V(rx_b, ry_b, ret_z0 - 6.0)))
    add_part(grp_fork, "Pan_Fork", "Direct-Drive Captive Pan Cradle (Straight D-Hub + 4x M3 Inserts)",
             pan_fork.removeSplitter(), COL_PRINT_BLUE)

    # 2. Bolt-On Flat Upper Pan Retainer Plate (Z = 161.2..164.7 -> 100% SUPPORT-FREE flat print!)
    ret_l = Part.makeBox(21.0, y_crad1 - y_front_bar, 3.5, V(CX - 49.5, y_front_bar, ret_z0))
    ret_r = Part.makeBox(21.0, y_crad1 - y_front_bar, 3.5, V(CX + 28.5, y_front_bar, ret_z0))
    ret_f = Part.makeBox(99.0, 9.5, 3.5, V(CX - 49.5, y_front_bar, ret_z0))
    ret_plate = ret_l.fuse(ret_r).fuse(ret_f)
    # Relief notch on right cheek edge around straight horizontal beam_r (X = 108.3..113.5, Y = 115.7..126.3)!
    ret_plate = ret_plate.cut(Part.makeBox(6.0, 10.6, 6.0, V(CX + 44.8, PICK_Y - 5.3, ret_z0 - 1.0)))
    for rx_b, ry_b in ret_bolt_xy:
        ret_plate = ret_plate.cut(Part.makeCylinder(1.7, 6.0, V(rx_b, ry_b, ret_z0 - 1.0)))
    add_part(grp_fork, "Pan_Fork_Top_Retainer", "Captive Pan Top Retainer Plate (4x M3 Bolted, Locks Pan 0..170°!)",
             ret_plate.removeSplitter(), COL_PRINT_ORG)

    if pan_shape is not None:
        pan_carried = pan_shape.copy()
        pan_carried.translate(V(0, 0, Z_CM))
        obj_p = add_part(grp_fork, "Carried_Powder_Pan", "RCBS Stainless Pan (Captured in Cradle)", pan_carried, (0.85, 0.87, 0.89))
        if HAS_GUI and obj_p.ViewObject:
            obj_p.ViewObject.Visibility = False

    # -------------------------------------------------------------------------
    # 05. REAL LYMAN ALUMINUM FUNNEL + QUICK-LIFT CRADLE ARM (NO ESD-PETG NEEDED!)
    # -------------------------------------------------------------------------
    grp_fun = doc.addObject("App::Part", "Funnel_Station")
    grp_fun.Label = "05 Real Lyman Aluminum Funnel + Quick-Lift Cradle Arm"
    root.addObject(grp_fun)

    FUN_BOT_Z = P["Funnel_Bottom_Z"]  # 76.0 mm (top mouth = 141.5 mm!)
    lyman_alu = make_lyman_aluminum_funnel(CX, DUMP_Y, FUN_BOT_Z)
    add_part(grp_fun, "Lyman_Aluminum_Funnel", "Lyman Machined Aluminum Funnel (Ø58.8x58 mm, Owned)", lyman_alu, COL_ALU_SILVER)

    lyman_ins_65 = make_lyman_orange_insert(CX, DUMP_Y, FUN_BOT_Z, caliber="65cm")
    add_part(grp_fun, "Lyman_Insert_65CM", "Lyman .25/6.5mm Orange Anodized Insert (Owned)", lyman_ins_65, COL_LYMAN_ORG)

    # Low-profile skeletonized Funnel_Cradle_Arm bolting FLUSH to Riser_Cradle_Front (Y = -4.0 mm) via 4x M4 bolts + heat-set inserts!
    # Wide 66 mm ear flange (X = CX ± 33.0, Y = -14.0..-4.0, Z = 55.0..77.5) + 45° support-free diagonal truss gusset under arm_neck!
    arm_base = Part.makeBox(66.0, 10.0, 22.5, V(CX - 33.0, -14.0, 55.0))
    arm_neck = Part.makeBox(26.0, 44.0, 12.0, V(CX - 13.0, -54.0, 100.0))
    arm_rise = Part.makeBox(26.0, 14.0, 57.0, V(CX - 13.0, -18.0, 55.0))
    # 45° support-free diagonal truss gusset from arm_rise bottom (Y=-18, Z=55) up to arm_neck (Y=-54, Z=100) — eliminates flat overhang!
    gus_pts = [V(CX - 13.0, -18.0, 55.0), V(CX - 13.0, -18.0, 102.0), V(CX - 13.0, -54.0, 102.0), V(CX - 13.0, -54.0, 99.0), V(CX - 13.0, -18.0, 55.0)]
    arm_gus = Part.Face(Part.makePolygon(gus_pts)).extrude(V(26.0, 0, 0))
    # Triangular lightening pocket inside the 45° gusset (leaves stiff 6.5 mm diagonal truss chords!)
    tri_cut_pts = [V(CX - 16.0, -24.0, 72.0), V(CX - 16.0, -24.0, 94.0), V(CX - 16.0, -42.0, 94.0), V(CX - 16.0, -24.0, 72.0)]
    arm_gus = arm_gus.cut(Part.Face(Part.makePolygon(tri_cut_pts)).extrude(V(32.0, 0, 0)))
    # Conical saddle ring hugging the Lyman funnel cone at Z = 100..112 mm!
    ring_out = Part.makeCylinder(24.0, 12.0, V(CX, DUMP_Y, 100.0))
    # Cut exact tapered cone clearance matching Lyman funnel cone (Z=96.5 R=10.3 -> Z=141.5 R=29.4 -> slope=0.4244)
    r_cone_100 = 10.3 + 0.4244 * (100.0 - 96.5) + 0.35
    r_cone_112 = 10.3 + 0.4244 * (112.0 - 96.5) + 0.35
    ring_in = Part.makeCone(r_cone_100, r_cone_112, 12.4, V(CX, DUMP_Y, 99.8))
    # Anti-rotation pocket cradle right under the Lyman +Y handle tab (tab bottom Z = 131.5 mm)
    tab_saddle = Part.makeBox(26.0, 24.0, 24.0, V(CX - 13.0, DUMP_Y + 26.0, 110.0)).cut(
        Part.makeBox(22.8, 30.0, 14.0, V(CX - 11.4, DUMP_Y + 22.0, 130.0))
    )
    fun_arm = arm_base.fuse(arm_rise).fuse(arm_neck).fuse(arm_gus).fuse(ring_out).fuse(tab_saddle).cut(ring_in).cut(
        Part.makeCone(10.6, 29.8, 46.0, V(CX, DUMP_Y, 96.2))
    )
    # Cut 4x REAL M4 mounting through-holes (Ø4.4 mm) + front SHCS counterbores (Ø8.0 x 2.5 mm) matching Riser_Cradle_Front inserts!
    for fx_m4 in (CX - 25.0, CX + 25.0):
        for fz_m4 in (61.5, 72.0):
            fun_arm = fun_arm.cut(Part.makeCylinder(2.2, 14.0, V(fx_m4, -16.0, fz_m4), V(0, 1, 0)))
            fun_arm = fun_arm.cut(Part.makeCylinder(4.0,  3.5, V(fx_m4, -15.0, fz_m4), V(0, 1, 0)))
    fun_arm = fun_arm.removeSplitter()
    add_part(grp_fun, "Funnel_Cradle_Arm", "Quick-Lift Cradle Arm for Lyman Aluminum Funnel (4x M4 Bolted)", fun_arm, COL_PRINT_ORG)

    # -------------------------------------------------------------------------
    # 06. DIRECT-DRIVE 12-STATION DUAL-CALIBER CAROUSEL (ZERO GEARS! MG995 + REAL BOLT HOLES!)
    #     - Motor 5 (YEJMKJ NEMA 14): Direct-drive at center, 2x counterbored M3 holes @ 43.84 mm!
    #     - Closed-bottom wheels (1.6 mm floor) -> brass rides ON wheel -> ZERO sliding friction!
    #     - Motor 6 (MG995 Full-Size): External rear 5 mm bulkhead (Y=-60..-55) w/ 4x REAL M3 holes
    #       @ 49.5x10 mm + 4x captive M3 hex-nut pockets + 100% open rear screwdriver access!
    #     - HiLetgo 3144E Hall: Solid standoff boss w/ M3 hole + Ø4.3x2.2 magnet pocket under wheels!
    # -------------------------------------------------------------------------
    grp_car_fix = doc.addObject("App::Part", "Rotary_Carousel_Base")
    grp_car_fix.Label = "06a Direct-Drive Carousel Housing (Real Bolt Holes), NEMA 14, MG995 & 3144E"
    root.addObject(grp_car_fix)

    BRASS_Z = P["Carousel_Brass_Z"]   # 25.0 mm (wheel Z=23.4..49.4, 1.6 mm floor -> brass at 25.0, +2.23 mm under funnel!)
    N14_FACE_Z = 17.5                 # NEMA 14 front face bolts flush under Z=17.5..22.0 shelf (+0.7 mm SHCS head clear!)
    # HiLetgo 3144E (B01NBE2XIR, caliper-measured 15.11 x 19.11 mm) in wide-open FRONT bay:
    # - Black TO-92 3144E IC tip sits at (MAG_X, MAG_Y) inside a 0.6 mm thin-roof ceiling pocket (Z=20.4..22.4 mm)
    #   directly 1.2 mm under the Deryun Ø4x2 mm neodymium magnet (Z=23.4..25.4 mm) in Carousel_Wheel!
    # - 2x discrete Ø5.0 mm standoff bosses w/ Ø1.80 mm M2 self-tapping pilot bores (11.1 mm center-to-center across Y,
    #   9.5 mm along +X from sensor tip; leaves unbroken 0.6 mm smooth top roof under Carousel_Wheel!)
    MAG_X, MAG_Y = CAR_X - 16.0, CAR_Y - 37.0    # (47.5, -167.0) -> R = 40.31 mm (solid wheel spoke #0!)
    HALL_M2_X    = MAG_X + 9.5                   # 57.0 mm (9.5 mm from 3144E sensor tip!)
    HALL_M2_SP   = 11.1                          # 11.1 mm center-to-center across 15.11 mm PCB width (±5.55 mm in Y!)
    HALL_PCB_Z_TOP = 20.2                        # Raised +2.2 mm closer to wheel (0.7 mm solder-joint clearance below Z=20.9 ceiling!)
    # Full-size MG995 lying flat on its side in open rear bay (Y=-55..-25.7, nose points -Y into Station 0!)
    # Ears press flat against rear bulkhead face Y = -55.0; 25T spline centered at (74.5, -68.6, 10.6)!
    MG995_X, MG995_Y_BASE, MG995_Z = 64.15, -25.7, 10.6
    BULK_Y0, BULK_Y1 = -60.0, -55.0   # 5.0 mm bulkhead (+1.0 mm behind Ø138 wheel Y_max=-61.0!)

    # 1. Outer cylindrical shell + symmetric rear MG995 bulkhead lobe (Z = 0..23.0 mm -> 100% flat top for upside-down print!)
    deck_outer = Part.makeCylinder(64.0, DECK_Z, V(CAR_X, CAR_Y, 0.0))
    elev_lobe  = Part.makeBox(64.5, 33.0, DECK_Z, V(32.0, -88.0, 0.0))  # X = 32.0..96.5, Y = -88.0..-55.0
    # Open underside cavity (ceiling at Z = 21.2 mm in elevator bay / Z = 20.9 mm in main deck -> clears 14 mm TDC yoke!)
    deck_cav   = Part.makeCylinder(56.0, 21.4, V(CAR_X, CAR_Y, -0.5))
    elev_cav   = Part.makeBox(56.5, 28.0, 21.7, V(36.0, -88.0, -0.5))   # Z = -0.5..21.2 mm; leaves 5.0 mm rear bulkhead at Y=-60..-55!
    housing = deck_outer.fuse(elev_lobe).cut(deck_cav).cut(elev_cav)

    # 2. Solid 4.5 mm thick Center NEMA 14 Mounting Shelf (Z = 17.5..22.0 mm, recessed 1 mm below Z=23!)
    n14_shelf = Part.makeCylinder(29.0, 4.5, V(CAR_X, CAR_Y, N14_FACE_Z))
    n14_ring  = Part.makeCylinder(29.0, 5.5, V(CAR_X, CAR_Y, N14_FACE_Z)).cut(
                Part.makeCylinder(25.5, 6.5, V(CAR_X, CAR_Y, N14_FACE_Z - 0.5)))
    thrust_ring = Part.makeCylinder(18.0, 1.0, V(CAR_X, CAR_Y, DECK_Z - 1.0)).cut(
                  Part.makeCylinder(12.5, 2.0, V(CAR_X, CAR_Y, DECK_Z - 1.5)))
    rib_x = Part.makeBox(120.0, 14.0, 5.5, V(CAR_X - 60.0, CAR_Y - 7.0, N14_FACE_Z))
    housing = housing.fuse(n14_shelf).fuse(n14_ring).fuse(thrust_ring).fuse(rib_x)
    # Recess top pocket (Z=22..24 mm) inside R=25.5 mm (outside thrust ring) so M3 SHCS heads sit strictly below Z=23!
    housing = housing.cut(Part.makeCylinder(25.5, 2.0, V(CAR_X, CAR_Y, DECK_Z - 1.0)).cut(
                          Part.makeCylinder(18.0, 3.0, V(CAR_X, CAR_Y, DECK_Z - 1.5))))
    # Center Ø23.0 mm pilot bore for NEMA 14 Ø22 mm boss & Ø5 mm D-shaft!
    housing = housing.cut(Part.makeCylinder(11.5, 10.0, V(CAR_X, CAR_Y, N14_FACE_Z - 1.0)))
    # 2x REAL counterbored M3 bolt holes @ exact 43.84 mm spacing (±21.92 mm along X)!
    # 2.2 mm flange below counterbore (Z=17.5..19.7) -> DIN 912 M3 SHCS head ends at Z=22.7 (+0.7 mm clear of wheel!)
    for dx_m3 in (-21.92, +21.92):
        housing = housing.cut(Part.makeCylinder(1.7, 10.0, V(CAR_X + dx_m3, CAR_Y, N14_FACE_Z - 1.0)))  # Ø3.4 mm M3 clear
        housing = housing.cut(Part.makeCylinder(3.1, 4.5, V(CAR_X + dx_m3, CAR_Y, N14_FACE_Z + 2.2)))   # Ø6.2 mm head c'bore

    # 3. MG995 Full-Size Rear Mounting Bulkhead (Y = -60.0..-55.0, X = 32.0..96.5, Z = 0..23.0 mm)!
    #    - 41.4 x 20.9 mm open-bottom U-cutout (prints 100% SUPPORT-FREE upside-down!)
    #    - 4x REAL Ø3.4 mm M3 bolt through-holes @ exact 49.5 x 10.0 mm MG995 pattern!
    #    - 4x Molded captive M3 hex-nut pockets (5.8 mm across flats x 2.6 mm deep) on -Y face (Y = -60.0..-57.4)!
    housing = housing.cut(Part.makeBox(41.4, 9.0, 21.4, V(MG995_X - 20.7, BULK_Y0 - 2.0, -0.5)))
    for dx_srv in (-24.75, +24.75):
        for dz_srv in (-5.0, +5.0):
            hx = MG995_X + dx_srv
            hz = MG995_Z + dz_srv
            housing = housing.cut(Part.makeCylinder(1.7, 10.0, V(hx, BULK_Y0 - 2.0, hz), V(0, 1, 0)))   # Ø3.4 mm M3 clear
            housing = housing.cut(make_hex_prism(5.8, 3.0, V(hx, BULK_Y0 - 0.4, hz), V(0, 1, 0)))       # M3 captive nut pocket!

    # 4. Solid Plunger Guide Bushing around Station 0 (CX, DUMP_Y) -> 2.0 mm long Ø7.8 mm precision bore (clears 14 mm TDC yoke!)
    pl_boss = Part.makeCylinder(6.0, 2.0, V(CX, DUMP_Y, DECK_Z - 2.0))  # Z = 21.0..23.0 mm
    housing = housing.fuse(pl_boss)
    housing = housing.cut(Part.makeCylinder(3.9, 10.0, V(CX, DUMP_Y, DECK_Z - 6.0)))  # Ø7.8 mm bore for Ø7.2 plunger

    # 5. HiLetgo 3144E (B01NBE2XIR, 15.11 x 19.11 mm) Precision 2x M2 Front-Bay Mount (Zero-90°-Bend Upgrade!):
    #    - OPEN through-window (9.0 x 7.0 mm) all the way through Z=23.0 top deck at (MAG_X, MAG_Y) -> removes 0.6 mm PLA roof!
    #      Works even at 0° flat (2.4 mm gap) or gentle ~20° upward bend (1.0 mm gap -> ~1,800 Gauss w/ 3x stacked magnets!)
    #    - 2x discrete Ø5.0 mm standoff bosses (Z=20.2..21.2) spaced 11.1 mm apart @ X = MAG_X + 9.5 mm w/ Ø1.80 x 2.4 mm M2 pilot bores!
    housing = housing.cut(Part.makeBox(9.0, 7.0, 4.0, V(MAG_X - 4.5, MAG_Y - 3.5, 20.0)))
    for dy_m2 in (-0.5 * HALL_M2_SP, +0.5 * HALL_M2_SP):
        m2_boss = Part.makeCylinder(2.5, 1.2, V(HALL_M2_X, MAG_Y + dy_m2, HALL_PCB_Z_TOP))
        m2_bore = Part.makeCylinder(0.90, 2.9, V(HALL_M2_X, MAG_Y + dy_m2, HALL_PCB_Z_TOP - 0.5))  # Ø1.80 mm PLA M2 self-tap (Z=20.2..22.6)
        housing = housing.fuse(m2_boss).cut(m2_bore)

    # 6. Wide open-bottom wire pass-through arches (Z = -0.5..18.0 mm -> 12.0 mm open height above 6 mm desk skeleton;
    #    100% support-free U-notches when printed upside-down, large enough for full 3-pin Dupont / JST connectors!):
    #    - Enlarged rear-right loom exit (Y = -98..-70, X = 94..120 -> 28 mm wide x 18 mm tall!)
    #    - Dedicated front-right Hall-sensor exit directly aligned w/ 3-pin header (Y = -178..-154, X = 92..130 -> ~28 mm wide x 18 mm tall, 24 mm clear of +X snap-clip!)
    housing = housing.cut(Part.makeBox(26.0, 28.0, 18.5, V(94.0,  -98.0, -0.5)))
    housing = housing.cut(Part.makeBox(38.0, 24.0, 18.5, V(92.0, -178.0, -0.5)))
    # 7. Snap-together 45° V-grooves on ±X outer rim (8 mm wall!) locking positively into Desk_Skeleton_Front clips!
    for sx_dir, t_dir, px_rim in [(V(1, 0, 0), V(0, 1, 0), CAR_X - 64.0), (V(-1, 0, 0), V(0, 1, 0), CAR_X + 64.0)]:
        ha, hc, mc = make_snap_clip_features(V(px_rim, CAR_Y, 0.0), sx_dir, t_dir, gap=0.25, L=14.0, bead_w=6.0)
        skel_f = skel_f.fuse(ha).cut(hc)
        housing = housing.cut(mc)
    add_part(grp_car_fix, "Carousel_Slide_Housing",
             "Direct-Drive Carousel Base Housing (Snap-In + NEMA14/MG995/3144E Holes!)",
             housing.removeSplitter(), COL_DECK_DARK)

    # Motor 5: YEJMKJ 0.9 deg NEMA 14 Round Pancake — DIRECT DRIVE at Center (CAR_X, CAR_Y)!
    # Body Z = 2.55..17.5 mm (2.55 mm clear of desk), Ø5x15 mm D-shaft extends up to Z = 32.5 mm!
    m5_x, m5_y = CAR_X, CAR_Y
    car_n14 = make_nema14_round_shape(V(m5_x, m5_y, N14_FACE_Z), V(0, 0, 1), ear_angle_deg=0.0, body_len=14.95, shaft_len=15.0)
    add_part(grp_car_fix, "Carousel_Motor_NEMA14", "Motor 5: Direct-Drive 0.9° NEMA 14 (SKR XM, 2x M3 @ 43.84)", car_n14, COL_STEPPER_BLK)

    # Motor 6: TowerPro MG995 Full-Size Metal-Gear Servo bolted to rear bulkhead (4x M3 @ 49.5x10 mm!)
    m6_mg995 = make_mg995_shape(V(MG995_X, MG995_Y_BASE, MG995_Z), rot_deg=(90, 0, 0))
    add_part(grp_car_fix, "Case_Elevator_MG995", "Motor 6: MG995 High-Torque Elevator Servo (HAT CH1, 4x M3 Bolted)", m6_mg995, COL_SERVO_BLUE)

    # HiLetgo 3144E (B01NBE2XIR) Hall Effect Sensor Module (exact 15.11 x 19.11 mm PCB w/ 2x M2 holes @ 11.1 mm spacing!)
    hall_pcb, hall_comp = make_hiletgo_3144e_shape(MAG_X, MAG_Y, HALL_PCB_Z_TOP, m2_x_offset=9.5, m2_y_spacing=HALL_M2_SP)
    add_part(grp_car_fix, "Carousel_Hall_Sensor", "HiLetgo 3144E PCB (15.11x19.11 mm, 2x M2 @ 11.1 mm)", hall_pcb, (0.08, 0.36, 0.72))
    add_part(grp_car_fix, "Carousel_Hall_IC_And_Pins", "3144E TO-92 Sensor Tip (1.2 mm under Magnet) + LM393/Pins", hall_comp, COL_STEPPER_BLK)

    # 06b. Skeletonized 6-Spoke Closed-Bottom Direct-Drive Dual-Caliber Wheels (-50% PLA & Rotational Inertia!)
    def build_carousel_wheel_solid(pocket_r, floor_hole_r):
        w_z0 = DECK_Z + 0.4        # 23.4 mm (0.4 mm air gap above Z=23.0 housing top!)
        floor_t = 1.6              # Solid 1.6 mm bottom floor -> brass rests at Z = 25.0 mm (+2.23 mm under funnel!)
        w_h = P["Carousel_Wheel_H"]  # 26.0 mm (Z = 23.4..49.4 mm)
        w = Part.makeCylinder(P["Carousel_OD"] / 2.0, w_h, V(CAR_X, CAR_Y, w_z0))
        # Skeletonized open-spoke center: scoop upper trough (R=15..46 mm, Z=+4..+26) + 6 full through-sector windows!
        # Spoke #0 is aligned directly through (MAG_X, MAG_Y) so the Ø4.3x2.2 magnet pocket sits in 100% solid PLA!
        ring_cut = Part.makeCylinder(46.0, w_h - 4.0, V(CAR_X, CAR_Y, w_z0 + 4.0)).cut(
                   Part.makeCylinder(15.0, w_h, V(CAR_X, CAR_Y, w_z0 + 3.0)))
        w = w.cut(ring_cut)
        mag_ang = math.atan2(MAG_Y - CAR_Y, MAG_X - CAR_X)
        # Cut 6 sector through-windows between the 6 radial spokes (R=17.5..44.5 mm, Z=full depth -> leaves 6x 8 mm stiff spokes!)
        sector_ring = Part.makeCylinder(44.5, w_h + 2.0, V(CAR_X, CAR_Y, w_z0 - 1.0)).cut(
                      Part.makeCylinder(17.5, w_h + 4.0, V(CAR_X, CAR_Y, w_z0 - 2.0)))
        spoke_keep = []
        for s_i in range(6):
            sa = mag_ang + s_i * (math.pi / 3.0)
            ux, uy = math.cos(sa), math.sin(sa)
            tx, ty = -uy, ux
            # 9.0 mm wide spoke (11.0 mm on magnet spoke #0!)
            hw_s = 5.5 if s_i == 0 else 4.2
            s_pts = [
                V(CAR_X + 14.0*ux - hw_s*tx, CAR_Y + 14.0*uy - hw_s*ty, w_z0 - 2.0),
                V(CAR_X + 47.0*ux - hw_s*tx, CAR_Y + 47.0*uy - hw_s*ty, w_z0 - 2.0),
                V(CAR_X + 47.0*ux + hw_s*tx, CAR_Y + 47.0*uy + hw_s*ty, w_z0 - 2.0),
                V(CAR_X + 14.0*ux + hw_s*tx, CAR_Y + 14.0*uy + hw_s*ty, w_z0 - 2.0),
                V(CAR_X + 14.0*ux - hw_s*tx, CAR_Y + 14.0*uy - hw_s*ty, w_z0 - 2.0),
            ]
            spoke_keep.append(Part.Face(Part.makePolygon(s_pts)).extrude(V(0, 0, w_h + 4.0)))
        # Keep local Ø12 mm boss around magnet pocket & M3 nut access on +X!
        spoke_keep.append(Part.makeCylinder(6.0, w_h + 4.0, V(MAG_X, MAG_Y, w_z0 - 2.0)))
        win_cuts = sector_ring.cut(Part.makeCompound(spoke_keep))
        w = w.cut(win_cuts)
        # Positive-drive D-shaft hub bore matching YEJMKJ NEMA 14 Ø5.0 mm (4.5 mm D-cut) steel shaft!
        # Bore Ø5.2 mm flattened at +X = CAR_X + 2.15 mm, 12.0 mm engagement (Z = 23.4..35.4 mm)
        d_bore = Part.makeCylinder(2.60, 14.0, V(CAR_X, CAR_Y, w_z0 - 1.0)).cut(
                 Part.makeBox(2.0, 8.0, 16.0, V(CAR_X + 2.15, CAR_Y - 4.0, w_z0 - 2.0)))
        w = w.cut(d_bore)
        # Optional M3 set-screw hole + captive M3 hex-nut drop-in slot facing the D-flat (+X)!
        w = w.cut(Part.makeCylinder(1.65, 16.0, V(CAR_X + 2.0, CAR_Y, w_z0 + 6.0), V(1, 0, 0)))
        w = w.cut(Part.makeBox(2.7, 5.7, 14.0, V(CAR_X + 7.5, CAR_Y - 2.85, w_z0 + 3.0)))
        # 12x Stepped Caliber Pockets: upper pocket holds brass, smaller floor hole passes Ø7.2 plunger!
        holes = []
        for k in range(P["Carousel_Stations"]):
            ang = math.radians(k * 30.0)
            px = CAR_X + CAR_R * math.sin(ang)
            py = CAR_Y + CAR_R * math.cos(ang)
            holes.append(Part.makeCylinder(pocket_r, w_h, V(px, py, w_z0 + floor_t)))
            holes.append(Part.makeCone(pocket_r, pocket_r + 1.1, 2.5, V(px, py, w_z0 + w_h - 2.3)))
            holes.append(Part.makeCylinder(floor_hole_r, floor_t + 3.0, V(px, py, w_z0 - 1.5)))
        # Local Ø9.0 x 7.2 mm boss on spoke #0 so 3x stacked Ø4x2 mm magnets (6.0 mm stack!) sit flush w/ wheel bottom!
        w = w.fuse(Part.makeCylinder(4.5, 7.2, V(MAG_X, MAG_Y, w_z0)))
        # Real Ø4.3 x 6.2 mm deep pocket for 3x stacked Deryun Ø4x2 mm (B081JVR49B) neodymium magnets directly over 3144E!
        holes.append(Part.makeCylinder(2.15, 6.4, V(MAG_X, MAG_Y, w_z0 - 0.2)))
        return w.cut(Part.makeCompound(holes)).removeSplitter()

    grp_wheel = doc.addObject("App::Part", "Carousel_Wheel_Group")
    grp_wheel.Label = "06b Direct-Drive 12-Station Carousel (6.5mm Creedmoor — Ø12.6 / Ø9.8 Floor)"
    root.addObject(grp_wheel)
    add_part(grp_wheel, "Carousel_Wheel", "Carousel Wheel — 6.5mm Creedmoor (Direct-Drive D-Hub)",
             build_carousel_wheel_solid(6.3, 4.9), COL_CAROUSEL)
    # Visible 3x stacked Deryun B081JVR49B Ø4.0 x 2.0 mm (6.0 mm tall) Neodymium Homing Magnet Stack flush w/ wheel underside!
    add_part(grp_wheel, "Carousel_Home_Magnet", "3x Stacked Deryun Ø4x2 mm Neodymium Homing Magnets (B081JVR49B)",
             Part.makeCylinder(2.0, 6.0, V(MAG_X, MAG_Y, DECK_Z + 0.45)), COL_ALU_SILVER)
    for k in range(P["Carousel_Stations"]):
        ang = math.radians(k * 30.0)
        px = CAR_X + CAR_R * math.sin(ang)
        py = CAR_Y + CAR_R * math.cos(ang)
        add_part(grp_wheel, f"Brass_Case_{k:02d}", f"6.5 Creedmoor Case #{k+1:02d}",
                 make_brass_case_shape(px, py, BRASS_Z, caliber="65cm"), COL_BRASS_CASE)

    # Alternate .223 Remington Direct-Drive Wheel + Lyman .22 Orange Insert (Hidden by default)
    grp_w223 = doc.addObject("App::Part", "Carousel_Wheel_223_Alt")
    grp_w223.Label = "06c Alt .223 Rem Direct-Drive Wheel (Ø10.2 / Ø8.0 Floor) & Lyman .22 Insert"
    root.addObject(grp_w223)
    add_part(grp_w223, "Carousel_Wheel_223Rem", "Carousel Wheel — .223 Remington (Direct-Drive D-Hub)",
             build_carousel_wheel_solid(5.1, 4.0), (0.14, 0.56, 0.42))
    add_part(grp_w223, "Carousel_Home_Magnet_223", "3x Stacked Deryun Ø4x2 mm Neodymium Magnets (.223 Wheel)",
             Part.makeCylinder(2.0, 6.0, V(MAG_X, MAG_Y, DECK_Z + 0.45)), COL_ALU_SILVER)
    add_part(grp_w223, "Lyman_Insert_223", "Lyman .22 Orange Anodized Insert (Owned)",
             make_lyman_orange_insert(CX, DUMP_Y, FUN_BOT_Z, caliber="223"), COL_LYMAN_ORG)
    for k in range(P["Carousel_Stations"]):
        ang = math.radians(k * 30.0)
        px = CAR_X + CAR_R * math.sin(ang)
        py = CAR_Y + CAR_R * math.cos(ang)
        dz_223 = P["Case_Lift_223"] if k == 0 else 0.0
        add_part(grp_w223, f"Brass_223_Case_{k:02d}", f".223 Rem Case #{k+1:02d}",
                 make_brass_case_shape(px, py, BRASS_Z + dz_223, caliber="223"), (0.90, 0.78, 0.30))
    if HAS_GUI and grp_w223.ViewObject:
        grp_w223.ViewObject.Visibility = False

    # 06d. Universal Ø7.2 mm Slotted Scotch-Yoke Case Elevator Plunger + 7.0 mm MG995 25T Eccentric Cam (14.0 mm Stroke!)
    #      Retracted top = Z = 22.6 mm (0.4 mm below deck, 0.8 mm CLEAR below rotating Z=23.4 mm Carousel_Wheel!)
    #      Extended TDC (+14.0 mm) = Z = 36.6 mm (+8.0 mm lift for 6.5 CM; +11.6 mm lift for .223 Rem!)
    grp_elev = doc.addObject("App::Part", "Case_Elevator_Moving")
    grp_elev.Label = "06d Universal Slotted Scotch-Yoke Plunger (Ø7.2 mm, 14 mm Stroke, MG995)"
    root.addObject(grp_elev)
    plunger_head = Part.makeCylinder(P["Plunger_OD"] / 2.0, (DECK_Z - 0.4) - 0.5, V(CX, DUMP_Y, 0.5))  # Z = 0.5..22.6 mm!
    # Scotch-yoke crosshead centered over DUMP_Y (Y = -75.7..-70.7, Z = 0.5..6.7 -> +14.0 = 20.7 < 21.0 pl_boss!)
    yoke_blk = Part.makeBox(25.0, 5.0, 6.2, V(CX, DUMP_Y - 3.7, 0.5))                                   # X = 63.5..88.5
    # REAL 15.0 x 4.2 mm horizontal slot (X = 70.5..85.5, Z = 1.5..5.7 -> centered at Z = 3.6 mm = 10.6 - 7.0!)
    yoke_slot = Part.makeBox(15.0, 8.0, 4.2, V(CX + 7.0, DUMP_Y - 5.0, 1.5))                            # +0.2 mm clear on Ø3.8 pin!
    plunger = plunger_head.fuse(yoke_blk).cut(yoke_slot).removeSplitter()
    add_part(grp_elev, "Elevator_Plunger", "Universal Slotted Scotch-Yoke Plunger (Ø7.2 mm, Z=22.6 Retracted)",
             plunger, COL_PRINT_ORG)

    # Real 3D 7.0 mm Eccentric Scotch-Yoke Cam (14.0 mm stroke!) for MG995 25T Spline at (74.5, -66.0, 10.6), pointing -Y!
    # Local frame: spline recess on +Y face (Y = 0..-2.6), solid cap (-2.6..-4.0), Ø3.8 pin (-4.0..-9.5)!
    cam_r = 7.0
    cam_hub = Part.makeCylinder(5.5, 4.0, V(0, 0, 0), V(0, -1, 0))
    cam_tip = Part.makeCylinder(3.1, 4.0, V(cam_r, 0, 0), V(0, -1, 0))
    cam_web = Part.makeBox(cam_r, 4.0, 6.2, V(0, -4.0, -3.1))
    cam_pin = Part.makeCylinder(1.9, 5.5, V(cam_r, -4.0, 0), V(0, -1, 0))                               # Beefy Ø3.8 x 5.5 mm drive pin!
    cam_shp = cam_hub.fuse(cam_tip).fuse(cam_web).fuse(cam_pin).removeSplitter()
    cam_shp = cam_shp.cut(Part.makeCylinder(3.05, 2.75, V(0, 0.05, 0), V(0, -1, 0)))                    # Ø6.1 mm 25T spline socket
    cam_shp = cam_shp.cut(Part.makeCylinder(1.65, 6.0, V(0, 1.0, 0), V(0, -1, 0)))                      # M3 center spline screw hole
    add_part(grp_car_fix, "Elevator_Cam", "MG995 25T 7.0 mm Scotch-Yoke Elevator Cam (14 mm Stroke, Ø3.8 Pin)", cam_shp, COL_PRINT_ORG)

    # -------------------------------------------------------------------------
    # 07. SNAP-TOGETHER SINGLE-SWITCH ENABLE/DISABLE POD — STARELO B09BKW2QDR (12 mm BLUE-LED)
    #     2x perpendicular vertical dovetails (+X & +Y) + 2x PLA 45° V-bead snap-clips into Desk_Skeleton_Front!
    # -------------------------------------------------------------------------
    grp_btn = doc.addObject("App::Part", "Start_Button_Pod")
    grp_btn.Label = "07 Snap-Together Enable/Disable Switch Pod (STARELO B09BKW2QDR 12 mm)"
    root.addObject(grp_btn)

    pod_h = 42.0   # +10 mm taller (Z = 0..42 mm; 37 mm interior cavity height for M12 switch + wires!)
    pod_outer = Part.makeBox(28.0, 32.0, pod_h, V(-34.0, -192.0, 0.0))
    pod_cav   = Part.makeBox(20.0, 24.0, pod_h - 4.0, V(-30.0, -188.0, -1.0))  # Z = -1..37 mm (5.0 mm solid top roof!)
    pod = pod_outer.cut(pod_cav)
    # Wide open rear (+Y) nut-tightening & wire-exit window: full 20.0 mm interior width (X=-30..-10)
    # x 29.5 mm tall (Z=7.5..37.0, flush with roof underside for direct M12 nut wrench access; keeps Z=0..7.5 solid for dovetail/clip!)
    pod = pod.cut(Part.makeBox(20.0, 10.0, 29.5, V(-30.0, -166.0, 7.5)))
    # Exact Ø12.2 mm (M12x0.75) mounting hole for STARELO B09BKW2QDR Enable/Disable switch!
    btn_x, btn_y = P["Start_Btn_X"], P["Start_Btn_Y"]
    pod = pod.cut(Part.makeCylinder(P["Start_Btn_Hole_D"] / 2.0, 12.0, V(btn_x, btn_y, pod_h - 8.0)))

    # 2x Perpendicular Vertical Dovetails (+Y rear face @ X=-24 & +X right face @ Y=-183 -> lock X, Y & rotation!)
    pod = pod.fuse(make_dovetail_prism(V(-24.0, -160.0, 0.0), V(0, 1, 0), 0.0, SKEL_H, 6.0, 9.0, 5.5, clear=0.0))
    skel_f = skel_f.cut(make_dovetail_prism(V(-24.0, -160.0, 0.0), V(0, 1, 0), 0.0, SKEL_H, 6.0, 9.0, 5.5, clear=0.20, z_pad=0.5))
    pod = pod.fuse(make_dovetail_prism(V(-6.0, -183.0, 0.0), V(1, 0, 0), 0.0, SKEL_H, 6.0, 9.0, 5.5, clear=0.0))
    skel_f = skel_f.cut(make_dovetail_prism(V(-6.0, -183.0, 0.0), V(1, 0, 0), 0.0, SKEL_H, 6.0, 9.0, 5.5, clear=0.20, z_pad=0.5))

    # 2x Compliant PLA 45° V-bead Snap-Clips locking Control_Pod_Body vertically (Z) into Desk_Skeleton_Front!
    #   - Rear snap-clip on +Y pod face (X = -10.5, root @ -19.0, tip @ -7.0 -> clear of X=-24 dovetail!)
    #   - Right snap-clip on +X pod face (Y = -166.0, root @ -175.0, tip @ -163.0 -> clear of Y=-183 dovetail!)
    ha, hc, mc = make_snap_clip_features(V(-10.5, -160.0, 0.0), V(0, -1, 0), V(1, 0, 0), gap=0.25, L=12.0, t=1.8, bead_w=4.5)
    skel_f = skel_f.fuse(ha).cut(hc)
    pod = pod.cut(mc)
    ha, hc, mc = make_snap_clip_features(V(-6.0, -166.0, 0.0), V(-1, 0, 0), V(0, 1, 0), gap=0.25, L=12.0, t=1.8, bead_w=4.5)
    skel_f = skel_f.fuse(ha).cut(hc)
    pod = pod.cut(mc)

    # Register finalized Desk_Skeleton_Front (now complete with ALL dovetails & snap-clips!)
    add_part(grp_base, "Desk_Skeleton_Front", "Snap-Together Desk Skeleton Front (6 mm, Dovetails + Clips)", skel_f.removeSplitter(), COL_SKELETON)
    add_part(grp_btn, "Control_Pod_Body", "Snap-In Enable/Disable Pod (42 mm Tall, Open Rear Nut Access, Ø12.2)", pod.removeSplitter(), COL_DECK_DARK)

    # STARELO B09BKW2QDR 12 mm Stainless Push Button (Ø13.8 bezel, Ø9.1 Blue LED ring, 25 mm body)
    b_bezel = Part.makeCylinder(P["Start_Btn_Bezel_D"] / 2.0, 1.6, V(btn_x, btn_y, pod_h))
    b_body  = Part.makeCylinder(5.9, 23.4, V(btn_x, btn_y, pod_h - 23.4))
    add_part(grp_btn, "Start_Button_Shell", "STARELO B09BKW2QDR 12mm Stainless Shell (M12x0.75)",
             b_bezel.fuse(b_body).removeSplitter(), COL_ALU_SILVER)
    b_led = Part.makeCylinder(4.6, 2.2, V(btn_x, btn_y, pod_h + 0.2))
    add_part(grp_btn, "Start_Push_Button", "STARELO B09BKW2QDR Enable/Disable Blue-LED Actuator", b_led, COL_BTN_BLUE)

    # -------------------------------------------------------------------------
    # 08. DESK-LEVEL SLIDE-OUT ELECTRONICS TRAY (SKR Mini E3 V3.0 + RPi + Waveshare HAT)
    #     Slides straight on desk inside the 92 mm cradle (Z = 0..42 mm, 38 mm headroom!)
    # -------------------------------------------------------------------------
    grp_elec = doc.addObject("App::Part", "Electronics_Bay_Group")
    grp_elec.Label = "08 Desk-Level Slide-Out Electronics Tray (SKR Mini E3 + RPi + HAT)"
    root.addObject(grp_elec)

    TRAY_Z0 = 0.0
    TRAY_X0, TRAY_W = 8.25, 110.5          # 0.25 mm slip gap to Riser_Cradle inner walls @ X=8.0 & 119.0!
    TRAY_Y0, TRAY_L = 10.0, 242.0
    tray_base = Part.makeBox(TRAY_W, TRAY_L, 3.0, V(TRAY_X0, TRAY_Y0, TRAY_Z0))
    tray_l = Part.makeBox(4.0, TRAY_L, 12.0, V(TRAY_X0, TRAY_Y0, TRAY_Z0))
    tray_r = Part.makeBox(4.0, TRAY_L, 12.0, V(TRAY_X0 + TRAY_W - 4.0, TRAY_Y0, TRAY_Z0))
    tray_pull = Part.makeBox(44.0, 8.0, 12.0, V(CX - 22.0, TRAY_Y0 + TRAY_L, TRAY_Z0))
    tray = tray_base.fuse(tray_l).fuse(tray_r).fuse(tray_pull)
    # Joint 6: 4x vertical sliding dovetail wedges locking Electronics_Tray into Riser_Cradle_Front (@ Y=60) & Rear (@ Y=205)!
    for y_tr in (60.0, 205.0):
        tray = tray.fuse(make_dovetail_prism(V(8.25,   y_tr, 0.0), V(-1, 0, 0), 0.0, 10.0, 5.4, 8.2, 5.5, clear=0.0, root_ext=1.5))
        tray = tray.fuse(make_dovetail_prism(V(118.75, y_tr, 0.0), V( 1, 0, 0), 0.0, 10.0, 5.4, 8.2, 5.5, clear=0.0, root_ext=1.5))
    # Skeletonize Electronics_Tray floor w/ large ventilation slots (strictly clear of all 5x official SKR & 4x RPi standoffs!)
    # Official BTT SKR Mini E3 V3.0 (BTT E3 SKR MINI V3.0_SIZE_20220301.pdf, +90° CCW so USB/SD face +Y toward RPi):
    #   World standoff XY: (31.22, 43.39), (31.02, 105.55), (66.20, 25.53), (68.84, 57.34), (95.69, 121.22)
    tray_slots = [
        # Front-right vent under SKR (X=42..98, Y=33.5..49.0 -> >=8 mm clear of H1/H3/H4!)
        Part.makeBox(56.0, 15.5, 8.0, V(42.0,  33.5, -2.0)),
        # Big center vent under SKR (X=26..98, Y=66.0..97.0 -> >=8.5 mm clear of H4/H2!)
        Part.makeBox(72.0, 31.0, 8.0, V(26.0,  66.0, -2.0)),
        # Rear-right vent under SKR (X=42..87, Y=103.0..122.0 -> >=8.5 mm clear of H2/H5!)
        Part.makeBox(45.0, 19.0, 8.0, V(42.0, 103.0, -2.0)),
        # Mid-tray open cable bay (Y=130..149 -> >=8.5 mm clear of H5 @ 121.2 & Pi @ 158.5!)
        Part.makeBox(80.0, 19.0, 8.0, V(TRAY_X0 + 14.0, 130.0, -2.0)),
        # Under Raspberry Pi (standoffs at Y=158.5 & 216.5 -> big open vent Y=168..207!)
        Part.makeBox(76.0, 39.0, 8.0, V(TRAY_X0 + 16.0, 168.0, -2.0)),
        # Rear tray lightening slot (Y=225..244)
        Part.makeBox(76.0, 19.0, 8.0, V(TRAY_X0 + 16.0, 225.0, -2.0)),
    ]
    tray = tray.cut(Part.makeCompound(tray_slots))

    # Official BTT SKR Mini E3 V3.0 mounting holes from BTT E3 SKR MINI V3.0_SIZE_20220301.pdf
    # Native drawing (u in 0..103.75, v in 0..70.25): (23.39,67.03), (85.55,67.23), (5.53,32.05), (37.34,29.41), (101.22,2.56)
    # Rigid +90° CCW top-side-up rotation (dx = 70.25 - v, dy = u) -> Micro-USB & MicroSD face +Y (Raspberry Pi)!
    SKR_X0, SKR_Y0, SKR_Z0 = 28.0, 20.0, TRAY_Z0 + 9.0
    SKR_HOLES = [
        (3.22,  23.39),   # Hole 1: between XM & YM stepper headers
        (3.02,  85.55),   # Hole 2: right of EM stepper header (near MicroSD)
        (38.20,  5.53),   # Hole 3: near Status/Power LEDs & DCIN
        (40.84, 37.34),   # Hole 4: center-mid near SWD header
        (67.69, 101.22),  # Hole 5: rear-right corner near TH0/EXP1
    ]
    for hx, hy in SKR_HOLES:
        boss = Part.makeCylinder(3.0, 6.0, V(SKR_X0 + hx, SKR_Y0 + hy, TRAY_Z0 + 3.0))
        hole = Part.makeCylinder(1.375, 7.5, V(SKR_X0 + hx, SKR_Y0 + hy, TRAY_Z0 + 2.0))  # Ø2.75 mm PLA M3 self-tap
        tray = tray.fuse(boss).cut(hole)

    PI_X0, PI_Y0, PI_Z0 = 35.5, 155.0, TRAY_Z0 + 9.0
    for px, py in [(3.5, 3.5), (52.5, 3.5), (3.5, 61.5), (52.5, 61.5)]:
        boss = Part.makeCylinder(3.0, 6.0, V(PI_X0 + px, PI_Y0 + py, TRAY_Z0 + 3.0))
        hole = Part.makeCylinder(1.15, 7.5, V(PI_X0 + px, PI_Y0 + py, TRAY_Z0 + 2.0))    # Ø2.30 mm PLA M2.5 self-tap
        tray = tray.fuse(boss).cut(hole)

    add_part(grp_elec, "Electronics_Tray", "Skeletonized Slide-Out Electronics Tray (108x242, Exact BTT SKR+RPi)", tray.removeSplitter(), COL_PRINT_SLATE)

    # BTT SKR Mini E3 V3.0 PCB (exact 70.25 x 103.75 mm w/ real Ø3.2 mm mounting holes + true +90° CCW connector layout!)
    skr_pcb = Part.makeBox(70.25, 103.75, 1.6, V(SKR_X0, SKR_Y0, SKR_Z0))
    for hx, hy in SKR_HOLES:
        skr_pcb = skr_pcb.cut(Part.makeCylinder(1.6, 3.0, V(SKR_X0 + hx, SKR_Y0 + hy, SKR_Z0 - 0.5)))
    add_part(grp_elec, "SKR_Mini_E3_PCB", "BTT SKR Mini E3 V3.0 (103.75x70.25, Exact 5x M3 Holes)", skr_pcb.removeSplitter(), COL_PCB_BLACK)
    skr_hs = Part.makeBox(12.0, 60.0, 12.0, V(SKR_X0 + 10.25, SKR_Y0 + 16.0, SKR_Z0 + 1.6))
    add_part(grp_elec, "SKR_TMC2209_Heatsink", "4x TMC2209 UART Heatsink", skr_hs, COL_ALU_SILVER)
    skr_hdr = Part.makeCompound([
        Part.makeBox(8.0, 12.0, 7.5, V(SKR_X0 + 0.25,  SKR_Y0 +  6.0, SKR_Z0 + 1.6)),   # XM stepper header (-X edge)
        Part.makeBox(8.0, 49.0, 7.5, V(SKR_X0 + 0.25,  SKR_Y0 + 29.0, SKR_Z0 + 1.6)),   # YM/ZM/EM stepper headers (clears Hole 1 @ 23.39!)
        Part.makeBox(10.0, 56.0, 7.5, V(SKR_X0 + 60.0, SKR_Y0 + 40.0, SKR_Z0 + 1.6)),   # FAN/STOP/TH headers (+X edge)
        Part.makeBox(8.4,  7.5, 4.5, V(SKR_X0 + 21.85, SKR_Y0 + 96.5, SKR_Z0 + 1.6)),   # Micro-USB port (+Y edge @ X=54.05)
    ])
    add_part(grp_elec, "SKR_Headers", "SKR Stepper, Endstop & Micro-USB Headers", skr_hdr, (0.90, 0.90, 0.88))
    skr_pwr = Part.makeBox(13.5, 34.0, 10.5, V(SKR_X0 + 56.5, SKR_Y0 + 4.0, SKR_Z0 + 1.6))  # POWER/HB/E0 terminals (+X front)
    add_part(grp_elec, "SKR_Power_Terms", "SKR DCIN 12V Terminals", skr_pwr, (0.12, 0.56, 0.28))

    pi_pcb = Part.makeBox(56.0, 85.0, 1.6, V(PI_X0, PI_Y0, PI_Z0))
    add_part(grp_elec, "RaspberryPi_PCB", "Raspberry Pi 4/5 (56x85)", pi_pcb, COL_PCB_GREEN)
    pi_ports = Part.makeCompound([
        Part.makeBox(16.0, 21.0, 15.5, V(PI_X0 + 2.0,  PI_Y0 + 65.0, PI_Z0 + 1.6)),
        Part.makeBox(14.0, 17.0, 15.5, V(PI_X0 + 20.0, PI_Y0 + 68.0, PI_Z0 + 1.6)),
        Part.makeBox(14.0, 17.0, 15.5, V(PI_X0 + 38.0, PI_Y0 + 68.0, PI_Z0 + 1.6)),
    ])
    add_part(grp_elec, "RaspberryPi_Ports", "Raspberry Pi USB/Ethernet Ports", pi_ports, COL_ALU_SILVER)

    hat_z = PI_Z0 + 17.5
    hat_pcb = Part.makeBox(56.0, 65.0, 1.6, V(PI_X0, PI_Y0, hat_z))
    add_part(grp_elec, "Waveshare_HAT_PCB", "Waveshare 16-Ch PCA9685 Servo HAT", hat_pcb, COL_PCB_BLUE)
    hat_srv = Part.makeBox(42.0, 18.0, 8.5, V(PI_X0 + 7.0, PI_Y0 + 40.0, hat_z + 1.6))
    add_part(grp_elec, "Waveshare_Servo_Headers", "PWM Servo Headers (CH0-CH1 MG90S)", hat_srv, COL_STEPPER_BLK)
    hat_vin = Part.makeBox(11.0, 9.0, 10.5, V(PI_X0 + 4.0, PI_Y0 + 12.0, hat_z + 1.6))
    add_part(grp_elec, "Waveshare_VIN_Term", "Waveshare HAT 12V VIN Terminal", hat_vin, (0.12, 0.56, 0.28))

    # -------------------------------------------------------------------------
    # 09. INTEGRATED 3D WIRE ROUTING HARNESSES (0.000 mm³ Collision — Routed Strictly Through Open Ports & Windows!)
    # -------------------------------------------------------------------------
    grp_wire = doc.addObject("App::Part", "Wire_Routing_Harnesses")
    grp_wire.Label = "09 3D Wire Routing & Cable Channels (Zero-Collision)"
    root.addObject(grp_wire)

    # Route 1: Front Motor 1 Y-Axis NEMA 17 -> drops outside Right_Rail_Frame_F (X=206, clear of Carousel & braces) -> enters open tie_web window (Y=68, Z=26) -> SKR YM!
    w_m1 = make_wire_pipe([
        V(SCREW_X, -188.0, 108.0), V(206.0, -188.0, 108.0), V(206.0, -188.0, 26.0),
        V(206.0, 68.0, 26.0), V(98.5, 68.0, 26.0),
    ], radius=2.0)
    add_part(grp_wire, "Harness_M1_Y_NEMA17", "Route 1: Front Motor 1 NEMA 17 -> SKR YM", w_m1, COL_WIRE_STEP)

    # Route 2: Motor 2 Cover Lifter NEMA 17 -> drops cleanly left of Left Wing -> enters open Left Wing window (Z=36) -> SKR ZAM (-X edge)!
    w_m2 = make_wire_pipe([
        V(-52.0, 125.0, COV_MOT_Z - 24.0), V(-42.0, 125.0, 36.0), V(-20.0, 125.0, 36.0),
        V(18.0, 125.0, 36.0), V(32.0, 74.0, 26.0),
    ], radius=2.0)
    add_part(grp_wire, "Harness_M2_Cover_NEMA17", "Route 2: Motor 2 NEMA 17 -> SKR ZAM", w_m2, COL_WIRE_STEP)

    # Route 3: Moving Carriage Braided Loom (M4 NEMA 14 -> SKR EM, M3 MG995 -> HAT CH0)
    # Exits rear of MG995 (Y=-18) -> slack loop outside rail frame (X=228) -> enters below 45° brace & through tie_web window (Y=56, Z=32)!
    w_car_loom = make_wire_pipe([
        V(208.0, -18.0, 161.0), V(228.0, -8.0, 148.0), V(228.0, 56.0, 92.0),
        V(228.0, 56.0, 32.0), V(114.0, 56.0, 32.0), V(105.0, 56.0, 25.0), V(99.5, 56.0, 25.0),
    ], radius=2.4)
    add_part(grp_wire, "Harness_M3M4_Carriage_Loom", "Route 3: Moving Carriage Braided Loom (M4->EM, M3->CH0)", w_car_loom, COL_WIRE_SERVO)

    # Route 4: Carousel NEMA 14 (M5 -> SKR XM), Elevator MG995 (M6 -> HAT CH1), & 3144E Hall -> X-STOP
    # Exits via Carousel rear-right cable port (X=104, Y=-90, Z=11.5) -> enters Riser front airflow window (X=96..101, Z=16..20)!
    w_m5 = make_wire_pipe([
        V(m5_x + 21.0, m5_y, 11.5), V(104.0, -98.0, 11.5), V(104.0, -68.0, 11.5),
        V(99.0, -14.0, 16.0), V(99.0, 30.0, 24.5), V(99.0, 36.0, 24.5),
    ], radius=1.8)
    w_m6 = make_wire_pipe([
        V(MG995_X, MG995_Y_BASE + 3.5, MG995_Z), V(MG995_X, -14.0, 16.0), V(92.0, -14.0, 16.0),
        V(92.0, 18.0, 36.0), V(92.0, 198.0, 40.0), V(87.0, 198.0, 40.0),
    ], radius=1.7)
    add_part(grp_wire, "Harness_M5M6_Carousel", "Route 4: Carousel M5->XM, M6->CH1 & 3144E->X-STOP",
             Part.makeCompound([w_m5, w_m6]), COL_WIRE_STEP)

    # Route 5: Enable/Disable Switch Pod (12 mm B09BKW2QDR) -> exits rear arch (Z=12) -> runs left of carousel -> enters front window (X=28, Z=18)!
    w_pod = make_wire_pipe([
        V(-20.0, -162.0, 12.0), V(-20.0, -146.0, 12.0), V(-20.0, -14.0, 14.0),
        V(28.0, -14.0, 18.0), V(28.0, 18.0, 26.0), V(38.0, 34.0, 26.0),
    ], radius=1.8)
    add_part(grp_wire, "Harness_Pod_Bus", "Route 5: Enable/Disable Switch (12mm B09BKW2QDR) -> Pi GPIO & 12V LED", w_pod, COL_WIRE_SENS)

    # Route 6: Short 150 mm Pi USB-A -> SKR Micro-USB jumper inside Electronics Bay (Micro-USB @ X=54.05, Y=123.75!)
    w_usb = make_wire_pipe([
        V(74.0, 162.0, 22.0), V(54.05, 142.0, 22.0), V(54.05, 126.5, 16.0),
    ], radius=1.9)
    add_part(grp_wire, "Harness_Pi_SKR_USB", "Route 6: 150 mm Pi USB-A -> SKR Micro-USB", w_usb, COL_WIRE_SENS)

    # Apply initial ready pose (6.5 CM Case 0 raised +9.0 mm into Lyman .25/6.5mm orange insert!)
    apply_v6_state(doc, cov_z=0.0, y_off=-P["Y_Travel"], z_lift=0.0, dump_deg=0.0,
                   carry=False, car_deg=0.0, case_lift=P["Case_Lift_65CM"],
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


def apply_v6_state(doc, cov_z=0.0, y_off=-187.0, z_lift=0.0, dump_deg=0.0,
                   carry=False, car_deg=0.0, case_lift=0.0, active_case_idx=0,
                   btn_press=0.0):
    P = V6_PARAMS
    cov_mov   = doc.getObject("Cover_Lifter_Moving")
    pinion    = doc.getObject("Cover_Lift_Pinion")
    y_mov     = doc.getObject("Y_Carriage_Group")
    lift_mov  = doc.getObject("Short_Lift_Moving")
    fork_rot  = doc.getObject("Fork_Rotor_Group")
    dump_p12  = doc.getObject("Dump_Pinion_Group")
    pan_scale = doc.getObject("CM_Powder_Pan_OnScale")
    pan_carry = doc.getObject("Carried_Powder_Pan")
    wheel_grp = doc.getObject("Carousel_Wheel_Group")
    elev_grp  = doc.getObject("Case_Elevator_Moving")
    start_btn = doc.getObject("Start_Push_Button")

    pin_z = P["CM_Elevation_Z"] + 88.0  # 166.0 mm (14T m=1.5 involute pinion, R_p=10.5 mm)
    cov_mov.Placement = App.Placement(V(0, 0, cov_z), App.Rotation())
    if pinion:
        pc = V(-24.0, 125.0, pin_z)
        R_pin = App.Rotation(V(1, 0, 0), +math.degrees(cov_z / 10.5))
        pinion.Placement = App.Placement(pc, R_pin)

    y_mov.Placement = App.Placement(V(0, y_off, 0), App.Rotation())
    lift_mov.Placement = App.Placement(V(0, 0, z_lift), App.Rotation())
    lift_pin = doc.getObject("Short_Lift_Pinion")
    if lift_pin:
        # 12T m=1.5 involute pinion (R_p = 9.0 mm) at (194.65, PICK_Y+28.0, 177.5); +deg around +Y rolls -X rack UP!
        lpin_c = V(194.65, P["Pick_Center_Y"] + 28.0, 177.5)
        lift_pin.Placement = App.Placement(lpin_c, App.Rotation(V(0, 1, 0), +math.degrees(z_lift / 9.0)))
    pivot = V(P["Center_X"], P["Pick_Center_Y"], P["Fork_Pivot_Z"])
    # Positive +dump_deg tilts pan forward toward -Y (into closed front crossbar & thumb-tab capture slot!)
    R_fork = App.Rotation(V(1, 0, 0), +dump_deg)
    fork_rot.Placement = App.Placement(pivot - R_fork.multVec(pivot), R_fork)

    if pan_scale and pan_carry and HAS_GUI:
        pan_scale.ViewObject.Visibility = not carry
        pan_carry.ViewObject.Visibility = carry

    car_c = V(P["Carousel_Center_X"], P["Carousel_Center_Y"], 0.0)
    R_car = App.Rotation(V(0, 0, 1), car_deg)
    wheel_grp.Placement = App.Placement(car_c - R_car.multVec(car_c), R_car)
    # Retracted plunger top sits at Z=22.6 (2.4 mm below BRASS_Z=25.0, 0.8 mm clear below rotating Z=23.4 wheel!)
    plunger_stroke = min(14.0, case_lift + 2.4) if case_lift > 0.0 else 0.0
    elev_grp.Placement = App.Placement(V(0, 0, plunger_stroke), App.Rotation())
    elev_cam = doc.getObject("Elevator_Cam")
    if elev_cam:
        cam_c = V(74.5, -66.0, 10.6)  # MG995 25T spline base (Y=-66.0..-70.0 arm, -70.0..-75.5 Ø3.8 pin!)
        s_val = max(-1.0, min(1.0, (plunger_stroke - 7.0) / 7.0))
        phi_deg = math.degrees(math.asin(s_val))
        elev_cam.Placement = App.Placement(cam_c, App.Rotation(V(0, 1, 0), -phi_deg))

    for k in range(P["Carousel_Stations"]):
        c_obj = doc.getObject(f"Brass_Case_{k:02d}")
        if c_obj:
            dz = max(0.0, plunger_stroke - 2.4) if (k == active_case_idx) else 0.0
            c_obj.Placement = App.Placement(V(0, 0, dz), App.Rotation())

    if start_btn:
        start_btn.Placement = App.Placement(V(0, 0, -btn_press), App.Rotation())


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "ChargeMaster_AutoDump_V6.FCStd")
    build_v6_assembly(save_path=out)
    print("Saved:", out)

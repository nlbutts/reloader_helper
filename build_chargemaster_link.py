"""Generate an accurate FreeCAD CAD assembly of the RCBS ChargeMaster Link (98944).

Run inside FreeCAD (GUI or headless) to rebuild RCBS_ChargeMaster_Link.FCStd.
All dimensions are in millimetres and use the reloader_helper coordinate system:
  - Origin (0, 0, 0): bench surface at front-left-bottom corner of the unit
  - +X: left -> right across width (127.0 mm, centerline at X = 63.5 mm)
  - +Y: front -> back along depth (267.0 mm)
  - +Z: bench surface upward (279.0 mm to top of hopper cap)
"""

import math
import os
import FreeCAD as App
import Part

try:
    import FreeCADGui as Gui
    HAS_GUI = App.GuiUp
except Exception:
    HAS_GUI = False


# =============================================================================
# Parametric Dimensions (mm) - RCBS ChargeMaster Link (Model 98944)
# =============================================================================
PARAMS = {
    "Unit_Width":        128.0,   # Ruler-measured body width (~5.04 in, excl. quick-drain knob)
    "Unit_Depth":        258.0,   # Ruler-measured base depth (30 front + 200 feet + 28 rear drum)
    "Unit_Height":       279.0,   # Overall height to top of hopper cap
    "Center_X":           64.0,   # Centerline X
    "Foot_Height":         7.0,   # Adjustable leveling feet height
    "Foot_Spacing_X":    106.0,   # Ruler-measured left-to-right foot center spacing
    "Foot_Spacing_Y":    200.0,   # Ruler-measured front-to-back foot center spacing
    "Foot_Front_Y":       30.0,   # Ruler-measured front nose to front foot center
    "Seam_Z":             25.0,   # Lower/upper housing parting seam Z
    "Front_Nose_Z":       34.0,   # Front edge top height
    "Deck_Z":             52.0,   # Flat platen deck height
    "Console_End_Y":      74.0,   # End of sloped touchscreen console
    "Tower_Front_Y":     152.0,   # Front face of rear dispenser tower
    "Tower_Top_Z":       145.0,   # Top surface of rear tower
    "Hopper_Center_Y":   206.0,   # Hopper axis Y
    "Hopper_OD":          80.0,   # Clear hopper tube OD
    "Hopper_ID":          75.0,   # Clear hopper tube ID
    "Hopper_Base_Z":     138.0,   # Hopper seated depth in collar
    "Hopper_Top_Z":      266.0,   # Clear tube top Z
    "Cap_OD":             86.0,   # Green hopper cap OD
    "Cap_Height":         18.0,   # Green hopper cap height (top at Z = 279)
    "Platen_Center_Y":   115.0,   # Ruler-measured front edge to platen center (~4.53 in!)
    "Platen_OD":          52.5,   # Ruler-measured sealed platen diameter
    "Platen_Top_Z":       64.0,   # Ruler-measured bench to platen top surface (64.0 mm exact!)
    "Pan_Base_OD":        35.0,   # Powder pan flat base OD (ruler-measured: 34.7 mm)
    "Pan_Bowl_Rim_OD":    49.4,   # Powder pan circular bowl rim OD (ruler-measured: 49.4 mm)
    "Pan_Rim_Z":          81.5,   # Powder pan rim Z (64.0 + 17.5 mm pan height)
    "Pan_Spout_Span":     88.0,   # Powder pan spout-to-spout width (ruler-measured: 88.0 mm)
    "Pan_Tab_Protrude":   11.3,   # Front diamond-knurled thumb tab protrusion (ruler-measured: 11.3 mm)
    "Pan_Tab_Width":      25.5,   # Front thumb tab width (ruler-measured: 25.5 mm)
    "Tube_OD":            12.4,   # Metal dispense tube OD
    "Tube_ID":             9.0,   # Metal dispense tube ID
    "Tube_Tip_Y":        122.0,   # Dispense tube mouth Y
    "Tube_Tip_Z":         99.2,   # Ruler-measured bottom of tube = 93.0 mm (+ 6.2 radius = 99.2 mm center!)
    "Drain_Knob_Y":      216.0,   # Right-side quick-drain knob Y
    "Drain_Knob_Z":       60.0,   # Right-side quick-drain knob Z
    "Drain_Knob_OD":      32.0,   # Knurled quick-drain cap OD
    "Draft_Cover_Top_Z": 116.0,   # Ruler-measured bench to top of clear curved draft cover (116.0 mm!)
}

V = App.Vector

# Visual colors (RGB 0..1)
COL_RCBS_GREEN = (0.11, 0.57, 0.35)
COL_CAP_GREEN  = (0.09, 0.50, 0.30)
COL_DARK_GREY  = (0.14, 0.15, 0.16)
COL_BLACK      = (0.08, 0.08, 0.09)
COL_SILVER     = (0.78, 0.80, 0.83)
COL_ALU_PAN    = (0.85, 0.87, 0.89)
COL_CLEAR      = (0.86, 0.93, 0.96)
COL_LCD_CYAN   = (0.30, 0.92, 0.68)
COL_LCD_BEZEL  = (0.09, 0.48, 0.30)
COL_BTN_RED    = (0.88, 0.27, 0.25)
COL_BTN_LIME   = (0.64, 0.88, 0.28)
COL_BRASS      = (0.82, 0.68, 0.24)
COL_BUBBLE     = (0.72, 0.90, 0.18)
COL_BRISTLE    = (0.32, 0.22, 0.14)


def make_footprint_face(x0, x1, y0, y1, rf, rr, z=0.0):
    """Rounded rectangle in XY with front corner radius rf and rear corner radius rr."""
    w = x1 - x0
    rf = min(rf, w / 2.0 - 0.5)
    rr = min(rr, w / 2.0 - 0.5)
    edges = []
    p1 = V(x0 + rf, y0, z)
    p2 = V(x1 - rf, y0, z)
    if p1.distanceToPoint(p2) > 1e-4:
        edges.append(Part.makeLine(p1, p2))
    c_fr = V(x1 - rf, y0 + rf, z)
    p3 = V(x1, y0 + rf, z)
    pm_fr = c_fr + V(rf * math.cos(-math.pi / 4), rf * math.sin(-math.pi / 4), 0)
    edges.append(Part.Arc(p2, pm_fr, p3).toShape())
    p4 = V(x1, y1 - rr, z)
    if p3.distanceToPoint(p4) > 1e-4:
        edges.append(Part.makeLine(p3, p4))
    c_rr = V(x1 - rr, y1 - rr, z)
    p5 = V(x1 - rr, y1, z)
    pm_rr = c_rr + V(rr * math.cos(math.pi / 4), rr * math.sin(math.pi / 4), 0)
    edges.append(Part.Arc(p4, pm_rr, p5).toShape())
    p6 = V(x0 + rr, y1, z)
    if p5.distanceToPoint(p6) > 1e-4:
        edges.append(Part.makeLine(p5, p6))
    c_rl = V(x0 + rr, y1 - rr, z)
    p7 = V(x0, y1 - rr, z)
    pm_rl = c_rl + V(rr * math.cos(3 * math.pi / 4), rr * math.sin(3 * math.pi / 4), 0)
    edges.append(Part.Arc(p6, pm_rl, p7).toShape())
    p8 = V(x0, y0 + rf, z)
    if p7.distanceToPoint(p8) > 1e-4:
        edges.append(Part.makeLine(p7, p8))
    c_fl = V(x0 + rf, y0 + rf, z)
    pm_fl = c_fl + V(rf * math.cos(-3 * math.pi / 4), rf * math.sin(-3 * math.pi / 4), 0)
    edges.append(Part.Arc(p8, pm_fl, p1).toShape())
    return Part.Face(Part.Wire(edges))


def build_model(save_path=None):
    P = PARAMS
    W = P["Unit_Width"]
    D = P["Unit_Depth"]
    H_TOTAL = P["Unit_Height"]
    CX = P["Center_X"]
    FOOT_H = P["Foot_Height"]
    SEAM_Z = P["Seam_Z"]
    FRONT_Z = P["Front_Nose_Z"]
    DECK_Z = P["Deck_Z"]
    CONSOLE_Y1 = P["Console_End_Y"]
    TOWER_Y0 = P["Tower_Front_Y"]
    TOWER_Z = P["Tower_Top_Z"]
    HOPPER_CY = P["Hopper_Center_Y"]
    HOPPER_OD = P["Hopper_OD"]
    HOPPER_ID = P["Hopper_ID"]
    HOPPER_Z0 = P["Hopper_Base_Z"]
    HOPPER_Z1 = P["Hopper_Top_Z"]
    CAP_OD = P["Cap_OD"]
    CAP_H = P["Cap_Height"]
    PLATEN_CY = P["Platen_Center_Y"]
    PLATEN_OD = P["Platen_OD"]
    PLATEN_TOP = P["Platen_Top_Z"]

    doc_name = "RCBS_ChargeMaster_Link"
    if doc_name in App.listDocuments():
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    App.setActiveDocument(doc_name)

    # Record dimensions in a Spreadsheet for easy inspection & integration
    sheet = doc.addObject("Spreadsheet::Sheet", "Reference_Params")
    sheet.Label = "Reference Parameters (mm)"
    sheet.set("A1", "Parameter")
    sheet.set("B1", "Value (mm)")
    for idx, (k, val) in enumerate(PARAMS.items(), start=2):
        sheet.set(f"A{idx}", k)
        sheet.set(f"B{idx}", str(val))

    root = doc.addObject("App::Part", "RCBS_ChargeMaster_Link")
    root.Label = "RCBS ChargeMaster Link (98944)"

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
    # 1. CHASSIS & HOUSING
    # -------------------------------------------------------------------------
    grp_chassis = doc.addObject("App::Part", "Chassis_Group")
    grp_chassis.Label = "01 Chassis & Housing"
    root.addObject(grp_chassis)

    # Lower skirt (Z = FOOT_H .. SEAM_Z)
    f_base_bot = make_footprint_face(2.0, W - 2.0, 2.0, D - 2.0, 12.0, 56.0, FOOT_H)
    f_base_top = make_footprint_face(0.0, W, 0.0, D, 13.0, 58.0, SEAM_Z)
    lower_base = Part.makeLoft([f_base_bot.OuterWire, f_base_top.OuterWire], True, True)

    # Upper deck with sloped front console (Z = SEAM_Z .. DECK_Z)
    f_deck = make_footprint_face(0.0, W, 0.0, D, 13.0, 58.0, SEAM_Z)
    deck_block = f_deck.extrude(V(0, 0, DECK_Z - SEAM_Z + 0.5))

    slope_cut_pts = [
        V(-10, -5, FRONT_Z),
        V(-10, CONSOLE_Y1, DECK_Z),
        V(-10, CONSOLE_Y1, DECK_Z + 40),
        V(-10, -5, DECK_Z + 40),
        V(-10, -5, FRONT_Z),
    ]
    slope_cutter = Part.Face(Part.makePolygon(slope_cut_pts)).extrude(V(W + 20, 0, 0))
    upper_deck = deck_block.cut(slope_cutter)
    body_base = lower_base.fuse(upper_deck).removeSplitter()

    # Rear dispenser tower (tapered walls, rounded semicircular rear)
    w_t_bot = make_footprint_face(1.5, W - 1.5, TOWER_Y0, D - 0.5, 6.0, 56.5, DECK_Z - 1.0).OuterWire
    w_t_mid = make_footprint_face(4.0, W - 4.0, TOWER_Y0 + 3.0, D - 2.5, 6.0, 54.5, TOWER_Z - 14.0).OuterWire
    w_t_top = make_footprint_face(6.0, W - 6.0, TOWER_Y0 + 6.0, D - 4.5, 6.0, 52.5, TOWER_Z).OuterWire
    tower = Part.makeLoft([w_t_bot, w_t_mid, w_t_top], True, True)

    chassis = body_base.fuse(tower).removeSplitter()

    # Arched dispensing cove recessed into front face of tower
    cove_r = 36.0
    cove_x0 = CX - cove_r
    cove_x1 = CX + cove_r
    cove_z_arch = 98.0
    cove_edges = [
        Part.makeLine(V(cove_x0, TOWER_Y0 - 6.0, DECK_Z), V(cove_x1, TOWER_Y0 - 6.0, DECK_Z)),
        Part.makeLine(V(cove_x1, TOWER_Y0 - 6.0, DECK_Z), V(cove_x1, TOWER_Y0 - 6.0, cove_z_arch)),
        Part.Arc(
            V(cove_x1, TOWER_Y0 - 6.0, cove_z_arch),
            V(CX, TOWER_Y0 - 6.0, cove_z_arch + cove_r),
            V(cove_x0, TOWER_Y0 - 6.0, cove_z_arch),
        ).toShape(),
        Part.makeLine(V(cove_x0, TOWER_Y0 - 6.0, cove_z_arch), V(cove_x0, TOWER_Y0 - 6.0, DECK_Z)),
    ]
    cove_cut = Part.Face(Part.Wire(cove_edges)).extrude(V(0, 32.0, 0))
    chassis = chassis.cut(cove_cut)

    # Dispense tube pass-through hole in cove back wall
    tube_hole = Part.makeCylinder(7.8, 30.0, V(CX, TOWER_Y0 + 18.0, 102.0), V(0, 1, 0))
    chassis = chassis.cut(tube_hole)

    # Raised circular collar & conical hopper throat on top of tower
    collar_outer = Part.makeCylinder(HOPPER_OD / 2.0 + 4.5, 5.5, V(CX, HOPPER_CY, TOWER_Z - 1.0))
    collar_inner = Part.makeCylinder(HOPPER_OD / 2.0 + 0.3, 18.0, V(CX, HOPPER_CY, TOWER_Z - 10.0))
    chassis = chassis.fuse(collar_outer).cut(collar_inner)

    throat = Part.makeCone(HOPPER_ID / 2.0, 14.0, 26.0, V(CX, HOPPER_CY, TOWER_Z - 9.0), V(0, 0, -1))
    chassis = chassis.cut(throat)

    # Left & right open-sided brass calibration weight pockets
    for wx in [14.5, W - 14.5]:
        wy = 192.0
        pocket_cyl = Part.makeCylinder(9.5, 36.0, V(wx, wy, TOWER_Z - 31.0))
        side_x = wx - 14.0 if wx < CX else wx
        side_slot = Part.makeBox(14.0, 12.0, 36.0, V(side_x, wy - 6.0, TOWER_Z - 31.0))
        chassis = chassis.cut(pocket_cyl).cut(side_slot)

    # Cleaning brush socket (rear-left behind left weight)
    brush_socket = Part.makeCylinder(4.5, 24.0, V(17.5, 222.0, TOWER_Z - 20.0))
    chassis = chassis.cut(brush_socket)

    # DC power jack recess (left side)
    dc_cut = Part.makeCylinder(4.2, 10.0, V(-1.0, 58.0, 25.0), V(1, 0, 0))
    chassis = chassis.cut(dc_cut)

    # Sloped console helper
    slope_ang = math.atan2(DECK_Z - FRONT_Z, CONSOLE_Y1)
    slope_deg = math.degrees(slope_ang)

    def on_console_placement(cx, cy, depth_offset=0.0):
        cz = FRONT_Z + (cy / CONSOLE_Y1) * (DECK_Z - FRONT_Z)
        ny = -math.sin(slope_ang)
        nz = math.cos(slope_ang)
        pos = V(cx, cy + ny * depth_offset, cz + nz * depth_offset)
        return App.Placement(pos, App.Rotation(V(1, 0, 0), slope_deg))

    # Recessed touchscreen bezel pocket
    lcd_recess = Part.makeBox(72.0, 56.0, 8.0, V(-36.0, -28.0, -4.0))
    lcd_recess.Placement = on_console_placement(CX, 41.0, -1.5)
    chassis = chassis.cut(lcd_recess)

    # Left (Power) & right (GO) button pockets
    for bx in [14.5, W - 14.5]:
        bp = Part.makeBox(16.0, 25.0, 8.0, V(-8.0, -12.5, -4.0))
        bp.Placement = on_console_placement(bx, 30.0, -1.0)
        chassis = chassis.cut(bp)

    # Bubble level recess (front-left on flat deck)
    bubble_cut = Part.makeCylinder(6.5, 6.0, V(18.0, 84.0, DECK_Z - 4.0))
    chassis = chassis.cut(bubble_cut)

    # Platen base well
    platen_well = Part.makeCylinder(25.0, 3.0, V(CX, PLATEN_CY, DECK_Z - 2.0))
    chassis = chassis.cut(platen_well)

    # Subtle outer parting seam groove at SEAM_Z
    seam_outer = make_footprint_face(-2.0, W + 2.0, -2.0, D + 2.0, 14.0, 59.0, SEAM_Z - 0.5).extrude(V(0, 0, 1.0))
    seam_inner = make_footprint_face(1.0, W - 1.0, 1.0, D - 1.0, 12.5, 57.0, SEAM_Z - 1.0).extrude(V(0, 0, 2.0))
    chassis = chassis.cut(seam_outer.cut(seam_inner))

    add_part(grp_chassis, "Chassis_Body", "Main Polymer Chassis", chassis, COL_RCBS_GREEN)

    # 4x Adjustable knurled rubber/plastic feet (exact measured 200.0 x 106.0 mm spacing, front feet @ Y=30.0 mm!)
    feet_shapes = []
    f_dx = P["Foot_Spacing_X"] / 2.0   # 53.0 mm
    f_y0 = P["Foot_Front_Y"]           # 30.0 mm
    f_y1 = f_y0 + P["Foot_Spacing_Y"]  # 230.0 mm
    for fx, fy in [(CX - f_dx, f_y0), (CX + f_dx, f_y0), (CX - f_dx, f_y1), (CX + f_dx, f_y1)]:
        foot = Part.makeCylinder(9.5, FOOT_H + 1.0, V(fx, fy, 0.0))
        for k in range(16):
            a = k * 2.0 * math.pi / 16.0
            groove = Part.makeCylinder(1.0, FOOT_H, V(fx + 9.6 * math.cos(a), fy + 9.6 * math.sin(a), 0.5))
            foot = foot.cut(groove)
        feet_shapes.append(foot)
    add_part(grp_chassis, "Adjustable_Feet", "Adjustable Leveling Feet (4x)", Part.makeCompound(feet_shapes), COL_BLACK)

    # DC Power Jack (left side)
    dc_ring = Part.makeCylinder(4.0, 3.0, V(0.0, 58.0, 25.0), V(1, 0, 0)).cut(
        Part.makeCylinder(2.5, 4.0, V(-0.5, 58.0, 25.0), V(1, 0, 0))
    )
    dc_pin = Part.makeCylinder(0.8, 3.0, V(0.5, 58.0, 25.0), V(1, 0, 0))
    add_part(grp_chassis, "DC_Power_Jack", "12V DC Power Jack", Part.makeCompound([dc_ring, dc_pin]), COL_BLACK)

    # Built-in Bubble Level (front-left flat deck)
    bubble_housing = Part.makeCylinder(6.2, 4.2, V(18.0, 84.0, DECK_Z - 3.8))
    add_part(grp_chassis, "Bubble_Level", "Built-in Bubble Level", bubble_housing, COL_BUBBLE, transparency=20)
    bubble_ring = Part.makeTorus(3.0, 0.35, V(18.0, 84.0, DECK_Z + 0.3))
    add_part(grp_chassis, "Bubble_Level_Ring", "Bubble Level Reference Ring", bubble_ring, COL_BLACK)

    # -------------------------------------------------------------------------
    # 2. CONTROL CONSOLE (LCD Touchscreen + Power / GO Buttons)
    # -------------------------------------------------------------------------
    grp_ui = doc.addObject("App::Part", "Console_Group")
    grp_ui.Label = "02 Touchscreen & Buttons"
    root.addObject(grp_ui)

    lcd_panel = Part.makeBox(68.0, 52.0, 2.2, V(-34.0, -26.0, -2.0))
    lcd_panel.Placement = on_console_placement(CX, 41.0, -0.4)
    add_part(grp_ui, "LCD_Touchscreen", "16-Segment LCD Touchscreen", lcd_panel, COL_LCD_CYAN)

    grid_bars = [Part.makeBox(62.0, 0.8, 0.4, V(-31.0, 7.0, 0.1))]
    for row_y in [-22.0, -15.0, -8.0, -1.0, 6.0]:
        grid_bars.append(Part.makeBox(60.0, 0.6, 0.35, V(-30.0, row_y, 0.1)))
    for col_x in [-30.0, -15.0, 0.0, 15.0, 30.0]:
        grid_bars.append(Part.makeBox(0.6, 28.0, 0.35, V(col_x - 0.3, -22.0, 0.1)))
    grid_comp = Part.makeCompound(grid_bars)
    grid_comp.Placement = on_console_placement(CX, 41.0, -0.2)
    add_part(grp_ui, "LCD_Grid", "Touchscreen Keypad Grid", grid_comp, COL_LCD_BEZEL)

    def make_pill_button(w, l, h):
        r = w / 2.0
        body = Part.makeBox(w, l - w, h, V(-r, -(l - w) / 2.0, 0))
        c1 = Part.makeCylinder(r, h, V(0, -(l - w) / 2.0, 0))
        c2 = Part.makeCylinder(r, h, V(0, +(l - w) / 2.0, 0))
        btn = body.fuse(c1).fuse(c2).removeSplitter()
        try:
            top_edges = [e for e in btn.Edges if abs(e.BoundBox.ZMin - h) < 0.1 and abs(e.BoundBox.ZMax - h) < 0.1]
            btn = btn.makeFillet(1.4, top_edges)
        except Exception:
            pass
        return btn

    btn_power = make_pill_button(13.0, 22.0, 3.8)
    btn_power.Placement = on_console_placement(14.5, 30.0, -1.2)
    add_part(grp_ui, "Button_Power", "ON/OFF Power Button (Red)", btn_power, COL_BTN_RED)

    btn_go = make_pill_button(13.0, 22.0, 3.8)
    btn_go.Placement = on_console_placement(W - 14.5, 30.0, -1.2)
    add_part(grp_ui, "Button_GO", "GO / Dispense Button (Green)", btn_go, COL_BTN_LIME)

    # -------------------------------------------------------------------------
    # 3. POWDER HOPPER & CAP
    # -------------------------------------------------------------------------
    grp_hopper = doc.addObject("App::Part", "Hopper_Group")
    grp_hopper.Label = "03 Powder Hopper & Cap"
    root.addObject(grp_hopper)

    hopper_outer = Part.makeCylinder(HOPPER_OD / 2.0, HOPPER_Z1 - HOPPER_Z0, V(CX, HOPPER_CY, HOPPER_Z0))
    hopper_inner = Part.makeCylinder(HOPPER_ID / 2.0, HOPPER_Z1 - HOPPER_Z0 + 2.0, V(CX, HOPPER_CY, HOPPER_Z0 - 1.0))
    add_part(grp_hopper, "Hopper_Tube", "Clear Powder Hopper (2000 gr)", hopper_outer.cut(hopper_inner), COL_CLEAR, transparency=75)

    cap_z0 = H_TOTAL - CAP_H
    cap_outer = Part.makeCylinder(CAP_OD / 2.0, CAP_H, V(CX, HOPPER_CY, cap_z0))
    try:
        top_e = [e for e in cap_outer.Edges if abs(e.BoundBox.ZMin - H_TOTAL) < 0.1]
        cap_outer = cap_outer.makeFillet(2.5, top_e)
    except Exception:
        pass
    cap_cavity = Part.makeCylinder(HOPPER_OD / 2.0 + 0.3, CAP_H - 3.5, V(CX, HOPPER_CY, cap_z0 - 0.5))
    add_part(grp_hopper, "Hopper_Cap", "Hopper Lid / Cap", cap_outer.cut(cap_cavity), COL_CAP_GREEN)

    # -------------------------------------------------------------------------
    # 4. DISPENSE TUBE & SIDE QUICK-DRAIN VALVE
    # -------------------------------------------------------------------------
    grp_disp = doc.addObject("App::Part", "Dispense_Group")
    grp_disp.Label = "04 Dispense Tube & Quick Drain"
    root.addObject(grp_disp)

    tube_start = V(CX, TOWER_Y0 + 26.0, 106.5)
    tube_end = V(CX, P["Tube_Tip_Y"], P["Tube_Tip_Z"])
    tube_vec = tube_end - tube_start
    tube_len = tube_vec.Length
    tube_dir = V(tube_vec.x / tube_len, tube_vec.y / tube_len, tube_vec.z / tube_len)
    t_out = Part.makeCylinder(P["Tube_OD"] / 2.0, tube_len, tube_start, tube_dir)
    t_in = Part.makeCylinder(P["Tube_ID"] / 2.0, tube_len + 2.0, tube_start - tube_dir, tube_dir)
    add_part(grp_disp, "Dispense_Tube", "Metal Powder Dispense Tube", t_out.cut(t_in), COL_SILVER)

    # Side quick-drain chute & knurled green cap (+X side of tower)
    drain_y = P["Drain_Knob_Y"]
    drain_z = P["Drain_Knob_Z"]
    drain_r = P["Drain_Knob_OD"] / 2.0
    drain_neck = Part.makeCylinder(8.0, 24.0, V(W - 8.0, drain_y, drain_z), V(1, 0, 0))
    drain_shroud = Part.makeBox(18.0, 16.0, 15.0, V(W - 6.0, drain_y - 8.0, drain_z - 7.5))
    drain_cap_x = W + 14.0
    drain_cap = Part.makeCylinder(drain_r, 8.0, V(drain_cap_x, drain_y, drain_z), V(1, 0, 0))
    for k in range(28):
        a = k * 2.0 * math.pi / 28.0
        notch = Part.makeCylinder(1.0, 9.0, V(drain_cap_x - 0.5, drain_y + (drain_r + 0.2) * math.cos(a), drain_z + (drain_r + 0.2) * math.sin(a)), V(1, 0, 0))
        drain_cap = drain_cap.cut(notch)
    grip_recess = Part.makeCylinder(drain_r - 3.5, 3.0, V(drain_cap_x + 5.5, drain_y, drain_z), V(1, 0, 0))
    grip_bar = Part.makeBox(4.0, drain_r * 1.65, 4.5, V(drain_cap_x + 5.0, drain_y - drain_r * 0.825, drain_z - 2.25))
    drain_cap = drain_cap.cut(grip_recess).fuse(grip_bar)
    drain_assembly = drain_neck.fuse(drain_shroud).fuse(drain_cap).removeSplitter()
    add_part(grp_disp, "Quick_Drain_Knob", "Side Quick-Drain Valve & Cap", drain_assembly, COL_RCBS_GREEN)

    # -------------------------------------------------------------------------
    # 5. SEALED PLATEN & ALUMINUM DUAL-SPOUT POWDER PAN
    # -------------------------------------------------------------------------
    grp_scale = doc.addObject("App::Part", "Scale_Group")
    grp_scale.Label = "05 Platen & Powder Pan"
    root.addObject(grp_scale)

    p_seal = Part.makeCylinder(23.5, 3.5, V(CX, PLATEN_CY, DECK_Z - 1.5))
    p_stem = Part.makeCylinder(11.0, 6.0, V(CX, PLATEN_CY, DECK_Z + 1.5))
    p_disc = Part.makeCylinder(PLATEN_OD / 2.0, 5.5, V(CX, PLATEN_CY, PLATEN_TOP - 5.5))
    try:
        e_p = [e for e in p_disc.Edges if abs(e.BoundBox.ZMin - PLATEN_TOP) < 0.1]
        p_disc = p_disc.makeChamfer(1.0, e_p)
    except Exception:
        pass
    platen = p_seal.fuse(p_stem).fuse(p_disc).removeSplitter()
    add_part(grp_scale, "Sealed_Platen", "Sealed Scale Platen (Ø53.5 mm)", platen, COL_DARK_GREY)

    def make_pan_wire(rx, ry, spout_x, z, n=72):
        pts = []
        for i in range(n):
            th = 2.0 * math.pi * i / n
            c = math.cos(th)
            s = math.sin(th)
            # Narrow tapering V-spouts along +/-X matching pics/PXL_20261128_165035056.jpg!
            spout_boost = spout_x * (abs(c) ** 7)
            x = CX + (rx + spout_boost) * c
            y = PLATEN_CY + ry * s * (1.0 - 0.30 * (abs(c) ** 5))
            pts.append(V(x, y, z))
        bs = Part.BSplineCurve()
        bs.interpolate(pts, PeriodicFlag=True)
        return Part.Wire([bs.toShape()])

    pan_z0 = PLATEN_TOP
    pan_h = P["Pan_Rim_Z"] - pan_z0
    r_base = P["Pan_Base_OD"] / 2.0          # 17.5 mm
    r_rim = P["Pan_Bowl_Rim_OD"] / 2.0       # 24.7 mm
    spout_ext = P["Pan_Spout_Span"] / 2.0 - r_rim  # 44.0 - 24.7 = 19.3 mm per side!
    w_out_0 = make_pan_wire(r_base, r_base, 0.0, pan_z0)
    w_out_1 = make_pan_wire(21.8, 21.6, 5.5, pan_z0 + pan_h * 0.42)
    w_out_2 = make_pan_wire(r_rim, r_rim, spout_ext, pan_z0 + pan_h)
    pan_outer = Part.makeLoft([w_out_0, w_out_1, w_out_2], True, False)

    w_in_0 = make_pan_wire(r_base - 1.1, r_base - 1.1, 0.0, pan_z0 + 1.1)
    w_in_1 = make_pan_wire(20.6, 20.4, 5.0, pan_z0 + pan_h * 0.45)
    w_in_2 = make_pan_wire(r_rim - 1.1, r_rim - 1.1, spout_ext - 1.0, pan_z0 + pan_h + 1.0)
    pan_inner = Part.makeLoft([w_in_0, w_in_1, w_in_2], True, False)
    pan_bowl = pan_outer.cut(pan_inner)

    # Top-rim diamond-knurled front thumb grip tab (-Y side: 25.5 mm wide, +11.3 mm past Ø49.4 rim!)
    tab_w = P["Pan_Tab_Width"]
    tab_p = P["Pan_Tab_Protrude"]
    tab_z = pan_z0 + pan_h - 1.2
    tab_r = tab_w / 2.0
    tab_c = Part.makeCylinder(tab_r, 1.2, V(CX, PLATEN_CY - r_rim - tab_p + tab_r, tab_z))
    tab_b = Part.makeBox(tab_w, tab_p, 1.2, V(CX - tab_r, PLATEN_CY - r_rim - tab_p + tab_r, tab_z))
    tab_keep = Part.makeBox(tab_w + 4.0, tab_p + 10.0, 4.0, V(CX - tab_r - 2.0, PLATEN_CY - r_rim - tab_p - 1.0, tab_z - 1.0))
    pan_tab = tab_c.fuse(tab_b).common(tab_keep).cut(pan_inner)
    powder_pan = pan_bowl.fuse(pan_tab).removeSplitter()
    add_part(grp_scale, "Powder_Pan", "RCBS Stainless Dual-Spout Pan (88x60.7x17.5 mm)", powder_pan, COL_ALU_PAN)

    # -------------------------------------------------------------------------
    # 6. REMOVABLE CLEAR CURVED DRAFT COVER
    # -------------------------------------------------------------------------
    grp_shield = doc.addObject("App::Part", "Draft_Shield_Group")
    grp_shield.Label = "06 Removable Clear Draft Cover"
    root.addObject(grp_shield)

    # Seated cleanly on flat platen deck (centered around measured Platen_Center_Y = 115.0 mm, top Z = 116.0 mm!)
    sh_x0, sh_x1 = 15.5, W - 15.5
    sh_y0, sh_y1 = 85.0, TOWER_Y0 + 3.0
    sh_z0, sh_z1 = DECK_Z + 0.1, P["Draft_Cover_Top_Z"]
    sh_t = 2.2

    def make_shield_solid(x0, x1, y0, y1, z0, z1, front_bulge=10.0):
        p_bl = V(x0, y1, z0)
        p_fl = V(x0, y0 + 8.0, z0)
        p_fm = V((x0 + x1) / 2.0, y0 - front_bulge, z0)
        p_fr = V(x1, y0 + 8.0, z0)
        p_br = V(x1, y1, z0)
        base_f = Part.Face(Part.Wire([
            Part.makeLine(p_bl, p_fl),
            Part.Arc(p_fl, p_fm, p_fr).toShape(),
            Part.makeLine(p_fr, p_br),
            Part.makeLine(p_br, p_bl),
        ]))
        blk = base_f.extrude(V(0, 0, z1 - z0))
        y_front = y0 - front_bulge
        side_f = Part.Face(Part.Wire([
            Part.makeLine(V(x0 - 5, y_front, z0), V(x0 - 5, y1, z0)),
            Part.makeLine(V(x0 - 5, y1, z0), V(x0 - 5, y1, z1)),
            Part.Arc(
                V(x0 - 5, y1, z1),
                V(x0 - 5, (y_front + y1) / 2.0 - 3.0, z1 - 3.5),
                V(x0 - 5, y_front, z0 + (z1 - z0) * 0.45),
            ).toShape(),
            Part.makeLine(V(x0 - 5, y_front, z0 + (z1 - z0) * 0.45), V(x0 - 5, y_front, z0)),
        ]))
        return blk.common(side_f.extrude(V(x1 - x0 + 10.0, 0, 0)))

    sh_outer = make_shield_solid(sh_x0, sh_x1, sh_y0, sh_y1, sh_z0, sh_z1, front_bulge=10.0)
    sh_inner = make_shield_solid(sh_x0 + sh_t, sh_x1 - sh_t, sh_y0 + sh_t, sh_y1 + 5.0, sh_z0 - 2.0, sh_z1 - sh_t, front_bulge=8.5)
    draft_shield = sh_outer.cut(sh_inner).cut(Part.makeBox(W, 20.0, 90.0, V(0, TOWER_Y0 + 3.0, DECK_Z)))
    add_part(grp_shield, "Draft_Cover", "Clear Curved Draft Cover (Removable)", draft_shield, COL_CLEAR, transparency=78)

    # -------------------------------------------------------------------------
    # 7. ACCESSORIES (2x 50g Brass Check Weights + Cleaning Brush)
    # -------------------------------------------------------------------------
    grp_acc = doc.addObject("App::Part", "Accessories_Group")
    grp_acc.Label = "07 Check Weights & Brush"
    root.addObject(grp_acc)

    def make_brass_weight(cx, cy, z_base):
        body = Part.makeCylinder(8.2, 29.0, V(cx, cy, z_base))
        flange = Part.makeCylinder(9.8, 2.8, V(cx, cy, z_base + 29.0))
        neck = Part.makeCylinder(2.2, 5.5, V(cx, cy, z_base + 31.8))
        knob = Part.makeSphere(3.4, V(cx, cy, z_base + 38.0))
        return body.fuse(flange).fuse(neck).fuse(knob).removeSplitter()

    add_part(grp_acc, "Check_Weight_L", "50g Brass Calibration Weight (Left)", make_brass_weight(14.5, 192.0, TOWER_Z - 29.0), COL_BRASS)
    add_part(grp_acc, "Check_Weight_R", "50g Brass Calibration Weight (Right)", make_brass_weight(W - 14.5, 192.0, TOWER_Z - 29.0), COL_BRASS)

    b_handle = Part.makeCylinder(2.4, 34.0, V(17.5, 222.0, TOWER_Z - 16.0))
    b_ferrule = Part.makeCylinder(2.8, 8.0, V(17.5, 222.0, TOWER_Z + 18.0))
    b_bristle = Part.makeCone(2.6, 4.0, 14.0, V(17.5, 222.0, TOWER_Z + 26.0))
    add_part(grp_acc, "Brush_Handle", "Cleaning Brush Handle", b_handle.fuse(b_ferrule), COL_SILVER)
    add_part(grp_acc, "Brush_Bristles", "Cleaning Brush Bristles", b_bristle, COL_BRISTLE)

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


if __name__ == "__main__":
    out_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "RCBS_ChargeMaster_Link.FCStd")
    build_model(save_path=out_file)

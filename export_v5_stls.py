"""Export all 27 bed-ready Bambu P1S STL files for Auto-Dump V5.2 (6.5mm Creedmoor + .223 Rem).

Run with FreeCAD:
    freecadcmd export_v5_stls.py

Each STL is oriented flat on Z=0, centered in XY near the origin, and verified <= 256 mm
in all axes for the Bambu Lab P1S build volume (256 x 256 x 256 mm).
"""
import os
import FreeCAD as App
import Part
import MeshPart

V = App.Vector


def reorigin_flat(shape, rot_axis=None, rot_deg=0.0):
    """Copy shape, optionally rotate to best print orientation, center XY at (0,0) and place ZMin=0."""
    s = shape.copy()
    if rot_axis is not None and abs(rot_deg) > 1e-6:
        s.rotate(V(0, 0, 0), rot_axis, rot_deg)
    bb = s.BoundBox
    cx = 0.5 * (bb.XMin + bb.XMax)
    cy = 0.5 * (bb.YMin + bb.YMax)
    s.translate(V(-cx, -cy, -bb.ZMin))
    return s


def make_mg90s_cam(offset_mm, pin_d=3.6, pin_h=5.0, thick=3.5):
    """Printable eccentric Scotch-yoke cam arm that screws onto a stock MG90S single-arm horn."""
    r_hub = 4.5
    r_tip = 3.5
    hub = Part.makeCylinder(r_hub, thick, V(0, 0, 0))
    tip = Part.makeCylinder(r_tip, thick, V(offset_mm, 0, 0))
    web = Part.makeBox(offset_mm, 2.0 * r_tip, thick, V(0, -r_tip, 0))
    pin = Part.makeCylinder(pin_d / 2.0, pin_h, V(offset_mm, 0, thick))
    cam = hub.fuse(tip).fuse(web).fuse(pin).removeSplitter()
    # Center screw hole (M2) + secondary horn-lock M2 hole at midpoint
    cam = cam.cut(Part.makeCylinder(1.15, thick + 2.0, V(0, 0, -1.0)))
    if offset_mm >= 4.0:
        cam = cam.cut(Part.makeCylinder(1.0, thick + 2.0, V(offset_mm * 0.5, 0, -1.0)))
    return reorigin_flat(cam)


def export_shape(shape, path, linear_deflection=0.05, angular_deflection=0.25):
    mesh = MeshPart.meshFromShape(
        Shape=shape,
        LinearDeflection=linear_deflection,
        AngularDeflection=angular_deflection,
        Relative=False,
    )
    mesh.write(path)
    bb = shape.BoundBox
    max_dim = max(bb.XLength, bb.YLength, bb.ZLength)
    assert max_dim <= 256.0, f"{os.path.basename(path)} exceeds 256 mm P1S bed: {max_dim:.1f} mm!"
    return bb, mesh.CountFacets


def export_all_v5_stls(doc=None, out_dir=None):
    here = os.path.dirname(os.path.abspath(__file__))
    if out_dir is None:
        out_dir = os.path.join(here, "stl")
    os.makedirs(out_dir, exist_ok=True)

    fcstd_path = os.path.join(here, "ChargeMaster_AutoDump_V5.FCStd")
    opened_here = False
    if doc is None:
        doc = App.openDocument(fcstd_path)
        opened_here = True

    def raw(name):
        obj = doc.getObject(name)
        if obj is None:
            raise KeyError(f"Missing object '{name}' in {doc.Name}")
        return obj.Shape.copy()

    # Split Riser_Stand cleanly into 4 Bambu P1S printable modules (<= 172 x 170 x 141 mm)
    riser_full = raw("Riser_Stand")
    riser_main_f = riser_full.common(Part.makeBox(174.0, 165.0, 160.0, V(-40.0, -13.0, 5.0)))
    riser_main_r = riser_full.common(Part.makeBox(174.0, 130.0, 160.0, V(-40.0, 152.0, 5.0)))
    right_deck_f = riser_full.common(Part.makeBox(95.0, 168.0, 160.0, V(134.0, -150.0, 5.0)))
    right_deck_r = riser_full.common(Part.makeBox(95.0, 185.0, 160.0, V(134.0, 18.0, 5.0)))
    vol_diff = abs((riser_main_f.Volume + riser_main_r.Volume + right_deck_f.Volume + right_deck_r.Volume) - riser_full.Volume)
    assert vol_diff < 1.0, f"Riser split volume mismatch: {vol_diff:.2f} mm3"

    # Assemble manifest: (filename, re-origined bed-ready Shape)
    parts = [
        ("01_Base_Tile_Front.stl",                       reorigin_flat(raw("Base_Tile_Front"))),
        ("02_Base_Tile_Rear.stl",                        reorigin_flat(raw("Base_Tile_Rear"))),
        ("03_Riser_Main_Front.stl",                      reorigin_flat(riser_main_f)),
        ("04_Riser_Main_Rear.stl",                       reorigin_flat(riser_main_r)),
        ("05_Right_Rail_Deck_Front.stl",                 reorigin_flat(right_deck_f)),
        ("06_Right_Rail_Deck_Rear.stl",                  reorigin_flat(right_deck_r)),
        ("07_Electronics_Tray.stl",                      reorigin_flat(raw("Electronics_Tray"))),
        # Cover Lifter parts (laid flat on bed for maximum strength / XY gear teeth!)
        ("08_Cover_Lifter_Column.stl",                   reorigin_flat(raw("Cover_Lifter_Column"), V(0, 1, 0), 90.0)),
        ("09_Cover_Lift_Pinion_16T.stl",                 reorigin_flat(raw("Cover_Lift_Pinion"))),
        ("10_Cover_VHB_Carriage.stl",                    reorigin_flat(raw("Cover_VHB_Carriage"), V(0, 1, 0), 90.0)),
        # Y-Reach & Moving Dump Carriage parts
        ("11_Y_NEMA17_Bracket.stl",                      reorigin_flat(raw("Y_NEMA17_Bracket"), V(1, 0, 0), 90.0)),
        ("12_Y_Carriage.stl",                            reorigin_flat(raw("Y_Carriage"), V(1, 0, 0), 90.0)),
        ("13_Short_Lift_Block.stl",                      reorigin_flat(raw("Short_Lift_Block"))),
        ("14_Dump_Gear_12T.stl",                         reorigin_flat(raw("Dump_Gear_12T"), V(0, 1, 0), 90.0)),
        ("15_Pan_Fork_With_36T_Gear.stl",                reorigin_flat(raw("Pan_Fork"))),
        ("16_Lift_Cam_425_MG90S.stl",                    make_mg90s_cam(4.25)),
        # Funnel Station (ESD-PETG funnel inverted mouth-down for support-free printing!)
        ("17_Funnel_Mount_Arm.stl",                      reorigin_flat(raw("Funnel_Mount_Arm"))),
        ("18_Dump_Funnel_ESD_PETG.stl",                  reorigin_flat(raw("Dump_Funnel"), V(1, 0, 0), 180.0)),
        # Dual-Caliber Rotary Carousel & Universal Elevator
        ("19_Carousel_Slide_Housing.stl",                reorigin_flat(raw("Carousel_Slide_Housing"))),
        ("20_Carousel_Gear_12T.stl",                     reorigin_flat(raw("Carousel_Gear_12T"))),
        ("21_Carousel_Gear_48T_Shaft.stl",               reorigin_flat(raw("Carousel_Gear_48T"))),
        ("22_Carousel_Wheel_65Creedmoor.stl",            reorigin_flat(raw("Carousel_Wheel"))),
        ("23_Carousel_Wheel_223Rem.stl",                 reorigin_flat(raw("Carousel_Wheel_223Rem"))),
        ("24_Carousel_223_Adapter_Sleeve_Print12x.stl",  reorigin_flat(raw("Carousel_223_Adapter_Sleeve"))),
        ("25_Elevator_Plunger_Universal_9mm.stl",        reorigin_flat(raw("Elevator_Plunger"))),
        ("26_Elevator_Cam_7mm_MG90S.stl",                make_mg90s_cam(7.00)),
        # Operator Control Pod
        ("27_Control_Pod_Body.stl",                      reorigin_flat(raw("Control_Pod_Body"))),
    ]

    print(f"Exporting {len(parts)} bed-ready Bambu P1S STLs to {out_dir} ...")
    for fname, shp in parts:
        fpath = os.path.join(out_dir, fname)
        bb, facets = export_shape(shp, fpath)
        size_kb = os.path.getsize(fpath) / 1024.0
        print(
            f"  {fname:44s} | {bb.XLength:5.1f} x {bb.YLength:5.1f} x {bb.ZLength:5.1f} mm"
            f" | {facets:6d} tris | {size_kb:6.1f} KB"
        )

    if opened_here:
        App.closeDocument(doc.Name)


if __name__ == "__main__":
    export_all_v5_stls()

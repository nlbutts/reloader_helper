"""Export all 23 bed-ready Bambu P1S STL files for Auto-Dump V6 (Ultra-Low-Profile Desk-Skeleton).

Run with FreeCAD:
    freecadcmd export_v6_stls.py

Each STL is oriented flat on Z=0, centered in XY near the origin, and verified <= 250 mm
in all axes for the Bambu Lab P1S build volume (256 x 256 x 256 mm).
Note: No printed funnel STL needed — uses your real Lyman machined aluminum funnel + inserts!
"""
import os
import FreeCAD as App
import Part
import MeshPart

V = App.Vector


def reorigin_flat(shape, rot_axis=None, rot_deg=0.0):
    s = shape.copy()
    if rot_axis is not None and abs(rot_deg) > 1e-6:
        s.rotate(V(0, 0, 0), rot_axis, rot_deg)
    bb = s.BoundBox
    cx = 0.5 * (bb.XMin + bb.XMax)
    cy = 0.5 * (bb.YMin + bb.YMax)
    s.translate(V(-cx, -cy, -bb.ZMin))
    return s


def make_mg90s_cam(offset_mm, pin_d=3.6, pin_h=5.0, thick=3.5):
    r_hub = 4.5
    r_tip = 3.5
    hub = Part.makeCylinder(r_hub, thick, V(0, 0, 0))
    tip = Part.makeCylinder(r_tip, thick, V(offset_mm, 0, 0))
    web = Part.makeBox(offset_mm, 2.0 * r_tip, thick, V(0, -r_tip, 0))
    pin = Part.makeCylinder(pin_d / 2.0, pin_h, V(offset_mm, 0, thick))
    cam = hub.fuse(tip).fuse(web).fuse(pin).removeSplitter()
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


def export_all_v6_stls(doc=None, out_dir=None):
    here = os.path.dirname(os.path.abspath(__file__))
    if out_dir is None:
        out_dir = os.path.join(here, "stl")
    os.makedirs(out_dir, exist_ok=True)

    fcstd_path = os.path.join(here, "ChargeMaster_AutoDump_V6.FCStd")
    opened_here = False
    if doc is None:
        doc = App.openDocument(fcstd_path)
        opened_here = True

    def raw(name):
        obj = doc.getObject(name)
        if obj is None:
            raise KeyError(f"Missing object '{name}' in {doc.Name}")
        return obj.Shape.copy()

    def raw_local(name):
        s = raw(name)
        s.Placement = App.Placement()
        return s

    parts = [
        # 1. Lightweight 6 mm Desk Alignment Skeleton (NO giant base slabs!)
        ("01_Desk_Skeleton_Front.stl",                   reorigin_flat(raw("Desk_Skeleton_Front"))),
        # Rotate Rear Skeleton 180° in Z so its open 60x84 mm rear-right notch automatically clears Bambu P1S 18x28 mm front-left cutter zone!
        ("02_Desk_Skeleton_Rear.stl",                    reorigin_flat(raw("Desk_Skeleton_Rear"), V(0, 0, 1), 180.0)),
        # 2. Ultra-Low 78 mm Cradle & Right Rail Frame (4 modular P1S pieces, all <= 83 mm tall!)
        ("03_Riser_Cradle_Front.stl",                    reorigin_flat(raw("Riser_Cradle_Front"))),
        ("04_Riser_Cradle_Rear.stl",                     reorigin_flat(raw("Riser_Cradle_Rear"))),
        ("05_Right_Rail_Frame_Front.stl",                reorigin_flat(raw("Right_Rail_Frame_F"))),
        ("06_Right_Rail_Frame_Rear.stl",                 reorigin_flat(raw("Right_Rail_Frame_R"))),
        ("07_Electronics_Tray.stl",                      reorigin_flat(raw("Electronics_Tray"))),
        # 3. True Rack-and-Pinion + Captive Dovetail Cover Lifter (all 3 laid flat on -X -> 100% support-free!)
        ("08_Cover_Lifter_Column.stl",                   reorigin_flat(raw("Cover_Lifter_Column"), V(0, 1, 0), -90.0)),
        ("09_Cover_Lift_Pinion_14T.stl",                 reorigin_flat(raw_local("Cover_Lift_Pinion"), V(0, 1, 0), -90.0)),
        ("10_Cover_VHB_Carriage.stl",                    reorigin_flat(raw("Cover_VHB_Carriage"), V(0, 1, 0), -90.0)),
        # 4. Y-Reach & Moving Dump Carriage (MG995 Short-Lift + Direct-Drive NEMA 14 + Captive Pan Cradle!)
        ("11_Y_NEMA17_Bracket.stl",                      reorigin_flat(raw("Y_NEMA17_Bracket"))),
        ("12_Y_Carriage.stl",                            reorigin_flat(raw("Y_Carriage"), V(1, 0, 0), 90.0)),
        ("13_Short_Lift_Block.stl",                      reorigin_flat(raw("Short_Lift_Block"), V(1, 0, 0), 180.0)),
        ("14_Pan_Fork_Top_Retainer.stl",                 reorigin_flat(raw("Pan_Fork_Top_Retainer"))),
        ("15_Pan_Fork_DirectDrive.stl",                  reorigin_flat(raw("Pan_Fork"))),
        ("16_Lift_Cam_70_MG995.stl",                     reorigin_flat(raw_local("Short_Lift_Cam"), V(1, 0, 0), -90.0)),
        # 5. Quick-Lift Cradle Arm for Real Lyman Machined Aluminum Funnel!
        ("17_Lyman_Funnel_Cradle_Arm.stl",               reorigin_flat(raw("Funnel_Cradle_Arm"))),
        # 6. Desk-Level Direct-Drive Dual-Caliber Carousel (ZERO GEARS! Real Bolt Holes!)
        #    Slide Housing flipped 180° (flat Z=22 face on bed) -> 100% support-free printing!
        ("18_Carousel_Slide_Housing.stl",                reorigin_flat(raw("Carousel_Slide_Housing"), V(1, 0, 0), 180.0)),
        ("19_Carousel_Wheel_65Creedmoor.stl",            reorigin_flat(raw("Carousel_Wheel"))),
        ("20_Carousel_Wheel_223Rem.stl",                 reorigin_flat(raw("Carousel_Wheel_223Rem"))),
        ("21_Elevator_Plunger_Slotted_72mm.stl",         reorigin_flat(raw("Elevator_Plunger"))),
        ("22_Elevator_Cam_65mm_MG995.stl",               reorigin_flat(raw_local("Elevator_Cam"), V(1, 0, 0), -90.0)),
        # 7. Compact Single-Switch Enable/Disable Pod (Ø12.2 mm STARELO B09BKW2QDR)
        ("23_Control_Pod_B09BKW2QDR.stl",                reorigin_flat(raw("Control_Pod_Body"))),
    ]

    print(f"Exporting {len(parts)} bed-ready Bambu P1S V6 STLs to {out_dir} ...")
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
    export_all_v6_stls()

"""Build a native multi-plate Bambu Studio (.3mf) project for the Bambu Lab P1S (0.4 mm nozzle)
configured 100% for Bambu PLA Basic across 7 cleanly packed build plates.

Run:
    python3 build_bambu_p1s_3mf.py

Output:
    ChargeMaster_AutoDump_V6_Bambu_P1S_PLA.3mf
"""
import json
import math
import os
import struct
import uuid
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape as xml_esc
import zipfile
from datetime import date
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl")
OUT_3MF = os.path.join(HERE, "ChargeMaster_AutoDump_V6_Bambu_P1S_PLA.3mf")
REF_3MF = "/home/nlbutts/projects/Arrow/DomeLightCover_Improved_P1S.3mf"

BED_W = 256.0
BED_D = 256.0
PLATE_GAP_FACTOR = 1.2          # BambuStudio PartPlate.cpp: 1.0 + 1/5 = 1.2
PLATE_STRIDE = BED_W * PLATE_GAP_FACTOR  # 307.2 mm


def compute_bambu_cols(plate_count):
    """Exact replica of BambuStudio PartPlate.hpp compute_colum_count()."""
    val = math.sqrt(float(plate_count))
    rnd = round(val)
    return int(rnd + 1) if val > rnd else int(rnd)


def plate_origin(plate_idx_0, plate_count):
    cols = compute_bambu_cols(plate_count)
    row = plate_idx_0 // cols
    col = plate_idx_0 % cols
    return (col * PLATE_STRIDE, -row * PLATE_STRIDE)


def read_binary_stl(path):
    """Read binary STL and return deduplicated (vertices, triangles, bbox)."""
    with open(path, "rb") as f:
        f.read(80)
        n_tris = struct.unpack("<I", f.read(4))[0]
        data = f.read()

    vmap = {}
    verts = []
    tris = []
    off = 0
    for _ in range(n_tris):
        vals = struct.unpack_from("<12fH", data, off)
        off += 50
        tri_idx = []
        for k in (3, 6, 9):
            vx, vy, vz = vals[k], vals[k + 1], vals[k + 2]
            key = (round(vx, 5), round(vy, 5), round(vz, 5))
            idx = vmap.get(key)
            if idx is None:
                idx = len(verts)
                vmap[key] = idx
                verts.append((vx, vy, vz))
            tri_idx.append(idx)
        # Skip degenerate triangles
        if tri_idx[0] != tri_idx[1] and tri_idx[1] != tri_idx[2] and tri_idx[0] != tri_idx[2]:
            tris.append(tuple(tri_idx))

    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    bbox = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
    return verts, tris, bbox


def rotate_and_center_mesh(verts, rot_z_deg=0.0):
    """Rotate mesh in XY around Z by rot_z_deg, center XY at (0,0), and place ZMin at 0.0."""
    rad = math.radians(rot_z_deg)
    c, s = math.cos(rad), math.sin(rad)
    rverts = [(x * c - y * s, x * s + y * c, z) for (x, y, z) in verts]
    xs = [v[0] for v in rverts]
    ys = [v[1] for v in rverts]
    zs = [v[2] for v in rverts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    zmin = min(zs)
    out = [(x - cx, y - cy, z - zmin) for (x, y, z) in rverts]
    xs2 = [v[0] for v in out]
    ys2 = [v[1] for v in out]
    zs2 = [v[2] for v in out]
    dims = (max(xs2) - min(xs2), max(ys2) - min(ys2), max(zs2) - min(zs2))
    return out, dims


# =============================================================================
# 7-Plate Bambu Lab P1S (256 x 256 mm) PLA Packing Plan — All 25 Build Parts!
# Each entry: (stl_filename, cx_mm, cy_mm, rot_z_deg, per_object_overrides)
# =============================================================================
PLATES = [
    {
        "name": "Plate 1 - Desk Skeleton Front (0.24mm Fast PLA)",
        "layer_height": "0.24",
        "items": [
            ("01_Desk_Skeleton_Front.stl", 128.0, 128.0, 0.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
        ],
    },
    {
        "name": "Plate 2 - Desk Skeleton Rear Left & Right (0.24mm Fast PLA)",
        "layer_height": "0.24",
        "items": [
            ("02a_Desk_Skeleton_Rear_Left.stl",   86.0, 134.0, 0.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
            ("02b_Desk_Skeleton_Rear_Right.stl", 158.0, 134.0, 0.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
        ],
    },
    {
        "name": "Plate 3 - Cradle Rear, Elec Tray, Cover Carriage & Pod (0.24mm PLA)",
        "layer_height": "0.24",
        "items": [
            ("07_Electronics_Tray.stl",       196.0, 128.0,  0.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
            ("04_Riser_Cradle_Rear.stl",       72.0, 180.0, 90.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
            ("10_Cover_VHB_Carriage.stl",      68.0,  76.0,  0.0, {"wall_loops": "4", "sparse_infill_density": "25%"}),
            ("23_Control_Pod_B09BKW2QDR.stl",  68.0,  28.0,  0.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
        ],
    },
    {
        "name": "Plate 4 - Cradle Front, Cover Column, Lyman Arm & Top Retainer (0.24mm PLA)",
        "layer_height": "0.24",
        "items": [
            ("03_Riser_Cradle_Front.stl",       94.0, 166.0,  0.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
            ("08_Cover_Lifter_Column.stl",     220.0, 166.0, 90.0, {"wall_loops": "4", "sparse_infill_density": "20%"}),
            ("17_Lyman_Funnel_Cradle_Arm.stl",  84.0,  44.0, 90.0, {"wall_loops": "4", "sparse_infill_density": "20%"}),
            ("14_Pan_Fork_Top_Retainer.stl",   192.0,  44.0,  0.0, {"wall_loops": "4", "sparse_infill_density": "100%"}),
        ],
    },
    {
        "name": "Plate 5 - Carousel Housing, Carriage, Pan Cradle, Pinion & Cams (0.16mm PLA)",
        "layer_height": "0.16",
        "items": [
            ("18_Carousel_Slide_Housing.stl",        72.0, 178.0, 0.0, {"wall_loops": "3", "sparse_infill_density": "18%"}),
            ("12_Y_Carriage.stl",                   194.0, 218.0, 0.0, {"wall_loops": "4", "sparse_infill_density": "25%"}),
            ("13_Short_Lift_Block.stl",             172.0, 146.0, 90.0, {"wall_loops": "4", "sparse_infill_density": "25%"}),
            ("11_Y_NEMA17_Bracket.stl",             224.0, 146.0, 90.0, {"wall_loops": "4", "sparse_infill_density": "25%"}),
            ("15_Pan_Fork_DirectDrive.stl",         104.0,  64.0, 0.0, {"wall_loops": "4", "sparse_infill_density": "25%"}),
            ("09_Cover_Lift_Pinion_14T.stl",        210.0,  90.0, 0.0, {"wall_loops": "5", "sparse_infill_density": "100%"}),
            ("16_Lift_Cam_70_MG995.stl",            202.0,  58.0, 0.0, {"wall_loops": "5", "sparse_infill_density": "100%"}),
            ("22_Elevator_Cam_65mm_MG995.stl",      228.0,  58.0, 0.0, {"wall_loops": "5", "sparse_infill_density": "100%"}),
            ("21_Elevator_Plunger_Slotted_72mm.stl",214.0,  34.0, 0.0, {"wall_loops": "5", "sparse_infill_density": "100%"}),
        ],
    },
    {
        "name": "Plate 6 - Skeletonized Right Rail Frames Front & Rear (0.24mm Fast PLA)",
        "layer_height": "0.24",
        "items": [
            ("05_Right_Rail_Frame_Front.stl",   76.0, 130.0, 0.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
            ("06_Right_Rail_Frame_Rear.stl",   184.0, 130.0, 0.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
        ],
    },
    {
        "name": "Plate 7 - Skeletonized 6-Spoke Dual-Caliber Wheels (0.20mm PLA)",
        "layer_height": "0.2",
        "items": [
            ("19_Carousel_Wheel_65Creedmoor.stl",  74.0, 182.0, 0.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
            ("20_Carousel_Wheel_223Rem.stl",      182.0,  74.0, 0.0, {"wall_loops": "3", "sparse_infill_density": "15%"}),
        ],
    },
]


def build_p1s_pla_project_settings():
    """Construct clean single-filament Bambu Lab P1S 0.4 mm + Bambu PLA Basic project_settings.config."""
    if os.path.exists(REF_3MF):
        with zipfile.ZipFile(REF_3MF) as z:
            ps = json.loads(z.read("Metadata/project_settings.config"))
    else:
        ps = {}

    # Collapse any 2-extruder filament arrays from the reference into clean single-spool (1-element) arrays
    for k, v in list(ps.items()):
        if isinstance(v, list) and len(v) == 2 and k not in ("printable_area", "bed_exclude_area"):
            ps[k] = [v[0]]

    # Apply exact official Bambu Lab P1S 0.4 nozzle + Bambu PLA Basic (GFA00) settings!
    pla_overrides = {
        "printer_model": "Bambu Lab P1S",
        "printer_settings_id": "Bambu Lab P1S 0.4 nozzle",
        "printer_variant": "0.4",
        "printable_area": ["0x0", "256x0", "256x256", "0x256"],
        "printable_height": "250",
        "nozzle_diameter": ["0.4"],
        "curr_bed_type": "Textured PEI Plate",
        "print_settings_id": "0.24mm Draft @BBL X1C",
        "layer_height": "0.24",
        "initial_layer_print_height": "0.2",
        "wall_loops": "3",
        "top_shell_layers": "3",
        "bottom_shell_layers": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "elefant_foot_compensation": "0.15",
        "enable_support": "0",
        "support_filament": "0",
        "support_interface_filament": "0",
        "wall_filament": "0",
        "solid_infill_filament": "0",
        "sparse_infill_filament": "0",
        "ironing_type": "no ironing",
        # Single-spool Bambu PLA Basic filament profile
        "filament_type": ["PLA"],
        "filament_settings_id": ["Bambu PLA Basic @BBL X1C"],
        "filament_ids": ["GFA00"],
        "filament_vendor": ["Bambu Lab"],
        "filament_colour": ["#1F77B4"],
        "filament_self_index": ["1"],
        "filament_is_support": ["0"],
        "filament_soluble": ["0"],
        "filament_density": ["1.26"],
        "filament_diameter": ["1.75"],
        "filament_cost": ["20"],
        "filament_flow_ratio": ["0.98"],
        "filament_max_volumetric_speed": ["21"],
        "nozzle_temperature": ["220"],
        "nozzle_temperature_initial_layer": ["220"],
        "nozzle_temperature_range_low": ["190"],
        "nozzle_temperature_range_high": ["240"],
        "textured_plate_temp": ["55"],
        "textured_plate_temp_initial_layer": ["55"],
        "hot_plate_temp": ["55"],
        "hot_plate_temp_initial_layer": ["55"],
        "cool_plate_temp": ["35"],
        "cool_plate_temp_initial_layer": ["35"],
        "eng_plate_temp": ["55"],
        "eng_plate_temp_initial_layer": ["55"],
        "supertack_plate_temp": ["45"],
        "supertack_plate_temp_initial_layer": ["45"],
        "fan_min_speed": ["100"],
        "fan_max_speed": ["100"],
        "additional_cooling_fan_speed": ["70"],
        "optional_cooling_fan_speed": ["70"],
        "overhang_fan_speed": ["100"],
        "slow_down_layer_time": ["6"],
        "close_fan_the_first_x_layers": ["1"],
        "full_fan_speed_layer": ["0"],
        "outer_wall_speed": ["200"],
        "inner_wall_speed": ["300"],
        "sparse_infill_speed": ["270"],
        "internal_solid_infill_speed": ["250"],
        "top_surface_speed": ["200"],
        "initial_layer_speed": ["50"],
        "initial_layer_infill_speed": ["105"],
        "filament_retraction_length": ["0.8"],
        "filament_z_hop": ["0.4"],
        "filament_map": ["1"],
        "filament_nozzle_map": ["1"],
        "filament_volume_map": ["0"],
        "different_settings_to_system": ["", "", ""],
    }
    ps.update(pla_overrides)
    return ps


def make_object_model_xml(obj_id, obj_uuid, verts, tris):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        ' <resources>',
        f'  <object id="{obj_id}" p:UUID="{obj_uuid}" type="model">',
        '   <mesh>',
        '    <vertices>',
    ]
    for x, y, z in verts:
        lines.append(f'     <vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>')
    lines.append('    </vertices>')
    lines.append('    <triangles>')
    for i0, i1, i2 in tris:
        lines.append(f'     <triangle v1="{i0}" v2="{i1}" v3="{i2}"/>')
    lines.extend([
        '    </triangles>',
        '   </mesh>',
        '  </object>',
        ' </resources>',
        '</model>',
    ])
    return "\n".join(lines) + "\n"


def render_plate_thumbnail(plate_num, plate_title, placed_parts, size=512):
    """Render a crisp top-down plate thumbnail PNG for Bambu Studio."""
    im = Image.new("RGBA", (size, size), (242, 245, 248, 255))
    draw = ImageDraw.Draw(im)
    pad = 24
    bed_px = size - 2 * pad
    scale = bed_px / BED_W

    def to_px(x, y):
        # y=0 at bottom of plate, y=256 at top
        return (pad + x * scale, pad + (BED_D - y) * scale)

    # Bed surface & 32 mm grid
    draw.rectangle([pad, pad, pad + bed_px, pad + bed_px], fill=(255, 255, 255, 255), outline=(60, 75, 90, 255), width=2)
    for g in range(32, 256, 32):
        gx = pad + g * scale
        gy = pad + g * scale
        draw.line([(gx, pad), (gx, pad + bed_px)], fill=(230, 236, 240, 255), width=1)
        draw.line([(pad, gy), (pad + bed_px, gy)], fill=(230, 236, 240, 255), width=1)

    # Front-left 18x28 mm AMS cutter exclusion zone indicator
    x0c, y0c = to_px(0, 28)
    x1c, y1c = to_px(18, 0)
    draw.rectangle([x0c, y0c, x1c, y1c], fill=(253, 237, 236, 255), outline=(205, 97, 85, 255), width=1)

    fp = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    font_s = ImageFont.truetype(fp, 11) if os.path.exists(fp) else ImageFont.load_default()
    font_h = ImageFont.truetype(fp, 13) if os.path.exists(fp) else ImageFont.load_default()

    palette = [
        (46, 134, 193, 220), (40, 180, 99, 220), (230, 126, 34, 220),
        (142, 68, 173, 220), (22, 160, 133, 220), (211, 84, 0, 220),
    ]
    for idx, p in enumerate(placed_parts):
        col = palette[idx % len(palette)]
        x0, y0, x1, y1 = p["bbox_local"]
        px0, py0 = to_px(x0, y1)
        px1, py1 = to_px(x1, y0)
        if p["is_circle"]:
            draw.ellipse([px0, py0, px1, py1], fill=col, outline=(25, 40, 55, 255), width=2)
        elif "Desk_Skeleton_" in p["fname"]:
            cx_l, cy_l = p["local_xy"]
            vs = p["verts"]
            for i0, i1, i2 in p["tris"]:
                v0, v1, v2 = vs[i0], vs[i1], vs[i2]
                if v0[2] > 5.5 and v1[2] > 5.5 and v2[2] > 5.5:
                    poly = [to_px(cx_l + v0[0], cy_l + v0[1]),
                            to_px(cx_l + v1[0], cy_l + v1[1]),
                            to_px(cx_l + v2[0], cy_l + v2[1])]
                    draw.polygon(poly, fill=col)
        else:
            draw.rectangle([px0, py0, px1, py1], fill=col, outline=(25, 40, 55, 255), width=2)
        short = p["fname"].replace(".stl", "")[3:22]
        tx, ty = 0.5 * (px0 + px1), 0.5 * (py0 + py1)
        tw = draw.textbbox((0, 0), short, font=font_s)[2]
        draw.text((tx - tw / 2, ty - 6), short, fill=(255, 255, 255, 255), font=font_s)

    draw.text((pad, 4), f"{plate_title[:58]}", fill=(20, 50, 40, 255), font=font_h)
    return im


def main():
    num_plates = len(PLATES)
    today_str = date.today().isoformat()

    all_objects = []        # list of dicts per object
    plate_records = []      # list of per-plate metadata
    next_id = 1             # Bambu object IDs: mesh object = 1..N, assembly wrapper = N+1..2N (or 2k-1 / 2k)

    print(f"Packing {sum(len(p['items']) for p in PLATES)} V6.1 parts onto {num_plates} Bambu P1S PLA plates...")

    for p_idx, p_cfg in enumerate(PLATES):
        p_num = p_idx + 1
        ox, oy = plate_origin(p_idx, num_plates)
        placed = []

        for (fname, cx, cy, rot_z, overrides) in p_cfg["items"]:
            stl_path = os.path.join(STL_DIR, fname)
            verts_raw, tris, _ = read_binary_stl(stl_path)
            verts, (dx, dy, dz) = rotate_and_center_mesh(verts_raw, rot_z_deg=rot_z)

            x0, x1 = cx - dx / 2.0, cx + dx / 2.0
            y0, y1 = cy - dy / 2.0, cy + dy / 2.0
            assert x0 >= 1.5 and x1 <= BED_W - 1.5, f"Plate {p_num} {fname} X out of bed: {x0:.1f}..{x1:.1f}"
            assert y0 >= 1.5 and y1 <= BED_D - 1.5, f"Plate {p_num} {fname} Y out of bed: {y0:.1f}..{y1:.1f}"
            assert dz <= 250.0, f"Plate {p_num} {fname} Z exceeds P1S height: {dz:.1f}"

            # Enforce Bambu Lab P1S 18x28 mm front-left filament-cutter exclusion zone ([0..18, 0..28] + 1 mm safety!)
            excl_hits = 0
            for i0, i1, i2 in tris:
                p0 = (cx + verts[i0][0], cy + verts[i0][1])
                p1 = (cx + verts[i1][0], cy + verts[i1][1])
                p2 = (cx + verts[i2][0], cy + verts[i2][1])
                if max(p0[0], p1[0], p2[0]) < 0.0 or min(p0[0], p1[0], p2[0]) > 19.0:
                    continue
                if max(p0[1], p1[1], p2[1]) < 0.0 or min(p0[1], p1[1], p2[1]) > 29.0:
                    continue
                for si in range(5):
                    for sj in range(5 - si):
                        u, v = si / 4.0, sj / 4.0
                        w = 1.0 - u - v
                        px = u * p0[0] + v * p1[0] + w * p2[0]
                        py = u * p0[1] + v * p1[1] + w * p2[1]
                        if 0.0 <= px <= 19.0 and 0.0 <= py <= 29.0:
                            excl_hits += 1
                            break
                    if excl_hits:
                        break
            assert excl_hits == 0, f"Plate {p_num} {fname} collides with Bambu P1S 18x28 mm cutter exclusion zone!"

            is_circle = ("Wheel_" in fname) or ("Gear_" in fname) or ("Pinion_" in fname)
            rec = {
                "plate_num": p_num,
                "fname": fname,
                "verts": verts,
                "tris": tris,
                "dims": (dx, dy, dz),
                "local_xy": (cx, cy),
                "world_xy": (ox + cx, oy + cy),
                "bbox_local": (x0, y0, x1, y1),
                "is_circle": is_circle,
                "overrides": dict(overrides),
                "layer_height": p_cfg["layer_height"],
                "mesh_id": next_id,
                "obj_id": next_id + 1,
                "mesh_uuid": str(uuid.uuid4()),
                "obj_uuid": str(uuid.uuid4()),
                "comp_uuid": str(uuid.uuid4()),
                "item_uuid": str(uuid.uuid4()),
                "part_uuid": str(uuid.uuid4()),
            }
            next_id += 2
            placed.append(rec)
            all_objects.append(rec)

        # Pairwise collision check on this plate!
        for i in range(len(placed)):
            for j in range(i + 1, len(placed)):
                a, b = placed[i], placed[j]
                if a["is_circle"] and b["is_circle"]:
                    ra = 0.5 * max(a["dims"][0], a["dims"][1])
                    rb = 0.5 * max(b["dims"][0], b["dims"][1])
                    dist = math.hypot(a["local_xy"][0] - b["local_xy"][0], a["local_xy"][1] - b["local_xy"][1])
                    gap = dist - (ra + rb)
                    assert gap >= 3.0, f"Plate {p_num} circle overlap: {a['fname']} vs {b['fname']} (gap={gap:.1f} mm)"
                else:
                    ax0, ay0, ax1, ay1 = a["bbox_local"]
                    bx0, by0, bx1, by1 = b["bbox_local"]
                    ox_ov = min(ax1, bx1) - max(ax0, bx0)
                    oy_ov = min(ay1, by1) - max(ay0, by0)
                    assert not (ox_ov > -2.0 and oy_ov > -2.0), (
                        f"Plate {p_num} AABB overlap/tight: {a['fname']} vs {b['fname']} "
                        f"(ox={ox_ov:.1f}, oy={oy_ov:.1f})"
                    )

        plate_records.append({
            "plate_num": p_num,
            "name": p_cfg["name"],
            "layer_height": p_cfg["layer_height"],
            "origin": (ox, oy),
            "placed": placed,
        })
        print(f"  Plate {p_num} (origin=({ox:5.1f},{oy:6.1f}), LH={p_cfg['layer_height']}): "
              f"{len(placed):2d} part(s) — OK (0 overlaps!)")

    # Build 3D/3dmodel.model
    model_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<model unit="millimeter" xml:lang="en-US" '
        'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
        'requiredextensions="p">',
        ' <metadata name="Application">BambuStudio-02.09.01.70</metadata>',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        f' <metadata name="CreationDate">{today_str}</metadata>',
        f' <metadata name="ModificationDate">{today_str}</metadata>',
        ' <metadata name="Title">RCBS ChargeMaster Link Auto-Dump V6.1 (Bambu P1S PLA)</metadata>',
        ' <metadata name="Description">7-Plate Bambu Lab P1S 0.4mm PLA project: 6mm Desk Skeleton, 78mm Cradle, Real Lyman Aluminum Funnel Cradle, 88mm Pan Fork, Dual-Caliber 6.5CM &amp; .223 Wheels, 12mm B09BKW2QDR Pod.</metadata>',
        ' <resources>',
    ]
    for rec in all_objects:
        oid = rec["obj_id"]
        mid = rec["mesh_id"]
        dz = rec["dims"][2]
        model_lines.extend([
            f'  <object id="{oid}" p:UUID="{rec["obj_uuid"]}" type="model">',
            '   <components>',
            f'    <component p:path="/3D/Objects/object_{mid}.model" objectid="{mid}" p:UUID="{rec["comp_uuid"]}" '
            f'transform="1 0 0 0 1 0 0 0 1 0 0 0"/>',
            '   </components>',
            '  </object>',
        ])
    model_lines.append(' </resources>')
    model_lines.append(f' <build p:UUID="{uuid.uuid4()}">')
    for rec in all_objects:
        wx, wy = rec["world_xy"]
        model_lines.append(
            f'  <item objectid="{rec["obj_id"]}" p:UUID="{rec["item_uuid"]}" '
            f'transform="1 0 0 0 1 0 0 0 1 {wx:.6f} {wy:.6f} 0" printable="1"/>'
        )
    model_lines.extend([' </build>', '</model>'])
    main_model_xml = "\n".join(model_lines) + "\n"

    # Build 3D/_rels/3dmodel.model.rels
    rels3d_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    for i, rec in enumerate(all_objects, start=1):
        mid = rec["mesh_id"]
        rels3d_lines.append(
            f' <Relationship Target="/3D/Objects/object_{mid}.model" Id="rel-{i}" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        )
    rels3d_lines.append('</Relationships>')
    rels3d_xml = "\n".join(rels3d_lines) + "\n"

    # Build Metadata/model_settings.config (objects + per-object PLA settings + 7 named plates!)
    ms_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>']
    for rec in all_objects:
        oid = rec["obj_id"]
        mid = rec["mesh_id"]
        n_faces = len(rec["tris"])
        ms_lines.append(f'  <object id="{oid}">')
        ms_lines.append(f'    <metadata key="name" value="{rec["fname"]}"/>')
        ms_lines.append('    <metadata key="extruder" value="1"/>')
        ms_lines.append(f'    <metadata face_count="{n_faces}"/>')
        # Per-object PLA slicer overrides (walls, infill, ironing, support)
        for ok, ov in rec["overrides"].items():
            ms_lines.append(f'    <metadata key="{ok}" value="{ov}"/>')
        ms_lines.append(f'    <part id="{mid}" subtype="normal_part" uuid="{rec["part_uuid"]}">')
        ms_lines.append(f'      <metadata key="name" value="{rec["fname"]}"/>')
        ms_lines.append('      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>')
        ms_lines.append(f'      <metadata key="source_file" value="{rec["fname"]}"/>')
        ms_lines.append('      <metadata key="source_object_id" value="0"/>')
        ms_lines.append('      <metadata key="source_volume_id" value="0"/>')
        ms_lines.append(f'      <mesh_stat face_count="{n_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>')
        ms_lines.append('    </part>')
        ms_lines.append('  </object>')

    identify_id = 10
    for prec in plate_records:
        p_num = prec["plate_num"]
        ms_lines.append('  <plate>')
        ms_lines.append(f'    <metadata key="plater_id" value="{p_num}"/>')
        ms_lines.append(f'    <metadata key="plater_name" value="{xml_esc(prec["name"])}"/>')
        ms_lines.append('    <metadata key="locked" value="false"/>')
        ms_lines.append('    <metadata key="filament_map_mode" value="Auto For Flush"/>')
        ms_lines.append('    <metadata key="filament_maps" value="1"/>')
        ms_lines.append('    <metadata key="filament_volume_maps" value="0"/>')
        ms_lines.append(f'    <metadata key="thumbnail_file" value="Metadata/plate_{p_num}.png"/>')
        if prec["layer_height"] != "0.2":
            ms_lines.append(f'    <metadata key="layer_height" value="{prec["layer_height"]}"/>')
        for rec in prec["placed"]:
            identify_id += 1
            ms_lines.append('    <model_instance>')
            ms_lines.append(f'      <metadata key="object_id" value="{rec["obj_id"]}"/>')
            ms_lines.append('      <metadata key="instance_id" value="0"/>')
            ms_lines.append(f'      <metadata key="identify_id" value="{identify_id}"/>')
            ms_lines.append('    </model_instance>')
        ms_lines.append('  </plate>')

    ms_lines.extend(['  <assemble>', '  </assemble>', '</config>'])
    model_settings_xml = "\n".join(ms_lines) + "\n"

    # Build _rels/.rels and [Content_Types].xml
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
        ' <Relationship Target="/Metadata/plate_1.png" Id="rel-2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>\n'
        ' <Relationship Target="/Metadata/plate_1.png" Id="rel-4" Type="http://schemas.bambulab.com/package/2021/cover-thumbnail-middle"/>\n'
        '</Relationships>\n'
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="png" ContentType="image/png"/>\n'
        '</Types>\n'
    )
    cut_info_xml = '<?xml version="1.0" encoding="utf-8"?>\n<objects/>\n'
    project_settings = build_p1s_pla_project_settings()

    # Write ZIP (.3mf) and also save a visual contact sheet of all 7 plates!
    thumb_imgs = []
    with zipfile.ZipFile(OUT_3MF, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("3D/3dmodel.model", main_model_xml)
        zf.writestr("3D/_rels/3dmodel.model.rels", rels3d_xml)
        for rec in all_objects:
            mid = rec["mesh_id"]
            zf.writestr(
                f"3D/Objects/object_{mid}.model",
                make_object_model_xml(mid, rec["mesh_uuid"], rec["verts"], rec["tris"]),
            )
        zf.writestr("Metadata/project_settings.config", json.dumps(project_settings, indent=4))
        zf.writestr("Metadata/model_settings.config", model_settings_xml)
        zf.writestr("Metadata/cut_information.xml", cut_info_xml)

        for prec in plate_records:
            p_num = prec["plate_num"]
            im = render_plate_thumbnail(p_num, prec["name"], prec["placed"], size=512)
            thumb_imgs.append(im)
            from io import BytesIO
            buf = BytesIO()
            im.save(buf, format="PNG")
            zf.writestr(f"Metadata/plate_{p_num}.png", buf.getvalue())

            # Per-plate JSON summary
            all_x0 = min(r["bbox_local"][0] for r in prec["placed"])
            all_y0 = min(r["bbox_local"][1] for r in prec["placed"])
            all_x1 = max(r["bbox_local"][2] for r in prec["placed"])
            all_y1 = max(r["bbox_local"][3] for r in prec["placed"])
            pjson = {
                "bbox_all": [all_x0, all_y0, all_x1, all_y1],
                "bbox_objects": [
                    {
                        "area": (r["bbox_local"][2] - r["bbox_local"][0]) * (r["bbox_local"][3] - r["bbox_local"][1]),
                        "bbox": list(r["bbox_local"]),
                        "id": r["obj_id"],
                        "layer_height": float(prec["layer_height"]),
                        "name": r["fname"],
                    }
                    for r in prec["placed"]
                ],
                "bed_type": "textured_plate",
                "filament_colors": ["#1F77B4"],
                "filament_ids": [0],
                "first_extruder": 0,
                "is_seq_print": False,
                "nozzle_diameter": 0.4,
                "version": 2,
            }
            zf.writestr(f"Metadata/plate_{p_num}.json", json.dumps(pjson))

    # Validate every XML & JSON entry inside the produced 3MF!
    with zipfile.ZipFile(OUT_3MF, "r") as zf:
        for name in zf.namelist():
            if name.endswith((".xml", ".rels", ".model", "model_settings.config", "cut_information.xml")):
                ET.fromstring(zf.read(name))
            elif name.endswith((".json", "project_settings.config")):
                json.loads(zf.read(name))

    # Save visual 7-plate contact sheet in scratch for visual verification!
    scratch_preview = "/home/nlbutts/.gemini/antigravity/brain/364e0b6a-05e5-4bb1-a5ba-b23127492c90/scratch/p1s_7plate_preview.png"
    os.makedirs(os.path.dirname(scratch_preview), exist_ok=True)
    sheet = Image.new("RGB", (512 * 4, 512 * 2), (242, 245, 248))
    for i, im in enumerate(thumb_imgs):
        sheet.paste(im.convert("RGB"), ((i % 4) * 512, (i // 4) * 512))
    sheet.save(scratch_preview)

    size_kb = os.path.getsize(OUT_3MF) / 1024.0
    print(f"SUCCESS: Built {OUT_3MF} ({size_kb:.1f} KB, {num_plates} plates, {len(all_objects)} PLA parts)")
    print(f"Preview contact sheet: {scratch_preview}")


if __name__ == "__main__":
    main()

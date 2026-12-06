# RCBS ChargeMaster Link — Auto-Dump V6.0 (Low-Profile Desk-Skeleton + Lyman Aluminum Funnel)

![Auto-Dump V6.0 12-Stage Cycle Animation](ChargeMaster_AutoDump_V6_Animation.gif)

An automated, zero-modification electro-mechanical pan dumper and 12-station dual-caliber (**6.5mm Creedmoor + .223 Remington**) rotary brass carousel for the **RCBS ChargeMaster Link**, calibrated directly from real Digi-Key ruler measurements of the **RCBS 88 × 60.5 × 17.5 mm double-spout pan** and **Lyman machined aluminum funnel (`Ø58.8 × 58 mm`) + anodized `.25/6.5mm` & `.22` inserts**.

## Key V6.0 Highlights

- **NO Heavy Solid Base Slabs — Desk = `Z = 0.0`:** Everything rests directly on your desk, locked in exact XY registration by a lightweight **`6 mm` tall 2-piece Desk Alignment Skeleton** (`~65 g` PETG total, `0.25 mm` keyed slip sockets).
- **Low-Profile Modular Height (All Parts Fit Easily on Bambu P1S `256 × 256 × 256 mm`):**
  - ChargeMaster Link Cradle (`Riser_Cradle_Front/Rear`): **`78 mm` tall** (still houses the slide-out `SKR Mini E3 V3.0 + RPi + Waveshare HAT` tray underneath with `27.4 mm` open airflow headroom).
  - Raised Right Linear Rail Frame (`Right_Rail_Frame_Front/Rear`): **`112 mm` deck (`117 mm` incl. molded `5 mm` `KP08` pads)** — places the `SCS8UU` linear blocks right at ChargeMaster platen level (`Z = 143 mm`) so the `Y_Carriage` is a simple `6 mm` flat sled and the **NEMA 14 motor drives straight horizontally into the powder pan** (zero tall tower, zero vertical drop strut!).
  - Compact Cover Lifter Column: **`158 mm` long × `30 mm` tall** laid flat on the bed (`100%` support-free, bolted via `4× M4` heat-set inserts to `Riser_Cradle_Front` Left Wing; true `m = 1.5 mm` `14T` involute pinion + `20T` rack + captive `45°` dovetail & rear anti-skip wall; `+60 mm` VHB lift clears the lifted pan by `19.9 mm`).
  - Desk-Level Direct-Drive Carousel Housing: **`23 mm` tall** sitting directly on the desk (`Z = 0..23 mm`, prints upside-down **100% support-free** with real bolted NEMA 14, full-size `MG995` + captive M3 nut pockets, and Hall sensor mounts — zero carousel gears!).
  - **Skeletonized PLA-Optimized Architecture (`-38%` Filament, `-44%` Print Time!):** Open top-deck chimney windows on `Riser_Cradle_Front/Rear`, hollow `45°`-peaked truss piers + diagonal arch braces + open deck bays on `Right_Rail_Frame_Front/Rear`, 6-spoke open-sector carousel wheels (`-45%` inertia), `45°`-trussed funnel arm, ventilated electronics tray, and tuned `0.24 mm` / `0.20 mm` / `0.16 mm` Bambu P1S PLA Basic profiles (`~1.04 kg` total for all 23 parts incl. both caliber wheels, **`~957 g`** for a single-caliber build — fits on **1 spool**, `~16.6 h` total across 7 support-free plates!).
- **Real Lyman Machined Aluminum Funnel + Anodized Inserts:** Drops directly into `17_Lyman_Funnel_Cradle_Arm` (bolted flush to `Riser_Cradle_Front` via `4× M4` counterbored bolts into `Ø5.6 × 8.5 mm` M4 heat-set inserts, indexing the embossed `Lyman` side tab) — **zero static cling, zero ESD-PETG filament needed**, and 5-second vertical lift-out to swap `.25/6.5mm` ↔ `.22` inserts.
- **Calibrated for Your Real RCBS Pan (`88.0 × 60.5 × 17.5 mm`):** Two-tine `Pan_Fork` (`58 mm` inner tine gap) clears the `Ø53.5 mm` platen by `2.7 mm`, slides cleanly under both `±X` spout wings (`3.7 mm` vertical clearance on insert), and sweeps `0°..170°` with `≥ 11.0 mm` pan clearance above the Lyman aluminum funnel.
- **Compact Single-Switch Enable/Disable Pod (`STARELO B09BKW2QDR`, `Ø12 mm` Blue-LED Switch):** Slim `28 × 32 × 32 mm` pod (`Ø12.2 mm` `M12 × 0.75` hole, `26 mm` depth) — **no separate E-Stop**, clearing the rotating `Ø138 mm` carousel wheel by **`+6.70 mm`**! Wire its `2× Blue` NO contacts to Pi `GPIO 17 / GND` as your Enable/Disable (Run/Pause) switch (works seamlessly with either the latching `B09BKW2QDR` or a 12 mm momentary switch toggled in software) and power its `Red/Black` **12 V** Blue ring LED from `+12 V` (not 3.3 V GPIO).

---

## What's in This Repository

Clone this repo and you can slice and print immediately:

| File / Folder | Description |
|---|---|
| `ChargeMaster_AutoDump_V6_Bambu_P1S_PLA.3mf` | **One-click Bambu Studio project** (`Bambu Lab P1S 0.4 nozzle`, **Bambu PLA Basic**, 7 pre-arranged build plates covering all 23 parts with zero supports and per-object wall/infill/ironing overrides baked in!). |
| `stl/` (`01_`–`23_`, 23 files) | Ready-to-print Bambu P1S STLs (`<= 250 mm` XY, **max Z height `117 mm`!**), oriented flat on `Z = 0` for support-free PLA printing, including raised rail frames, simplified side-by-side carriage & inverted `Short_Lift_Block`, direct-drive captive pan cradle + bolt-on top retainer, direct-drive dual-caliber wheels, `MG995` cams, and `B09BKW2QDR` control pod. |
| `ChargeMaster_AutoDump_V6.FCStd` | Complete **Auto-Dump V6** FreeCAD 1.0 assembly (59/59 carriage/rail/kinematic/bolt checks + 85+ carousel & snap-base checks verified `0.0000 mm³`). |
| `RCBS_ChargeMaster_Link.FCStd` | Stock RCBS ChargeMaster Link reference CAD updated with the ruler-measured `88.0 × 60.5 × 17.5 mm` stainless pan. |
| `ChargeMaster_AutoDump_V6_Build_Guide.pdf` | Complete **13-page illustrated Bambu P1S Build Manual (Rev 6.5)** with sourced BOM, M3/M4 heat-set insert map (`F1–F10`), 7-plate PLA plan, zero-collision wire routing, wiring diagram, Klipper `printer.cfg`, Python 2-stage lift snippet, and commissioning checklist. |
| `ChargeMaster_AutoDump_V6_Animation.mp4` / `.gif` | Full 12-stage animated cycle with live 6-axis HUD. |
| `V5_CoverLift_And_PanLift_Explainer.png` | Visual cutaway explainer of the rack-and-pinion VHB cover lifter (`Motor 2`) and the self-locking `MG90S` Scotch-yoke pan lift (`Motor 3`). |
| `build_chargemaster_link.py` / `build_autodump_v6.py` / `export_v6_stls.py` / `build_bambu_p1s_3mf.py` / `animate_autodump_v6.py` | Parametric FreeCAD Python scripts to rebuild both `.FCStd` files, re-export all 24 bed-ready STLs, rebuild the 7-plate Bambu P1S PLA `.3mf`, and play/render the animation. |

---

## Hardware Architecture (Rev 6.0)

- **Controller & Host:** Raspberry Pi 4/5 + Waveshare 16-Ch PCA9685 Servo HAT (`I²C 0x40`, 6–12 V VIN max) + **BIGTREETECH SKR Mini E3 V3.0** running Klipper (`kinematics: none` + `[manual_stepper]`).
- **Actuators (4 Silent `TMC2209` Steppers + 2 Full-Size `MG995` High-Torque Servos):**
  - **Motor 1 (Y-Reach, `SKR YM` + `Y-DIAG`):** `STEPPERONLINE 17HE15-1504S` NEMA 17 (`4× M3` in `Y_NEMA17_Bracket`, bolted via `4× M4` heat-set inserts) + uncut **NUIBBYED `B0BK4JMM2K` 300 mm linear kit** on raised `112 mm` `Right_Rail_Frame` (`4× SK8` + `2× KP08` bolted via `12× M4` heat-set inserts + M4 washers; `2× SCS8UU` bolted via `8× M4` & `T8` nut via `4× M3` heat-set inserts in low-profile `Y_Carriage`).
  - **Motor 2 (VHB Cover Lifter, `SKR ZAM` + `Z-DIAG`):** `STEPPERONLINE 17HE15-1504S` NEMA 17 (`4× M3` counterbored holes in `Cover_Lifter_Column`, bolted to `Riser_Cradle_Front` Left Wing via `4× M4` heat-set inserts) + true `m = 1.5 mm` `20°` involute `14T` pinion (`PCD = 21 mm`, keyed D-hub + M3 set-screw insert) driving a real `20T` vertical rack captured between a front `45°` dovetail rail and rear anti-skip guide wall (`+60 mm` lift).
  - **Motor 3 (Pan Short-Lift, `HAT CH 0`):** Full-size **`MG995`** bolted to `Y_Carriage`'s rear-right bulkhead (`4× M3` heat-set inserts @ `49.5 × 10 mm`) + `7.0 mm` `25T` Scotch-yoke cam (`Ø4.0 mm` pin) driving `Short_Lift_Block` (`0..+14.0 mm` programmable lift: **`+5.5 mm`** at scale pickup clears platen & stays `+5.68 mm` clear of dispense tube; **`+14.0 mm`** at dump clears Lyman funnel across `0°..170°`).
  - **Motor 4 (170° Pan Dump, `SKR EM` + `E0-DIAG`):** **Straight Horizontal 1:1 Direct-Drive** `YEJMKJ 0.9°` NEMA 14 Round (`2×` counterbored M3 @ `43.84 mm` in `Short_Lift_Block`, ZERO dump gears, ZERO vertical drop strut!) coupled straight across `12 mm` via keyed D-shaft hub + M3 heat-set set-screw directly into the **Captive Dual C-Channel Pan Cradle** (`Pan_Fork` + `4× M3` bolt-on `Pan_Fork_Top_Retainer` locking the pan across `0°..170°`).
  - **Motor 5 (12-Station Carousel, `SKR XM`):** **1:1 Direct-Drive** `YEJMKJ 0.9°` NEMA 14 Round bolted via `2×` counterbored M3 screws (`43.84 mm` spacing) into closed-bottom dual-caliber wheels (zero sliding friction, zero gears, D-shaft keyed hub + captive M3 set-screw nut slot) + **HiLetgo `3144E` Hall sensor (`B01NBE2XIR`)** (`1.25 mm` thin-roof pocket over `Deryun Ø4×2 mm` magnet `B081JVR49B`).
  - **Motor 6 (Case Elevator, `HAT CH 1`):** Full-size **`MG995`** high-torque metal-gear servo bolted to an external rear `5 mm` bulkhead (`4×` M3 bolts @ `49.5 × 10 mm` + `4×` molded captive M3 hex-nut pockets, 100% open rear screwdriver access) + `6.5 mm` `25T` eccentric cam (`Ø4.0 mm` drive pin) + universal `Ø7.2 mm` slotted Scotch-yoke plunger (`+8.0 mm` lift for 6.5 CM into `.25/6.5mm` insert; `+12.0 mm` lift for `.223` into `.22` insert).
- **Hardware & Fasteners (M3 & M4 ONLY — Zero M2, Zero M5!):** Standard brass heat-set inserts (**M4** `Ø5.6 × 8.5 mm` for `SK8`, `KP08` w/ M4 washers, `Y_NEMA17_Bracket`, `Funnel_Cradle_Arm`, and `Cover_Lifter_Column`; **M3** `Ø4.2 × 6.0 mm` for `T8` nut, `MG995` short-lift, `Pan_Fork` D-hub set-screw, top pan retainer, and `Cover_Lift_Pinion` D-hub set-screw), plus snap-together dovetails & PLA `45°` V-bead cantilever snap-clips uniting the desk skeleton, all 4 cradles, carousel housing, and start pod!

---

## Regenerating CAD & STLs

Requires **FreeCAD 1.0+**:

```bash
freecadcmd build_chargemaster_link.py
freecadcmd build_autodump_v6.py
freecadcmd export_v6_stls.py
```

---

## Safety Reminders

- **12 V Max for Waveshare Servo HAT:** Feed a single **12 V 6 A PSU** (with a 5 V USB-C buck converter for the Raspberry Pi). Cap the NEMA 14 pancake run current at **`0.40 A`** so the motors stay cool against PLA parts.
- **Verified SKR Mini E3 V3.0 Stepper Pinout:** Per BTT's official schematic (`SCH.pdf`), headers are wired **`2B–2A–1A–1B`** (Pins 1–2 = Coil 2, Pins 3–4 = Coil 1). Always verify coil continuity with a multimeter before powering on.
- **Smokeless Powder Safety:** Complete dry-run commissioning plus 100 supervised live cycles before unattended operation. See `ChargeMaster_AutoDump_V6_Build_Guide.pdf` for the full checklist.

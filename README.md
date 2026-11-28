# RCBS ChargeMaster Link — Auto-Dump V5.2 (Dual-Caliber 6.5mm Creedmoor + .223 Rem)

![Auto-Dump V5.2 12-Stage Cycle Animation](ChargeMaster_AutoDump_V5_Animation.gif)

An automated, zero-modification electro-mechanical pan dumper and 12-station rotary brass carousel for the **RCBS ChargeMaster Link**, engineered to print on a **Bambu P1S (`256 × 256 × 256 mm`)** with **zero heat-set inserts** and **zero funnel/plunger readjustment** between **6.5mm Creedmoor** and **.223 Remington**.

## What's in This Repository

Clone this repository and you can slice and print immediately — all 27 Bambu P1S-ready STL files, the FreeCAD assembly files, the parametric rebuild scripts, and the illustrated build guide are included:

| File / Folder | Description |
|---|---|
| `stl/` (`01_`–`27_`, 27 files) | Ready-to-print Bambu P1S STLs (`<= 250 mm`, flat on `Z = 0`), including both quick-swap wheels (`22_Carousel_Wheel_65Creedmoor.stl` & `23_Carousel_Wheel_223Rem.stl`), drop-in `.223` sleeves (`24_`), ESD-PETG funnel (`18_`), universal `Ø9.0 mm` plunger (`25_`), and both `MG90S` eccentric cams (`16_`, `26_`). |
| `ChargeMaster_AutoDump_V5.FCStd` | Complete **Auto-Dump V5.2** FreeCAD 1.0 assembly (6.5 CM + .223 Rem, 3D wire routing, slide-out SKR+RPi tray). |
| `RCBS_ChargeMaster_Link.FCStd` | Accurate stock RCBS ChargeMaster Link reference model. |
| `ChargeMaster_AutoDump_V5_Build_Guide.pdf` | Complete **13-page illustrated Bambu P1S Build Manual (Rev 5.2)** covering the sourced BOM, zero-insert fastener map (`F1–F9`), 6-plate P1S print layout, physical wire routing, verified SKR wiring diagram, ready-to-flash Klipper `printer.cfg`, Python control snippet, and commissioning checklist. |
| `V5_CoverLift_And_PanLift_Explainer.png` | Visual cutaway explainer of the rack-and-pinion VHB cover lifter (`Motor 2`) and the self-locking `MG90S` Scotch-yoke pan lift (`Motor 3`). |
| `ChargeMaster_AutoDump_V5_Animation.mp4` / `.gif` | Full 12-stage animated cycle of Auto-Dump V5.2 with live 6-axis telemetry HUD (`animate_autodump_v5.py`). |
| `build_chargemaster_link.py` / `build_autodump_v5.py` / `export_v5_stls.py` / `animate_autodump_v5.py` | Parametric FreeCAD Python scripts to rebuild both `.FCStd` files, re-export all 27 bed-ready STLs, and play/render the animation. |

---

## Hardware Architecture (Rev 5.2)

- **Dual-Caliber Support (`6.5mm Creedmoor` + `.223 Remington`):**
  - **Universal `Ø9.0 mm` Case Elevator Plunger** (`Ø9.8 mm` guide bore) fits cleanly inside both `Ø12.6 mm` (6.5 CM) and `Ø10.2 mm` (.223 Rem) pockets.
  - **Raised Flared ESD-PETG Drop-Nozzle (`Z = 86–99 mm`, `Ø12.0 → Ø8.4 mm`)**:
    - `6.5mm Creedmoor` (`48.77 mm`): `3.90 mm` rotating clearance → seats **`10.8 mm` inside** when raised `+14 mm`.
    - `.223 Remington` (`44.70 mm`): `7.79 mm` rotating clearance → seats **`6.7 mm` inside** when raised `+14 mm`.
  - **10-Second Caliber Changeover:** Swap lift-off `Carousel_Wheel` (`Ø12.6 mm`) ↔ `Carousel_Wheel_223Rem` (`Ø10.2 mm`), or drop 12× printed `Carousel_223_Adapter_Sleeve` (`Ø12.5 OD / Ø10.2 ID`) into the 6.5 CM wheel.
- **Controller & Host:** Raspberry Pi 4/5 + Waveshare 16-Ch PCA9685 Servo HAT (`I²C 0x40`, 6–12 V VIN) + **BIGTREETECH SKR Mini E3 V3.0** running Klipper (`kinematics: none` + `[manual_stepper]`).
- **Actuators (4 Silent `TMC2209` Steppers + 2 `MG90S` Micro Servos):**
  - **Motor 1 (Y-Reach, `SKR YM` + `Y-DIAG`):** `STEPPERONLINE 17HE15-1504S` NEMA 17 driving an uncut **NUIBBYED `B0BK4JMM2K` 300 mm linear kit** (`2× Ø8×300 mm` rods, `T8×300` leadscrew, `4× SK8`, `2× SCS8UU` + 2 spares, `2× KP08`).
  - **Motor 2 (VHB Cover Lifter, `SKR ZAM` + `Z-DIAG`):** `STEPPERONLINE 17HE15-1504S` NEMA 17 with `Ø24 mm` 16T rack-and-pinion.
  - **Motor 3 (Pan Short-Lift, `HAT CH 0`):** `MG90S` micro servo + `4.25 mm` self-locking Scotch-yoke cam (`+8.5 mm` lift, 26× torque margin).
  - **Motor 4 (170° Pan Dump, `SKR EM` + `E0-DIAG`):** Flat `YEJMKJ 0.9°` NEMA 14 Round Pancake + printed 3:1 (`12T→36T`) spur gears + `608ZZ` hub bearing + `0.0°` hard rest-stop.
  - **Motor 5 (12-Station Carousel, `SKR XM`):** Flat `YEJMKJ 0.9°` NEMA 14 Round Pancake + printed 4:1 (`12T→48T`) spur gears + `608ZZ` + **HiLetgo `3144E` Hall sensor (`B01NBE2XIR`)** on `X-STOP (PC0)` (`^!PC0`, active-LOW).
  - **Motor 6 (+14 mm Case Elevator, `HAT CH 1`):** `MG90S` micro servo + `7.0 mm` eccentric cam tucked inside the carousel housing (70× torque margin).
- **Zero Heat-Set Inserts Required:** Uses standard M3/M4/M5 bolts & hex nuts, factory threads on motors and `SCS8UU` blocks, drop-in M3 captive hex-nut slots on printed gear hubs, and direct PETG pilot holes for PCBs and `MG90S` servos.

---

## Regenerating the FreeCAD Models & STLs

Requires **FreeCAD 1.0+** (`freecadcmd` or FreeCAD GUI):

```bash
# 1. Regenerate the stock RCBS ChargeMaster Link reference model
freecadcmd build_chargemaster_link.py

# 2. Regenerate the complete Auto-Dump V5.2 assembly (ChargeMaster_AutoDump_V5.FCStd)
freecadcmd build_autodump_v5.py

# 3. Re-export all 27 bed-ready Bambu P1S STLs into stl/
freecadcmd export_v5_stls.py
```

### Exporting the `.223 Remington` Wheel or Drop-In Sleeves
Open `ChargeMaster_AutoDump_V5.FCStd` in FreeCAD:
- The `6.5mm Creedmoor` wheel (`Carousel_Wheel`, `Ø12.6 mm` pockets) is visible by default under `Carousel_Wheel_Group`.
- Expand the hidden group `Carousel_Wheel_223_Alt` to toggle visibility or export STLs for:
  - `Carousel_Wheel_223Rem` (`Ø10.2 mm` pockets), and
  - `Carousel_223_Adapter_Sleeve` (`Ø12.5 OD / Ø10.2 ID × 26 mm`, print 12×).

---

## Safety Reminders

- **12 V Max for Waveshare Servo HAT:** Power the system from a single **12 V 6 A PSU**. Tap the Raspberry Pi's 5 V USB-C buck converter *before* the Red NC E-Stop so hitting E-Stop kills all motion power without corrupting the Pi's SD card.
- **Verified SKR Mini E3 V3.0 Stepper Pinout:** Per BTT's official schematic (`SCH.pdf`), motor headers are wired **`2B–2A–1A–1B`** (Pins 1–2 = Coil 2, Pins 3–4 = Coil 1). Always verify coil continuity with a multimeter before powering on.
- **Smokeless Powder Safety:** Print `Dump_Funnel` in **ESD-PETG** and complete dry-run commissioning plus 100 supervised live cycles before unattended operation. See `ChargeMaster_AutoDump_V5_Build_Guide.pdf` for the full commissioning checklist.

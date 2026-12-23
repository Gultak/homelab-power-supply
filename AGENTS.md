# homelab-power-supply — Agent Instructions

Rack power distribution board (54 V / 12 V / 5 V) for a 3D-printed 1U 10" rack case.

## Repository Layout
- Root: KiCad 9 board (`rack-power-board.kicad_pcb`, `.kicad_pro`, `.kicad_dru`), gerbers zip, `README.md`, `BOM.md`, `digikey-bom.csv`.
- `build.py` / `post.py`: generates the PCB via `pcbnew` and fills zones + runs JLCPCB DRC.
- `tools/bom_data.py` & `tools/gen_bom.py`: source parts list and generator for `BOM.md` and `digikey-bom.csv` (never edit `BOM.md` or the CSV by hand).
- `tools/export.sh`: renders fixed-name `docs/top.png`, `docs/bottom.png`, `docs/3d_top.png`, `docs/3d_bottom.png`, 3D model `docs/rack-power-board.glb`, assembly PDF, and gerbers zip.
- `tools/agent-tools/`: git submodule (`Gultak/agent-tools`) providing `pcbtools/{boardkit,post,export,render,pcb2glb,boardsig,dru}.py`, `models3d/`, and `bom/bomgen.py`.

## Environment & Build Workflow
- Always invoke **`/usr/bin/python3`** (system Python, where `pcbnew` lives — not pyenv/venv).
- Ubuntu 24.04 sandbox setup: `git submodule update --init --recursive && bash tools/agent-tools/env/setup-kicad9.sh` (wired in `.agents/environment.json`).
- Standard build & verification cycle:
  ```bash
  /usr/bin/python3 build.py          # writes rack-power-board.kicad_pcb (no zone fill)
  /usr/bin/python3 post.py           # fills zones + JLCPCB DRC -> docs/drc-report.txt
  bash tools/export.sh               # renders docs/{top,bottom,3d_top,3d_bottom}.png, docs/rack-power-board.glb, PDF, gerbers zip
  /usr/bin/python3 tools/gen_bom.py  # regenerates BOM.md + digikey-bom.csv from tools/bom_data.py
  ```
- **DRC target:** 0 electrical violations, 0 unconnected. Remaining acceptable notices are library footprint silkscreen overlaps/edge notices and TP1–TP5 silk circles (0.14 mm vs 0.15 mm rule; library footprints are kept unmodified).
- **Refactor verification:** Compare boards by content (never raw `.kicad_pcb` diffs):
  ```bash
  /usr/bin/python3 tools/agent-tools/pcbtools/boardsig.py old.kicad_pcb rack-power-board.kicad_pcb
  ```
- **Sync rule:** Keep `README.md`, `BOM.md`, `digikey-bom.csv`, and this file in sync with every board or parts change. Keep fixed render filenames (`docs/top.png`, `docs/bottom.png`, `docs/3d_top.png`, `docs/3d_bottom.png`).
- **Submodule rule:** Changes to `tools/agent-tools` are made and pushed in `Gultak/agent-tools` first, then bumped here (`git -C tools/agent-tools pull origin main && git add tools/agent-tools`).

## Board Specification (Rev C)
- **Dimensions & stackup:** 83.2 × 80 mm, 2 layers, 2 oz copper, 1.6 mm, 1.5 mm corner fillets. Four M3 mounting holes at `(4, 4)`, `(79.2, 4)`, `(4, 75.5)`, `(79.2, 75.5)` with 4.5 mm radius (9 mm Ø) copper keep-outs.
- **Inputs (no input fuses; PSUs have internal protection):**
  - `J1` (54 V from Mean Well LOP-300-54): 6-pin JST VH (`B6P-VH`), pins 1–3 `+`, 4–6 `GND`, top-left at `(6.1, 15.3)` rot 270.
  - `J10` (12 V from Mean Well LOP-300-12): 6-pin JST VH (`B6P-VH`), pins 1–3 `+`, 4–6 `GND`, top-right at `(W−5.8, 10.0)` rot 270.
- **Outputs (2-pin 5.08 mm screw terminals `YE0001XC321`, MKDS-1,5 footprint, wire entry at board edge):**
  - Bottom edge (`y = 75.3`, left to right): 5 V (`J8`, `x = 26.8`), 12 V 1–4 (`J4–J7`, `x = 26.8 + 10.3·i`).
  - Left edge (`x = 5.0`, rot 270): 54 V 1 (`J2`, `y = 53.8`), 54 V 2 (`J3`, `y = 64.1`).
  - Top-left AUX (`J9`, Molex 8981 right-angle with extra tab holes): non-PC pinout **`+5V, GND, GND, +5V`**.
- **54 V rail:** Isolated passthrough with its own `GND54` (1.5 mm isolation gap, no ground-bond jumper). Fuses `F2`/`F3` at `x = 26.8 / 16.5`, `y = 42.0` (`F3` → `J3`, `F2` → `J2`): 5×20 mm 2.5 A time-lag DC-rated (Schurter SPT `0001.2508`, 300 VDC, 1.5 kA) in Schurter `0031.8201` holders + `0853.0551` covers.
- **12 V rail:** Fuses `F4–F7` (ATM 5 A `0297005.WXNV` in Keystone `3568` holders) at `y = 53.0` (`x + 1.7` above terminals); `F8` (5 A) at `(67.5, 9.5)` rot 180 feeds the 5 V regulator. Polymer bulk caps `C5`/`C6`: 470 µF 25 V (Chemi-Con `APSW250ELL471MHB5S`, Ø8 × 13 mm) at `(76.5, 38)` and `(76.5, 47)`.
- **5 V rail (6 A budget, ~2.8 A from 12 V):** Pololu `D24V90F5` (`U2`, custom footprint origin `PX0, PY0 = 31.0, 14.5`, outline 40.6 × 20.3 mm; `pol(u, v) = (PX0 + 40.6 − v, PY0 + u)`):
  - Mounted flat via 2× 4-pin 0.1" headers (`u = 6.35, 8.89` live; `11.43, 13.97` GND; `v = 5.08, 35.52`) + solid wire links through the four large holes (2.8 mm pad / 1.6 mm drill, `u = 7.62` VIN/VOUT, `u = 12.70` GND, `v = 2.54 / 38.06`). No M2 standoffs. Maintain 2.5–5 mm air gap under the module.
  - Orientation: `VOUT` end left; `FB/PG/EN` pin column toward front (output) edge; `GND` is the large hole on the column side.
- **Status LEDs (~10 mA each):** External Lumex `SSI-LXMP059ID` on 2.54 mm Dupont headers `D2–D4` with on-board series resistors:
  - `R1` 10 kΩ 2512 1 W (`541-10.0KAFCT-ND` / `CRCW251210K0FKEG`, 0.27 W) at `(5.5, 40.5)` / `D2` `(4.5, 44.6)`
  - `R2` 1 kΩ 1206 at `(50, 47)` / `D3` `(54.5, 47)`
  - `R3` 300 Ω 1206 at `(35.3, 40.5)` / `D4` `(35.3, 45.1)`
  - **Test-bench LEDs `D5–D7`:** Red 0603 Kingbright `APT1608EC` (GaAsP/GaP, 2.0/2.5 V matching Lumex case LEDs) wired straight across `D2/D3/D4` header pins (`TEST-BENCH LEDS` in `build.py`), sharing `R1–R3` (no extra resistors/vias; only `R1–R3` and `D5–D7` are SMD).
- **Test points:** `TP1` +54V `(21, 18.5)`, `TP2` GND54 `(21, 24)`, `TP3` +12V `(64.5, 38.5)`, `TP4` GND `(69.5, 38.5)`, `TP5` +5V `(34.2, 51.1)`.
- **Zones, clearance & finish:**
  - Pours: `+54V` top (`x < 28.8`, `y 14.1–44`), `+5V` top, `+12V` top, `GND54` bottom (`x < 28.8`, `y 14.1–71.5`), `GND` bottom elsewhere.
  - Coordinates in `build.py` are mm from top-left (`y` down); `P(x, y)` adds sheet offset `OX = OY = 30`.
  - Thermal relief on THT pads: 4 spokes × 1.0 mm, 0.5 mm gap (SMD pads solid); edge-pour high-current pads (`J1`/`J10`/Pololu large holes) overridden to 1.8 mm spokes.
  - Solder mask pulled back 0.5 mm from board edge (`F/B.Mask` strokes); copper-to-edge clearance 0.8 mm; bottom pour-to-pad clearance 0.6 mm (IPC-2221 54 V uncoated).
  - JLCPCB 2 oz rules written to `rack-power-board.kicad_dru` via `pcbtools/dru.py` (≥0.2 mm track/space, 0.3 mm board copper clearance, silk ≥1.0 mm height / 0.15 mm stroke via `dru.fab_silk()`). Bump `REV` in `build.py` before next fab order.
- **54 V external distribution (planned):** Anderson Powerpole PP15 (standard housings `1327` red / `1327G6` black or `1327G16` yellow, closed-barrel `1332` contacts, optional clamp `1462G1`) — keyed differently from 12 V 5.5/2.1 barrels so 54 V cannot plug into 12 V. Wire gauge: 16 AWG inputs (matches JST VH crimps 22–16 AWG), 18 AWG outputs.

## Key Technical Decisions
- **Dual PSUs (`LOP-300-54` + `LOP-300-12`) + Pololu `D24V90F5`:** Replaced single-PSU + DOSA brick (v1 removed) due to brick availability/cost.
- **Isolated `GND54`:** Prevents ground loops through PoE switches.
- **5×20 mm DC-rated fuses on 54 V:** ATM blades are only rated 32 V; ceramic SPT `0001.2508` is 300 VDC / 1.5 kA.
- **Powerpole PP15 over GX12/GX16 or 5.5/2.5 barrels:** GX pins short while mating; 5.5/2.5 still loosely mates 5.5/2.1; Powerpole is genderless and panel-mountable.

## Technical Gotchas
- **KiCad 9 `pcbnew`:**
  - Zone fill segfaults inside `build.py` — always run zone fill in `post.py` after `BuildConnectivity()`.
  - Footprint children use board coordinates; `FP_SHAPE`/`SetPos0`/`SetStart0`/`SetDrawCoord()` are gone. Use `GetDefaultNetclass()` and `EDA_UNITS_MM`.
  - Mini-blade fuse holder footprint has duplicate pads per contact — tie them with tracks or DRC reports unconnected pads.
  - MKDS terminal library courtyards overlap at 10.3 mm pitch — `tight_courtyard()` replaces them with `(−2.6..7.68, −5.3..4.7)`.
  - `5 V` track starts at `(32, 42)` inside the `+5V` pour to avoid clashing with `R3`/`D4` and Pololu GND.
  - `kicad-cli --page-size-mode 2` leaves margins; `pcbtools/render.py` crops to `Edge.Cuts`.
- **Pololu `D24V90F5` datasheet drawing:** Isometric views are flipped end-over-end. Verify on physical hardware: `FB/PG/EN` pin column is nearer **VIN**, and **GND is the large hole on the column side**.
- **Viability review notes (accepted / build-time):**
  - `LOP-300` needs ~11 CFM for full 25 A on 12 V (15 A convection); route case airflow across PSUs and verify temps under load.
  - `J1` and `J10` share the 6-pin VH footprint — keep harnesses too short to swap or key a cavity on the 54 V plug.
  - Dupont LED leads are unpolarised — mark pin 1 (`+` on silkscreen).
  - No TVS on 54 V outputs (accepted).

## Open Technical Items
- [ ] Verify Pololu `D24V90F5` physical pin labels against board VIN/VOUT silkscreen and confirm solid wire gauge for large holes.
- [x] Measure Powerpole PP15 mating depth and test-print the panel-mount pocket (verified Dec 15).

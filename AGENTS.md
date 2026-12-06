# homelab-power-supply — Agent Instructions

Rack power distribution board (54 V / 12 V / 5 V) for a 3D-printed 1U 10" homelab rack case.
**Read [`HANDOFF.md`](HANDOFF.md) first** for full board geometry, component decisions, BOM status, and open items.

## Environment & Build Commands
- Always run KiCad scripts with **`/usr/bin/python3`** (system Python, where `pcbnew` lives — not pyenv/venv).
- Cloud sandbox setup: `git submodule update --init --recursive && bash tools/agent-tools/env/setup-kicad9.sh` (also wired in `.agents/environment.json`).
- Build & verification cycle:
  ```bash
  /usr/bin/python3 build.py          # writes rack-power-board.kicad_pcb (no zone fill)
  /usr/bin/python3 post.py           # fills zones + JLCPCB DRC -> docs/drc-report.txt
  bash tools/export.sh               # renders docs/top.png, docs/bottom.png, PDF, gerbers zip
  /usr/bin/python3 tools/gen_bom.py  # regenerates BOM.md + digikey-bom.csv from tools/bom_data.py
  ```
- Goal for DRC: **0 electrical violations, 0 unconnected**.
- Compare board refactors by content (never raw `.kicad_pcb` diffs):
  ```bash
  /usr/bin/python3 tools/agent-tools/pcbtools/boardsig.py old.kicad_pcb rack-power-board.kicad_pcb
  ```

## Working Conventions
- **Owner & locale:** Based in **Ireland** — prices/suppliers in **EUR**, DigiKey Ireland (pooled orders). Never put the owner's personal email address in external requests.
- **Git workflow:** Commit directly to `main` and push unless the owner asks for a PR. Keep fixed render names (`docs/top.png`, `docs/bottom.png`).
- **Keep docs & BOM in sync:** Edit parts only in `tools/bom_data.py` and run `tools/gen_bom.py` (do not edit `BOM.md` or `digikey-bom.csv` by hand). Also keep `README.md`, `HANDOFF.md`, and the owner's Google Sheet (`1z1KpDu3kS2owVtD70TbM7qWvPu_nlZOJC3aDv1fbhj8`) in sync when parts change.
- **Shared tooling:** Changes to `tools/agent-tools` are made and pushed in `Gultak/agent-tools` first, then the submodule pointer is bumped here.

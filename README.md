# ARACHNID-1 — Real-World Web Shooter Lab & 3D CAD

Interactive virtual engineering simulator and parametric **Blender 4.0** 3D model for a Spider-Man–inspired wrist web shooter built using **Earth-available materials**, real gas/pressure physics, peer-reviewed polymer chemistry, and a bio-organic gene/hormone comparison tab.

![ARACHNID-1 Hero 3/4 Blender Cycles Render](renders/render_hero.png)

## Features

### 1. Interactive Web Shooter Lab (`index.html`)
Self-contained browser app (no build step required — open `index.html` or serve via GitHub Pages):
- **Blueprint & Build:** Live cutaway/exploded SVG schematic, hoop-stress vessel check (`σ = Pr/t`), tensile margins, anchor pull-out checks, `USD / ₹ INR` cost toggle, and real hardware presets (**Maker Spool Mk.II**, **Tufts Silklab 2024**, **Hybrid Apex**, **DIY Garage Alpha**, **Comic Target Benchmark**).
- **Live Fire & Swing Physics Sim:** Real-time HTML5 Canvas physics with **Horizontal Shot**, **Pendulum Swing**, and **Free-Fall Arrest** modes, Kelvin–Voigt elastic cord stretch, G-force spikes, double-tap palm switch trigger, and synthesized Web Audio pneumatic *THWIP* sound.
- **Materials & Chemistry Lab:** Ashby log-log plot, stress–strain curves, and an interactive **Tufts-style RSF-DA + Chitosan + Borate + Acetone** liquid silk mixer (grounded in Lo Presti et al., *Advanced Functional Materials*, Oct 2024).
- **Build Plan & BOM:** Auto-generated Bill of Materials with Markdown copy and Blueprint JSON export.
- **Bio-Organic (Bite & Gene) Tab:** Conceptual forearm silk-gland anatomy, gene-vector comparison (wild venom vs. AAV/CRISPR vs. real transgenic silkworms/yeast/BioSteel goats), hormone triggers, and daily protein/calorie math.

### 2. Parametric 3D CAD & Blender 4.0 Cycles Renders (`3d/` & `renders/`)
Scaled at `1 Blender unit = 100 mm` (`148 × 58 × 38 mm` real wrist footprint):

| Render | Preview |
|---|---|
| **CO₂ & Valve Flank** | ![CO2 Side](renders/render_co2_side.png) |
| **Exploded Assembly** | ![Exploded View](renders/render_exploded.png) |
| **Side Orthographic** | ![Side Ortho](renders/render_side_ortho.png) |

| File | Description |
|---|---|
| `3d/build_arachnid.py` | Parametric Blender 4.0 Python generator script |
| `3d/arachnid_1_web_shooter.blend` | Native Blender 4.0 project with PBR shaders & studio rig |
| `3d/arachnid_1_web_shooter.glb` | Portable glTF 2.0 binary for web/AR/3D viewers |
| `3d/arachnid_1_chassis.stl` | Millimeter-scaled CNC/3D-printable main housing frame |

## Quick Start

```bash
# Open the interactive simulator directly in any modern browser
open index.html   # or enable GitHub Pages on the main branch

# Re-generate all 3D exports and Cycles renders in Blender 4.0+
blender --background --python-exit-code 1 --python 3d/build_arachnid.py
```

## Real-World Runtime Summary

| Subsystem | Runtime (firing every ~4–5 s) | Notes |
|---|---|---|
| Dyneema SK99 wrist spool | ~10–15 s (2 shots @ 12 m) | Compact wrist drum limit |
| 12 g CO₂ cartridge | ~1.5–2.5 min (20–30 pulses) | Rapid fire self-chills pressure |
| HPA 3000 psi micro-tank | ~5–6 min (60–75 pulses) | Regulated, no cold-drop sag |
| Liquid silk bay (22 mL) | ~30–60 s (7–14 shots) | Acetone sheath cures in ~0.08–0.3 s |
| 350 mAh 2S LiPo | ~15+ min (180+ shots) | Short solenoid pulses |

## Phase 0.5 — Pre-Hardware Dry-Fire Bench

Test the electronics, trigger firmware, and ergonomic 3D fit-check shell **before** machining metal or using any pressurized gas:

- **`phase05.html`** — Interactive dry-fire bench (exact port of `trigger_fsm.h`, live 3-channel oscilloscope, 115200-baud serial log, SVG wiring diagram, and interactive India ₹ INR BOM / 10-point Go/No-Go checklist).
- **`firmware/trigger_fsm.h`** & **`firmware/arachnid_trigger.ino`** — Seeed XIAO ESP32-C3 double-tap Hall-effect trigger FSM (`40 ms` debounce, `80–450 ms` window, `60 ms` hard watchdog cap, `1500 ms` cooldown, `<6.8 V` low-battery lockout).
- **`firmware/test_trigger_fsm.cpp`** — Host C++11 unit tests (`g++ -std=c++11 -Wall -Wextra -Werror firmware/test_trigger_fsm.cpp -o /tmp/test_fsm && /tmp/test_fsm` — **9/9 passing**).
- **`docs/wiring_schematic.svg`** — Pin-by-pin wiring diagram (`XIAO ESP32-C3`, `A3144`, `IRLZ44N`, `1N5819`, `2S LiPo`).
- **`docs/phase_0_5_sourcing_india.md`** — Approx. ₹2,155–₹2,885 INR India starter BOM, FDM print spec, and 10-point Go/No-Go checklist.

![ARACHNID-1 Phase 0.5 Wiring Schematic](docs/wiring_schematic.svg)

## Phase 1 — Benchtop Low-Pressure Rig (`≤8 bar`) & Load-Cell Proof

Clamped, shielded **non-human-load** test bench measuring real knot efficiency, shot range, and HX711 peak tension:

- **`phase1.html`** — Interactive pull-test & knot-efficiency simulator with live HX711 EMA filtering, CSV import/export, and India add-on BOM / Phase 1→2 promotion gate.
- **`firmware/load_cell_analyzer.h`** & **`firmware/hx711_rig_logger.ino`** — 20 kg bar cell + HX711 CSV logger (`t_ms,raw_n,filt_n,peak_n,sf,status`) with snap & overload latches.
- **`firmware/test_load_cell_analyzer.cpp`** — Host C++11 unit tests (**8/8 passing** under `-Wall -Wextra -Werror`).
- **`tools/analyze_phase1_csv.py`** + **`data/sample_phase1_pull.csv`** — Zero-dependency pull-log analyzer (reports peak N/kgf, knot efficiency, impulse, snap event & PASS/FAIL).
- **`3d/build_phase1_rig.py`** + **`3d/phase1_test_jig.stl`** — Parametric Blender 4.0 2020-extrusion test rig & printable clamping saddle.
- **`docs/phase_1_bench_test_plan.md`** — `≤8 bar` safety envelope, India add-on BOM (~₹2,180–₹3,260), knot efficiency table, and promotion criteria.

![ARACHNID-1 Phase 1 Benchtop Load-Cell Rig](renders/render_phase1_rig.png)

## Safety Note

This project is a **virtual engineering and educational simulation**. Pressurized CO₂ (~57 bar / 830 psi) and HPA (207 bar) systems can rupture dangerously if housed in thin plastics, organic solvents/adhesives require fume extraction and PPE, and no wrist-mounted prototype should ever be used for unsecured suspension or swinging from heights.

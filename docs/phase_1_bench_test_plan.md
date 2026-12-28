# Phase 1 — Benchtop Low-Pressure Rig (`≤8 bar`) & Load-Cell Test Plan

**Goal:** Move from Phase 0.5 dry-fire electronics to a **clamped, shielded benchtop test rig** measuring real shot range, target-sled pull strength (`50 g – 500 g` test targets), and real knot efficiency using an HX711 strain-gauge logger.

> **Safety Envelope (Mandatory):**
> - **Pressure cap:** `≤ 8 bar (116 psi)` using a **commercial rated regulator/pump with relief valve** (e.g., regulated floor pump or air compressor line). Never pressurize raw 3D-printed FDM plastic vessels.
> - **Shielding & PPE:** `4 mm` polycarbonate blast shield between operator and shot line, ANSI-rated safety glasses, zero aiming at people or animals, **zero human suspension loads**.
> - **Chemical note:** If testing liquid silk/acetone prototypes, run strictly inside a vented fume hood with nitrile gloves.

## 1. Phase 1 Add-On BOM (India Approx. Prices, INR)

*(Assumes Phase 0.5 XIAO ESP32-C3 + trigger kit is already complete)*

| # | Part / Spec | Qty | Est. Cost (₹) | Vendor |
|---:|---|---:|---:|---|
| 1 | 20 kg Straight-Bar Load Cell + HX711 ADC Module | 1 | ₹260–₹360 | Robu.in / Evelta |
| 2 | 2020 Aluminum T-Slot Extrusion (`600 mm`) + Corner Brackets | 1 set | ₹450–₹650 | Robu.in / local CNC |
| 3 | `4 mm` Clear Polycarbonate Shield Sheet (`300 × 250 mm`) | 1 | ₹320–₹480 | Local acrylic shop |
| 4 | Regulated Floor Pump / Low-Pressure Brass Gauge (`0–10 bar`) | 1 | ₹550–₹850 | Bike shop / hardware |
| 5 | Dyneema SK99 / Braided PE Fishing Line (`0.4 mm`, 100 m) | 1 spool | ₹320–₹500 | Tackle shop / Amazon.in |
| 6 | ANSI Polycarbonate Safety Goggles + Digital Calibration Weight (`1 kg`) | 1 set | ₹280–₹420 | Hardware / lab supply |

**Estimated Phase 1 Add-On Total:** **₹2,180 – ₹3,260** (~$25–$38 USD).

## 2. Empirical Knot & Termination Efficiency Reference

Every real knot cuts straight-line tensile strength (modeled in `phase1.html`):

| Termination | Typical Efficiency | Notes |
|---|---:|---|
| Brummel Eye Splice (UHMWPE) | `88–95%` | Best real-world choice for Dyneema/Spectra |
| Figure-8 on a Bight | `75–80%` | Reliable, easy to inspect visually |
| Bowline | `68–75%` | Can slip on ultra-slick UHMWPE without tail stopper |
| Overhand Knot | `50–55%` | Sharp bend radius crushes outer fibers |

## 3. Running Firmware & CSV Analysis

```bash
# 1. Verify load-cell analyzer logic locally
g++ -std=c++11 -Wall -Wextra -Werror firmware/test_load_cell_analyzer.cpp -o /tmp/test_lc && /tmp/test_lc

# 2. Flash firmware/hx711_rig_logger.ino to XIAO ESP32-C3 (D8=DOUT, D9=SCK)
#    Calibrate with known 1 kg mass (9.81 N) before recording tests!

# 3. Analyze recorded CSV pull log
python3 tools/analyze_phase1_csv.py data/sample_phase1_pull.csv --target-kg 0.5 --rated-n 180
```

## 4. Phase 1 → Phase 2 Promotion Criteria

Promote to **Phase 2 (Anchor Pull-Out & Sandbag Rig)** only after passing all 5 gates:
1. HX711 calibrated within `±2%` against a verified `1.0 kg` mass.
2. **5 consecutive pull tests** recorded with clean CSV logs & zero sensor dropouts.
3. Measured knot/splice efficiency matches `≥ 70%` of straight-line rating.
4. Safety factor **`≥ 3.0×`** held cleanly for `≥ 500 ms` against the `0.5 kg` target mass (`≥ 14.7 N`).
5. Zero frame cracking, clamp slippage, or unintended double-tap misfires across 30 bench shots.

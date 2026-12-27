# Phase 0.5 — India Sourcing BOM, Print Spec & Dry-Fire Checklist

**Goal:** Build and verify the **non-pressurized dry-fire wrist trigger, electronics, and ergonomic 3D fit-check frame** *before* ordering any machined metal or rated pneumatic hardware.

> **Safety Gate:** Zero pressurized gas (CO₂/HPA) and zero volatile solvents (acetone/cyanoacrylate) in Phase 0.5. Test strictly with `≤12 V DC` dummy LED or low-current micro-solenoid.

## 1. India Starter Kit BOM (Approx. Prices, INR)

| # | Part / Specification | Qty | Est. Cost (₹) | Typical India Vendor |
|---:|---|---:|---:|---|
| 1 | Seeed XIAO ESP32-C3 (or Arduino Nano clone) | 1 | ₹450–₹650 | Robu.in / Evelta |
| 2 | A3144 Hall-Effect Sensor + 3×1 mm N52 Magnet | 2 | ₹80 | QuartzComponents / Robu.in |
| 3 | IRLZ44N Logic-Level N-MOSFET (TO-220) | 2 | ₹70 | Robu.in / Evelta |
| 4 | 1N5819 Schottky Flyback Diode | 2 | ₹20 | Local electronics market |
| 5 | 2S 350 mAh LiPo + JST-PH + 2A Inline Fuse | 1 | ₹450–₹650 | Robu.in / RC bazaar |
| 6 | MP1584 5V Mini Buck Regulator | 1 | ₹110 | Robu.in / Amazon.in |
| 7 | Resistors (220 Ω, 330 Ω, 3.3 kΩ, 10 kΩ) + G/A/R LEDs | 1 kit | ₹60 | Local market |
| 8 | SPDT Mini Toggle (Arm Safety Switch) | 1 | ₹35 | Local market |
| 9 | 300 mm Perfboard + Silicone 24 AWG Wire + Heat-shrink | 1 kit | ₹160 | Amazon.in / Robu.in |
| 10 | **Optional Load:** 6–12 V Mini Push-Pull Solenoid | 1 | ₹280–₹420 | Robu.in / Evelta |
| 11 | **3D Fit-Check Print:** `3d/arachnid_1_chassis.stl` (PETG/PLA+) | 1 | ₹300–₹550 | Robu 3D Print / local shop |
| 12 | M3 Stainless Socket Bolts + 25 mm Hook-and-Loop Wrist Straps | 1 set | ₹140 | Hardware / Amazon.in |

**Estimated Phase 0.5 Total:** **₹2,155 – ₹2,885** (~$25–$34 USD) *(excluding optional 2S LiPo balance charger ~₹600 if not already owned)*.

## 2. FDM Print Settings (Fit-Check Shell Only)

- **File:** `3d/arachnid_1_chassis.stl` (already scaled in **millimeters**)
- **Material:** PLA+ or PETG (for ergonomics, wire routing, and strap fit — **do NOT pressurize!**)
- **Layer height:** `0.20 mm` · **Walls:** `4–5 perimeters` · **Infill:** `35–40% Gyroid`
- **Clearance check:** Verify forearm cuff straps sit flat without pinching radial/ulnar wrist tendons, and palm double-tap magnet moves smoothly across `1–3 mm` sensing gap.

## 3. 10-Point Go / No-Go Dry-Fire Bench Checklist

Pass **10/10** before moving to Phase 1:

1. **Boot safety:** MOSFET gate (`D4`) stays `0.0 V` through power-up and MCU reset.
2. **Disarmed block:** Double-tapping Hall sensor with Arm switch OFF triggers **0/20** shots.
3. **Single-tap rejection:** Single palm tap `100/100` times returns to `ARMED_IDLE` after `450 ms`.
4. **Double-tap reliability:** Deliberate double-tap within `80–450 ms` fires cleanly `≥ 19/20` tries.
5. **Debounce check:** Rapid magnet vibration `<40 ms` never registers as a valid tap.
6. **Pulse accuracy:** Oscilloscope / Serial confirms pulse width cuts off hard at `40 ms` (hard cap `≤60 ms`).
7. **Cooldown lockout:** Re-tapping inside `1500 ms` after a shot stays blocked (blinking amber LED).
8. **Low-battery cutoff:** Reducing bench supply below `6.8 V` locks out firing and blinks red LED; clears only at `≥7.1 V`.
9. **Flyback check:** `1N5819` cathode band connected to `VBAT+`; zero MCU resets after 50 consecutive solenoid pulses.
10. **Wrist ergonomics:** Full cuff mass comfortable during 15 min wear; zero accidental triggers while gripping a coffee mug or typing.

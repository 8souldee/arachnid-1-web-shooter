#!/usr/bin/env python3
"""
ARACHNID-1 Phase 1 — HX711 Load-Cell CSV Pull-Test Analyzer
Usage:
  python3 tools/analyze_phase1_csv.py data/sample_phase1_pull.csv --target-kg 0.5 --rated-n 180
"""
import argparse
import csv
import math
import sys


def load_rows(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        lines = [ln for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
    reader = csv.DictReader(lines)
    for r in reader:
        rows.append({
            "t_ms": float(r["t_ms"]),
            "raw_n": float(r["raw_n"]),
            "filt_n": float(r.get("filt_n", r["raw_n"])),
            "status": r.get("status", "UNKNOWN").strip(),
        })
    return rows


def analyze(rows, target_kg=0.5, rated_n=None, min_sf=3.0):
    if len(rows) < 2:
        raise ValueError("CSV must contain at least 2 valid samples.")

    target_n = target_kg * 9.80665
    peak_row = max(rows, key=lambda r: r["filt_n"])
    peak_n = peak_row["filt_n"]
    peak_kgf = peak_n / 9.80665
    sf = peak_n / max(1e-6, target_n)

    # Trapezoidal force-time impulse (N*s)
    impulse_ns = 0.0
    for a, b in zip(rows, rows[1:]):
        dt_s = max(0.0, (b["t_ms"] - a["t_ms"]) / 1000.0)
        impulse_ns += 0.5 * (a["filt_n"] + b["filt_n"]) * dt_s

    snapped = any(r["status"] == "SNAPPED" for r in rows)
    overloaded = any(r["status"] == "OVERLOAD" for r in rows)

    if not snapped and peak_n > 1.5 and rows[-1]["filt_n"] <= peak_n * 0.55:
        snapped = True

    pass_hold = (sf >= min_sf) and (not overloaded)

    print("=== ARACHNID-1 PHASE 1 PULL-TEST REPORT ===")
    print(f"Samples      : {len(rows)} ({(rows[-1]['t_ms'] - rows[0]['t_ms'])/1000.0:.2f} s)")
    print(f"Target Mass  : {target_kg:.2f} kg ({target_n:.2f} N)")
    print(f"Peak Force   : {peak_n:.2f} N ({peak_kgf:.2f} kgf) @ t = {peak_row['t_ms']/1000.0:.2f} s")
    print(f"Safety Factor: {sf:.2f}x (min {min_sf:.1f}x required)")
    print(f"Impulse      : {impulse_ns:.2f} N*s")
    if rated_n and rated_n > 0:
        eff = (peak_n / rated_n) * 100.0
        print(f"Knot/Rig Eff.: {eff:.1f}% of {rated_n:.1f} N datasheet rating")
    print(f"Snap Event   : {'YES' if snapped else 'NO'}")
    print(f"Overload     : {'YES — INSPECT LOAD CELL' if overloaded else 'NO'}")
    print(f"Verdict      : {'PASS (Phase 1 Margin Met)' if pass_hold else 'FAIL — UPGRADE LINE / KNOT'}")
    return 0 if pass_hold else 2


def main():
    ap = argparse.ArgumentParser(description="Analyze ARACHNID-1 Phase 1 HX711 CSV pull log")
    ap.add_argument("csv_path", help="Path to CSV log (t_ms,raw_n[,filt_n,status])")
    ap.add_argument("--target-kg", type=float, default=0.5, help="Target test sled mass in kg")
    ap.add_argument("--rated-n", type=float, default=None, help="Datasheet straight-line break strength in N")
    ap.add_argument("--min-sf", type=float, default=3.0, help="Required safety factor")
    args = ap.parse_args()
    rows = load_rows(args.csv_path)
    sys.exit(analyze(rows, args.target_kg, args.rated_n, args.min_sf))


if __name__ == "__main__":
    main()

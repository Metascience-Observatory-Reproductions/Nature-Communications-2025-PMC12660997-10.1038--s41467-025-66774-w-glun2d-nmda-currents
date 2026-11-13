"""Consistency checks that need no random-number generator: how the published summary tables and
the Fig. 1d values relate to the raw-data table, and what the reproduced blocks have in common.
Reads only the committed CSVs (and the block list in replay.py)."""

import csv
import statistics
from pathlib import Path

from replay import BLOCKS

HERE = Path(__file__).resolve().parent
raw = list(csv.DictReader(open(HERE / "s2b_raw_data.csv", encoding="utf-8")))
means = list(csv.DictReader(open(HERE / "s2b_means.csv", encoding="utf-8")))
fig = list(csv.DictReader(open(HERE / "fig1d_normalised.csv", encoding="utf-8")))

COND_ROWS = {"BL": (4, 13), "1 NAB-14": (15, 24), "5 NAB-14": (26, 35), "20 NAB-14": (37, 46), "D-APV": (48, 57)}
data_cols = [c for c in raw[0] if c.startswith(("IN ", "PC "))]
by_row = {int(r["sheet_row"]): r for r in raw}

print("1. Size of the raw-data table (sheet 'S2', block 'S2b')")
n_cells = sum(1 for r in raw for c in data_cols if r[c] != "")
gen_cells = {}
for bid, col, r0, r1, al, pos, a, b in BLOCKS:
    for r in range(r0, r1 + 1):
        gen_cells[(col, r)] = bid
print(f"   {n_cells} numeric cells in {len(data_cols)} cell columns x 5 conditions; "
      f"{len(gen_cells)} of them ({100 * len(gen_cells) / n_cells:.1f}%) are reproduced by the generator (replay.py)")
for col in sorted({c for c, _ in gen_cells}, key=lambda c: (c[:2], int(c.split("Cell")[1]))):
    rows = sorted(r for c, r in gen_cells if c == col)
    blocks = [name for name, (a, b) in COND_ROWS.items() if any(a <= r <= b for r in rows)]
    miss = [name for name in COND_ROWS if name not in blocks]
    print(f"   {col}: {len(rows)} reproduced cells, in conditions {', '.join(blocks)}; "
          f"no match in {', '.join(miss) if miss else '-'}")

print("2. 'Means' tables = mean of the ten raw values, rounded to 4 significant digits")
ok = tot = 0
for m in means:
    col = f"{m['cell_type']} {m['cell']}"
    for cond, (a, b) in COND_ROWS.items():
        vals = [float(by_row[r][col]) for r in range(a, b + 1) if by_row[r][col] != ""]
        pub = float(m[cond])
        tot += 1
        ok += abs(float(f"{statistics.fmean(vals):.4g}") - pub) < 1e-9
print(f"   {ok} of {tot} published means equal the 4-significant-digit mean of the raw rows")

print("3. Fig. 1d values = (X - D-APV) / (BL - D-APV) x 100, from the rounded 'Means' table")
mean_tab = {(m["cell_type"], m["cell"]): m for m in means}
worst, n = 0.0, 0
dep = 0
affected = []
for f in fig:
    typ = f["cell_type"]
    key = f["condition"].replace(" -14", "-14")      # '20 NAB -14' in the workbook
    for i in range(1, 13):
        if f[f"Cell{i}"] == "":
            continue
        m = mean_tab[(typ, f"Cell{i}")]
        bl, x, apv = float(m["BL"]), float(m[key]), float(m["D-APV"])
        calc = (x - apv) / (bl - apv) * 100
        worst = max(worst, abs(calc - float(f[f"Cell{i}"])))
        n += 1
        col = f"{typ} Cell{i}"
        hit = any((col, r) in gen_cells for c in ("BL", key, "D-APV") for r in range(COND_ROWS[c][0], COND_ROWS[c][1] + 1))
        if hit:
            dep += 1
            affected.append(f"{col} @ {key}")
print(f"   {n} plotted values recomputed; largest absolute difference {worst:.1e} (percentage points)")
print(f"   {dep} of the {n} values depend on at least one reproduced block: {', '.join(affected)}")

print("4. Recipe parameters of the reproduced blocks (value = a + b*z)")
for bid, col, r0, r1, al, pos, a, b in sorted(BLOCKS, key=lambda t: t[7]):
    cond = next(k for k, (x, y) in COND_ROWS.items() if x <= r0 <= y)
    print(f"   {bid:<3} {col:<9} {cond:<9} a={a:<10} b={b}")
scales = sorted((b, bid) for bid, col, r0, r1, al, pos, a, b in BLOCKS)
pairs = [(s1, s2) for s1, s2 in zip(scales, scales[1:]) if abs(s1[0] - s2[0]) < 5e-4]
print("   pairs of blocks whose scale b agrees within 0.0005: "
      + "; ".join(f"{p[0][1]}/{p[1][1]} ({p[0][0]}, {p[1][0]})" for p in pairs))

print("5. Time column vs Methods")
steps = set()
for lo, hi in COND_ROWS.values():
    t = [float(by_row[r]["time [sec]"]) for r in range(lo, hi + 1)]
    steps |= {round(y - x, 6) for x, y in zip(t, t[1:])}
print(f"   spacing of the 'time [sec]' column within each 10-row condition block: {sorted(steps)} s; "
      "Methods: 'Ten peak current amplitudes with an interval of 30 s were averaged'")

print("6. Cell counts vs the Fig. 1 legend (n = 12 interneurons, n = 11 pyramidal cells at 1/5/20 uM)")
for typ in ("IN", "PC"):
    ncell = len([c for c in data_cols if c.startswith(typ)])
    print(f"   {typ}: {ncell} cell columns in S2b")

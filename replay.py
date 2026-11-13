"""Regenerate, with plain NumPy, the cells of the raw-data table (Source Data sheet 'S2', block
'S2b') that equal the output of a seeded random-number generator, and compare them with the
published values in s2b_raw_data.csv.

Each block is: np.random.RandomState(42), optionally one random_sample() call first ("odd"
alignment), then standard normal draws; value = a + b * z, rounded to the 3 decimals printed.
Writes compare.csv (published, generated = exact float, diff = published - generated).
Exits non-zero unless every cell of every block equals the published value at its printed
precision.  The last line printed is 'N of N ...'.
"""

import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SEED = 42

# (block id, column in s2b_raw_data.csv, first sheet row, last sheet row, alignment,
#  stream position of the first value, a (mean), b (sd))
BLOCKS = [
    ("B1", "IN Cell8", 4, 13, "even", 2, 127.903, 14.4203),
    ("B2", "IN Cell9", 4, 13, "odd", 54, 128.65186, 6.614),
    ("B3", "IN Cell11", 37, 46, "odd", 76, 50.0735, 10.1221),
    ("B4", "IN Cell9", 37, 46, "even", 92, 42.1572, 10.404),
    ("B5", "IN Cell10", 5, 13, "even", 113, 127.1287, 6.614),
    ("B6", "IN Cell8", 37, 46, "even", 132, 49.7038, 10.1222),
    ("B7", "IN Cell10", 37, 46, "odd", 146, 41.549, 10.4036),
    ("B8", "IN Cell10", 48, 57, "odd", 156, 15.0, 2.0),
    ("B9", "IN Cell10", 26, 35, "even", 304, 66.1367, 5.0),
    ("B10", "PC Cell10", 4, 13, "odd", 378, 221.0, 5.0),
]
DECIMALS = 3          # every reproduced cell is printed to at most 3 decimals


def stream(alignment, upto):
    rs = np.random.RandomState(SEED)
    if alignment == "odd":
        rs.random_sample(1)            # one raw uniform draw before the normals
    return rs.standard_normal(upto)    # numpy's legacy (polar-method) normals


def excel_column(col):
    """Column letter in sheet 'S2': interneurons Cell1.. start at C, pyramidal cells at Y."""
    i = (2 if col.startswith("IN") else 24) + int(col.split("Cell")[1]) - 1
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return (letters[i // 26 - 1] if i >= 26 else "") + letters[i % 26]


def load_table():
    with open(HERE / "s2b_raw_data.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def generate(block):
    _, _, r0, r1, al, pos, a, b = block
    n = r1 - r0 + 1
    return a + b * stream(al, pos + n)[pos:pos + n]


def main():
    table = {int(r["sheet_row"]): r for r in load_table()}
    out, ok_total, n_total = [], 0, 0
    for blk in BLOCKS:
        bid, col, r0, r1, al, pos, a, b = blk
        gen = generate(blk)
        ok = 0
        for i, r in enumerate(range(r0, r1 + 1)):
            pub_txt = table[r][col]
            pub = float(pub_txt)
            g = float(gen[i])
            d = pub - g
            same = abs(round(g, DECIMALS) - pub) < 1e-9
            ok += same
            out.append({
                "sheet_row": r, "excel_cell": f"{excel_column(col)}{r}",
                "column": col, "condition": table[r]["Condition"], "time_sec": table[r]["time [sec]"],
                "block": bid, "published": pub_txt, "generated": repr(g),
                "diff": "0" if d == 0 else f"{d:.2e}",
            })
        n = r1 - r0 + 1
        ok_total += ok
        n_total += n
        print(f"{bid}: {col} rows {r0}-{r1}, {al} stream, positions {pos}-{pos + n - 1}, "
              f"{a} + {b} * z: {ok} of {n} reproduced")
    with open(HERE / "compare.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)

    # --- diagnostic, not claimed: the first row of the 'IN Cell10' baseline block (L4) ----------
    bl = BLOCKS[4]
    g4 = float(bl[6] + bl[7] * stream(bl[4], bl[5])[bl[5] - 1])
    print(f"not claimed: IN Cell10 Control row 4 (L4) published {table[4]['IN Cell10']}, "
          f"the stream value one position before block B5 would give {g4!r}")

    print(f"{ok_total} of {n_total} cells reproduced at the printed precision ({DECIMALS} decimals).")
    return 0 if ok_total == n_total else 1


if __name__ == "__main__":
    sys.exit(main())

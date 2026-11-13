"""Transcribe the published values from the Source Data workbook (sheets 'S2' and 'Figure 1')
into CSV.  Needs openpyxl and sources/41467_2025_66774_MOESM4_ESM.xlsx (Nature Communications
Source Data file for the paper; not redistributed in this repository).  The CSVs it writes
are committed, so replay.py and checks.py do not need the workbook or openpyxl."""
import csv
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
wb = openpyxl.load_workbook(HERE / "sources" / "41467_2025_66774_MOESM4_ESM.xlsx", data_only=True)
s2 = wb["S2"]
f1 = wb["Figure 1"]


def cols(first, last):
    return [openpyxl.utils.get_column_letter(i) for i in range(
        openpyxl.utils.column_index_from_string(first), openpyxl.utils.column_index_from_string(last) + 1)]


IN = cols("C", "N")      # Interneurons Cell1..Cell12
PC = cols("Y", "AI")     # Pyramidal cells Cell1..Cell11
fmt = lambda v: "" if v is None else (repr(v) if not isinstance(v, str) else v)

# --- raw data (pA), sheet S2, block 'S2b', rows 4-57 -------------------------------------------
cond = None
with open(HERE / "s2b_raw_data.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["sheet_row", "Condition", "time [sec]"] + [f"IN {s2[c + '3'].value}" for c in IN]
               + [f"PC {s2[c + '3'].value}" for c in PC])
    for r in range(4, 58):
        if s2[f"B{r}"].value is None:
            continue
        cond = s2[f"A{r}"].value or cond
        w.writerow([r, cond.strip(), s2[f"B{r}"].value] + [fmt(s2[f"{c}{r}"].value) for c in IN + PC])

# --- 'Means' tables next to the raw data --------------------------------------------------------
with open(HERE / "s2b_means.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["cell_type", "sheet_row", "cell", "BL", "1 NAB-14", "5 NAB-14", "20 NAB-14", "D-APV"])
    for typ, lab, c0, r1 in (("IN", "P", "Q", 15), ("PC", "AL", "AM", 14)):
        cs = cols(c0, openpyxl.utils.get_column_letter(openpyxl.utils.column_index_from_string(c0) + 4))
        for r in range(4, r1 + 1):
            w.writerow([typ, r, s2[f"{lab}{r}"].value] + [fmt(s2[f"{c}{r}"].value) for c in cs])

# --- Figure 1 sheet, Fig. 1d: currents normalised to baseline = 100 %, D-APV = 0 % --------------
with open(HERE / "fig1d_normalised.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["cell_type", "condition", "sheet_row"] + [f"Cell{i}" for i in range(1, 13)])
    for typ, c0, n in (("IN", "B", 12), ("PC", "P", 11)):
        cs = cols(c0, openpyxl.utils.get_column_letter(openpyxl.utils.column_index_from_string(c0) + n - 1))
        for r in (4, 5, 7):
            w.writerow([typ, f1[f"{'A' if typ == 'IN' else 'O'}{r}"].value.replace("\xa0", " ").strip(), r]
                       + [fmt(f1[f"{c}{r}"].value) for c in cs] + [""] * (12 - n))
print("written")

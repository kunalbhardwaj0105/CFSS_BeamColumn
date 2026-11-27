"""
Deeper extraction of Program.xlsx Sheet3 (EWM + Distortional formulas)
Focus on EXACT formula logic and cell references
"""
import openpyxl
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

wb_f = openpyxl.load_workbook(r"Excel Format/Program.xlsx", data_only=False)
wb_v = openpyxl.load_workbook(r"Excel Format/Program.xlsx", data_only=True)

ws3_f = wb_f["Sheet3"]
ws3_v = wb_v["Sheet3"]
ws1_f = wb_f["Sheet1"]
ws1_v = wb_v["Sheet1"]

# Print Sheet3 systematically, group by column ranges
print("=" * 100)
print("SHEET3 - ALL CELLS WITH VALUES (EWM / Distortional / Global Buckling)")
print("=" * 100)

for r in range(1, ws3_f.max_row + 1):
    for c in range(1, ws3_f.max_column + 1):
        cell_f = ws3_f.cell(r, c)
        cell_v = ws3_v.cell(r, c)
        if cell_f.value is not None:
            col_letter = openpyxl.utils.get_column_letter(c)
            ref = f"{col_letter}{r}"
            formula = str(cell_f.value)
            value = str(cell_v.value) if cell_v.value is not None else ""
            print(f"  [{ref:6s}] value={value:<30s}  formula={formula}")

print()
print("=" * 100)
print("SHEET1 KEY INPUT / GROSS SECTION / ITERATION STRUCTURE")
print("=" * 100)

# Focus on the iteration structure (rows 15 onwards)
# Already dumped. Focus on specific areas

# Print the gross section block (rows 2-13)
print("\n--- GROSS SECTION INPUTS AND GEOMETRY (Sheet1 B2:L12) ---")
for r in range(2, 14):
    for c in range(1, 20):
        cell_f = ws1_f.cell(r, c)
        cell_v = ws1_v.cell(r, c)
        if cell_f.value is not None:
            col_letter = openpyxl.utils.get_column_letter(c)
            ref = f"{col_letter}{r}"
            formula = str(cell_f.value)
            value = str(cell_v.value) if cell_v.value is not None else ""
            print(f"  [{ref:6s}] value={value:<30s}  formula={formula}")

print()
print("--- ITERATION 1 (Sheet1 rows 15-22) ---")
for r in range(15, 23):
    for c in range(1, 20):
        cell_f = ws1_f.cell(r, c)
        cell_v = ws1_v.cell(r, c)
        if cell_f.value is not None:
            col_letter = openpyxl.utils.get_column_letter(c)
            ref = f"{col_letter}{r}"
            formula = str(cell_f.value)
            value = str(cell_v.value) if cell_v.value is not None else ""
            print(f"  [{ref:6s}] value={value:<30s}  formula={formula}")

print()
print("--- ITERATION 2 (Sheet1 rows 24-31) ---")
for r in range(24, 32):
    for c in range(1, 20):
        cell_f = ws1_f.cell(r, c)
        cell_v = ws1_v.cell(r, c)
        if cell_f.value is not None:
            col_letter = openpyxl.utils.get_column_letter(c)
            ref = f"{col_letter}{r}"
            formula = str(cell_f.value)
            value = str(cell_v.value) if cell_v.value is not None else ""
            print(f"  [{ref:6s}] value={value:<30s}  formula={formula}")


"""
Deep analysis of Excel Format/Program.xlsx - reads formulas and values from both sheets
"""
import openpyxl
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

wb_formula = openpyxl.load_workbook(r"Excel Format/Program.xlsx", data_only=False)
wb_values  = openpyxl.load_workbook(r"Excel Format/Program.xlsx", data_only=True)

for sheet_name in wb_formula.sheetnames:
    ws_f = wb_formula[sheet_name]
    ws_v = wb_values[sheet_name]
    print(f"\n{'='*80}")
    print(f"SHEET: {sheet_name}  (rows={ws_f.max_row}, cols={ws_f.max_column})")
    print(f"{'='*80}")

    for r in range(1, ws_f.max_row + 1):
        for c in range(1, ws_f.max_column + 1):
            cell_f = ws_f.cell(r, c)
            cell_v = ws_v.cell(r, c)
            if cell_f.value is not None:
                col_letter = openpyxl.utils.get_column_letter(c)
                ref = f"{col_letter}{r}"
                formula = str(cell_f.value)
                value   = str(cell_v.value) if cell_v.value is not None else ""
                print(f"  [{ref:6s}] value={value:<20s}  formula={formula}")

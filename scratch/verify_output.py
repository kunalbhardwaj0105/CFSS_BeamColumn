import openpyxl

# 1. Verify output/analysis_results.xlsx
wb_res = openpyxl.load_workbook("output/analysis_results.xlsx", data_only=True)
ws_res = wb_res.active
print("analysis_results.xlsx total rows:", ws_res.max_row, "total cols:", ws_res.max_column)

ned_local_rows = []
for r in range(1, ws_res.max_row + 1):
    val = ws_res.cell(r, 1).value
    if val and "Ned,local" in str(val):
        ned_local_rows.append((r, str(val), ws_res.cell(r, 2).value, ws_res.cell(r, 3).value))

print("\nNed,local rows found in analysis_results.xlsx:")
for r, name, v1, v2 in ned_local_rows:
    print(f"Row {r:3d}: {name} -> Col2: {v1}, Col3: {v2}")

# 2. Verify output/research_paper_comparison.xlsx
wb_comp = openpyxl.load_workbook("output/research_paper_comparison.xlsx", data_only=True)
print("\nresearch_paper_comparison.xlsx sheet names:", wb_comp.sheetnames)

ws1 = wb_comp["Benchmark Comparison"]
print("\nSheet 1 'Benchmark Comparison' headers (Row 5):")
headers_s1 = [ws1.cell(5, c).value for c in range(1, ws1.max_column + 1)]
for idx, h in enumerate(headers_s1, 1):
    if "Ned" in str(h):
        print(f"Col {idx:2d}: {h}")

print("\nSheet 1 Sample Specimen (Row 6):")
for idx in range(1, ws1.max_column + 1):
    h = ws1.cell(5, idx).value
    v = ws1.cell(6, idx).value
    if any(k in str(h) for k in ["Specimen", "Ned", "Pu"]):
        print(f"  Col {idx:2d} ({h}): {v}")

ws2 = wb_comp["EC3 Intermediate (Table A1)"]
print("\nSheet 2 'EC3 Intermediate (Table A1)' headers (Row 4):")
headers_s2 = [ws2.cell(4, c).value for c in range(1, ws2.max_column + 1)]
for idx, h in enumerate(headers_s2, 1):
    print(f"Col {idx:2d}: {h}")

print("\nSheet 2 Sample Specimen (Row 5):")
for idx in range(1, ws2.max_column + 1):
    h = ws2.cell(4, idx).value
    v = ws2.cell(5, idx).value
    print(f"  Col {idx:2d} ({h}): {v}")


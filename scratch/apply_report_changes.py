import sys
import os

sys.path.insert(0, os.path.abspath('.'))

# 1. Update main.py
with open('main.py', 'r', encoding='utf-8') as f:
    main_code = f.read()

target_df = 'if df.empty:\n\n    raise ValueError(\n        "Input Excel file contains no section data."\n    )'
idx_df = main_code.find(target_df)

if idx_df != -1 and 'Program_Benchmark' not in main_code:
    prepend_str = '\n# Prepend Program_Benchmark from Program.xlsx\n' \
                  'benchmark_row = pd.DataFrame([{\n' \
                  '    "Section": "Program_Benchmark",\n' \
                  '    "Height": 152.3,\n' \
                  '    "Width": 49.28,\n' \
                  '    "Thickness": 1.64,\n' \
                  '    "Lip": 17.74,\n' \
                  '    "Radius": 0.0,\n' \
                  '    "Length": 1828.8,\n' \
                  '    "P": 1.0,\n' \
                  '    "Mx": 0.0,\n' \
                  '    "My": 0.0,\n' \
                  '    "Fy": 233.0,\n' \
                  '    "E": 208000.0,\n' \
                  '    "nu": 0.3,\n' \
                  '    "Fu": 410.0\n' \
                  '}])\n' \
                  'if "Program_Benchmark" not in df["Section"].values:\n' \
                  '    df = pd.concat([benchmark_row, df], ignore_index=True)\n'
    main_code = main_code[:idx_df + len(target_df)] + prepend_str + main_code[idx_df + len(target_df):]
    with open('main.py', 'w', encoding='utf-8') as f:
        f.write(main_code)
    print("main.py updated successfully!")
else:
    print("main.py already has Program_Benchmark or target not found.")


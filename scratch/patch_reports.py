import re

# 1. Patch core/excel_report.py
with open("core/excel_report.py", "r", encoding="utf-8") as f:
    code = f.read()

# Group 7 addition
g7_target = '                    ("Governing Effective Area, Aeff (mm^2)", lambda s: s.effective.area),\n'
g7_repl = ('                    ("Governing Effective Area, Aeff (mm^2)", lambda s: s.effective.area),\n'
           '                    ("Axial Compressive Resistance after Local Buckling, Ned,local (N)", lambda s: getattr(s.effective, "Ned_local", getattr(s.buckling, "Ned_local", 0.0))),\n'
           '                    ("Axial Compressive Resistance after Local Buckling, Ned,local (kN)", lambda s: getattr(s.effective, "Ned_local_kN", getattr(s.buckling, "Ned_local_kN", 0.0))),\n')
if 'Ned,local (N)' not in code:
    code = code.replace(g7_target, g7_repl)

# Group 13 update
g13_target = '                    ("Distortional Axial Resistance, Ned (N)", lambda s: self.get(s.buckling, "Ned_distortional", 0.0)),\n'
g13_repl = ('                    ("Axial Resistance after Local Buckling, Ned,local (N)", lambda s: self.get(s.buckling, "Ned_local", self.get(s.buckling, "Ned_distortional", 0.0))),\n'
            '                    ("Axial Resistance after Local Buckling, Ned,local (kN)", lambda s: self.get(s.buckling, "Ned_local_kN", self.get(s.buckling, "Ned_distortional", 0.0) / 1000.0)),\n')
if g13_target in code:
    code = code.replace(g13_target, g13_repl)

# Group 15 addition
g15_target = '                    ("Research Paper Experimental Ultimate Capacity, Pu Test (kN)", lambda s: self.get_paper(s.name, "paper_PuTest")),\n'
g15_repl = ('                    ("Research Paper Experimental Ultimate Capacity, Pu Test (kN)", lambda s: self.get_paper(s.name, "paper_PuTest")),\n'
            '                    ("Axial Resistance after Local Buckling, Ned,local (kN)", lambda s: getattr(s.effective, "Ned_local_kN", getattr(s.buckling, "Ned_local_kN", 0.0))),\n')
if '("Axial Resistance after Local Buckling, Ned,local (kN)", lambda s: getattr(s.effective, "Ned_local_kN"' not in code:
    code = code.replace(g15_target, g15_repl)

with open("core/excel_report.py", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(code)
print("Updated core/excel_report.py")

# 2. Patch build_comparison.py
with open("build_comparison.py", "r", encoding="utf-8") as f:
    bcode = f.read()

# Add r_Ned_local lookup
b_target1 = "    r_Ned = find_row('Combined Beam-Column Global Resistance (Aeff+McRd), Ned (N)', 'Ned (N)')\n"
b_repl1 = ("    r_Ned = find_row('Combined Beam-Column Global Resistance (Aeff+McRd), Ned (N)', 'Ned (N)')\n"
           "    r_Ned_local = find_row('Axial Compressive Resistance after Local Buckling, Ned,local (kN)', 'Axial Resistance after Local Buckling, Ned,local (kN)', 'Ned,local (kN)')\n")
if "r_Ned_local = find_row" not in bcode:
    bcode = bcode.replace(b_target1, b_repl1)

# Update grp_ranges
b_target2 = '''    grp_ranges = [
        ("A4:I4", "1. SPECIMEN GEOMETRY & IMPERFECTIONS (Tables 1-4 & 7)", fill_geo_grp),
        ("J4:O4", "2. GROSS PROPERTIES & MATERIAL (Tables 1-4 & 6)", fill_mat_grp),
        ("P4:Y4", "3. RESEARCH PAPER EUROCODE 3 PREDICTIONS (Table A1 & Tables 8-11)", fill_paper_grp),
        ("Z4:AG4", "4. PYTHON EUROCODE 3 IMPLEMENTATION (EN 1993-1-3 / EN 1993-1-5)", fill_code_grp),
        ("AH4:AP4", "5. DIRECT STRENGTH METHOD (AISI S100-16 / Section 9)", fill_dsm_grp),
        ("AQ4:BA4", "6. ACCURACY & COMPARISON RATIOS", fill_eval_grp)
    ]'''
b_repl2 = '''    grp_ranges = [
        ("A4:I4", "1. SPECIMEN GEOMETRY & IMPERFECTIONS (Tables 1-4 & 7)", fill_geo_grp),
        ("J4:O4", "2. GROSS PROPERTIES & MATERIAL (Tables 1-4 & 6)", fill_mat_grp),
        ("P4:Y4", "3. RESEARCH PAPER EUROCODE 3 PREDICTIONS (Table A1 & Tables 8-11)", fill_paper_grp),
        ("Z4:AH4", "4. PYTHON EUROCODE 3 IMPLEMENTATION (EN 1993-1-3 / EN 1993-1-5)", fill_code_grp),
        ("AI4:AQ4", "5. DIRECT STRENGTH METHOD (AISI S100-16 / Section 9)", fill_dsm_grp),
        ("AR4:BB4", "6. ACCURACY & COMPARISON RATIOS", fill_eval_grp)
    ]'''
bcode = bcode.replace(b_target2, b_repl2)

# Update headers_s1 Group 4
b_target3 = '''        ("Code Shift Iter en_x (mm)", fill_code_sub),
        ("Code Shift EC3 en_x,EC3 (mm)", fill_code_sub),
        ("Code Ned (kN)", fill_code_sub),'''
b_repl3 = '''        ("Code Shift Iter en_x (mm)", fill_code_sub),
        ("Code Shift EC3 en_x,EC3 (mm)", fill_code_sub),
        ("Code Ned,local (kN)", fill_code_sub),
        ("Code Ned (kN)", fill_code_sub),'''
if '("Code Ned,local (kN)", fill_code_sub),' not in bcode:
    bcode = bcode.replace(b_target3, b_repl3)

# Update row extraction in loop
b_target4 = '''            val_en_x = safe_float(ws_res.cell(r_en_x, c_res).value) if r_en_x else 0.0
            val_en_x_EC3 = safe_float(ws_res.cell(r_en_x_EC3, c_res).value) if r_en_x_EC3 else 0.0
            val_ned = (safe_float(ws_res.cell(r_Ned, c_res).value) / 1000.0) if r_Ned else 0.0'''
b_repl4 = '''            val_en_x = safe_float(ws_res.cell(r_en_x, c_res).value) if r_en_x else 0.0
            val_en_x_EC3 = safe_float(ws_res.cell(r_en_x_EC3, c_res).value) if r_en_x_EC3 else 0.0
            val_ned_local = safe_float(ws_res.cell(r_Ned_local, c_res).value) if r_Ned_local else 0.0
            val_ned = (safe_float(ws_res.cell(r_Ned, c_res).value) / 1000.0) if r_Ned else 0.0'''
if 'val_ned_local =' not in bcode:
    bcode = bcode.replace(b_target4, b_repl4)

# In row_vals
b_target5 = '''            round(val_en_x_EC3, 2),
            round(val_ned, 1),
            # DSM'''
b_repl5 = '''            round(val_en_x_EC3, 2),
            round(val_ned_local, 1),
            round(val_ned, 1),
            # DSM'''
bcode = bcode.replace(b_target5, b_repl5)

# In row_dict statistics
b_target6 = '''        row_dict = {
            42: stat_cov(r_ag_list) if stat_name == "COV (%)" else stat_calc(func, r_ag_list),
            43: stat_cov(r_aeff_list) if stat_name == "COV (%)" else stat_calc(func, r_aeff_list),
            44: stat_cov(r_nbrd_list) if stat_name == "COV (%)" else stat_calc(func, r_nbrd_list),
            46: stat_cov(r_pu1_list) if stat_name == "COV (%)" else stat_calc(func, r_pu1_list),
            47: stat_cov(r_pu2_list) if stat_name == "COV (%)" else stat_calc(func, r_pu2_list),
            48: stat_cov(r_test_list) if stat_name == "COV (%)" else stat_calc(func, r_test_list),
            49: stat_cov(r_dsm_auth_list) if stat_name == "COV (%)" else stat_calc(func, r_dsm_auth_list),
            50: stat_cov(r_dsm_test_list) if stat_name == "COV (%)" else stat_calc(func, r_dsm_test_list),
        }'''
b_repl6 = '''        row_dict = {
            44: stat_cov(r_ag_list) if stat_name == "COV (%)" else stat_calc(func, r_ag_list),
            45: stat_cov(r_aeff_list) if stat_name == "COV (%)" else stat_calc(func, r_aeff_list),
            46: stat_cov(r_nbrd_list) if stat_name == "COV (%)" else stat_calc(func, r_nbrd_list),
            48: stat_cov(r_pu1_list) if stat_name == "COV (%)" else stat_calc(func, r_pu1_list),
            49: stat_cov(r_pu2_list) if stat_name == "COV (%)" else stat_calc(func, r_pu2_list),
            50: stat_cov(r_test_list) if stat_name == "COV (%)" else stat_calc(func, r_test_list),
            51: stat_cov(r_dsm_auth_list) if stat_name == "COV (%)" else stat_calc(func, r_dsm_auth_list),
            52: stat_cov(r_dsm_test_list) if stat_name == "COV (%)" else stat_calc(func, r_dsm_test_list),
        }'''
bcode = bcode.replace(b_target6, b_repl6)

# Sheet 2 updates
b_target7 = '''    headers_s2 = [
        ("Specimen", fill_stat),
        ("Type", fill_stat),
        ("L (mm)", fill_geo_sub),
        ("Le (mm)", fill_geo_sub),
        ("Paper Aeff (mm²)", fill_paper_sub),
        ("Code Aeff (mm²)", fill_code_sub),
        ("Ratio Aeff", fill_eval_sub),
        ("Paper λ̄", fill_paper_sub),
        ("Code λ̄", fill_code_sub),
        ("Ratio λ̄", fill_eval_sub),
        ("Paper χ", fill_paper_sub),
        ("Code χ", fill_code_sub),
        ("Ratio χ", fill_eval_sub),
        ("Paper NbRd (kN)", fill_paper_sub),
        ("Code NbRd (kN)", fill_code_sub),
        ("Ratio NbRd", fill_eval_sub),
        ("Paper McRd (kNm)", fill_paper_sub),
        ("Code McRd,y (kNm)", fill_code_sub),
    ]'''
b_repl7 = '''    headers_s2 = [
        ("Specimen", fill_stat),
        ("Type", fill_stat),
        ("L (mm)", fill_geo_sub),
        ("Le (mm)", fill_geo_sub),
        ("Paper Aeff (mm²)", fill_paper_sub),
        ("Code Aeff (mm²)", fill_code_sub),
        ("Ratio Aeff", fill_eval_sub),
        ("Paper λ̄", fill_paper_sub),
        ("Code λ̄", fill_code_sub),
        ("Ratio λ̄", fill_eval_sub),
        ("Paper χ", fill_paper_sub),
        ("Code χ", fill_code_sub),
        ("Ratio χ", fill_eval_sub),
        ("Paper NbRd (kN)", fill_paper_sub),
        ("Code NbRd (kN)", fill_code_sub),
        ("Ratio NbRd", fill_eval_sub),
        ("Paper McRd (kNm)", fill_paper_sub),
        ("Code McRd,y (kNm)", fill_code_sub),
        ("Code Ned,local (kN)", fill_code_sub),
        ("Code Ned,global (kN)", fill_code_sub),
    ]'''
bcode = bcode.replace(b_target7, b_repl7)

# Sheet 2 row_vals
b_target8 = '''        r_vals = [
            spec, pdata['type'], pdata['L'], pdata['Le'],
            round(p_aeff, 1), round(val_aeff, 1), safe_div(val_aeff, p_aeff),
            round(p_lmb, 3), round(val_lmb, 3), safe_div(val_lmb, p_lmb),
            round(p_chi, 3), round(val_chi, 3), safe_div(val_chi, p_chi),
            round(p_nbrd, 1), round(val_nbrd, 1), safe_div(val_nbrd, p_nbrd),
            round(p_mcrd, 2), round(val_mcrd_y, 2)
        ]'''
b_repl8 = '''        val_ned_loc = safe_float(ws_res.cell(r_Ned_local, c_res).value) if (c_res and r_Ned_local) else 0.0
        val_ned_glo = (safe_float(ws_res.cell(r_Ned, c_res).value) / 1000.0) if (c_res and r_Ned) else 0.0
        r_vals = [
            spec, pdata['type'], pdata['L'], pdata['Le'],
            round(p_aeff, 1), round(val_aeff, 1), safe_div(val_aeff, p_aeff),
            round(p_lmb, 3), round(val_lmb, 3), safe_div(val_lmb, p_lmb),
            round(p_chi, 3), round(val_chi, 3), safe_div(val_chi, p_chi),
            round(p_nbrd, 1), round(val_nbrd, 1), safe_div(val_nbrd, p_nbrd),
            round(p_mcrd, 2), round(val_mcrd_y, 2),
            round(val_ned_loc, 1), round(val_ned_glo, 1)
        ]'''
bcode = bcode.replace(b_target8, b_repl8)

# Sheet 2 title merges
bcode = bcode.replace('ws2.merge_cells("A1:R1")', 'ws2.merge_cells("A1:T1")')
bcode = bcode.replace('ws2.merge_cells("A2:R2")', 'ws2.merge_cells("A2:T2")')

with open("build_comparison.py", "w", encoding="utf-8", newline="\r\n") as f:
    f.write(bcode)
print("Updated build_comparison.py")


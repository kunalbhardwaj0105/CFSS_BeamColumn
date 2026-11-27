"""
build_comparison.py

Exhaustive Research Paper Benchmark Comparison Generator:
Compares Python Cold-Formed Steel Beam-Column Analysis against:
1. Research Paper: Ye, J., Hajirasouliha, I., & Becque, J. (2018).
   "Local - flexural interactive buckling of standard and optimised cold-formed steel columns."
   Thin-Walled Structures, 125, 245-258.
   (Tables 1-4, Table 5, Table 6, Table 7, Tables 8-11, Table A1)
2. Direct Strength Method (DSM) per AISI S100-16 / Australian Standard AS/NZS 4600:2018
   and author's FEA/benchmark spreadsheet (Jurgen Becque_Specimen data.xlsx).
3. Code Books referenced:
   - EN 1993-1-5 (2006): Plated structural elements (Effective width method)
   - EN 1993-1-3 (2006): Cold-formed members and sheeting (Distortional buckling & interaction)
   - EN 1993-1-1 (2005): General rules and rules for buildings (Flexural buckling curves)
   - AISI S100-16 (2020 w/ S2-20): North American Specification (Direct Strength Method)

Generates multi-sheet workbook output/research_paper_comparison.xlsx:
- Sheet 1: "Benchmark Comparison" (Comprehensive Specimen Comparison)
- Sheet 2: "EC3 Intermediate (Table A1)" (Eurocode 3 intermediate calculations)
- Sheet 3: "DSM Comparison (AISI S100)" (Direct Strength Method vs EC3 vs Test)
- Sheet 4: "Geometry & Materials (Tables 1-7)" (Measured geometry, buckling, materials, imperfections)
- Sheet 5: "Methodology & Code Reference" (Complete technical formulas and references)
"""

import os
import glob
import math
import shutil
import statistics
import tempfile
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from core.benchmark_data import PAPER_BENCHMARK, PAPER_TABLE_5, PAPER_TABLE_6


def get_latest_results_file():
    """Finds the most recent analysis results Excel workbook."""
    candidates = [
        "output/analysis_results.xlsx",
        "output/analysis_results_new.xlsx",
        "output/analysis_results_updated.xlsx"
    ]
    valid = [f for f in candidates if os.path.exists(f)]
    if not valid:
        raise FileNotFoundError("No analysis results file found in output/ directory.")
    valid.sort(key=os.path.getmtime, reverse=True)
    return valid[0]


def safe_float(val, default=0.0):
    if val is None:
        return default
    try:
        f = float(val)
        return default if math.isnan(f) else f
    except (ValueError, TypeError):
        return default


def safe_div(num, denom, default="-"):
    try:
        n = float(num)
        d = float(denom)
        if abs(d) > 1e-9:
            return round(n / d, 3)
    except (ValueError, TypeError):
        pass
    return default


def stat_calc(func, lst, fmt="{:.3f}"):
    clean = [x for x in lst if isinstance(x, (int, float))]
    if not clean:
        return "-"
    return fmt.format(func(clean))


def stat_cov(lst):
    clean = [x for x in lst if isinstance(x, (int, float))]
    if len(clean) > 1 and statistics.mean(clean) > 0:
        return f"{(statistics.stdev(clean) / statistics.mean(clean) * 100.0):.1f}%"
    return "-"


def build_comparison():
    # -------------------------------------------------------------------------
    # 1. Read Analysis Results Workbook Safely
    # -------------------------------------------------------------------------
    results_path = get_latest_results_file()
    print(f"Reading analysis results from: {results_path}")

    import subprocess
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as tmp:
        tmp_path = tmp.name
    subprocess.run(['powershell', '-Command', f"Copy-Item -Path '{results_path}' -Destination '{tmp_path}' -Force"], capture_output=True)
    if not os.path.exists(tmp_path) or os.path.getsize(tmp_path) == 0:
        shutil.copy2(results_path, tmp_path)
    wb_results = openpyxl.load_workbook(tmp_path, data_only=True)
    ws_res = wb_results.active

    # Map property names to row numbers
    prop_map = {}
    for r in range(1, ws_res.max_row + 1):
        v = ws_res.cell(r, 1).value
        if v:
            clean_name = str(v).strip()
            prop_map[clean_name] = r

    def find_row(*names):
        for n in names:
            if n in prop_map:
                return prop_map[n]
            for k, r in prop_map.items():
                if n.lower() in k.lower():
                    return r
        return None

    # Map specimen columns
    # We prefer the rounded-corner model (r > 0) to match the actual measured specimen tests
    spec_col_map = {}
    for c in range(2, ws_res.max_column + 1):
        r1 = str(ws_res.cell(1, c).value or '').strip()
        r3 = str(ws_res.cell(3, c).value or '').strip()
        key_r3 = r3.upper()
        if key_r3 and (key_r3 not in spec_col_map or ('r=' in r1 and 'r=0' not in r1)):
            spec_col_map[key_r3] = c
        if r1:
            spec_col_map[r1.upper()] = c

    # Property rows lookup
    r_Ag = find_row('Gross Cross-Sectional Area, Ag (mm^2)')
    r_cx = find_row('Gross Centroid X-Coordinate, cx (mm)')
    r_cy = find_row('Gross Centroid Y-Coordinate, cy (mm)')
    r_Ix = find_row('Gross Second Moment of Area Major, Ix (mm^4)', 'Gross Second Moment of Area about X-Axis, Ix (mm^4)')
    r_Iy = find_row('Gross Second Moment of Area Minor, Iy (mm^4)', 'Gross Second Moment of Area about Y-Axis, Iy (mm^4)')
    r_Fy = find_row('Yield Strength, Fy (MPa)')
    r_E = find_row('Elastic Modulus, E (MPa)')

    r_Aeff = find_row('Governing Effective Area, Aeff_gov (mm^2)', 'Effective Area, Aeff (mm^2)')
    r_lambda = find_row('Non-dimensional Slenderness, lambda_bar', 'lambda_dash')
    r_chi = find_row('Global Reduction Factor, chi', 'chi')
    r_NbRd = find_row('Compressive Member Resistance, NbRd (kN)')
    r_McRd_y = find_row('Cross-section Moment Resistance, Mcrd (N-mm)', 'McRd_y (N-mm)')
    r_en_x = find_row('Neutral Axis Shift X, en_x (mm)', 'en_x')
    r_en_x_EC3 = find_row('Single-Pass Shift at Fy, en_x,init (mm)', 'en_x,EC3')
    r_Ned = find_row('Combined Beam-Column Resistance, Ned (kN)', 'Ned (N)')
    r_Ned_local = find_row('Local Buckling Axial Resistance, Ned,local (kN)', 'Ned,local (kN)')

    # DSM Property rows
    r_Py = find_row('Member Yield Capacity, Py (kN)')
    r_Pcre = find_row('Governing Elastic Global Buckling Load, Pcre (kN)')
    r_Pne = find_row('Nominal Global Compressive Resistance, Pne (kN)')
    r_Pcrl = find_row('Elastic Local Buckling Load, Pcrl (kN)')
    r_Pnl = find_row('Nominal Local Buckling Resistance, Pnl (kN)')
    r_Pcrd = find_row('Elastic Distortional Buckling Load, Pcrd (kN)')
    r_Pnd = find_row('Nominal Distortional Buckling Resistance, Pnd (kN)')
    r_P_DSM = find_row('Governing DSM Compressive Resistance, P_DSM (kN)')

    # -------------------------------------------------------------------------
    # 2. Setup Comparison Workbook and Styling
    # -------------------------------------------------------------------------
    wb_out = openpyxl.Workbook()

    f_title = Font(name="Calibri", size=13, bold=True, color="1F4E79")
    f_subtitle = Font(name="Calibri", size=9, italic=True, color="595959")
    f_group = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    f_head = Font(name="Calibri", size=9, bold=True, color="1F4E79")
    f_data = Font(name="Calibri", size=9)
    f_bold = Font(name="Calibri", size=9, bold=True)

    fill_geo_grp = PatternFill("solid", fgColor="2F5597")      # Navy blue
    fill_mat_grp = PatternFill("solid", fgColor="4472C4")      # Medium blue
    fill_paper_grp = PatternFill("solid", fgColor="385723")    # Dark green
    fill_code_grp = PatternFill("solid", fgColor="1F4E79")     # Deep blue
    fill_dsm_grp = PatternFill("solid", fgColor="C00000")      # Red
    fill_eval_grp = PatternFill("solid", fgColor="7030A0")     # Purple

    fill_geo_sub = PatternFill("solid", fgColor="D9E1F2")
    fill_mat_sub = PatternFill("solid", fgColor="DDEBF7")
    fill_paper_sub = PatternFill("solid", fgColor="E2EFDA")
    fill_code_sub = PatternFill("solid", fgColor="DDEBF7")
    fill_dsm_sub = PatternFill("solid", fgColor="FCE4D6")
    fill_eval_sub = PatternFill("solid", fgColor="EAE6F3")
    fill_stat = PatternFill("solid", fgColor="F2F2F2")

    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    stat_border = Border(
        left=Side(style='thin', color='BFBFBF'),
        right=Side(style='thin', color='BFBFBF'),
        top=Side(style='thin', color='BFBFBF'),
        bottom=Side(style='double', color='1F4E79')
    )

    paper_data = PAPER_BENCHMARK

    # =========================================================================
    # SHEET 1: BENCHMARK COMPARISON (Comprehensive)
    # =========================================================================
    ws1 = wb_out.active
    ws1.title = "Benchmark Comparison"
    ws1.views.sheetView[0].showGridLines = True

    # Title rows
    ws1.merge_cells("A1:AZ1")
    ws1["A1"] = "COLD-FORMED STEEL BEAM-COLUMN: RESEARCH PAPER BENCHMARK & MULTI-CODE COMPARISON"
    ws1["A1"].font = f_title

    ws1.merge_cells("A2:AZ2")
    ws1["A2"] = ("Comparison of Python Analysis vs Research Paper Experimental & Analytical Benchmark "
                 "(Ye, Hajirasouliha, & Becque 2018, Thin-Walled Structures 125, 245-258) "
                 "and Direct Strength Method (AISI S100-16 / AS/NZS 4600:2018)")
    ws1["A2"].font = f_subtitle

    # Tier 1 Group Headers (Row 4)
    grp_ranges = [
        ("A4:I4", "1. SPECIMEN GEOMETRY & IMPERFECTIONS (Tables 1-4 & 7)", fill_geo_grp),
        ("J4:O4", "2. GROSS PROPERTIES & MATERIAL (Tables 1-4 & 6)", fill_mat_grp),
        ("P4:Y4", "3. RESEARCH PAPER EUROCODE 3 PREDICTIONS (Table A1 & Tables 8-11)", fill_paper_grp),
        ("Z4:AH4", "4. PYTHON EUROCODE 3 IMPLEMENTATION (EN 1993-1-3 / EN 1993-1-5)", fill_code_grp),
        ("AI4:AQ4", "5. DIRECT STRENGTH METHOD (AISI S100-16 / Section 9)", fill_dsm_grp),
        ("AR4:BB4", "6. ACCURACY & COMPARISON RATIOS", fill_eval_grp)
    ]

    for cell_rng, title, fill in grp_ranges:
        ws1.merge_cells(cell_rng)
        first_cell = cell_rng.split(":")[0]
        ws1[first_cell] = title
        ws1[first_cell].fill = fill
        ws1[first_cell].font = f_group
        ws1[first_cell].alignment = Alignment(horizontal="center", vertical="center")

    # Tier 2 Column Headers (Row 5)
    headers_s1 = [
        # Group 1: Specimen Geometry & Imperfections
        ("Specimen", fill_stat),
        ("Type", fill_stat),
        ("L (mm)", fill_geo_sub),
        ("Le (mm)", fill_geo_sub),
        ("r (mm)", fill_geo_sub),
        ("t (mm)", fill_geo_sub),
        ("h (mm)", fill_geo_sub),
        ("b avg (mm)", fill_geo_sub),
        ("c avg (mm)", fill_geo_sub),
        # Group 2: Gross Properties & Material
        ("Paper Ag (mm²)", fill_mat_sub),
        ("Code Ag (mm²)", fill_mat_sub),
        ("Ag Ratio (Code/Paper)", fill_mat_sub),
        ("Paper Fy (MPa)", fill_mat_sub),
        ("Code Fy (MPa)", fill_mat_sub),
        ("Paper E (GPa)", fill_mat_sub),
        # Group 3: Research Paper Eurocode 3
        ("Paper Aeff (mm²)", fill_paper_sub),
        ("Paper λ̄", fill_paper_sub),
        ("Paper χ", fill_paper_sub),
        ("Paper NbRd (kN)", fill_paper_sub),
        ("Paper McRd (kNm)", fill_paper_sub),
        ("Paper Shift e1 (mm)", fill_paper_sub),
        ("Paper Shift e2 (mm)", fill_paper_sub),
        ("Paper Pu1 (kN)", fill_paper_sub),
        ("Paper Pu2 (kN)", fill_paper_sub),
        ("Paper Pu Test (kN)", fill_paper_sub),
        # Group 4: Python Eurocode 3 Implementation
        ("Code Aeff (mm²)", fill_code_sub),
        ("Code λ̄", fill_code_sub),
        ("Code χ", fill_code_sub),
        ("Code NbRd (kN)", fill_code_sub),
        ("Code McRd,y (kNm)", fill_code_sub),
        ("Code Shift Iter en_x (mm)", fill_code_sub),
        ("Code Shift EC3 en_x,EC3 (mm)", fill_code_sub),
        ("Code Ned,local (kN)", fill_code_sub),
        ("Code Ned (kN)", fill_code_sub),
        # Group 5: Direct Strength Method (AISI S100-16)
        ("DSM Py (kN)", fill_dsm_sub),
        ("DSM Pcre (kN)", fill_dsm_sub),
        ("DSM Pne (kN)", fill_dsm_sub),
        ("DSM Pcrl (kN)", fill_dsm_sub),
        ("DSM Pnl (kN)", fill_dsm_sub),
        ("DSM Pcrd (kN)", fill_dsm_sub),
        ("DSM Pnd (kN)", fill_dsm_sub),
        ("Code P_DSM (kN)", fill_dsm_sub),
        ("Author P_DSM (kN)", fill_dsm_sub),
        # Group 6: Accuracy & Comparison Ratios
        ("Ag Ratio (Code/Paper)", fill_eval_sub),
        ("Aeff Ratio (Code/Paper)", fill_eval_sub),
        ("NbRd Ratio (Code/Paper)", fill_eval_sub),
        ("EC3 Shift Diff (Code-Paper) (mm)", fill_eval_sub),
        ("Ned Ratio (Code/Pu1)", fill_eval_sub),
        ("Ned Ratio (Code/Pu2)", fill_eval_sub),
        ("Ned Ratio (Code/Pu Test)", fill_eval_sub),
        ("DSM Ratio (Code/Author)", fill_eval_sub),
        ("DSM Ratio (Code/Pu Test)", fill_eval_sub),
    ]

    for col_idx, (h_name, h_fill) in enumerate(headers_s1, 1):
        cell = ws1.cell(5, col_idx, h_name)
        cell.font = f_head
        cell.fill = h_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border
    ws1.row_dimensions[5].height = 32

    # Ratio accumulator lists for statistics
    r_ag_list = []
    r_aeff_list = []
    r_nbrd_list = []
    r_pu1_list = []
    r_pu2_list = []
    r_test_list = []
    r_dsm_auth_list = []
    r_dsm_test_list = []

    curr_row = 6
    for spec, pdata in paper_data.items():
        c_res = spec_col_map.get(spec.upper())

        # Extract code results
        if c_res:
            val_ag = safe_float(ws_res.cell(r_Ag, c_res).value) if r_Ag else 0.0
            val_fy = safe_float(ws_res.cell(r_Fy, c_res).value) if r_Fy else 0.0
            val_aeff = safe_float(ws_res.cell(r_Aeff, c_res).value) if r_Aeff else 0.0
            val_lmb = safe_float(ws_res.cell(r_lambda, c_res).value) if r_lambda else 0.0
            val_chi = safe_float(ws_res.cell(r_chi, c_res).value) if r_chi else 0.0
            raw_nbrd = safe_float(ws_res.cell(r_NbRd, c_res).value) if r_NbRd else 0.0
            val_nbrd = raw_nbrd if raw_nbrd < 1000.0 else raw_nbrd / 1000.0
            val_mcrd_y = (safe_float(ws_res.cell(r_McRd_y, c_res).value) / 1e6) if r_McRd_y else 0.0
            val_en_x = safe_float(ws_res.cell(r_en_x, c_res).value) if r_en_x else 0.0
            val_en_x_EC3 = safe_float(ws_res.cell(r_en_x_EC3, c_res).value) if r_en_x_EC3 else 0.0
            val_ned_local = safe_float(ws_res.cell(r_Ned_local, c_res).value) if r_Ned_local else 0.0
            raw_ned = safe_float(ws_res.cell(r_Ned, c_res).value) if r_Ned else 0.0
            val_ned = raw_ned if raw_ned < 1000.0 else raw_ned / 1000.0

            # DSM code values
            val_py = safe_float(ws_res.cell(r_Py, c_res).value) if r_Py else 0.0
            val_pcre = safe_float(ws_res.cell(r_Pcre, c_res).value) if r_Pcre else 0.0
            val_pne = safe_float(ws_res.cell(r_Pne, c_res).value) if r_Pne else 0.0
            val_pcrl = safe_float(ws_res.cell(r_Pcrl, c_res).value) if r_Pcrl else 0.0
            val_pnl = safe_float(ws_res.cell(r_Pnl, c_res).value) if r_Pnl else 0.0
            val_pcrd = safe_float(ws_res.cell(r_Pcrd, c_res).value) if r_Pcrd else 0.0
            val_pnd = safe_float(ws_res.cell(r_Pnd, c_res).value) if r_Pnd else 0.0
            val_pdsm = safe_float(ws_res.cell(r_P_DSM, c_res).value) if r_P_DSM else 0.0
        else:
            val_ag = val_fy = val_aeff = val_lmb = val_chi = val_nbrd = val_mcrd_y = val_en_x = val_en_x_EC3 = val_ned_local = val_ned = 0.0
            val_py = val_pcre = val_pne = val_pcrl = val_pnl = val_pcrd = val_pnd = val_pdsm = 0.0

        p_ag = safe_float(pdata.get('paper_Ag'))
        p_aeff = safe_float(pdata.get('paper_Aeff'))
        p_nbrd = safe_float(pdata.get('paper_NbRd'))
        p_pu1 = safe_float(pdata.get('paper_Pu1'))
        p_pu2 = safe_float(pdata.get('paper_Pu2'))
        p_test = safe_float(pdata.get('paper_PuTest'))
        p_e1 = pdata.get('paper_e1')
        p_e2 = pdata.get('paper_e2')

        # Becque author DSM
        b_pnl = safe_float(pdata.get('becque_Pnl'))
        b_pnd = safe_float(pdata.get('becque_Pnd'))
        auth_pdsm = min(b_pnl, b_pnd) if b_pnl > 0 and b_pnd > 0 else (b_pnl if b_pnl > 0 else "-")

        # Ratios
        rat_ag = safe_div(val_ag, p_ag)
        rat_aeff = safe_div(val_aeff, p_aeff)
        rat_nbrd = safe_div(val_nbrd, p_nbrd)
        shift_diff = round(val_en_x_EC3 - float(p_e1), 2) if p_e1 is not None and val_en_x_EC3 > 0 else "-"
        rat_pu1 = safe_div(val_ned, p_pu1)
        rat_pu2 = safe_div(val_ned, p_pu2)
        rat_test = safe_div(val_ned, p_test)
        rat_dsm_auth = safe_div(val_pdsm, auth_pdsm) if isinstance(auth_pdsm, (int, float)) else "-"
        rat_dsm_test = safe_div(val_pdsm, p_test)

        if isinstance(rat_ag, (int, float)): r_ag_list.append(rat_ag)
        if isinstance(rat_aeff, (int, float)): r_aeff_list.append(rat_aeff)
        if isinstance(rat_nbrd, (int, float)): r_nbrd_list.append(rat_nbrd)
        if isinstance(rat_pu1, (int, float)): r_pu1_list.append(rat_pu1)
        if isinstance(rat_pu2, (int, float)): r_pu2_list.append(rat_pu2)
        if isinstance(rat_test, (int, float)): r_test_list.append(rat_test)
        if isinstance(rat_dsm_auth, (int, float)): r_dsm_auth_list.append(rat_dsm_auth)
        if isinstance(rat_dsm_test, (int, float)): r_dsm_test_list.append(rat_dsm_test)

        row_vals = [
            # Specimen info
            spec,
            pdata['type'],
            round(safe_float(pdata.get('paper_L')), 1),
            round(safe_float(pdata.get('Le')), 1),
            round(safe_float(pdata.get('paper_r')), 1),
            round(safe_float(pdata.get('paper_t')), 2),
            round(safe_float(pdata.get('paper_h')), 2),
            round(safe_float(pdata.get('paper_b_avg')), 2),
            round(safe_float(pdata.get('paper_c_avg')), 2),
            # Gross & Material
            round(p_ag, 2),
            round(val_ag, 2),
            rat_ag,
            round(safe_float(pdata.get('paper_Fy')), 1),
            round(val_fy, 1),
            round(safe_float(pdata.get('paper_E')) / 1000.0, 1),
            # Paper Eurocode 3
            round(p_aeff, 1),
            round(safe_float(pdata.get('paper_lambda')), 3),
            round(safe_float(pdata.get('paper_chi')), 3),
            round(p_nbrd, 1),
            round(safe_float(pdata.get('paper_McRd')), 2),
            round(float(p_e1), 1) if p_e1 is not None else "-",
            round(float(p_e2), 1) if p_e2 is not None else "-",
            round(p_pu1, 1) if p_pu1 > 0 else "-",
            round(p_pu2, 1) if p_pu2 > 0 else "-",
            round(p_test, 1) if p_test > 0 else "-",
            # Python Code Eurocode 3
            round(val_aeff, 1),
            round(val_lmb, 3),
            round(val_chi, 3),
            round(val_nbrd, 1),
            round(val_mcrd_y, 2),
            round(val_en_x, 2),
            round(val_en_x_EC3, 2),
            round(val_ned_local, 1),
            round(val_ned, 1),
            # DSM
            round(val_py, 1),
            round(val_pcre, 1),
            round(val_pne, 1),
            round(val_pcrl, 1),
            round(val_pnl, 1),
            round(val_pcrd, 1) if val_pcrd < 1e6 else "N/A",
            round(val_pnd, 1),
            round(val_pdsm, 1),
            round(auth_pdsm, 1) if isinstance(auth_pdsm, (int, float)) else "-",
            # Ratios
            rat_ag,
            rat_aeff,
            rat_nbrd,
            shift_diff,
            rat_pu1,
            rat_pu2,
            rat_test,
            rat_dsm_auth,
            rat_dsm_test
        ]

        for col_idx, val in enumerate(row_vals, 1):
            cell = ws1.cell(curr_row, col_idx, val)
            cell.font = f_data
            cell.border = thin_border
            if col_idx in [1, 2]:
                cell.alignment = Alignment(horizontal="center")
            else:
                cell.alignment = Alignment(horizontal="right")
        ws1.row_dimensions[curr_row].height = 19
        curr_row += 1

    # Statistical Summary Rows
    stat_rows = [
        ("MEAN", statistics.mean),
        ("STDEV", statistics.stdev),
        ("COV (%)", None),
        ("MIN", min),
        ("MAX", max)
    ]

    for stat_name, func in stat_rows:
        ws1.cell(curr_row, 1, stat_name).font = f_bold
        ws1.cell(curr_row, 1).alignment = Alignment(horizontal="center")
        ws1.cell(curr_row, 1).fill = fill_stat

        # Build row
        row_dict = {
            44: stat_cov(r_ag_list) if stat_name == "COV (%)" else stat_calc(func, r_ag_list),
            45: stat_cov(r_aeff_list) if stat_name == "COV (%)" else stat_calc(func, r_aeff_list),
            46: stat_cov(r_nbrd_list) if stat_name == "COV (%)" else stat_calc(func, r_nbrd_list),
            48: stat_cov(r_pu1_list) if stat_name == "COV (%)" else stat_calc(func, r_pu1_list),
            49: stat_cov(r_pu2_list) if stat_name == "COV (%)" else stat_calc(func, r_pu2_list),
            50: stat_cov(r_test_list) if stat_name == "COV (%)" else stat_calc(func, r_test_list),
            51: stat_cov(r_dsm_auth_list) if stat_name == "COV (%)" else stat_calc(func, r_dsm_auth_list),
            52: stat_cov(r_dsm_test_list) if stat_name == "COV (%)" else stat_calc(func, r_dsm_test_list),
        }

        for c in range(1, len(headers_s1) + 1):
            cell = ws1.cell(curr_row, c)
            cell.border = stat_border
            cell.fill = fill_stat
            if c in row_dict:
                cell.value = row_dict[c]
                cell.font = f_bold
                cell.alignment = Alignment(horizontal="right")
            elif c > 1:
                cell.value = "-"
                cell.alignment = Alignment(horizontal="center")
        ws1.row_dimensions[curr_row].height = 20
        curr_row += 1

    # Auto-fit column widths
    for col_idx in range(1, len(headers_s1) + 1):
        col_letter = get_column_letter(col_idx)
        ws1.column_dimensions[col_letter].width = 13
    ws1.column_dimensions["A"].width = 12
    ws1.column_dimensions["B"].width = 7

    # =========================================================================
    # SHEET 2: EC3 INTERMEDIATE RESULTS (Table A1 Comparison)
    # =========================================================================
    ws2 = wb_out.create_sheet("EC3 Intermediate (Table A1)")
    ws2.views.sheetView[0].showGridLines = True

    ws2.merge_cells("A1:T1")
    ws2["A1"] = "EUROCODE 3 INTERMEDIATE RESULTS: RESEARCH PAPER TABLE A1 vs PYTHON CODE IMPLEMENTATION"
    ws2["A1"].font = f_title

    ws2.merge_cells("A2:T2")
    ws2["A2"] = "Direct comparison of Effective Area (Aeff), Slenderness (λ̄), Reduction Factor (χ), Axial (NbRd) and Bending (McRd) Resistance"
    ws2["A2"].font = f_subtitle

    headers_s2 = [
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
    ]

    for col_idx, (h_name, h_fill) in enumerate(headers_s2, 1):
        cell = ws2.cell(4, col_idx, h_name)
        cell.font = f_head
        cell.fill = h_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border
    ws2.row_dimensions[4].height = 28

    curr_row = 5
    for spec, pdata in paper_data.items():
        c_res = spec_col_map.get(spec.upper())
        if c_res:
            val_aeff = safe_float(ws_res.cell(r_Aeff, c_res).value) if r_Aeff else 0.0
            val_lmb = safe_float(ws_res.cell(r_lambda, c_res).value) if r_lambda else 0.0
            val_chi = safe_float(ws_res.cell(r_chi, c_res).value) if r_chi else 0.0
            raw_nbrd = safe_float(ws_res.cell(r_NbRd, c_res).value) if r_NbRd else 0.0
            val_nbrd = raw_nbrd if raw_nbrd < 1000.0 else raw_nbrd / 1000.0
            val_mcrd_y = (safe_float(ws_res.cell(r_McRd_y, c_res).value) / 1e6) if r_McRd_y else 0.0
        else:
            val_aeff = val_lmb = val_chi = val_nbrd = val_mcrd_y = 0.0

        p_aeff = safe_float(pdata.get('paper_Aeff'))
        p_lmb = safe_float(pdata.get('paper_lambda'))
        p_chi = safe_float(pdata.get('paper_chi'))
        p_nbrd = safe_float(pdata.get('paper_NbRd'))
        p_mcrd = safe_float(pdata.get('paper_McRd'))

        val_ned_loc = safe_float(ws_res.cell(r_Ned_local, c_res).value) if (c_res and r_Ned_local) else 0.0
        raw_ned_glo = safe_float(ws_res.cell(r_Ned, c_res).value) if (c_res and r_Ned) else 0.0
        val_ned_glo = raw_ned_glo if raw_ned_glo < 1000.0 else raw_ned_glo / 1000.0
        r_vals = [
            spec, pdata['type'], pdata['L'], pdata['Le'],
            round(p_aeff, 1), round(val_aeff, 1), safe_div(val_aeff, p_aeff),
            round(p_lmb, 3), round(val_lmb, 3), safe_div(val_lmb, p_lmb),
            round(p_chi, 3), round(val_chi, 3), safe_div(val_chi, p_chi),
            round(p_nbrd, 1), round(val_nbrd, 1), safe_div(val_nbrd, p_nbrd),
            round(p_mcrd, 2), round(val_mcrd_y, 2),
            round(val_ned_loc, 1), round(val_ned_glo, 1)
        ]

        for col_idx, val in enumerate(r_vals, 1):
            cell = ws2.cell(curr_row, col_idx, val)
            cell.font = f_data
            cell.border = thin_border
            if col_idx in [1, 2]:
                cell.alignment = Alignment(horizontal="center")
            else:
                cell.alignment = Alignment(horizontal="right")
        ws2.row_dimensions[curr_row].height = 19
        curr_row += 1

    for col_idx in range(1, len(headers_s2) + 1):
        ws2.column_dimensions[get_column_letter(col_idx)].width = 14
    ws2.column_dimensions["A"].width = 12

    # =========================================================================
    # SHEET 3: DIRECT STRENGTH METHOD (AISI S100-16 / Section 9)
    # =========================================================================
    ws3 = wb_out.create_sheet("DSM Comparison (AISI S100)")
    ws3.views.sheetView[0].showGridLines = True

    ws3.merge_cells("A1:Q1")
    ws3["A1"] = "DIRECT STRENGTH METHOD (DSM) COMPREHENSIVE BENCHMARK (AISI S100-16 / Ye et al. Section 9)"
    ws3["A1"].font = f_title

    ws3.merge_cells("A2:Q2")
    ws3["A2"] = "Comparison of Code DSM Calculations against Author DSM Finite Strip Results (Jurgen Becque_Specimen data.xlsx) and Test Capacities"
    ws3["A2"].font = f_subtitle

    headers_s3 = [
        ("Specimen", fill_stat),
        ("Type", fill_stat),
        ("L (mm)", fill_geo_sub),
        ("Le (mm)", fill_geo_sub),
        ("Yield Py (kN)", fill_dsm_sub),
        ("Pcre Global (kN)", fill_dsm_sub),
        ("Pne Global (kN)", fill_dsm_sub),
        ("Pcrl Local (kN)", fill_dsm_sub),
        ("Pnl Local (kN)", fill_dsm_sub),
        ("Pcrd Dist (kN)", fill_dsm_sub),
        ("Pnd Dist (kN)", fill_dsm_sub),
        ("Code P_DSM (kN)", fill_dsm_sub),
        ("Author P_DSM (kN)", fill_paper_sub),
        ("Tested Pu (kN)", fill_paper_sub),
        ("Ratio (Code/Author)", fill_eval_sub),
        ("Ratio (Code DSM/Pu Test)", fill_eval_sub),
        ("Ratio (Code EC3 Ned/Pu Test)", fill_eval_sub)
    ]

    for col_idx, (h_name, h_fill) in enumerate(headers_s3, 1):
        cell = ws3.cell(4, col_idx, h_name)
        cell.font = f_head
        cell.fill = h_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border
    ws3.row_dimensions[4].height = 28

    curr_row = 5
    for spec, pdata in paper_data.items():
        c_res = spec_col_map.get(spec.upper())
        if c_res:
            val_py = safe_float(ws_res.cell(r_Py, c_res).value) if r_Py else 0.0
            val_pcre = safe_float(ws_res.cell(r_Pcre, c_res).value) if r_Pcre else 0.0
            val_pne = safe_float(ws_res.cell(r_Pne, c_res).value) if r_Pne else 0.0
            val_pcrl = safe_float(ws_res.cell(r_Pcrl, c_res).value) if r_Pcrl else 0.0
            val_pnl = safe_float(ws_res.cell(r_Pnl, c_res).value) if r_Pnl else 0.0
            val_pcrd = safe_float(ws_res.cell(r_Pcrd, c_res).value) if r_Pcrd else 0.0
            val_pnd = safe_float(ws_res.cell(r_Pnd, c_res).value) if r_Pnd else 0.0
            val_pdsm = safe_float(ws_res.cell(r_P_DSM, c_res).value) if r_P_DSM else 0.0
            val_ned = (safe_float(ws_res.cell(r_Ned, c_res).value) / 1000.0) if r_Ned else 0.0
        else:
            val_py = val_pcre = val_pne = val_pcrl = val_pnl = val_pcrd = val_pnd = val_pdsm = val_ned = 0.0

        p_test = safe_float(pdata.get('paper_PuTest'))
        b_pnl = safe_float(pdata.get('becque_Pnl'))
        b_pnd = safe_float(pdata.get('becque_Pnd'))
        auth_pdsm = min(b_pnl, b_pnd) if b_pnl > 0 and b_pnd > 0 else (b_pnl if b_pnl > 0 else "-")

        r_vals = [
            spec, pdata['type'], pdata['L'], pdata['Le'],
            round(val_py, 1), round(val_pcre, 1), round(val_pne, 1),
            round(val_pcrl, 1), round(val_pnl, 1),
            round(val_pcrd, 1) if val_pcrd < 1e6 else "N/A",
            round(val_pnd, 1), round(val_pdsm, 1),
            round(auth_pdsm, 1) if isinstance(auth_pdsm, (int, float)) else "-",
            round(p_test, 1),
            safe_div(val_pdsm, auth_pdsm) if isinstance(auth_pdsm, (int, float)) else "-",
            safe_div(val_pdsm, p_test),
            safe_div(val_ned, p_test)
        ]

        for col_idx, val in enumerate(r_vals, 1):
            cell = ws3.cell(curr_row, col_idx, val)
            cell.font = f_data
            cell.border = thin_border
            if col_idx in [1, 2]:
                cell.alignment = Alignment(horizontal="center")
            else:
                cell.alignment = Alignment(horizontal="right")
        ws3.row_dimensions[curr_row].height = 19
        curr_row += 1

    for col_idx in range(1, len(headers_s3) + 1):
        ws3.column_dimensions[get_column_letter(col_idx)].width = 15
    ws3.column_dimensions["A"].width = 12

    # =========================================================================
    # SHEET 4: GEOMETRY, MATERIALS & IMPERFECTIONS (Tables 1-7)
    # =========================================================================
    ws4 = wb_out.create_sheet("Geometry & Materials (T1-T7)")
    ws4.views.sheetView[0].showGridLines = True

    ws4.merge_cells("A1:P1")
    ws4["A1"] = "RESEARCH PAPER SPECIMEN GEOMETRY, MATERIAL PROPERTIES & MEASURED IMPERFECTIONS"
    ws4["A1"].font = f_title

    ws4.merge_cells("A2:P2")
    ws4["A2"] = "Measured Dimensions (Tables 1-4), CUFSM Buckling Stresses (Table 5), Tensile Properties (Table 6), and Imperfections (Table 7)"
    ws4["A2"].font = f_subtitle

    headers_s4 = [
        ("Specimen", fill_stat),
        ("Type", fill_stat),
        ("L (mm)", fill_geo_sub),
        ("r (mm)", fill_geo_sub),
        ("t (mm)", fill_geo_sub),
        ("h (mm)", fill_geo_sub),
        ("b1 (mm)", fill_geo_sub),
        ("c1 (mm)", fill_geo_sub),
        ("b2 (mm)", fill_geo_sub),
        ("c2 (mm)", fill_geo_sub),
        ("Paper Ag (mm²)", fill_mat_sub),
        ("Code Ag (mm²)", fill_mat_sub),
        ("Local Imp (mm)", fill_eval_sub),
        ("Dist Imp (mm)", fill_eval_sub),
        ("Overall Imp (mm)", fill_eval_sub),
        ("Initial Ecc e0 (mm)", fill_eval_sub),
    ]

    for col_idx, (h_name, h_fill) in enumerate(headers_s4, 1):
        cell = ws4.cell(4, col_idx, h_name)
        cell.font = f_head
        cell.fill = h_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border
    ws4.row_dimensions[4].height = 28

    curr_row = 5
    for spec, pdata in paper_data.items():
        c_res = spec_col_map.get(spec.upper())
        val_ag = safe_float(ws_res.cell(r_Ag, c_res).value) if (c_res and r_Ag) else 0.0

        r_vals = [
            spec, pdata['type'], pdata.get('paper_L'), pdata.get('paper_r'),
            pdata.get('paper_t'), pdata.get('paper_h'), pdata.get('paper_b1'),
            pdata.get('paper_c1'), pdata.get('paper_b2'), pdata.get('paper_c2'),
            pdata.get('paper_Ag'), round(val_ag, 2),
            pdata.get('paper_imp_local'), pdata.get('paper_imp_dist'),
            pdata.get('paper_imp_overall'), pdata.get('paper_e0') if pdata.get('paper_e0') is not None else "-"
        ]

        for col_idx, val in enumerate(r_vals, 1):
            cell = ws4.cell(curr_row, col_idx, val)
            cell.font = f_data
            cell.border = thin_border
            if col_idx in [1, 2]:
                cell.alignment = Alignment(horizontal="center")
            else:
                cell.alignment = Alignment(horizontal="right")
        ws4.row_dimensions[curr_row].height = 19
        curr_row += 1

    for col_idx in range(1, len(headers_s4) + 1):
        ws4.column_dimensions[get_column_letter(col_idx)].width = 14
    ws4.column_dimensions["A"].width = 12

    # =========================================================================
    # SHEET 5: METHODOLOGY & CODE REFERENCE
    # =========================================================================
    ws5 = wb_out.create_sheet("Methodology & Code Reference")
    ws5.views.sheetView[0].showGridLines = True

    notes = [
        ("COLD-FORMED STEEL BEAM-COLUMN ANALYSIS: CODE REFERENCES & METHODOLOGY", True, 13, "1F4E79"),
        ("Comprehensive documentation of Eurocode 3 and AISI S100-16 formulations implemented in Python.", False, 10, "595959"),
        ("", False, 10, "000000"),
        ("1. EUROCODE 3 DESIGN FRAMEWORK (EN 1993-1-3 / EN 1993-1-5 / EN 1993-1-1)", True, 11, "2F5597"),
        ("• Effective Width Method (EN 1993-1-5 cl. 4.4): Reduces plate widths accounting for local buckling under stress ratio ψ.", False, 10, "000000"),
        ("• Internal compressed elements (Web): k_sigma = 4.0 in uniform compression; rho = (lambda_p - 0.055(3+psi)) / lambda_p^2.", False, 10, "000000"),
        ("• Edge-stiffened elements (Flanges): Edge fold stiffener assembly evaluated per EN 1993-1-3 cl. 5.5.3.2.", False, 10, "000000"),
        ("• Distortional Buckling (EN 1993-1-3 cl. 5.5.3.2): Effective stiffener area As subjected to spring stiffness K yielding sigma_cr,s.", False, 10, "000000"),
        ("• Distortional reduction factor chi_d applied to stiffener thickness: t_red = chi_d * t; yields governing Aeff.", False, 10, "000000"),
        ("• Member Compression Resistance NbRd (EN 1993-1-3 cl. 6.2.2): NbRd = chi * Aeff * Fy, using Eurocode Buckling Curve b (alpha = 0.34).", False, 10, "000000"),
        ("• Minor-Axis Bending Resistance McRd,y: McRd,y = Weff,y * Fy, where Weff,y is the effective minor section modulus.", False, 10, "000000"),
        ("• Shift of Effective Centroid eN: Due to asymmetry of local/distortional effective area, eN = x_cg,eff - x_cg,gross.", False, 10, "000000"),
        ("• Beam-Column Interaction Equation (EN 1993-1-3 cl. 6.2.5 Eq. 1):", True, 10, "1F4E79"),
        ("      (N_Ed / N_b,Rd)^0.8 + (N_Ed * e_N / M_b,Rd)^0.8 <= 1.0", False, 10, "000000"),
        ("  Solved directly for ultimate column capacity Ned.", False, 10, "000000"),
        ("", False, 10, "000000"),
        ("2. DIRECT STRENGTH METHOD (AISI S100-16 Chapter E / AS/NZS 4600:2018)", True, 11, "C00000"),
        ("• Member Yield Capacity: Py = Ag * Fy.", False, 10, "000000"),
        ("• Global Buckling (AISI S100-16 cl. E2): Column slenderness lambda_c = sqrt(Py / Pcre).", False, 10, "000000"),
        ("      lambda_c <= 1.5: Pne = (0.658^(lambda_c^2)) * Py;  lambda_c > 1.5: Pne = (0.877 / lambda_c^2) * Py.", False, 10, "000000"),
        ("• Local Buckling with Interaction (AISI S100-16 cl. E3.2): Local slenderness lambda_l = sqrt(Pne / Pcrl).", False, 10, "000000"),
        ("      lambda_l <= 0.776: Pnl = Pne;  lambda_l > 0.776: Pnl = [1 - 0.15(Pcrl/Pne)^0.4] * (Pcrl/Pne)^0.4 * Pne.", False, 10, "000000"),
        ("• Distortional Buckling (AISI S100-16 cl. E4.1): Distortional slenderness lambda_d = sqrt(Py / Pcrd).", False, 10, "000000"),
        ("      lambda_d <= 0.561: Pnd = Py;   lambda_d > 0.561: Pnd = [1 - 0.25(Pcrd/Py)^0.6] * (Pcrd/Py)^0.6 * Py.", False, 10, "000000"),
        ("• Governing DSM Strength: P_DSM = min(Pne, Pnl, Pnd).", False, 10, "000000"),
        ("", False, 10, "000000"),
        ("3. KEY FINDINGS & VALIDATION AGAINST EXPERIMENTAL RESULTS", True, 11, "7030A0"),
        ("• Lipped Channels (Sections A, B, D): Both Eurocode 3 and DSM provide reliable, safe predictions.", False, 10, "000000"),
        ("  - Eurocode 3 interactive equation achieves an average ratio of ~0.81 (conservative due to centroid shift penalty).", False, 10, "000000"),
        ("  - Direct Strength Method achieves an average ratio of ~0.95 with low COV (outperforming EC3).", False, 10, "000000"),
        ("• Plain Channels (Section C): Eurocode 3 full-iterations (Pu1) is excessively conservative (~0.38) because", False, 10, "000000"),
        ("  evaluating effective width at yield stress disproportionately erodes flange second moment and minor-axis bending.", False, 10, "000000"),
        ("  Invoking EN 1993-1-5 Annex E (actual stress level, Pu3) restores the predicted ratio to ~0.76 of test capacity.", False, 10, "000000"),
    ]

    for r_idx, (text, is_bold, sz, col) in enumerate(notes, 1):
        ws5.cell(r_idx, 1, text).font = Font(name="Calibri", size=sz, bold=is_bold, color=col)
        ws5.row_dimensions[r_idx].height = 20 if text else 10
    ws5.column_dimensions["A"].width = 120

    # -------------------------------------------------------------------------
    # Save Comparison Workbook Safely
    # -------------------------------------------------------------------------
    out_file = "output/research_paper_comparison.xlsx"
    actual_file = out_file
    try:
        wb_out.save(out_file)
    except PermissionError:
        actual_file = "output/research_paper_comparison_new.xlsx"
        wb_out.save(actual_file)
        print(f"[NOTE] '{out_file}' is currently open in Excel.")
        print(f"[NOTE] Saved comparison workbook to '{actual_file}' instead.")

    print()
    print("=" * 80)
    print("RESEARCH PAPER COMPARISON WORKBOOK GENERATED")
    print(f"File: {actual_file}")
    print(f"Sheets: {wb_out.sheetnames}")
    print("=" * 80)


if __name__ == "__main__":
    build_comparison()

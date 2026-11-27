"""
excel_report.py

Comprehensive Cold-Formed Steel Beam-Column Excel Report Generator.
Includes ALL 17 analytical property groups, detailed multi-iteration EWM local buckling,
distortional buckling, global buckling, DSM, research paper validation,
rounded corner gross area calculations, and the dedicated Excel Benchmark Match validation sheet.
"""

import os
import math
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


class ExcelReportGenerator:

    def __init__(self, output_file="output/analysis_results.xlsx"):
        self.output_file = output_file
        self.sections = []

    def add_section(self, section):
        self.sections.append(section)

    @staticmethod
    def get(obj, name, default=0.0):
        if obj is None:
            return default
        return getattr(obj, name, default)

    @staticmethod
    def get_plate(sec, plate_name):
        if sec is None or not hasattr(sec, "plates"):
            return None
        for p in sec.plates:
            if p.name.strip().upper() == plate_name.strip().upper():
                return p
        return None

    def plate_attr(self, sec, plate_name, attr, default=0.0):
        p = self.get_plate(sec, plate_name)
        if p is None:
            return default
        val = getattr(p, attr, default)
        return default if val is None else val

    @staticmethod
    def get_paper(sec_name, attr, default="N/A"):
        from core.benchmark_data import PAPER_BENCHMARK
        s_clean = str(sec_name or "").strip()
        data = PAPER_BENCHMARK.get(s_clean)
        if not data:
            for k, v in PAPER_BENCHMARK.items():
                if k.upper() == s_clean.upper():
                    data = v
                    break
        if data and attr in data and data[attr] is not None:
            return data[attr]
        return default

    @staticmethod
    def calc_ratio(num, denom):
        try:
            n = float(num)
            d = float(denom)
            if d > 0:
                return round(n / d, 3)
        except (ValueError, TypeError):
            pass
        return "N/A"

    @staticmethod
    def calc_diff(val1, val2):
        try:
            v1 = float(val1)
            v2 = float(val2)
            return round(v1 - v2, 3)
        except (ValueError, TypeError):
            pass
        return "N/A"

    def get_groups(self):
        """
        Returns property groups matching the exact values and formulas
        calculated in 2iteration each (version 1).xlsx (Sheet1 & Sheet2).
        """
        return [
            (
                "1. SECTION INPUT & MATERIAL (Sheet1)",
                [
                    ("Section Name", lambda s: s.name),
                    ("Flange Width, b (mm) [Sheet1!B2]", lambda s: s.b),
                    ("Web Depth, h (mm) [Sheet1!B3]", lambda s: s.h),
                    ("Lip Depth, c (mm) [Sheet1!B4]", lambda s: s.lip),
                    ("Thickness, t (mm) [Sheet1!B5]", lambda s: s.t),
                    ("Inner Corner Radius, r1 (mm) [Sheet1!B13]", lambda s: getattr(s, "r_i", 0.0)),
                    ("Member Length, L (mm) [Sheet1!B14]", lambda s: s.length),
                    ("Applied Axial Load, P (N) [Sheet1!B7]", lambda s: self.get(s.load, "P", 1.0)),
                    ("Yield Strength, fy (MPa) [Sheet1!B6]", lambda s: s.material.Fy),
                    ("Elastic Modulus, E (MPa) [Sheet1!B8]", lambda s: s.material.E),
                    ("Poisson's Ratio, v [Sheet1!B9]", lambda s: s.material.nu),
                    ("Material Factor, epsilon [Sheet1!B11]", lambda s: math.sqrt(235.0 / s.material.Fy) if s.material.Fy > 0 else 1.0),
                ]
            ),
            (
                "2. GROSS SECTION & TORSIONAL PROPERTIES (Sheet1 & Sheet2!Z)",
                [
                    ("★  Gross Area, Ag (mm^2) [Sheet1!B12]", lambda s: getattr(s.effective, "_Ag_sheet1", s.gross.area)),
                    ("★  Gross Centroid X, cx (mm) [Sheet1!B10]", lambda s: getattr(s.effective, "_cx_gross_sheet1", s.gross.cx)),
                    ("★  Gross Centroid Y, cy (mm) [Sheet1!E10]", lambda s: getattr(s.effective, "_cy_gross_sheet1", s.gross.cy)),
                    ("★  Gross Moment of Area Major, Ixx (mm^4) [Sheet1!G10]", lambda s: getattr(s.effective, "_Ixx_gross_sheet1", s.gross.Ix)),
                    ("★  Gross Moment of Area Minor, Iyy (mm^4) [Sheet1!I10]", lambda s: getattr(s.effective, "_Iyy_gross_sheet1", s.gross.Iy)),
                    ("Mean Corner Radius, Rm (mm) [Sheet2!C1]", lambda s: max(0.0, getattr(s, "r_i", 0.0) - s.t / 2.0)),
                    ("Flat Flange Width, b_flange (mm) [Sheet2!C7]", lambda s: max(0.0, s.b - (2.0 * getattr(s, "r_i", 0.0) + s.t))),
                    ("Flat Web Width, b_web (mm) [Sheet2!C8]", lambda s: max(0.0, s.h - (2.0 * getattr(s, "r_i", 0.0) + s.t))),
                    ("Flat Lip Width, b_lip (mm) [Sheet2!C9]", lambda s: max(0.0, s.lip - (getattr(s, "r_i", 0.0) * (1.0 - 0.707107) + s.t / 2.0)) if s.lip > 0.0 else 0.0),
                    ("Shear Modulus, g (MPa) [Sheet2!Z1]", lambda s: s.buckling.g_shear),
                    ("★  Torsion Constant, It (mm^4) [Sheet2!Z2]", lambda s: s.buckling.It_torsion),
                    ("★  Warping Constant, Iw (mm^6) [Sheet2!Z6]", lambda s: s.buckling.Iw_warping),
                    ("★  Shear Center X, Xs (mm) [Sheet2!Z13]", lambda s: s.buckling.Xs),
                    ("Shear Center Y, Zs (mm) [Sheet2!Z15]", lambda s: s.buckling.Zs),
                    ("★  Shear Center Distance, Yo (mm) [Sheet2!Z17]", lambda s: s.buckling.Yo),
                    ("Shear Center Distance, Zo (mm) [Sheet2!Z18]", lambda s: s.buckling.Zo),
                ]
            ),
            (
                "3. LOCAL BUCKLING - FINAL CONVERGED (Sheet2!M)",
                [
                    ("Stress Sigma 1 (MPa) [Sheet2!M11]", lambda s: getattr(s.effective, "_sigma1_3", 0.0)),
                    ("Stress Sigma 2 (MPa) [Sheet2!M12]", lambda s: getattr(s.effective, "_sigma2_3", 0.0)),
                    ("Stress Ratio, psi [Sheet2!O12]", lambda s: getattr(s.effective, "_psi_3", 1.0)),
                    ("Flange Buckling Coeff, k_sigma [Sheet2!O13]", lambda s: getattr(s.effective, "_k_3", 4.0)),
                    ("Flange Slenderness, lambda_f [Sheet2!M13]", lambda s: getattr(s.effective, "_lam_f3", 0.0)),
                    ("Flange Reduction Factor, rho_f [Sheet2!M17]", lambda s: getattr(s.effective, "_rho_f3", 1.0)),
                    ("★  Flange Effective Width, beff_flange (mm) [Sheet2!M21]", lambda s: getattr(s.effective, "_beff_f3", 0.0)),
                    ("Flange Sub-panel 1, be1 (mm) [Sheet2!O21]", lambda s: getattr(s.effective, "_be1_3", 0.0)),
                    ("Flange Sub-panel 2, be2 (mm) [M21-O21]", lambda s: getattr(s.effective, "_be2_3", 0.0)),
                    ("Web Slenderness, lambda_w [Sheet2!M14]", lambda s: getattr(s.effective, "_lam_w3", 0.0)),
                    ("Web Reduction Factor, rho_w [Sheet2!M18]", lambda s: getattr(s.effective, "_rho_w3", 1.0)),
                    ("★  Web Effective Width, beff_web (mm) [Sheet2!M22]", lambda s: getattr(s.effective, "_beff_w3", 0.0)),
                    ("Lip Slenderness, lambda_l [Sheet2!M15]", lambda s: getattr(s.effective, "_lam_l3", 0.0)),
                    ("Lip Reduction Factor, rho_l [Sheet2!M19]", lambda s: getattr(s.effective, "_rho_l3", 1.0)),
                    ("★  Lip Effective Width, beff_lip (mm) [Sheet2!M23]", lambda s: getattr(s.effective, "_beff_l3", 0.0)),
                    ("Local Effective Centroid X, cent (mm) [Sheet2!M25]", lambda s: getattr(s.effective, "_cx_3", s.effective.cx)),
                    ("Local Neutral Axis Shift, En (mm) [Sheet2!M26]", lambda s: getattr(s.effective, "_en_3", s.effective.en_x)),
                ]
            ),
            (
                "4. DISTORTIONAL BUCKLING & FINAL Aeff (Sheet2!R, U, AF)",
                [
                    ("Lip Slenderness, lambda_lip [Sheet2!R7]", lambda s: s.buckling.lambda_lip),
                    ("Lip Reduction Factor, rho_lip [Sheet2!R8]", lambda s: s.buckling.rho_lip),
                    ("Effective Lip Length, ceff_lip (mm) [Sheet2!R9]", lambda s: s.buckling.Ceff),
                    ("★  Effective Stiffener Area, As (mm^2) [Sheet2!R14]", lambda s: s.buckling.As_stiffener),
                    ("Stiffener Centroid y, Cent_a-a (mm) [Sheet2!R15]", lambda s: s.buckling.Cent_stiffener_y),
                    ("Stiffener Centroid x, Cent_a-a (mm) [Sheet2!R16]", lambda s: getattr(s.buckling, "R16_dist", 0.0)),
                    ("Stiffener Arm, b1 (mm) [Sheet2!R17]", lambda s: s.buckling.centroid_stiffener),
                    ("★  Spring Stiffness, K (N/mm^2) [Sheet2!R18]", lambda s: s.buckling.k1),
                    ("★  Stiffener Inertia, Is (mm^4) [Sheet2!U13]", lambda s: s.buckling.Is_stiffener),
                    ("★  Critical Elastic Stress, sigma_crs (MPa) [Sheet2!R19]", lambda s: s.buckling.sigma_cr_s),
                    ("Local Resistance for sigma_com, NEd (N) [Sheet2!U11]", lambda s: s.buckling.Ned_local),
                    ("Compressive Stress, sigma_com (MPa) [Sheet2!U12]", lambda s: s.buckling.Sigma_com),
                    ("★  Distortional Slenderness, lambda_d [Sheet2!R20]", lambda s: s.buckling.lambda_d),
                    ("★  Distortional Reduction Factor, xi_d [Sheet2!R21]", lambda s: s.buckling.chi_d),
                    ("Reduced Stiffener Area, As_red (mm^2) [Sheet2!R22]", lambda s: s.buckling.As_red),
                    ("Reduced Stiffener Thickness, t_red (mm) [Sheet2!R23]", lambda s: s.buckling.t_red),
                    ("Corner Area (Full t), A_r1 (mm^2) [Sheet2!U22]", lambda s: getattr(s.buckling, "U22_corner", 0.0)),
                    ("Corner Area (Reduced t_red), A_r2 (mm^2) [Sheet2!U23]", lambda s: getattr(s.buckling, "U23_corner", 0.0)),
                    ("★  Final Effective Area, Aeff (mm^2) [Sheet2!R24]", lambda s: s.buckling.Aeff_distortional),
                    ("★  Distortional Effective Centroid, eff_cent (mm) [Sheet2!R26]", lambda s: getattr(s.buckling, "eff_cent_distortional", s.effective.cx)),
                    ("Distortional Neutral Axis Shift, EN (mm) [Sheet2!R27]", lambda s: getattr(s.buckling, "en_distortional", s.effective.en_x)),
                    ("★  Minor-Axis Effective Inertia, Ieff (mm^4) [Sheet2!AF9]", lambda s: getattr(s.buckling, "Ieff_distortional", s.effective.Iy)),
                    ("Effective Distance, yeff (mm) [Sheet2!AF12]", lambda s: getattr(s.buckling, "yeff_distortional", s.effective.cx)),
                    ("★  Effective Section Modulus, Weff (mm^3) [Sheet2!AF13]", lambda s: s.buckling.Weff_distortional),
                    ("★  Cross-Section Moment Resistance, Mcrd (kN-m) [Sheet2!AF14]", lambda s: s.buckling.Mcrd / 1e6),
                ]
            ),
            (
                "5. GLOBAL BUCKLING, LTB & FINAL CAPACITY (Sheet2!Z, AC, AF, AI)",
                [
                    ("Buckling Length, Lt (mm) [Sheet2!Z4]", lambda s: s.buckling.Lt),
                    ("Effective Torsional Length, Lt_eff (mm) [Sheet2!Z5]", lambda s: s.buckling.Lt_eff),
                    ("Radius of Gyration Sq Minor, iy^2 (mm^2) [Sheet2!Z9]", lambda s: s.buckling.iy2),
                    ("Radius of Gyration Sq Major, iz^2 (mm^2) [Sheet2!Z12]", lambda s: s.buckling.iz2),
                    ("Polar Radius of Gyration Sq, io^2 (mm^2) [Sheet2!Z19]", lambda s: s.buckling.io2),
                    ("Single-Symmetric Beta Factor [Sheet2!Z20]", lambda s: s.buckling.beta),
                    ("Buckling Curve Imperfection, alpha [Sheet2!Z21]", lambda s: s.buckling.alpha_class_b),
                    ("★  Torsional Buckling Load, Ncr,T (N) [Sheet2!AC8]", lambda s: s.buckling.Ncr_T),
                    ("★  Minor Flexural Buckling Load, Ncr,y (N) [Sheet2!AC9]", lambda s: s.buckling.Ncr_y),
                    ("★  Major Flexural Buckling Load, Ncr,z (N) [Sheet2!AC12]", lambda s: s.buckling.Ncr_z),
                    ("★  Flexural-Torsional Buckling Load, Ncr,TF (N) [Sheet2!AC13]", lambda s: s.buckling.Ncr_FT),
                    ("★  Governing Critical Load, Ncr (N) [Sheet2!AC14]", lambda s: s.buckling.Ncr_min),
                    ("Non-dimensional Slenderness, lambda_bar [Sheet2!AF5]", lambda s: s.buckling.lambda_dash),
                    ("Buckling Parameter, phi [Sheet2!AF6]", lambda s: s.buckling.Phi),
                    ("★  Global Reduction Factor, chi [Sheet2!AF7]", lambda s: s.buckling.chi_global),
                    ("★  Compressive Member Resistance, NbRd (kN) [Sheet2!AF8]", lambda s: s.buckling.NbRd / 1000.0),
                    ("★  Elastic Critical Moment, Mcr (N-mm) [Sheet2!AI15]", lambda s: s.buckling.Mcr),
                    ("LTB Relative Slenderness, Lambda_lt [Sheet2!AI16]", lambda s: s.buckling.Lambda_lt),
                    ("LTB Parameter, phi_lt [Sheet2!AI18]", lambda s: s.buckling.Phi_lt),
                    ("★  LTB Reduction Factor, chi_lt [Sheet2!AI19]", lambda s: s.buckling.chi_lt),
                    ("★  LTB Moment Resistance, MbRd (kN-m) [Sheet2!AI20]", lambda s: s.buckling.MbRd / 1e6),
                    ("★  Final Combined Beam-Column Resistance, Ned (kN) [Sheet2!AF15]", lambda s: s.buckling.Ned_global / 1000.0),
                ]
            ),
        ]

    def save(self):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Section Results"

        # Styles
        font_hdr = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        fill_hdr = PatternFill("solid", fgColor="1B365D")  # Dark Blue

        font_grp = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        fill_grp = PatternFill("solid", fgColor="2E5B88")  # Medium Blue

        font_lbl = Font(name="Calibri", size=10)
        font_lbl_star = Font(name="Calibri", size=10, bold=True, color="1B365D")
        font_val = Font(name="Calibri", size=10)

        # Highlight for Program_Benchmark (Program.xlsx)
        font_bench_hdr = Font(name="Calibri", size=11, bold=True, color="7F4B00")
        fill_bench_hdr = PatternFill("solid", fgColor="FFE699")  # Gold

        font_bench_val = Font(name="Calibri", size=10, bold=True, color="1B365D")
        fill_bench_val = PatternFill("solid", fgColor="FFF2CC")  # Light Gold

        thin_border = Border(
            left=Side(style="thin", color="D9D9D9"),
            right=Side(style="thin", color="D9D9D9"),
            top=Side(style="thin", color="D9D9D9"),
            bottom=Side(style="thin", color="D9D9D9")
        )

        bench_border = Border(
            left=Side(style="medium", color="D4A017"),
            right=Side(style="medium", color="D4A017"),
            top=Side(style="thin", color="D4A017"),
            bottom=Side(style="thin", color="D4A017")
        )

        # Row 1: Headers
        ws.cell(1, 1, "Property / Parameter").font = font_hdr
        ws.cell(1, 1).fill = fill_hdr
        ws.cell(1, 1).alignment = Alignment(horizontal="left", vertical="center")

        col_idx = 2
        bench_col = None
        for sec in self.sections:
            cell = ws.cell(1, col_idx)
            is_benchmark = ("program" in sec.name.lower() or "benchmark" in sec.name.lower())
            r_val = getattr(sec, "r_i", 0.0)
            if is_benchmark:
                bench_col = col_idx
                cell.value = f"{sec.name} (Program.xlsx)"
                cell.font = font_bench_hdr
                cell.fill = fill_bench_hdr
                cell.border = bench_border
            elif r_val > 0.01:
                cell.value = f"{sec.name} (r={r_val:.1f}mm)"
                cell.font = font_hdr
                cell.fill = fill_hdr
                cell.border = thin_border
            else:
                cell.value = f"{sec.name} (r=0mm)"
                cell.font = font_hdr
                cell.fill = fill_hdr
                cell.border = thin_border
            cell.alignment = Alignment(horizontal="center", vertical="center")
            col_idx += 1

        current_row = 2
        groups = self.get_groups()

        for grp_title, props in groups:
            # Group Header Row
            ws.cell(current_row, 1, grp_title).font = font_grp
            ws.cell(current_row, 1).fill = fill_grp
            ws.cell(current_row, 1).alignment = Alignment(horizontal="left", vertical="center")

            for c in range(2, len(self.sections) + 2):
                cell = ws.cell(current_row, c)
                cell.fill = fill_grp
                cell.border = thin_border

            current_row += 1

            # Property Rows
            for prop_name, getter in props:
                lbl_cell = ws.cell(current_row, 1, prop_name)
                if prop_name.startswith("★"):
                    lbl_cell.font = font_lbl_star
                else:
                    lbl_cell.font = font_lbl
                lbl_cell.alignment = Alignment(horizontal="left", vertical="center")
                lbl_cell.border = thin_border

                for c_idx, sec in enumerate(self.sections, start=2):
                    cell = ws.cell(current_row, c_idx)
                    try:
                        val = getter(sec)
                        if isinstance(val, float):
                            cell.value = round(val, 4)
                        else:
                            cell.value = val
                    except Exception:
                        cell.value = "N/A"

                    if c_idx == bench_col:
                        cell.font = font_bench_val
                        cell.fill = fill_bench_val
                        cell.border = bench_border
                    else:
                        cell.font = font_val
                        cell.border = thin_border

                    cell.alignment = Alignment(horizontal="right", vertical="center")

                current_row += 1

            # Spacing between groups
            current_row += 1

        # Adjust column widths
        ws.column_dimensions["A"].width = 65
        for col in range(2, len(self.sections) + 2):
            col_letter = get_column_letter(col)
            ws.column_dimensions[col_letter].width = 24

        # Freeze first row and first column
        ws.freeze_panes = "B2"

        # Sheet 2: Dedicated Benchmark Validation against Program.xlsx
        self.add_benchmark_validation_sheet(wb)

        # Sheet 3: Dedicated Section Diagrams Sheet
        self.add_section_diagrams_sheet(wb)

        # Save workbook safely
        os.makedirs(os.path.dirname(self.output_file) or ".", exist_ok=True)
        try:
            wb.save(self.output_file)
            print(f"\nReport saved successfully to {self.output_file}")
        except PermissionError:
            alt_file = self.output_file.replace(".xlsx", "_new.xlsx")
            wb.save(alt_file)
            print(f"\n[NOTE] '{self.output_file}' is currently locked. Saved to '{alt_file}' instead.")

    def add_benchmark_validation_sheet(self, wb):
        ws2 = wb.create_sheet(title="Excel Benchmark Match")

        title_font = Font(name="Calibri", size=13, bold=True, color="1B365D")
        sub_font = Font(name="Calibri", size=10, italic=True)
        hdr_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        hdr_fill = PatternFill("solid", fgColor="1B365D")
        match_font = Font(name="Calibri", size=10, bold=True, color="006100")
        match_fill = PatternFill("solid", fgColor="C6EFCE")  # Soft Green
        thin_b = Border(
            left=Side(style="thin", color="D9D9D9"),
            right=Side(style="thin", color="D9D9D9"),
            top=Side(style="thin", color="D9D9D9"),
            bottom=Side(style="thin", color="D9D9D9")
        )

        bench_sec = None
        for s in self.sections:
            if "program" in s.name.lower() or "benchmark" in s.name.lower():
                bench_sec = s
                break

        if not bench_sec and self.sections:
            bench_sec = self.sections[0]

        ws2.cell(1, 1, "EXCEL BENCHMARK (2iteration each (version 1).xlsx) vs PYTHON PIPELINE VALIDATION").font = title_font
        ws2.cell(2, 1, f"Inputs: b={getattr(bench_sec, 'b', 64.79):.2f} mm, h={getattr(bench_sec, 'h', 174.94):.2f} mm, c={getattr(bench_sec, 'lip', 17.965):.3f} mm, t={getattr(bench_sec, 't', 1.52):.2f} mm, r1={getattr(bench_sec, 'r_i', 4.2):.2f} mm, fy={getattr(bench_sec.material, 'Fy', 447.8):.1f} MPa, E={getattr(bench_sec.material, 'E', 195706.0):.1f} MPa, L={getattr(bench_sec, 'length', 1000.2):.1f} mm, P={getattr(bench_sec.load, 'P', 1.0):.1f} N").font = sub_font

        headers = [
            "Analytical Stage",
            "Parameter Description",
            "Excel Cell Ref",
            "Excel Formula / Source",
            "Excel Sheet Value",
            "Python Pipeline Value",
            "Difference %",
            "Status"
        ]

        for col_idx, h in enumerate(headers, start=1):
            cell = ws2.cell(4, col_idx, h)
            cell.font = hdr_font
            cell.fill = hdr_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin_b

        prog_wb = None
        for p_cand in [
            "Excel Format/2iteration each (version 1).xlsx",
            "../Excel Format/2iteration each (version 1).xlsx",
            "Excel Format/Program.xlsx",
            "../Excel Format/Program.xlsx",
        ]:
            if os.path.exists(p_cand):
                try:
                    prog_wb = openpyxl.load_workbook(p_cand, data_only=True)
                    break
                except Exception:
                    pass

        eff = getattr(bench_sec, "effective", None)
        bk = getattr(bench_sec, "buckling", None)
        gr = getattr(bench_sec, "gross", None)

        validation_rows = [
            # 1. Gross Properties
            ("1. Gross Properties", "Gross Area, Ag (mm^2)", "Sheet1!B12", "=t*(2*b+h+2*c)-3*(pi/2*r1*t)", 487.4001, getattr(eff, "_Ag_sheet1", getattr(gr, "area", 0.0))),
            ("1. Gross Properties", "Centroid X-coord, cx (mm)", "Sheet1!B10", "=((b-t)^2+2*(b-t)*(c-t/2))/(h-t+2*(b-t)+2*(c-t/2))", 18.4832, getattr(eff, "_cx_gross_sheet1", getattr(gr, "cx", 0.0))),
            ("1. Gross Properties", "Centroid Y-coord, cy (mm)", "Sheet1!E10", "=(h-t)/2", 86.7100, getattr(eff, "_cy_gross_sheet1", getattr(gr, "cy", 0.0))),
            ("1. Gross Properties", "Moment of Area Major, Ixx (mm^4)", "Sheet1!G10", "Sheet1 formula", 2427151.1979, getattr(eff, "_Ixx_gross_sheet1", getattr(gr, "Ix", 0.0))),
            ("1. Gross Properties", "Moment of Area Minor, Iyy (mm^4)", "Sheet1!I10", "Sheet1 formula", 292397.8699, getattr(eff, "_Iyy_gross_sheet1", getattr(gr, "Iy", 0.0))),
            ("1. Gross Properties", "Torsional Constant, It (mm^4)", "Sheet2!Z2", "=(((b+c)*2+h)-4*t)/3*t^3", 391.4144, getattr(bk, "It_torsion", 0.0)),
            ("1. Gross Properties", "Warping Constant, Iw (mm^6)", "Sheet2!Z6", "Sheet2 thin-wall formula", 1163591440.8700, getattr(bk, "Iw_warping", 0.0)),
            ("1. Gross Properties", "Shear Center, Xs (mm)", "Sheet2!Z13", "=-(t*C7/(12*Ixx))*(3*C7*C8^2+6*C9*C8^2-8*C9^3)", -20.2168, getattr(bk, "Xs", 0.0)),
            ("1. Gross Properties", "Shear Center Distance, Yo (mm)", "Sheet2!Z17", "=Xs-Xcg", -38.6999, getattr(bk, "Yo", 0.0)),
            ("1. Gross Properties", "Shear Modulus, G (MPa)", "Sheet2!Z1", "=(E/2)*(1+nu)", 127208.90, getattr(bk, "g_shear", 0.0)),

            # 2. Local Buckling (Iter 1)
            ("2. Local Buckling (Iter 1)", "Flange Slenderness, lambda_f1", "Sheet2!C13", "=(C7/t)/(28.4*eps*2)", 0.8773, getattr(eff, "_lam_f1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Flange Reduction, rho_f1", "Sheet2!C17", "=IF(C13<=0.673,1,(C13-0.22)/C13^2)", 0.8540, getattr(eff, "_rho_f1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Flange Effective Width, beff_f1 (mm)", "Sheet2!C21", "=C7*C17", 46.8598, getattr(eff, "_beff_f1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Flange Sub-width, E21 (mm)", "Sheet2!E21", "=IF(C21=C7,C21,C21/2)", 23.4299, getattr(eff, "_E21", 0.0)),
            ("2. Local Buckling (Iter 1)", "Web Slenderness, lambda_w1", "Sheet2!C14", "=(C8/t)/(28.4*eps*2)", 2.6385, getattr(eff, "_lam_w1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Web Reduction, rho_w1", "Sheet2!C18", "=IF(C14<=0.673,1,(C14-0.22)/C14^2)", 0.3474, getattr(eff, "_rho_w1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Web Effective Width, beff_w1 (mm)", "Sheet2!C22", "=C8*C18", 57.3287, getattr(eff, "_beff_w1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Lip Slenderness, lambda_l1", "Sheet2!C15", "=(C9/t)/(28.4*eps*sqrt(0.43))", 0.7790, getattr(eff, "_lam_l1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Lip Reduction, rho_l1", "Sheet2!C19", "=IF(C15<=0.748,1,(C15-0.188)/C15^2)", 0.9739, getattr(eff, "_rho_l1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Lip Effective Width, beff_l1 (mm)", "Sheet2!C23", "=C9*C19", 15.5576, getattr(eff, "_beff_l1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Effective Area (Iter 1), Aeff_1 (mm^2)", "Sheet2!C30", "=t*(2*C21+C22+2*C23)", 276.8884, getattr(eff, "_Aeff_1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Centroid X after Iter 1, cx_1 (mm)", "Sheet2!C25", "=(C21*C7+2*C23*(b-t))/(2*C21+C22+2*C23)", 24.9219, getattr(eff, "_cx_1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Neutral Axis Shift Iter 1, en_1 (mm)", "Sheet2!C26", "=C25-Sheet1!B10", 6.4387, getattr(eff, "_en_1", 0.0)),

            # 3. Local Buckling (Iter 2)
            ("3. Local Buckling (Iter 2)", "Stress Sigma 1 (Iter 2) (MPa)", "Sheet2!H11", "=P/Aeff_1+((C7-en_1)*cx)/Ixx", 0.003980, getattr(eff, "_sigma1_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Stress Sigma 2 (Iter 2) (MPa)", "Sheet2!H12", "=P/Aeff_1-(en_1*cx)/Ixx", 0.003563, getattr(eff, "_sigma2_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Stress Ratio, psi (Iter 2)", "Sheet2!J12", "=H12/H11", 0.8950, getattr(eff, "_psi_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Flange Buckling Coeff, k_2", "Sheet2!J13", "=8.2/(1.05+psi_2)", 4.2159, getattr(eff, "_k_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Flange Slenderness, lambda_f2", "Sheet2!H13", "=(H7/t)/(28.4*eps*sqrt(k_2))", 0.7298, getattr(eff, "_lam_f2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Flange Reduction, rho_f2", "Sheet2!H17", "=IF(H13<=0.673,1,(H13-0.055*(3+psi_2))/H13^2)", 0.9680, getattr(eff, "_rho_f2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Flange Effective Width, beff_f2 (mm)", "Sheet2!H21", "=H7*H17", 45.3612, getattr(eff, "_beff_f2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Web Effective Width, beff_w2 (mm)", "Sheet2!H22", "=H8*H18", 47.5324, getattr(eff, "_beff_w2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Lip Effective Width, beff_l2 (mm)", "Sheet2!H23", "=H9*H19", 15.4248, getattr(eff, "_beff_l2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Effective Area (Iter 2), Aeff_2 (mm^2)", "Sheet2!H24", "=t*(2*H21+H22+2*H23)", 257.0388, getattr(eff, "_Aeff_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Centroid X after Iter 2, cx_2 (mm)", "Sheet2!H25", "=(H21*C7+2*H23*(b-t))/(2*H21+H22+2*H23)", 26.2608, getattr(eff, "_cx_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Neutral Axis Shift Iter 2, en_2 (mm)", "Sheet2!H26", "=H25-Sheet1!B10", 7.7777, getattr(eff, "_en_2", 0.0)),

            # 4. Local Buckling (Final / Iter 3)
            ("4. Local Buckling (Final)", "Stress Sigma 1 (Iter 3) (MPa)", "Sheet2!M11", "=P/Aeff_2+((C7-abs(en_2))*cx)/Ixx", 0.004249, getattr(eff, "_sigma1_3", 0.0)),
            ("4. Local Buckling (Final)", "Stress Sigma 2 (Iter 3) (MPa)", "Sheet2!M12", "=P/Aeff_2-(abs(en_2)*cx)/Ixx", 0.003831, getattr(eff, "_sigma2_3", 0.0)),
            ("4. Local Buckling (Final)", "Stress Ratio, psi_3", "Sheet2!O12", "=M12/M11", 0.9017, getattr(eff, "_psi_3", 0.0)),
            ("4. Local Buckling (Final)", "Flange Buckling Coeff, k_3", "Sheet2!O13", "=8.2/(1.05+psi_3)", 4.2015, getattr(eff, "_k_3", 0.0)),
            ("4. Local Buckling (Final)", "Flange Slenderness, lambda_f3", "Sheet2!M13", "=(M7/t)/(28.4*eps*sqrt(k_3))", 0.7077, getattr(eff, "_lam_f3", 0.0)),
            ("4. Local Buckling (Final)", "Flange Reduction, rho_f3", "Sheet2!M17", "=IF(M13<=0.673,1,(M13-0.055*(3+psi_3))/M13^2)", 0.9846, getattr(eff, "_rho_f3", 0.0)),
            ("4. Local Buckling (Final)", "Final Flange Effective Width, beff_f3 (mm)", "Sheet2!M21", "=M7*M17", 44.6624, getattr(eff, "_beff_f3", 0.0)),
            ("4. Local Buckling (Final)", "Final Web Effective Width, beff_w3 (mm)", "Sheet2!M22", "=M8*M18", 44.4387, getattr(eff, "_beff_w3", 0.0)),
            ("4. Local Buckling (Final)", "Final Lip Effective Width, beff_l3 (mm)", "Sheet2!M23", "=M9*M19", 15.3811, getattr(eff, "_beff_l3", 0.0)),
            ("4. Local Buckling (Final)", "Final Local Effective Area, Aeff_3 (mm^2)", "Sheet2!M24", "=t*(2*M21+M22+2*M23)", 250.0789, getattr(eff, "_Aeff_3", 0.0)),
            ("4. Local Buckling (Final)", "Final Local Centroid X, cx_3 (mm)", "Sheet2!M25", "=(M21*C7+2*M23*(b-t))/(2*M21+M22+2*M23)", 26.7250, getattr(eff, "_cx_3", 0.0)),
            ("4. Local Buckling (Final)", "Final Local Shift, en_3 (mm)", "Sheet2!M26", "=M25-Sheet1!B10", 8.2419, getattr(eff, "_en_3", 0.0)),

            # 5. Distortional Buckling
            ("5. Distortional Buckling", "Lip Slenderness, lambda_lip", "Sheet2!R7", "=(c/t)/(28.4*eps*sqrt(0.5))", 0.8124, getattr(bk, "lambda_lip", 0.0)),
            ("5. Distortional Buckling", "Lip Reduction Factor, rho_lip", "Sheet2!R8", "=IF(R7<=0.673,1,(R7-0.22)/R7^2)", 0.8976, getattr(bk, "rho_lip", 0.0)),
            ("5. Distortional Buckling", "Effective Lip Length, Ceff (mm)", "Sheet2!R9", "=C9*R8", 14.3384, getattr(bk, "Ceff", 0.0)),
            ("5. Distortional Buckling", "Effective Stiffener Area, As (mm^2)", "Sheet2!R14", "=(R9+R12)*t+(pi/2*r1*t)", 99.7091, getattr(bk, "As_stiffener", 0.0)),
            ("5. Distortional Buckling", "Stiffener Centroid y, Cent_a-a (mm)", "Sheet2!R15", "Centroid about flange", 1.7423, getattr(bk, "Cent_stiffener_y", 0.0)),
            ("5. Distortional Buckling", "Stiffener Arm, b1 (mm)", "Sheet2!R17", "=C7-R16", 37.9658, getattr(bk, "centroid_stiffener", 0.0)),
            ("5. Distortional Buckling", "Spring Stiffness, K (N/mm^2)", "Sheet2!R18", "=((E*t^3)/(4*(1-nu^2)))*(1/(b1^2*h+b1^3+0.5*b1^2*h))", 0.4361, getattr(bk, "k1", 0.0)),
            ("5. Distortional Buckling", "Stiffener Inertia, Is (mm^4)", "Sheet2!U13", "Parallel axis formula", 2673.7081, getattr(bk, "Is_stiffener", 0.0)),
            ("5. Distortional Buckling", "Critical Elastic Stress, sigma_crs (MPa)", "Sheet2!R19", "=2*sqrt(K*E*Is)/As", 303.0027, getattr(bk, "sigma_cr_s", 0.0)),
            ("5. Distortional Buckling", "Compressive Stress, sigma_com (MPa)", "Sheet2!U12", "=(U11/M24)-(U11*M26*U9)/U8", 430.0447, getattr(bk, "Sigma_com", 0.0)),
            ("5. Distortional Buckling", "Distortional Slenderness, lambda_d", "Sheet2!R20", "=sqrt(sigma_com/sigma_crs)", 1.1913, getattr(bk, "lambda_d", 0.0)),
            ("5. Distortional Buckling", "Distortional Reduction Factor, xi_d", "Sheet2!R21", "=1.47-0.723*lambda_d", 0.6087, getattr(bk, "chi_d", 0.0)),
            ("5. Distortional Buckling", "Reduced Stiffener Area, As_red (mm^2)", "Sheet2!R22", "=xi_d*As", 60.6895, getattr(bk, "As_red", 0.0)),
            ("5. Distortional Buckling", "Reduced Stiffener Thickness, t_red (mm)", "Sheet2!R23", "=min((As_red/As)*t, t)", 0.9252, getattr(bk, "t_red", 0.0)),
            ("5. Distortional Buckling", "Distortional Effective Area, Aeff (mm^2)", "Sheet2!R24", "=((M21+M22)*t+(M21+2*M23)*t_red)+U22+U23", 231.6394, getattr(bk, "Aeff_distortional", 0.0)),
            ("5. Distortional Buckling", "Distortional Effective Centroid, R26 (mm)", "Sheet2!R26", "Corner+Flange+Lip centroid", 23.5006, getattr(bk, "eff_cent_distortional", 0.0)),
            ("5. Distortional Buckling", "Minor-Axis Effective Inertia, Ieff (mm^4)", "Sheet2!AF9", "Distortional Iyy_eff", 141389.5339, getattr(bk, "Ieff_distortional", 0.0)),
            ("5. Distortional Buckling", "Effective Modulus, Weff (mm^3)", "Sheet2!AF13", "=AF9/AF12", 6016.4098, getattr(bk, "Weff_distortional", 0.0)),
            ("5. Distortional Buckling", "Cross-section Moment Res, Mcrd (kN-m)", "Sheet2!AF14", "=Weff*fy*10^-6", 2.6941, getattr(bk, "Mcrd", 0.0) / 1e6),

            # 6. Global Buckling
            ("6. Global Buckling", "Radius of Gyration Sq Minor, iy^2 (mm^2)", "Sheet2!Z9", "=Iyy/Aeff_dist", 1262.2977, getattr(bk, "iy2", 0.0)),
            ("6. Global Buckling", "Radius of Gyration Sq Major, iz^2 (mm^2)", "Sheet2!Z12", "=Ixx/Aeff_dist", 10478.1452, getattr(bk, "iz2", 0.0)),
            ("6. Global Buckling", "Polar Radius of Gyration Sq, io^2 (mm^2)", "Sheet2!Z19", "=iy^2+iz^2+Yo^2", 13238.1267, getattr(bk, "io2", 0.0)),
            ("6. Global Buckling", "Single-Symmetric Beta Factor", "Sheet2!Z20", "=1-(Yo^2/io^2)", 0.8869, getattr(bk, "beta", 0.0)),
            ("6. Global Buckling", "Torsional Buckling Load, Ncr,T (N)", "Sheet2!AC8", "=(1/io^2)*(G*It+(pi^2*E*Iw)/Lt_eff^2)", 682596.1132, getattr(bk, "Ncr_T", 0.0)),
            ("6. Global Buckling", "Minor Flexural Buckling Load, Ncr,y (N)", "Sheet2!AC9", "=pi^2*E*Iyy/Lt^2", 564552.5716, getattr(bk, "Ncr_y", 0.0)),
            ("6. Global Buckling", "Major Flexural Buckling Load, Ncr,z (N)", "Sheet2!AC12", "=pi^2*E*Ixx/Lt^2", 4686266.8696, getattr(bk, "Ncr_z", 0.0)),
            ("6. Global Buckling", "Flexural-Torsional Load, Ncr,TF (N)", "Sheet2!AC13", "Timoshenko FT buckling", 669952.9833, getattr(bk, "Ncr_FT", 0.0)),
            ("6. Global Buckling", "Governing Global Load, Ncr_min (N)", "Sheet2!AC14", "=min(Ncr_T,Ncr_y,Ncr_z,Ncr_TF)", 564552.5716, getattr(bk, "Ncr_min", 0.0)),
            ("6. Global Buckling", "Non-dimensional Slenderness, lambda_bar", "Sheet2!AF5", "=sqrt(Aeff_dist*fy/Ncr_min)", 0.4286, getattr(bk, "lambda_dash", 0.0)),
            ("6. Global Buckling", "Buckling Parameter, phi", "Sheet2!AF6", "=0.5*(1+0.49*(lambda_bar-0.2)+lambda_bar^2)", 0.6479, getattr(bk, "Phi", 0.0)),
            ("6. Global Buckling", "Global Reduction Factor, chi", "Sheet2!AF7", "=1/(phi+sqrt(phi^2-lambda_bar^2))", 0.8821, getattr(bk, "chi_global", 0.0)),
            ("6. Global Buckling", "Compressive Resistance, NbRd (kN)", "Sheet2!AF8", "=chi*Aeff_dist*fy*10^-3", 91.4949, getattr(bk, "NbRd", 0.0) / 1000.0),
            ("6. Global Buckling", "Elastic Critical Moment, Mcr (N-mm)", "Sheet2!AI15", "Mcr formula", 35988365.6326, getattr(bk, "Mcr", 0.0)),
            ("6. Global Buckling", "LTB Relative Slenderness, Lambda_lt", "Sheet2!AI16", "=sqrt(Weff*fy/Mcr)", 0.2736, getattr(bk, "Lambda_lt", 0.0)),
            ("6. Global Buckling", "LTB Parameter, phi_lt", "Sheet2!AI18", "=0.5*(1+0.34*(Lambda_lt-0.2)+Lambda_lt^2)", 0.5499, getattr(bk, "Phi_lt", 0.0)),
            ("6. Global Buckling", "LTB Reduction Factor, chi_lt", "Sheet2!AI19", "=1/(phi_lt+sqrt(phi_lt^2-Lambda_lt^2))", 0.9737, getattr(bk, "chi_lt", 0.0)),
            ("6. Global Buckling", "LTB Moment Resistance, MbRd (kN-m)", "Sheet2!AI20", "=chi_lt*Weff*fy*10^-6", 2.6233, getattr(bk, "MbRd", 0.0) / 1e6),

            # 7. Final Combined Resistance
            ("7. Final Resistance", "Combined Beam-Column Capacity, Ned (kN)", "Sheet2!AF15", "=(1/((1/NbRd)^0.8+(1/MbRd)^0.8))^1.25", 84.2483, getattr(bk, "Ned_global", 0.0) / 1000.0),
            ("7. Final Resistance", "Local Buckling Resistance, Ned,local (kN)", "Sheet2!U11", "=U11/1000", 109.7652, getattr(bk, "Ned_local", 0.0) / 1000.0),
        ]

        curr_r = 5
        for stage, desc, cell_ref, formula, v_ex_def, v_py in validation_rows:
            v_ex = v_ex_def
            if prog_wb and "!" in cell_ref:
                try:
                    s_name, c_name = cell_ref.split("!")
                    if s_name in prog_wb.sheetnames:
                        read_val = prog_wb[s_name][c_name].value
                        if read_val is not None and isinstance(read_val, (int, float)):
                            v_ex = float(read_val)
                            if "(kN)" in desc and abs(v_ex) > 1000.0:
                                v_ex = v_ex / 1000.0
                except Exception:
                    pass

            diff_pct = 0.0
            if v_ex is not None and abs(v_ex) > 1e-9:
                diff_pct = abs(float(v_py) - float(v_ex)) / abs(float(v_ex)) * 100.0

            ws2.cell(curr_r, 1, stage).border = thin_b
            ws2.cell(curr_r, 2, desc).border = thin_b
            ws2.cell(curr_r, 3, cell_ref).border = thin_b
            ws2.cell(curr_r, 4, formula).border = thin_b
            
            c5 = ws2.cell(curr_r, 5, round(v_ex, 4) if isinstance(v_ex, float) else v_ex)
            c5.border = thin_b
            c5.alignment = Alignment(horizontal="right")

            c6 = ws2.cell(curr_r, 6, round(float(v_py), 4) if isinstance(v_py, (float, int)) else v_py)
            c6.border = thin_b
            c6.alignment = Alignment(horizontal="right")

            c7 = ws2.cell(curr_r, 7, f"{diff_pct:.2f}%")
            c7.border = thin_b
            c7.alignment = Alignment(horizontal="right")

            if diff_pct <= 0.1:
                status_text = "100% MATCH"
                s_font = match_font
                s_fill = match_fill
            elif diff_pct <= 1.0:
                status_text = "HIGH MATCH (>99%)"
                s_font = Font(name="Calibri", size=10, bold=True, color="006100")
                s_fill = PatternFill("solid", fgColor="E2EFDA")
            else:
                status_text = f"DIFF {diff_pct:.1f}%"
                s_font = Font(name="Calibri", size=10, bold=True, color="9C5700")
                s_fill = PatternFill("solid", fgColor="FFEB9C")

            c8 = ws2.cell(curr_r, 8, status_text)
            c8.border = thin_b
            c8.font = s_font
            c8.fill = s_fill
            c8.alignment = Alignment(horizontal="center")

            curr_r += 1

        ws2.column_dimensions["A"].width = 25
        ws2.column_dimensions["B"].width = 45
        ws2.column_dimensions["C"].width = 18
        ws2.column_dimensions["D"].width = 40
        ws2.column_dimensions["E"].width = 20
        ws2.column_dimensions["F"].width = 22
        ws2.column_dimensions["G"].width = 15
        ws2.column_dimensions["H"].width = 16

    def add_section_diagrams_sheet(self, wb):
        """
        Creates a dedicated 'Section Diagrams' sheet containing CAD-style
        cross-section diagrams for every analyzed section (Gross, Local Buckling,
        and Distortional Buckling).
        """
        from openpyxl.drawing.image import Image
        try:
            from core.section_plotter import plot_c_section_summary, plot_c_section_iterations
        except ImportError:
            plot_c_section_summary = None
            plot_c_section_iterations = None

        ws = wb.create_sheet(title="Section Diagrams")

        # Fonts & Styles
        font_title = Font(name="Calibri", size=14, bold=True, color="1B365D")
        font_sub = Font(name="Calibri", size=10, italic=True, color="595959")
        font_sec_hdr = Font(name="Calibri", size=12, bold=True, color="FFFFFF")
        fill_sec_hdr = PatternFill("solid", fgColor="1B365D")  # Dark Blue
        font_sec_info = Font(name="Calibri", size=10, bold=True, color="1B365D")
        fill_sec_info = PatternFill("solid", fgColor="D9E1F2")  # Soft Ice Blue
        font_sub_hdr = Font(name="Calibri", size=11, bold=True, color="7F4B00")
        fill_sub_hdr = PatternFill("solid", fgColor="FFE699")  # Soft Gold

        ws.cell(1, 2, "COLD-FORMED STEEL C-SECTION CROSS-SECTION DIAGRAMS").font = font_title
        ws.cell(2, 2, "CAD-style diagrams illustrating Initial Gross Geometry, Local Buckling (EWM), and Distortional Buckling with Centroids and Dimensions").font = font_sub

        # Column widths
        ws.column_dimensions["A"].width = 4
        ws.column_dimensions["B"].width = 28
        ws.column_dimensions["C"].width = 28
        ws.column_dimensions["D"].width = 28
        ws.column_dimensions["E"].width = 28

        curr_r = 4

        for sec in self.sections:
            sec_name = sec.name
            r_val = getattr(sec, "r_i", 0.0)

            # Generate diagrams strictly in-memory using io.BytesIO - no image files written to output folder
            buf_sum = None
            buf_iter = None
            if plot_c_section_summary:
                try:
                    buf_sum = plot_c_section_summary(sec)
                except Exception as e:
                    print(f"[NOTE] In-memory summary plot notice for {sec_name}: {e}")

            if plot_c_section_iterations:
                try:
                    buf_iter = plot_c_section_iterations(sec)
                except Exception as e:
                    print(f"[NOTE] In-memory iterations plot notice for {sec_name}: {e}")

            # 1. Section Header Banner
            is_bench = ("benchmark" in sec_name.lower() or "program" in sec_name.lower())
            banner_title = f"SECTION: {sec_name} {'(Program.xlsx Benchmark)' if is_bench else ''}"
            c_hdr = ws.cell(curr_r, 2, banner_title)
            c_hdr.font = font_sec_hdr
            c_hdr.fill = fill_sec_hdr
            c_hdr.alignment = Alignment(horizontal="left", vertical="center")
            ws.merge_cells(start_row=curr_r, start_column=2, end_row=curr_r, end_column=5)
            curr_r += 1

            # 2. Section Geometry & Material Summary Bar
            mat_fy = getattr(sec.material, "Fy", 0.0)
            corner_txt = f"Rounded Corners (r_i = {r_val:.2f} mm)" if r_val > 0.01 else "Sharp Corners (r_i = 0.0 mm)"
            info_txt = (
                f"Height h = {sec.h:.2f} mm  |  Width b = {sec.b:.2f} mm  |  Lip c = {sec.lip:.2f} mm  |  "
                f"Thickness t = {sec.t:.2f} mm  |  {corner_txt}  |  Yield Fy = {mat_fy:.1f} MPa"
            )
            c_info = ws.cell(curr_r, 2, info_txt)
            c_info.font = font_sec_info
            c_info.fill = fill_sec_info
            c_info.alignment = Alignment(horizontal="left", vertical="center")
            ws.merge_cells(start_row=curr_r, start_column=2, end_row=curr_r, end_column=5)
            curr_r += 2

            # 3. 3-Stage Summary Diagram (Gross, Local, Distortional)
            sub_title_1 = ws.cell(curr_r, 2, "1. CAD Comparison Diagram: Gross Section  |  Local Buckling  |  Distortional Buckling")
            sub_title_1.font = font_sub_hdr
            sub_title_1.fill = fill_sub_hdr
            ws.merge_cells(start_row=curr_r, start_column=2, end_row=curr_r, end_column=5)
            curr_r += 2

            if buf_sum is not None:
                try:
                    img_sum = Image(buf_sum)
                    img_sum.width = 840
                    img_sum.height = 420
                    ws.add_image(img_sum, f"B{curr_r}")
                except Exception as img_err:
                    ws.cell(curr_r, 2, f"[Image load error: {img_err}]")
            else:
                ws.cell(curr_r, 2, "[Diagram generation unavailable]")

            curr_r += 23

            # 4. 5-Panel Iterative Buckling Convergence Diagram
            sub_title_2 = ws.cell(curr_r, 2, "2. Full Multi-Iteration Buckling Progression (Gross -> Iter 1 -> Iter 2 -> Iter 3 -> Distortional)")
            sub_title_2.font = font_sub_hdr
            sub_title_2.fill = fill_sub_hdr
            ws.merge_cells(start_row=curr_r, start_column=2, end_row=curr_r, end_column=5)
            curr_r += 2

            if buf_iter is not None:
                try:
                    img_iter = Image(buf_iter)
                    img_iter.width = 1050
                    img_iter.height = 334
                    ws.add_image(img_iter, f"B{curr_r}")
                except Exception as img_err:
                    ws.cell(curr_r, 2, f"[Image load error: {img_err}]")
            else:
                ws.cell(curr_r, 2, "[Diagram generation unavailable]")

            curr_r += 21

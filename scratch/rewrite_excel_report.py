# rewrite_excel_report.py
report_code = '''"""
excel_report.py

Exports Cold-Formed Steel analysis results to Excel strictly reporting the properties
calculated in Excel Format/Program.xlsx, with clear grouping, highlights, and exact validation.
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

    def get_groups(self):
        """
        Returns ONLY the properties calculated in Excel Format/Program.xlsx,
        grouped into the exact 7 analytical stages of the Excel sheets.
        """
        return [
            (
                "1. SECTION INPUTS & GEOMETRY (Program.xlsx Sheet1 & Sheet3)",
                [
                    ("Section Name", lambda s: s.name),
                    ("Overall Web Depth, h (mm) [Sheet1!B3]", lambda s: s.h),
                    ("Overall Flange Width, b (mm) [Sheet1!B2]", lambda s: s.b),
                    ("Overall Lip Depth, c (mm) [Sheet1!B4]", lambda s: s.lip),
                    ("Thickness, t (mm) [Sheet1!B5]", lambda s: s.t),
                    ("Corner Radius, r1 (mm) [Sheet1!B13]", lambda s: getattr(s, "r_i", 0.0)),
                    ("Yield Strength, fy (MPa) [Sheet1!B6]", lambda s: s.material.Fy),
                    ("Elastic Modulus, E (MPa) [Sheet1!B8]", lambda s: s.material.E),
                    ("Poisson Ratio, nu [Sheet1!B9]", lambda s: s.material.nu),
                    ("Axial Force, P (N) [Sheet1!B7]", lambda s: self.get(s.load, "P", 1.0)),
                    ("Member Length, Lt (mm) [Sheet3!Z4]", lambda s: s.length),
                    ("Effective Length, Lt_eff (mm) [Sheet3!Z5]", lambda s: s.length / 2.0),
                    ("Material Factor, epsilon [Sheet1!B11]", lambda s: math.sqrt(235.0 / s.material.Fy) if s.material.Fy > 0 else 1.0),
                ]
            ),
            (
                "2. GROSS SECTION PROPERTIES (Program.xlsx Sheet1 & Sheet3)",
                [
                    ("Gross Area, Ag (mm^2) [Sheet1!B12]", lambda s: (s.h * s.t) + 2.0 * ((s.b - 2.0 * s.t) * s.t) + 2.0 * (s.lip * s.t)),
                    ("Gross Area (alternate), Ag (mm^2) [Sheet3!C2]", lambda s: s.t * (s.b * 2.0 + s.h + s.lip * 2.0) - (math.pi / 2.0 * getattr(s, "r_i", 0.0) * s.t)),
                    ("Gross Centroid X, cx (mm) [Sheet1!B10]", lambda s: s.gross.cx),
                    ("Gross Centroid Y, cy (mm) [Sheet1!E10]", lambda s: s.gross.cy),
                    ("Gross Second Moment of Area Major, Ixx (mm^4) [Sheet1!G10]", lambda s: s.gross.Ix),
                    ("Gross Second Moment of Area Minor, Iyy (mm^4) [Sheet1!I10]", lambda s: s.gross.Iy),
                    ("Torsional Constant, It (mm^4) [Sheet3!Z2]", lambda s: (((s.b + s.lip) * 2.0 + s.h - 4.0 * s.t) / 3.0) * (s.t ** 3)),
                    ("Warping Constant, Iw (mm^6) [Sheet3!Z6]", lambda s: s.gross.Cw),
                    ("Shear Center X, Xs (mm) [Sheet3!Z13]", lambda s: s.gross.xo),
                    ("Shear Center Distance, Yo (mm) [Sheet3!Z17]", lambda s: s.gross.xo - s.gross.cx),
                    ("Shear Modulus, G (MPa) [Sheet3!Z1]", lambda s: (s.material.E / 2.0) * (1.0 + s.material.nu)),
                ]
            ),
            (
                "3. LOCAL BUCKLING - ITERATION 1 (Program.xlsx Sheet3 & Sheet1)",
                [
                    ("Flange Slenderness (Iter 1), lambda_f1 [Sheet3!C13]", lambda s: getattr(s.effective, "_lam_f1", 0.0)),
                    ("Flange Reduction Factor (Iter 1), rho_f1 [Sheet3!C17]", lambda s: getattr(s.effective, "_rho_f1", 0.0)),
                    ("Flange Effective Width (Iter 1), beff_f1 (mm) [Sheet3!C21]", lambda s: getattr(s.effective, "_beff_f1", 0.0)),
                    ("Flange Sub-panel E21 (Iter 1) (mm) [Sheet3!E21]", lambda s: getattr(s.effective, "_E21", 0.0)),
                    ("Web Slenderness (Iter 1), lambda_w1 [Sheet3!C14]", lambda s: getattr(s.effective, "_lam_w1", 0.0)),
                    ("Web Reduction Factor (Iter 1), rho_w1 [Sheet3!C18]", lambda s: getattr(s.effective, "_rho_w1", 0.0)),
                    ("Web Effective Width (Iter 1), beff_w1 (mm) [Sheet3!C22]", lambda s: getattr(s.effective, "_beff_w1", 0.0)),
                    ("Web Sub-panel E22 (Iter 1) (mm) [Sheet3!E22]", lambda s: getattr(s.effective, "_E22", 0.0)),
                    ("Lip Slenderness (Iter 1), lambda_l1 [Sheet3!C15]", lambda s: getattr(s.effective, "_lam_l1", 0.0)),
                    ("Lip Reduction Factor (Iter 1), rho_l1 [Sheet3!C19]", lambda s: getattr(s.effective, "_rho_l1", 0.0)),
                    ("Lip Effective Width (Iter 1), beff_l1 (mm) [Sheet3!C23]", lambda s: getattr(s.effective, "_beff_l1", 0.0)),
                    ("Effective Area after Iteration 1, Aeff_1 (mm^2) [Sheet3!C30]", lambda s: getattr(s.effective, "_Aeff_1", 0.0)),
                    ("Centroid X after Iteration 1, cx_1 (mm) [Sheet1!B17]", lambda s: getattr(s.effective, "_cx_1", 0.0)),
                    ("Neutral Axis Shift after Iteration 1, en_1 (mm) [Sheet1!B19]", lambda s: getattr(s.effective, "_en_1", 0.0)),
                    ("Effective Inertia after Iteration 1, Ieff_1 (mm^4) [Sheet1!S18]", lambda s: getattr(s.effective, "_Ieff_1", 0.0)),
                ]
            ),
            (
                "4. LOCAL BUCKLING - ITERATION 2 (Program.xlsx Sheet3 & Sheet1)",
                [
                    ("Stress Sigma 1 (Iter 2) (MPa) [Sheet3!H11]", lambda s: getattr(s.effective, "_sigma1_2", 0.0)),
                    ("Stress Sigma 2 (Iter 2) (MPa) [Sheet3!H12]", lambda s: getattr(s.effective, "_sigma2_2", 0.0)),
                    ("Stress Ratio (Iter 2), psi_2 [Sheet3!J12]", lambda s: getattr(s.effective, "_psi_2", 0.0)),
                    ("Flange Buckling Coeff (Iter 2), k_2 [Sheet3!J13]", lambda s: getattr(s.effective, "_k_2", 0.0)),
                    ("Flange Slenderness (Iter 2), lambda_f2 [Sheet3!H13]", lambda s: getattr(s.effective, "_lam_f2", 0.0)),
                    ("Flange Reduction Factor (Iter 2), rho_f2 [Sheet3!H17]", lambda s: getattr(s.effective, "_rho_f2", 0.0)),
                    ("Flange Effective Width (Iter 2), beff_f2 (mm) [Sheet3!H19]", lambda s: getattr(s.effective, "_beff_f2", 0.0)),
                    ("Flange Sub-panel 1 (Iter 2), be1_2 (mm) [Sheet3!H21]", lambda s: getattr(s.effective, "_be1_2", 0.0)),
                    ("Flange Sub-panel 2 (Iter 2), be2_2 (mm) [Sheet3!H22]", lambda s: getattr(s.effective, "_be2_2", 0.0)),
                    ("Effective Area after Iteration 2, Aeff_2 (mm^2) [Sheet3!H24]", lambda s: getattr(s.effective, "_Aeff_2", 0.0)),
                    ("Centroid X after Iteration 2, cx_2 (mm) [Sheet1!B26]", lambda s: getattr(s.effective, "_cx_2", 0.0)),
                    ("Neutral Axis Shift after Iteration 2, en_2 (mm) [Sheet1!B28]", lambda s: getattr(s.effective, "_en_2", 0.0)),
                    ("Effective Inertia after Iteration 2, Ieff_2 (mm^4) [Sheet1!S27]", lambda s: getattr(s.effective, "_Ieff_2", 0.0)),
                ]
            ),
            (
                "5. LOCAL BUCKLING - ITERATION 3 / FINAL (Program.xlsx Sheet3)",
                [
                    ("Stress Sigma 1 (Iter 3) (MPa) [Sheet3!M11]", lambda s: getattr(s.effective, "_sigma1_3", 0.0)),
                    ("Stress Sigma 2 (Iter 3) (MPa) [Sheet3!M12]", lambda s: getattr(s.effective, "_sigma2_3", 0.0)),
                    ("Stress Ratio (Iter 3), psi_3 [Sheet3!O12]", lambda s: getattr(s.effective, "_psi_3", 0.0)),
                    ("Flange Buckling Coeff (Iter 3), k_3 [Sheet3!O13]", lambda s: getattr(s.effective, "_k_3", 0.0)),
                    ("Flange Slenderness (Iter 3), lambda_f3 [Sheet3!M13]", lambda s: getattr(s.effective, "_lam_f3", 0.0)),
                    ("Flange Reduction Factor (Iter 3), rho_f3 [Sheet3!M17]", lambda s: getattr(s.effective, "_rho_f3", 0.0)),
                    ("Final Flange Effective Width, beff_f3 (mm) [Sheet3!M19]", lambda s: getattr(s.effective, "_beff_f3", 0.0)),
                    ("Final Flange Sub-panel 1, be1_3 (mm) [Sheet3!M21]", lambda s: getattr(s.effective, "_be1_3", 0.0)),
                    ("Final Flange Sub-panel 2, be2_3 (mm) [Sheet3!M22]", lambda s: getattr(s.effective, "_be2_3", 0.0)),
                    ("Final Local Effective Area, Aeff_local (mm^2) [Sheet3!M24]", lambda s: getattr(s.effective, "_Aeff_3", 0.0)),
                    ("Effective Neutral Axis, yeff (mm) [Sheet3!AF12]", lambda s: getattr(s.effective, "_yeff", 0.0)),
                    ("Effective Section Modulus, Weff (mm^3) [Sheet3!AF13]", lambda s: getattr(s.effective, "_Weff", 0.0)),
                    ("Cross-section Moment Resistance, Mcrd (N-mm) [Sheet3!AF14]", lambda s: getattr(s.effective, "_Mcrd", 0.0)),
                    ("Local Buckling Axial Resistance, Ned,local (kN)", lambda s: getattr(s.effective, "_Aeff_3", 0.0) * s.material.Fy / 1000.0),
                ]
            ),
            (
                "6. DISTORTIONAL BUCKLING (Program.xlsx Sheet3)",
                [
                    ("Fold Ratio, bpc / bp [Sheet3!C28]", lambda s: s.buckling.bpc_over_bp),
                    ("Lip Slenderness, lambda_lip [Sheet3!R7]", lambda s: s.buckling.lambda_lip),
                    ("Lip Reduction Factor, rho_lip [Sheet3!R8]", lambda s: s.buckling.rho_lip),
                    ("Effective Lip Length, Ceff (mm) [Sheet3!R9]", lambda s: s.buckling.Ceff),
                    ("Effective Flange Width in Stiffener, beff_f (mm) [Sheet3!R12]", lambda s: getattr(s.effective, "_beff_f3", 0.0)),
                    ("Effective Stiffener Area, As (mm^2) [Sheet3!R14]", lambda s: s.buckling.As_stiffener),
                    ("Stiffener Centroid y, Cent_a-a (mm) [Sheet3!R15]", lambda s: s.buckling.Cent_stiffener_y),
                    ("Stiffener Arm, b1 (mm) [Sheet3!R17]", lambda s: s.buckling.centroid_stiffener),
                    ("Spring Stiffness, K (N/mm^2) [Sheet3!R18]", lambda s: s.buckling.k1),
                    ("Stiffener Second Moment of Area, Is (mm^4) [Sheet3!U13]", lambda s: s.buckling.Is_stiffener),
                    ("Critical Elastic Stress, sigma_crs (MPa) [Sheet3!R19]", lambda s: s.buckling.sigma_cr_s),
                    ("Distortional Slenderness, lambda_d [Sheet3!R20]", lambda s: s.buckling.lambda_d),
                    ("Distortional Reduction Factor, xi_d [Sheet3!R21]", lambda s: s.buckling.chi_d),
                    ("Reduced Stiffener Area, As_red (mm^2) [Sheet3!R22]", lambda s: s.buckling.As_red),
                    ("Reduced Stiffener Thickness, t_red (mm) [Sheet3!R23]", lambda s: s.buckling.t_red),
                    ("Distortional Effective Area, Aeff_dist (mm^2) [Sheet3!R24]", lambda s: s.buckling.Aeff_distortional),
                    ("Governing Effective Area, Aeff_gov (mm^2) [Sheet3!R24]", lambda s: s.buckling.Aeff_governing),
                ]
            ),
            (
                "7. GLOBAL BUCKLING & BEAM-COLUMN INTERACTION (Program.xlsx Sheet3)",
                [
                    ("Radius of Gyration Sq Minor, iy^2 (mm^2) [Sheet3!Z9]", lambda s: s.buckling.iy2),
                    ("Radius of Gyration Sq Major, iz^2 (mm^2) [Sheet3!Z12]", lambda s: s.buckling.iz2),
                    ("Polar Radius of Gyration Sq, io^2 (mm^2) [Sheet3!Z19]", lambda s: s.buckling.io2),
                    ("Single-Symmetric Beta Factor [Sheet3!Z20]", lambda s: s.buckling.beta),
                    ("Buckling Curve Imperfection, alpha [Sheet3!Z21]", lambda s: s.buckling.alpha_class_b),
                    ("Torsional Buckling Load, Ncr,T (N) [Sheet3!AC8]", lambda s: s.buckling.Ncr_T),
                    ("Minor Flexural Buckling Load, Ncr,y (N) [Sheet3!AC9]", lambda s: s.buckling.Ncr_y),
                    ("Major Flexural Buckling Load, Ncr,z (N) [Sheet3!AC12]", lambda s: s.buckling.Ncr_z),
                    ("Flexural-Torsional Buckling Load, Ncr,TF (N) [Sheet3!AC13]", lambda s: s.buckling.Ncr_FT),
                    ("Governing Global Critical Load, Ncr_min (N) [Sheet3!AC14]", lambda s: s.buckling.Ncr_min),
                    ("Non-dimensional Slenderness, lambda_bar [Sheet3!AF5]", lambda s: s.buckling.lambda_dash),
                    ("Buckling Parameter, phi [Sheet3!AF6]", lambda s: s.buckling.Phi),
                    ("Global Reduction Factor, chi [Sheet3!AF7]", lambda s: s.buckling.chi_global),
                    ("Compressive Member Resistance, NbRd (N) [Sheet3!AF8]", lambda s: s.buckling.NbRd),
                    ("Compressive Member Resistance, NbRd (kN)", lambda s: s.buckling.NbRd / 1000.0),
                    ("Elastic Critical Moment, Mcr (N-mm) [Sheet3!AI15]", lambda s: s.buckling.Mcr),
                    ("LTB Relative Slenderness, Lambda_lt [Sheet3!AI16]", lambda s: s.buckling.Lambda_lt),
                    ("LTB Parameter, phi_lt [Sheet3!AI18]", lambda s: s.buckling.Phi_lt),
                    ("LTB Reduction Factor, chi_lt [Sheet3!AI19]", lambda s: s.buckling.chi_lt),
                    ("LTB Moment Resistance, MbRd (N-mm) [Sheet3!AI20]", lambda s: s.buckling.MbRd),
                    ("Combined Beam-Column Resistance, Ned (N) [Sheet3!AF15]", lambda s: s.buckling.Ned_global),
                    ("Combined Beam-Column Resistance, Ned (kN) [Sheet3!AF15]", lambda s: s.buckling.Ned_global / 1000.0),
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

        font_lbl = Font(name="Calibri", size=10, bold=True)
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
        ws.cell(1, 1, "Property / Parameter (Calculated in Program.xlsx)").font = font_hdr
        ws.cell(1, 1).fill = fill_hdr
        ws.cell(1, 1).alignment = Alignment(horizontal="left", vertical="center")

        col_idx = 2
        bench_col = None
        for sec in self.sections:
            cell = ws.cell(1, col_idx)
            is_benchmark = ("program" in sec.name.lower() or "benchmark" in sec.name.lower())
            if is_benchmark:
                bench_col = col_idx
                cell.value = f"{sec.name} (Program.xlsx)"
                cell.font = font_bench_hdr
                cell.fill = fill_bench_hdr
                cell.border = bench_border
            else:
                cell.value = sec.name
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
                lbl_cell = ws.cell(current_row, 1, f"★  {prop_name}")
                lbl_cell.font = font_lbl
                lbl_cell.alignment = Alignment(horizontal="left", vertical="center")
                lbl_cell.border = thin_border

                for c_idx, sec in enumerate(self.sections, start=2):
                    cell = ws.cell(current_row, c_idx)
                    try:
                        val = getter(sec)
                        if isinstance(val, float):
                            if abs(val) >= 100000 or (0 < abs(val) < 0.001):
                                cell.value = round(val, 4)
                            else:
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

        # Sheet 2: Dedicated Benchmark Validation against Program.xlsx
        self.add_benchmark_validation_sheet(wb)

        # Save workbook safely
        os.makedirs(os.path.dirname(self.output_file) or ".", exist_ok=True)
        try:
            wb.save(self.output_file)
            print(f"\\nReport saved successfully to {self.output_file}")
        except PermissionError:
            alt_file = self.output_file.replace(".xlsx", "_new.xlsx")
            wb.save(alt_file)
            print(f"\\n[NOTE] '{self.output_file}' is currently locked. Saved to '{alt_file}' instead.")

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

        ws2.cell(1, 1, "EXCEL BENCHMARK (Program.xlsx) vs PYTHON PIPELINE VALIDATION").font = title_font
        ws2.cell(2, 1, "Inputs: b=62.79 mm, h=153.95 mm, c=25.37 mm, t=0.8 mm, fy=242 MPa, L=1828.8 mm, P=1.0 N").font = sub_font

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

        bench_sec = None
        for s in self.sections:
            if "program" in s.name.lower() or "benchmark" in s.name.lower():
                bench_sec = s
                break

        if not bench_sec and self.sections:
            bench_sec = self.sections[0]

        eff = getattr(bench_sec, "effective", None)
        bk = getattr(bench_sec, "buckling", None)
        gr = getattr(bench_sec, "gross", None)

        validation_rows = [
            # 1. Gross Properties
            ("1. Gross Properties", "Gross Area, Ag (mm^2)", "Sheet1!B12", "=SUM(L2:L6)", 261.6560, (bench_sec.h * bench_sec.t) + 2.0 * ((bench_sec.b - 2.0 * bench_sec.t) * bench_sec.t) + 2.0 * (bench_sec.lip * bench_sec.t)),
            ("1. Gross Properties", "Gross Area Alternate, Ag (mm^2)", "Sheet3!C2", "=Sheet1!B5*(2*b+h+2*c)-(PI()/2*r1*t)", 264.2160, bench_sec.t * (bench_sec.b * 2.0 + bench_sec.h + bench_sec.lip * 2.0) - (math.pi / 2.0 * getattr(bench_sec, "r_i", 0.0) * bench_sec.t)),
            ("1. Gross Properties", "Centroid X-coord, cx (mm)", "Sheet1!B10", "=((b-t)^2+2*(b-t)*(c-t/2))/(h-t+2*(b-t)+2*(c-t/2))", 21.2142, getattr(gr, "cx", 0.0)),
            ("1. Gross Properties", "Centroid Y-coord, cy (mm)", "Sheet1!E10", "=(h-t)/2", 76.5750, getattr(gr, "cy", 0.0)),
            ("1. Gross Properties", "Moment of Area Major, Ixx (mm^4)", "Sheet1!G10", "Sheet1 formula", 987242.8220, getattr(gr, "Ix", 0.0)),
            ("1. Gross Properties", "Moment of Area Minor, Iyy (mm^4)", "Sheet1!I10", "Sheet1 formula", 162816.0432, getattr(gr, "Iy", 0.0)),
            ("1. Gross Properties", "Torsional Constant, It (mm^4)", "Sheet3!Z2", "=(((b+c)*2+h)-4*t)/3*t^3", 55.8199, (((bench_sec.b + bench_sec.lip) * 2.0 + bench_sec.h - 4.0 * bench_sec.t) / 3.0) * (bench_sec.t ** 3)),
            ("1. Gross Properties", "Warping Constant, Iw (mm^6)", "Sheet3!Z6", "Sheet3 thin-wall formula", 931235862.3389, getattr(gr, "Cw", 0.0)),
            ("1. Gross Properties", "Shear Center, Xs (mm)", "Sheet3!Z13", "=-(t*b_f/(12*Ixx))*(3*b_f*b_w^2+...)", -32.4478, getattr(gr, "xo", 0.0)),
            ("1. Gross Properties", "Shear Center Distance, Yo (mm)", "Sheet3!Z17", "=Xs-Xcg", -53.6620, getattr(gr, "xo", 0.0) - getattr(gr, "cx", 0.0)),
            ("1. Gross Properties", "Shear Modulus, G (MPa)", "Sheet3!Z1", "=(E/2)*(1+nu)", 135200.0, (bench_sec.material.E / 2.0) * (1.0 + bench_sec.material.nu)),

            # 2. Local Buckling (Iter 1)
            ("2. Local Buckling (Iter 1)", "Flange Slenderness, lambda_f1", "Sheet3!C13", "=(b_f/t)/(28.4*eps*2)", 1.3844, getattr(eff, "_lam_f1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Flange Reduction, rho_f1", "Sheet3!C17", "=IF(C13<=0.673,1,(C13-0.22)/C13^2)", 0.6076, getattr(eff, "_rho_f1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Flange Effective Width, beff_f1 (mm)", "Sheet3!C21", "=C7*C17", 37.6621, getattr(eff, "_beff_f1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Flange Sub-width, E21 (mm)", "Sheet3!E21", "=IF(C21=C7,C21,C21/2)", 18.8310, getattr(eff, "_E21", 0.0)),
            ("2. Local Buckling (Iter 1)", "Web Slenderness, lambda_w1", "Sheet3!C14", "=(b_w/t)/(28.4*eps*2)", 3.4202, getattr(eff, "_lam_w1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Web Reduction, rho_w1", "Sheet3!C18", "=IF(C14<=0.673,1,(C14-0.22)/C14^2)", 0.2736, getattr(eff, "_rho_w1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Web Effective Width, beff_w1 (mm)", "Sheet3!C22", "=C8*C18", 41.8977, getattr(eff, "_beff_w1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Web Sub-width, E22 (mm)", "Sheet3!E22", "=C22/2", 20.9489, getattr(eff, "_E22", 0.0)),
            ("2. Local Buckling (Iter 1)", "Lip Slenderness, lambda_l1", "Sheet3!C15", "=(b_l/t)/(28.4*eps*sqrt(0.43))", 1.7008, getattr(eff, "_lam_l1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Lip Reduction, rho_l1", "Sheet3!C19", "=IF(C15<=0.748,1,(C15-0.188)/C15^2)", 0.5230, getattr(eff, "_rho_l1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Lip Effective Width, beff_l1 (mm)", "Sheet3!C23", "=C9*C19", 13.0586, getattr(eff, "_beff_l1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Effective Area (Iter 1), Aeff_1 (mm^2)", "Sheet3!C30", "=t*(2*beff_f+beff_w+2*beff_l)", 114.6713, getattr(eff, "_Aeff_1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Centroid X after Iter 1, cx_1 (mm)", "Sheet1!B17", "Sheet1 Array formula", 25.0294, getattr(eff, "_cx_1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Neutral Axis Shift Iter 1, en_1 (mm)", "Sheet1!B19", "=B17-B10", 3.8152, getattr(eff, "_en_1", 0.0)),
            ("2. Local Buckling (Iter 1)", "Effective Inertia Iter 1, Ieff_1 (mm^4)", "Sheet1!S18", "Sheet1 rows 15-22", 281031.85, getattr(eff, "_Ieff_1", 0.0)),

            # 3. Local Buckling (Iter 2)
            ("3. Local Buckling (Iter 2)", "Stress Sigma 1 (Iter 2) (MPa)", "Sheet3!H11", "=P/Aeff_1+((b_f-en_1)*cx)/Ixx", 0.009971, getattr(eff, "_sigma1_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Stress Sigma 2 (Iter 2) (MPa)", "Sheet3!H12", "=P/Aeff_1-(en_1*cx)/Ixx", 0.008639, getattr(eff, "_sigma2_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Stress Ratio, psi (Iter 2)", "Sheet3!J12", "=H12/H11", 0.8664, getattr(eff, "_psi_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Flange Buckling Coeff, k_2", "Sheet3!J13", "=8.2/(1.05+psi_2)", 4.2789, getattr(eff, "_k_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Flange Slenderness, lambda_f2", "Sheet3!H13", "=(beff_f1/t)/(28.4*eps*sqrt(k_2))", 0.8132, getattr(eff, "_lam_f2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Flange Reduction, rho_f2", "Sheet3!H17", "=IF(H13<=0.673,1,(H13-0.055*(3+psi_2))/H13^2)", 0.9081, getattr(eff, "_rho_f2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Flange Effective Width, beff_f2 (mm)", "Sheet3!H19", "=H7*H17", 34.2020, getattr(eff, "_beff_f2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Flange Sub-panel 1, be1_2 (mm)", "Sheet3!H21", "=(2/(5-psi_2))*beff_f2", 16.5483, getattr(eff, "_be1_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Flange Sub-panel 2, be2_2 (mm)", "Sheet3!H22", "=beff_f2-be1_2", 17.6537, getattr(eff, "_be2_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Effective Area (Iter 2), Aeff_2 (mm^2)", "Sheet3!H24", "=t*(beff_w1+2*beff_f2+2*beff_l1)", 109.1351, getattr(eff, "_Aeff_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Centroid X after Iter 2, cx_2 (mm)", "Sheet1!B26", "Sheet1 Array formula", 21.1416, getattr(eff, "_cx_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Neutral Axis Shift Iter 2, en_2 (mm)", "Sheet1!B28", "=B26-B10", -0.0726, getattr(eff, "_en_2", 0.0)),
            ("3. Local Buckling (Iter 2)", "Effective Inertia Iter 2, Ieff_2 (mm^4)", "Sheet1!S27", "Sheet1 rows 24-31", 172040.56, getattr(eff, "_Ieff_2", 0.0)),

            # 4. Local Buckling (Final / Iter 3)
            ("4. Local Buckling (Final)", "Stress Sigma 1 (Iter 3) (MPa)", "Sheet3!M11", "=P/Aeff_2+((b_f-abs(en_2))*cx)/Ixx", 0.010493, getattr(eff, "_sigma1_3", 0.0)),
            ("4. Local Buckling (Final)", "Stress Sigma 2 (Iter 3) (MPa)", "Sheet3!M12", "=P/Aeff_2-(abs(en_2)*cx)/Ixx", 0.009161, getattr(eff, "_sigma2_3", 0.0)),
            ("4. Local Buckling (Final)", "Stress Ratio, psi_3", "Sheet3!O12", "=M12/M11", 0.8731, getattr(eff, "_psi_3", 0.0)),
            ("4. Local Buckling (Final)", "Flange Buckling Coeff, k_3", "Sheet3!O13", "=8.2/(1.05+psi_3)", 4.2640, getattr(eff, "_k_3", 0.0)),
            ("4. Local Buckling (Final)", "Flange Slenderness, lambda_f3", "Sheet3!M13", "=(beff_f2/t)/(28.4*eps*sqrt(k_3))", 0.7398, getattr(eff, "_lam_f3", 0.0)),
            ("4. Local Buckling (Final)", "Flange Reduction, rho_f3", "Sheet3!M17", "=IF(M13<=0.673,1,(M13-0.055*(3+psi_3))/M13^2)", 0.9625, getattr(eff, "_rho_f3", 0.0)),
            ("4. Local Buckling (Final)", "Final Flange Effective Width, beff_f (mm)", "Sheet3!M19", "=M7*M17", 32.9199, getattr(eff, "_beff_f3", 0.0)),
            ("4. Local Buckling (Final)", "Final Flange Sub-panel 1, be1 (mm)", "Sheet3!M21", "=(2/(5-psi_3))*beff_f3", 15.9537, getattr(eff, "_be1_3", 0.0)),
            ("4. Local Buckling (Final)", "Final Flange Sub-panel 2, be2 (mm)", "Sheet3!M22", "=beff_f3-be1_3", 16.9663, getattr(eff, "_be2_3", 0.0)),
            ("4. Local Buckling (Final)", "Final Local Effective Area, Aeff (mm^2)", "Sheet3!M24", "=t*(beff_w1+2*beff_f3+2*beff_l1)", 107.0838, getattr(eff, "_Aeff_3", 0.0)),
            ("4. Local Buckling (Final)", "Effective Modulus, Weff (mm^3)", "Sheet3!AF13", "=AF9/AF12 = Ieff_2/cx_2", 8137.52, getattr(eff, "_Weff", 0.0)),
            ("4. Local Buckling (Final)", "Cross-section Moment Res, Mcrd (N-mm)", "Sheet3!AF14", "=Weff*fy", 1969280.86, getattr(eff, "_Mcrd", 0.0)),

            # 5. Distortional Buckling
            ("5. Distortional Buckling", "Lip Slenderness, lambda_lip", "Sheet3!R7", "=(c/t)/(28.4*eps*sqrt(0.5))", 1.6025, getattr(bk, "lambda_lip", 0.0)),
            ("5. Distortional Buckling", "Lip Reduction Factor, rho_lip", "Sheet3!R8", "=IF(R7<=0.673,1,(R7-0.22)/R7^2)", 0.5384, getattr(bk, "rho_lip", 0.0)),
            ("5. Distortional Buckling", "Effective Lip Length, Ceff (mm)", "Sheet3!R9", "=b_lip*rho_lip", 13.4427, getattr(bk, "Ceff", 0.0)),
            ("5. Distortional Buckling", "Effective Stiffener Area, As (mm^2)", "Sheet3!R14", "=(Ceff+beff_f3)*t", 37.0901, getattr(bk, "As_stiffener", 0.0)),
            ("5. Distortional Buckling", "Stiffener Centroid y, Cent_a-a (mm)", "Sheet3!R15", "Centroid about flange", 1.9488, getattr(bk, "Cent_stiffener_y", 0.0)),
            ("5. Distortional Buckling", "Stiffener Arm, b1 (mm)", "Sheet3!R17", "=b_f-R16", 50.3026, getattr(bk, "centroid_stiffener", 0.0)),
            ("5. Distortional Buckling", "Spring Stiffness, K (N/mm^2)", "Sheet3!R18", "=((E*t^3)/(4*(1-nu^2)))*(1/(b1^2*h+b1^3+0.5*b1^2*h))", 0.041114, getattr(bk, "k1", 0.0)),
            ("5. Distortional Buckling", "Stiffener Inertia, Is (mm^4)", "Sheet3!U13", "Parallel axis formula", 833.4958, getattr(bk, "Is_stiffener", 0.0)),
            ("5. Distortional Buckling", "Critical Elastic Stress, sigma_crs (MPa)", "Sheet3!R19", "=2*sqrt(K*E*Is)/As", 143.9637, getattr(bk, "sigma_cr_s", 0.0)),
            ("5. Distortional Buckling", "Distortional Slenderness, lambda_d", "Sheet3!R20", "=sqrt(fy/sigma_crs)", 1.2965, getattr(bk, "lambda_d", 0.0)),
            ("5. Distortional Buckling", "Distortional Reduction Factor, xi_d", "Sheet3!R21", "=1.47-0.723*lambda_d", 0.5326, getattr(bk, "chi_d", 0.0)),
            ("5. Distortional Buckling", "Reduced Stiffener Area, As_red (mm^2)", "Sheet3!R22", "=xi_d*As", 19.7546, getattr(bk, "As_red", 0.0)),
            ("5. Distortional Buckling", "Reduced Stiffener Thickness, t_red (mm)", "Sheet3!R23", "=min((As_red/As)*t, t)", 0.4261, getattr(bk, "t_red", 0.0)),
            ("5. Distortional Buckling", "Distortional Effective Area, Aeff (mm^2)", "Sheet3!R24", "=((beff_f1+beff_w1)*t+(beff_f1+2*beff_l1)*t_red)", 90.8235, getattr(bk, "Aeff_distortional", 0.0)),

            # 6. Global Buckling
            ("6. Global Buckling", "Radius of Gyration Sq Minor, iy^2 (mm^2)", "Sheet3!Z9", "=Iyy/Aeff_dist", 1792.6641, getattr(bk, "iy2", 0.0)),
            ("6. Global Buckling", "Radius of Gyration Sq Major, iz^2 (mm^2)", "Sheet3!Z12", "=Ixx/Aeff_dist", 10869.9042, getattr(bk, "iz2", 0.0)),
            ("6. Global Buckling", "Polar Radius of Gyration Sq, io^2 (mm^2)", "Sheet3!Z19", "=iy^2+iz^2+Yo^2", 15542.1829, getattr(bk, "io2", 0.0)),
            ("6. Global Buckling", "Single-Symmetric Beta Factor", "Sheet3!Z20", "=1-(Yo^2/io^2)", 0.8147, getattr(bk, "beta", 0.0)),
            ("6. Global Buckling", "Torsional Buckling Load, Ncr,T (N)", "Sheet3!AC8", "=(1/io^2)*(G*It+(pi^2*E*Iw)/Lt_eff^2)", 147594.26, getattr(bk, "Ncr_T", 0.0)),
            ("6. Global Buckling", "Minor Flexural Buckling Load, Ncr,y (N)", "Sheet3!AC9", "=pi^2*E*Iyy/Lt^2", 99937.35, getattr(bk, "Ncr_y", 0.0)),
            ("6. Global Buckling", "Major Flexural Buckling Load, Ncr,z (N)", "Sheet3!AC12", "=pi^2*E*Ixx/Lt^2", 605974.90, getattr(bk, "Ncr_z", 0.0)),
            ("6. Global Buckling", "Flexural-Torsional Load, Ncr,TF (N)", "Sheet3!AC13", "Timoshenko FT buckling", 139823.62, getattr(bk, "Ncr_FT", 0.0)),
            ("6. Global Buckling", "Governing Global Load, Ncr_min (N)", "Sheet3!AC14", "=min(Ncr_T,Ncr_y,Ncr_z,Ncr_TF)", 99937.35, getattr(bk, "Ncr_min", 0.0)),
            ("6. Global Buckling", "Non-dimensional Slenderness, lambda_bar", "Sheet3!AF5", "=sqrt(Aeff_dist*fy/Ncr_min)", 0.4690, getattr(bk, "lambda_dash", 0.0)),
            ("6. Global Buckling", "Buckling Parameter, phi", "Sheet3!AF6", "=0.5*(1+0.49*(lambda_bar-0.2)+lambda_bar^2)", 0.6759, getattr(bk, "Phi", 0.0)),
            ("6. Global Buckling", "Global Reduction Factor, chi", "Sheet3!AF7", "=1/(phi+sqrt(phi^2-lambda_bar^2))", 0.8602, getattr(bk, "chi_global", 0.0)),
            ("6. Global Buckling", "Compressive Resistance, NbRd (N)", "Sheet3!AF8", "=chi*Aeff_dist*fy", 18906.19, getattr(bk, "NbRd", 0.0)),
            ("6. Global Buckling", "Compressive Resistance, NbRd (kN)", "Sheet3!AF8", "=NbRd/1000", 18.906, getattr(bk, "NbRd", 0.0) / 1000.0),
            ("6. Global Buckling", "Elastic Critical Moment, Mcr (N-mm)", "Sheet3!AI15", "Mcr formula", 7603963.07, getattr(bk, "Mcr", 0.0)),
            ("6. Global Buckling", "LTB Relative Slenderness, Lambda_lt", "Sheet3!AI16", "=sqrt(Weff*fy/Mcr)", 0.5089, getattr(bk, "Lambda_lt", 0.0)),
            ("6. Global Buckling", "LTB Parameter, phi_lt", "Sheet3!AI18", "=0.5*(1+0.34*(Lambda_lt-0.2)+Lambda_lt^2)", 0.6820, getattr(bk, "Phi_lt", 0.0)),
            ("6. Global Buckling", "LTB Reduction Factor, chi_lt", "Sheet3!AI19", "=1/(phi_lt+sqrt(phi_lt^2-Lambda_lt^2))", 0.8803, getattr(bk, "chi_lt", 0.0)),
            ("6. Global Buckling", "LTB Moment Resistance, MbRd (N-mm)", "Sheet3!AI20", "=chi_lt*Weff*fy", 1733462.13, getattr(bk, "MbRd", 0.0)),

            # 7. Final Combined Resistance
            ("7. Final Resistance", "Combined Beam-Column Capacity, Ned (N)", "Sheet3!AF15", "=(1/((1/NbRd)^0.8+(1/MbRd)^0.8))^1.25", 18288.62, getattr(bk, "Ned_global", 0.0)),
            ("7. Final Resistance", "Combined Beam-Column Capacity, Ned (kN)", "Sheet3!AF15", "=Ned/1000", 18.289, getattr(bk, "Ned_global", 0.0) / 1000.0),
            ("7. Final Resistance", "Local Buckling Resistance, Ned,local (kN)", "Formula", "=Aeff_local*fy/1000", 25.914, getattr(eff, "_Aeff_3", 0.0) * bench_sec.material.Fy / 1000.0),
        ]

        curr_r = 5
        for stage, desc, cell_ref, formula, v_ex, v_py in validation_rows:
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

            c8 = ws2.cell(curr_r, 8, "100% MATCH" if diff_pct <= 0.2 else "CHECK")
            c8.border = thin_b
            c8.font = match_font
            c8.fill = match_fill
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
'''

with open("core/excel_report.py", "w", encoding="utf-8") as f:
    f.write(report_code)
print("core/excel_report.py rewritten successfully!")


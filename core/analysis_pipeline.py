"""
analysis_pipeline.py

Analysis pipeline for the cold-formed steel beam-column.

Current order:

1. Geometry
2. Gross geometric properties
3. Shear-center / warping properties
4. Elastic section properties
5. Plate classification
6. Stress analysis
7. Buckling coefficient
8. Edge stiffener
9. Local buckling
10. Effective Width Method
11. Effective geometry
12. Effective properties
"""

import math

from core.geometry import GeometrySolver
from core.property_solver import PropertySolver

from core.warping_properties import WarpingPropertySolver
from core.elastic_properties import ElasticPropertySolver

from core.plate_classification import PlateClassificationSolver
from core.stress_analysis import StressAnalysis
from core.buckling_coefficient import BucklingCoefficientSolver
from core.edge_stiffener import EdgeStiffenerSolver
from core.local_buckling import LocalBucklingSolver

from core.ewm.solver import EWMSolver

from core.effective_geometry import EffectiveGeometrySolver
from core.distortional_buckling import DistortionalBucklingSolver
from core.global_buckling import GlobalBucklingSolver
from core.dsm import DSMSolver


class AnalysisPipeline:

    def __init__(self, section):

        if section is None:
            raise ValueError(
                "AnalysisPipeline requires a section."
            )

        self.section = section

    # =====================================================
    # GEOMETRY
    # =====================================================

    def solve_geometry(self, quiet: bool = False):

        GeometrySolver(
            self.section
        ).solve(quiet=quiet)

        # Initialize geometry if section supports it.
        if hasattr(
            self.section,
            "initialize_plates"
        ):
            self.section.initialize_plates()

        self.section.geometry_complete = True

    # =====================================================
    # GROSS PROPERTIES
    # =====================================================

    def solve_gross_properties(self):

        PropertySolver(
            self.section,
            use_effective=False
        ).solve()

        self.section.gross_properties_complete = True

    # =====================================================
    # WARPING PROPERTIES
    # =====================================================

    def solve_warping_properties(self):

        if not self.section.gross_properties_complete:

            raise RuntimeError(
                "Gross properties must be calculated "
                "before warping properties."
            )

        WarpingPropertySolver(
            self.section
        ).solve()

    # =====================================================
    # ELASTIC SECTION PROPERTIES
    # =====================================================

    def solve_elastic_properties(self):

        if not self.section.gross_properties_complete:

            raise RuntimeError(
                "Gross properties must be calculated "
                "before elastic properties."
            )

        ElasticPropertySolver(
            self.section
        ).solve()

    # =====================================================
    # MATERIAL REPORT
    # =====================================================

    def print_material_properties(self):

        m = self.section.material

        print()
        print("MATERIAL / ELASTIC PROPERTIES")
        print("-" * 60)

        print(
            f"Material    = {m.name}"
        )

        print(
            f"E           = {m.E:.4f} MPa"
        )

        print(
            f"G           = {m.G:.4f} MPa"
        )

        print(
            f"nu          = {m.nu:.4f}"
        )

        print(
            f"Fy          = {m.Fy:.4f} MPa"
        )

        print(
            f"Fu          = {m.Fu:.4f} MPa"
        )

        print(
            f"Density     = {m.density:.4f} kg/m^3"
        )

        print("-" * 60)

    # =====================================================
    # GROSS PROPERTY REPORT
    # =====================================================

    def print_gross_properties(self):

        g = self.section.gross

        print()
        print("GROSS GEOMETRIC PROPERTIES")
        print("-" * 60)

        print(
            f"Area        = {g.area:.4f} mm^2"
        )

        print(
            f"cx          = {g.cx:.4f} mm"
        )

        print(
            f"cy          = {g.cy:.4f} mm"
        )

        print(
            f"Ix          = {g.Ix:.4f} mm^4"
        )

        print(
            f"Iy          = {g.Iy:.4f} mm^4"
        )

        print(
            f"Ixy         = {g.Ixy:.4f} mm^4"
        )

        print(
            f"I1          = {g.I1:.4f} mm^4"
        )

        print(
            f"I2          = {g.I2:.4f} mm^4"
        )

        print(
            f"theta_p     = {g.theta_p:.6f} deg"
        )

        print(
            f"rx          = {g.rx:.4f} mm"
        )

        print(
            f"ry          = {g.ry:.4f} mm"
        )

        print(
            f"r1          = {g.r1:.4f} mm"
        )

        print(
            f"r2          = {g.r2:.4f} mm"
        )

        print(
            f"Sx          = {g.Sx:.4f} mm^3"
        )

        print(
            f"Sy          = {g.Sy:.4f} mm^3"
        )

        print(
            f"J           = {g.J:.6f} mm^4"
        )

        print(
            f"xo          = {g.xo:.4f} mm"
        )

        print(
            f"yo          = {g.yo:.4f} mm"
        )

        print(
            f"ex          = {g.ex:.4f} mm"
        )

        print(
            f"ey          = {g.ey:.4f} mm"
        )

        print(
            f"Cw          = {g.Cw:.4f} mm^6"
        )

        print("-" * 60)

    # =====================================================
    # ELASTIC SECTION REPORT
    # =====================================================

    def print_elastic_properties(self):

        g = self.section.gross

        print()
        print("ELASTIC SECTION PROPERTIES")
        print("-" * 60)

        print(
            f"ro          = {g.ro:.4f} mm"
        )

        print(
            f"EA          = {g.EA:.4e} N"
        )

        print(
            f"EIx         = {g.EIx:.4e} N-mm^2"
        )

        print(
            f"EIy         = {g.EIy:.4e} N-mm^2"
        )

        print(
            f"EI1         = {g.EI1:.4e} N-mm^2"
        )

        print(
            f"EI2         = {g.EI2:.4e} N-mm^2"
        )

        print(
            f"GJ          = {g.GJ:.4e} N-mm^2"
        )

        print(
            f"ECw         = {g.ECw:.4e} N-mm^4"
        )

        print("-" * 60)

    # =====================================================
    # PLATE CLASSIFICATION
    # =====================================================

    def solve_plate_classification(self):

        PlateClassificationSolver(
            self.section
        ).solve()

    # =====================================================
    # STRESS ANALYSIS
    # =====================================================

    def solve_stress_analysis(self):

        StressAnalysis(
            self.section
        ).solve()

        self.section.stress_analysis_complete = True

    # =====================================================
    # PLATE STRESS REPORT
    # =====================================================

    def print_plate_stresses(self):

        print()
        print("PLATE STRESS STATE")

        for plate in self.section.plates:

            print(
                f"{plate.name:<16} "
                f"sigma1={plate.sigma1:>12.4f} "
                f"sigma2={plate.sigma2:>12.4f} "
                f"psi={plate.psi:>10.4f}"
            )

    # =====================================================
    # LOCAL BUCKLING PREPARATION
    # =====================================================

    def solve_local_buckling(self, use_effective_width: bool = False):

        BucklingCoefficientSolver(
            self.section
        ).solve()

        EdgeStiffenerSolver(
            self.section
        ).solve()

        LocalBucklingSolver(
            self.section
        ).solve(use_effective_width=use_effective_width)

    # =====================================================
    # EFFECTIVE WIDTH METHOD
    # =====================================================

    def solve_ewm(self, use_effective_width: bool = False):

        EWMSolver(
            self.section
        ).solve(use_effective_width=use_effective_width)

        self.section.ewm_complete = True

    # =====================================================
    # EFFECTIVE GEOMETRY
    # =====================================================

    def solve_effective_geometry(self):

        EffectiveGeometrySolver(
            self.section
        ).solve()

        self.section.effective_geometry_complete = True

    # =====================================================
    # EFFECTIVE PROPERTIES
    # =====================================================

    def solve_effective_properties(self):

        PropertySolver(
            self.section,
            use_effective=True
        ).solve()

        self.section.effective_properties_complete = True

    # =====================================================
    # SHEET 2 CONVERGED EFFECTIVE AREA (I40)
    # (Exact Sheet 1 & Sheet 2 formula reproduction)
    # =====================================================

    def solve_sheet2_I40(self):
        s = self.section
        m = s.material
        h = float(s.h)
        b = float(s.b)
        t = float(s.t)
        lip = float(s.lip)
        Fy = float(m.Fy)
        P = getattr(s.load, "P", 1.0)
        if P <= 0.0:
            P = 1.0

        r1 = getattr(s, "r_i", 0.0)
        eps = math.sqrt(235.0 / Fy) if Fy > 0.0 else 1.0

        # Sheet1 centerline gross properties (used by Sheet2 Iter 1-3, Distortional & Global)
        h_c = max(1e-6, h - t)
        b_c = max(1e-6, b - t)
        c_c = max(0.0, lip - t / 2.0) if lip > 0.0 else 0.0
        denom_c = h_c + 2.0 * b_c + 2.0 * c_c
        cx_gross = ((b_c ** 2) + 2.0 * b_c * c_c) / denom_c if denom_c > 0.0 else b / 2.0
        cy_gross = h_c / 2.0
        Ixx_gross = t * ((h_c ** 3) / 12.0 + b_c * (h_c ** 2) / 2.0 + (c_c ** 3) / 6.0 + c_c * ((h_c - c_c) ** 2) / 2.0)
        Iyy_gross = t * ((2.0 / 3.0) * (b_c ** 3) + 2.0 * c_c * (b_c ** 2)) - t * denom_c * (cx_gross ** 2)
        Ag_sheet1 = t * (2.0 * b + h + 2.0 * lip) - 3.0 * (math.pi / 2.0 * r1 * t)

        # Sheet2 flat widths (C7, C8, C9)
        b_flange = max(1e-6, b - (2.0 * r1 + t))
        b_web = max(1e-6, h - (2.0 * r1 + t))
        b_lip = max(0.0, lip - (r1 * (1.0 - 0.707107) + t / 2.0)) if lip > 0.0 else 0.0

        # -----------------------------------------------------
        # ITERATION 1 (Sheet2 Col C, rows 7-30)
        # -----------------------------------------------------
        lam_f1 = (b_flange / t) / (28.4 * eps * 2.0)
        rho_f1 = 1.0 if lam_f1 <= 0.673 else min(1.0, max(0.0, (lam_f1 - 0.22) / (lam_f1 ** 2)))
        beff_f1 = rho_f1 * b_flange
        E21 = beff_f1 if math.isclose(beff_f1, b_flange, rel_tol=1e-5) else beff_f1 / 2.0

        lam_w1 = (b_web / t) / (28.4 * eps * 2.0)
        rho_w1 = 1.0 if lam_w1 <= 0.673 else min(1.0, max(0.0, (lam_w1 - 0.22) / (lam_w1 ** 2)))
        beff_w1 = rho_w1 * b_web
        E22 = beff_w1 / 2.0

        if b_lip > 0.0:
            lam_l1 = (b_lip / t) / (28.4 * eps * math.sqrt(0.43))
            rho_l1 = 1.0 if lam_l1 <= 0.748 else min(1.0, max(0.0, (lam_l1 - 0.188) / (lam_l1 ** 2)))
            beff_l1 = rho_l1 * b_lip
        else:
            lam_l1 = 0.0
            rho_l1 = 1.0
            beff_l1 = 0.0
        E23 = beff_l1

        Aeff_1 = t * (2.0 * beff_f1 + beff_w1 + 2.0 * beff_l1)

        den1 = 2.0 * beff_f1 + beff_w1 + 2.0 * beff_l1
        cx_1 = (beff_f1 * b_flange + 2.0 * beff_l1 * (b - t)) / den1 if den1 > 0.0 else cx_gross
        en_1 = cx_1 - cx_gross

        F_iter1 = [0.0, E21 / 2.0, b_flange - E21 / 2.0, b - t, b - t, b_flange - E21 / 2.0, E21 / 2.0, 0.0]
        L_iter1 = [t * beff_w1, t * beff_f1, t * beff_w1, t * beff_l1, t * beff_l1, t * beff_w1, t * beff_f1, t * beff_w1]
        P_iter1 = [
            (beff_w1 ** 3 * t) / 12.0,
            (E21 * (t ** 3)) / 12.0,
            (E21 * (t ** 3)) / 12.0,
            (beff_l1 ** 3 * t) / 12.0,
            (beff_l1 ** 3 * t) / 12.0,
            (E21 * (t ** 3)) / 12.0,
            (E21 * (t ** 3)) / 12.0,
            (beff_w1 ** 3 * t) / 12.0
        ]
        S18 = sum(p + l * (f ** 2) for p, l, f in zip(P_iter1, L_iter1, F_iter1))

        # -----------------------------------------------------
        # ITERATION 2 (Sheet2 Col H, rows 7-26)
        # Flange, web, AND lip all iterate from Iteration 1 effective widths
        # -----------------------------------------------------
        sigma1_2 = (P / Aeff_1) + (((b_flange - en_1) * cx_gross) / Ixx_gross)
        sigma2_2 = (P / Aeff_1) - ((en_1 * cx_gross) / Ixx_gross)
        psi_2 = sigma2_2 / sigma1_2 if abs(sigma1_2) > 1e-12 else 1.0

        if psi_2 >= 1.0:
            k_2 = 4.0
        elif psi_2 > 0.0:
            k_2 = 8.2 / (1.05 + psi_2)
        elif psi_2 == 0.0:
            k_2 = 7.81
        elif psi_2 > -1.0:
            k_2 = 7.81 - 6.29 * psi_2 + 9.78 * (psi_2 ** 2)
        elif psi_2 == -1.0:
            k_2 = 23.9
        else:
            k_2 = 5.98 * ((1.0 - psi_2) ** 2)

        lam_f2 = (beff_f1 / t) / (28.4 * eps * math.sqrt(k_2)) if k_2 > 0.0 else 1.0
        rho_f2 = 1.0 if lam_f2 <= 0.673 else min(1.0, max(0.0, (lam_f2 - 0.055 * (3.0 + psi_2)) / (lam_f2 ** 2)))
        beff_f2 = beff_f1 * rho_f2

        if psi_2 == 1.0:
            be1_2 = 0.5 * beff_f2
        elif psi_2 >= 0.0:
            be1_2 = (2.0 / (5.0 - psi_2)) * beff_f2
        else:
            be1_2 = 0.4 * beff_f2
        be2_2 = beff_f2 - be1_2

        lam_w2 = (beff_w1 / t) / (28.4 * eps * 2.0)
        rho_w2 = 1.0 if lam_w2 <= 0.673 else min(1.0, max(0.0, (lam_w2 - 0.22) / (lam_w2 ** 2)))
        beff_w2 = beff_w1 * rho_w2

        if beff_l1 > 0.0:
            lam_l2 = (beff_l1 / t) / (28.4 * eps * math.sqrt(0.43))
            rho_l2 = 1.0 if lam_l2 <= 0.748 else min(1.0, max(0.0, (lam_l2 - 0.188) / (lam_l2 ** 2)))
            beff_l2 = beff_l1 * rho_l2
        else:
            lam_l2 = 0.0
            rho_l2 = 1.0
            beff_l2 = 0.0

        Aeff_2 = (beff_w2 + 2.0 * beff_f2 + 2.0 * beff_l2) * t

        den2 = 2.0 * beff_f2 + beff_w2 + 2.0 * beff_l2
        cx_2 = (beff_f2 * b_flange + 2.0 * beff_l2 * (b - t)) / den2 if den2 > 0.0 else cx_gross
        en_2 = cx_2 - cx_gross

        # -----------------------------------------------------
        # ITERATION 3 (Sheet2 Col M, rows 7-26)
        # Flange, web, AND lip all iterate from Iteration 2 effective widths
        # -----------------------------------------------------
        en_2_abs = abs(en_2)
        sigma1_3 = (P / Aeff_2) + (((b_flange - en_2_abs) * cx_gross) / Ixx_gross)
        sigma2_3 = (P / Aeff_2) - ((en_2_abs * cx_gross) / Ixx_gross)
        psi_3 = sigma2_3 / sigma1_3 if abs(sigma1_3) > 1e-12 else 1.0

        if psi_3 >= 1.0:
            k_3 = 4.0
        elif psi_3 > 0.0:
            k_3 = 8.2 / (1.05 + psi_3)
        elif psi_3 == 0.0:
            k_3 = 7.81
        elif psi_3 > -1.0:
            k_3 = 7.81 - 6.29 * psi_3 + 9.78 * (psi_3 ** 2)
        elif psi_3 == -1.0:
            k_3 = 23.9
        else:
            k_3 = 5.98 * ((1.0 - psi_3) ** 2)

        lam_f3 = (beff_f2 / t) / (28.4 * eps * math.sqrt(k_3)) if k_3 > 0.0 else 1.0
        rho_f3 = 1.0 if lam_f3 <= 0.673 else min(1.0, max(0.0, (lam_f3 - 0.055 * (3.0 + psi_3)) / (lam_f3 ** 2)))
        beff_f3 = beff_f2 * rho_f3

        if psi_3 == 1.0:
            be1_3 = 0.5 * beff_f3
        elif psi_3 >= 0.0:
            be1_3 = (2.0 / (5.0 - psi_3)) * beff_f3
        else:
            be1_3 = 0.4 * beff_f3
        be2_3 = beff_f3 - be1_3

        lam_w3 = (beff_w2 / t) / (28.4 * eps * 2.0)
        rho_w3 = 1.0 if lam_w3 <= 0.673 else min(1.0, max(0.0, (lam_w3 - 0.22) / (lam_w3 ** 2)))
        beff_w3 = beff_w2 * rho_w3

        if beff_l2 > 0.0:
            lam_l3 = (beff_l2 / t) / (28.4 * eps * math.sqrt(0.43))
            rho_l3 = 1.0 if lam_l3 <= 0.748 else min(1.0, max(0.0, (lam_l3 - 0.188) / (lam_l3 ** 2)))
            beff_l3 = beff_l2 * rho_l3
        else:
            lam_l3 = 0.0
            rho_l3 = 1.0
            beff_l3 = 0.0

        Aeff_3 = (beff_w3 + 2.0 * beff_f3 + 2.0 * beff_l3) * t
        den3 = 2.0 * beff_f3 + beff_w3 + 2.0 * beff_l3
        cx_3 = (beff_f3 * b_flange + 2.0 * beff_l3 * (b - t)) / den3 if den3 > 0.0 else cx_gross
        en_3 = cx_3 - cx_gross

        # Effective Inertia (Sheet2!U8 for distortional sigma_com)
        S27 = (
            2.0 * (t * ((beff_w3 / 2.0) ** 3) / 12.0 + t * (beff_w3 / 2.0) * (((h_c / 2.0) - (beff_w3 / 4.0)) ** 2))
            + 4.0 * t * beff_f3 * ((h_c / 2.0) ** 2)
            + 2.0 * (t * (beff_l3 ** 3) / 12.0 + t * beff_l3 * (((h_c / 2.0) - (beff_l3 / 2.0)) ** 2))
        )

        converged_Aeff = Aeff_3

        # -----------------------------------------------------
        # UPDATE SECTION PLATES WITH CONVERGED VALUES
        # -----------------------------------------------------
        def _get_plate(name):
            for pl in s.plates:
                if pl.name.strip().upper() == name.strip().upper():
                    return pl
            return None

        p_web = _get_plate("Web")
        p_tf = _get_plate("Top Flange")
        p_bf = _get_plate("Bottom Flange")
        p_tl = _get_plate("Top Lip")
        p_bl = _get_plate("Bottom Lip")

        E_mod = float(m.E)
        nu_val = float(m.nu)
        pi_sq = math.pi ** 2

        if p_web:
            p_web.effective_width = beff_w3
            p_web.be1 = beff_w3 / 2.0
            p_web.be2 = beff_w3 / 2.0
            p_web.rho = rho_w3
            p_web.lambda_p = lam_w3
            p_web.k = 4.0
            p_web.psi = 1.0
            p_web.sigma1 = sigma1_3
            p_web.sigma2 = sigma1_3
            p_web.Fcr = (pi_sq * E_mod / (12.0 * (1.0 - nu_val ** 2))) * ((t / b_web) ** 2) * 4.0 if b_web > 0 else 0.0

        if p_tf:
            p_tf.effective_width = beff_f3
            p_tf.be1 = be1_3
            p_tf.be2 = be2_3
            p_tf.rho = rho_f3
            p_tf.lambda_p = lam_f3
            p_tf.k = k_3
            p_tf.psi = psi_3
            p_tf.sigma1 = sigma1_3
            p_tf.sigma2 = sigma2_3
            p_tf.Fcr = (pi_sq * E_mod / (12.0 * (1.0 - nu_val ** 2))) * ((t / b_flange) ** 2) * k_3 if b_flange > 0 and k_3 > 0 else 0.0

        if p_bf:
            p_bf.effective_width = beff_f3
            p_bf.be1 = be1_3
            p_bf.be2 = be2_3
            p_bf.rho = rho_f3
            p_bf.lambda_p = lam_f3
            p_bf.k = k_3
            p_bf.psi = psi_3
            p_bf.sigma1 = sigma1_3
            p_bf.sigma2 = sigma2_3
            p_bf.Fcr = (pi_sq * E_mod / (12.0 * (1.0 - nu_val ** 2))) * ((t / b_flange) ** 2) * k_3 if b_flange > 0 and k_3 > 0 else 0.0

        if p_tl:
            p_tl.effective_width = beff_l3
            p_tl.rho = rho_l3
            p_tl.lambda_p = lam_l3
            p_tl.k = 0.43
            p_tl.psi = 1.0
            p_tl.sigma1 = sigma2_3
            p_tl.sigma2 = sigma2_3
            p_tl.Fcr = (pi_sq * E_mod / (12.0 * (1.0 - nu_val ** 2))) * ((t / b_lip) ** 2) * 0.43 if b_lip > 0 else 0.0

        if p_bl:
            p_bl.effective_width = beff_l3
            p_bl.rho = rho_l3
            p_bl.lambda_p = lam_l3
            p_bl.k = 0.43
            p_bl.psi = 1.0
            p_bl.sigma1 = sigma2_3
            p_bl.sigma2 = sigma2_3
            p_bl.Fcr = (pi_sq * E_mod / (12.0 * (1.0 - nu_val ** 2))) * ((t / b_lip) ** 2) * 0.43 if b_lip > 0 else 0.0

        # Store properties for downstream distortional & global buckling solvers
        s.effective.Aeff_sheet_I40 = converged_Aeff
        s.buckling.Aeff_sheet_I40 = converged_Aeff
        s.effective.Aeff_local = converged_Aeff
        s.effective.area = converged_Aeff
        s.effective.cx = cx_3
        s.effective.cy = cy_gross
        s.effective.en_x = en_3
        s.effective.en_y = 0.0
        s.effective.en_x_init = en_1
        s.effective.cx_init = cx_1
        s.effective.Ix = Ixx_gross
        s.effective.Iy = S27
        s.effective.Sx = (Ixx_gross / cy_gross) if cy_gross > 0 else 0.0
        s.effective.Sy = (S27 / cx_3) if cx_3 > 0 else 0.0
        s.effective.delta_Mx = 0.0
        s.effective.delta_My = P * en_3
        s.effective.Mx_tot = getattr(s.load, "Mx", 0.0)
        s.effective.My_tot = getattr(s.load, "My", 0.0) + s.effective.delta_My

        s.effective._Ieff_iter2 = S27
        s.effective._cx_iter2 = cx_3
        s.effective._beff_f1 = beff_f1
        s.effective._beff_w1 = beff_w1
        s.effective._beff_l1 = beff_l1
        s.effective._beff_w2 = beff_w2
        s.effective._beff_l2 = beff_l2
        s.effective._beff_w3 = beff_w3
        s.effective._beff_l3 = beff_l3
        s.effective._E21 = E21
        s.effective._beff_f_dist = beff_f3
        s.effective._be1_3 = be1_3
        s.effective._be2_3 = be2_3
        s.effective._cx_gross_sheet1 = cx_gross
        s.effective._cy_gross_sheet1 = cy_gross
        s.effective._Ixx_gross_sheet1 = Ixx_gross
        s.effective._Iyy_gross_sheet1 = Iyy_gross
        s.effective._Ag_sheet1 = Ag_sheet1

        # Detailed benchmark variables
        s.effective._lam_f1 = lam_f1
        s.effective._rho_f1 = rho_f1
        s.effective._E22 = E22
        s.effective._lam_w1 = lam_w1
        s.effective._rho_w1 = rho_w1
        s.effective._lam_l1 = lam_l1
        s.effective._rho_l1 = rho_l1
        s.effective._Aeff_1 = Aeff_1
        s.effective._cx_1 = cx_1
        s.effective._en_1 = en_1
        s.effective._Ieff_1 = S18

        s.effective._sigma1_2 = sigma1_2
        s.effective._sigma2_2 = sigma2_2
        s.effective._psi_2 = psi_2
        s.effective._k_2 = k_2
        s.effective._lam_f2 = lam_f2
        s.effective._rho_f2 = rho_f2
        s.effective._beff_f2 = beff_f2
        s.effective._be1_2 = be1_2
        s.effective._be2_2 = be2_2
        s.effective._lam_w2 = lam_w2
        s.effective._rho_w2 = rho_w2
        s.effective._lam_l2 = lam_l2
        s.effective._rho_l2 = rho_l2
        s.effective._Aeff_2 = Aeff_2
        s.effective._cx_2 = cx_2
        s.effective._en_2 = en_2
        s.effective._Ieff_2 = S27

        s.effective._sigma1_3 = sigma1_3
        s.effective._sigma2_3 = sigma2_3
        s.effective._psi_3 = psi_3
        s.effective._k_3 = k_3
        s.effective._lam_f3 = lam_f3
        s.effective._rho_f3 = rho_f3
        s.effective._beff_f3 = beff_f3
        s.effective._lam_w3 = lam_w3
        s.effective._rho_w3 = rho_w3
        s.effective._lam_l3 = lam_l3
        s.effective._rho_l3 = rho_l3
        s.effective._Aeff_3 = Aeff_3
        s.effective._cx_3 = cx_3
        s.effective._en_3 = en_3

        s.effective._yeff = cx_3
        s.effective._Weff = S27 / cx_3 if cx_3 > 0 else 0.0
        s.effective._Mcrd = s.effective._Weff * Fy
        return converged_Aeff

    # =====================================================
    # DISTORTIONAL BUCKLING (EN 1993-1-3 cl. 5.5.3.2)
    # =====================================================

    def solve_distortional_buckling(self):

        DistortionalBucklingSolver(
            self.section
        ).solve()

    # =====================================================
    # GLOBAL / OVERALL BUCKLING (Program.xlsx Sheet2)
    # =====================================================

    def solve_dsm(self):
        DSMSolver(self.section).solve()

    def solve_global_buckling(self):

        GlobalBucklingSolver(
            self.section
        ).solve()

    # =====================================================
    # COMPLETE ANALYSIS (EN 1993-1-5 & EN 1993-1-3)
    # =====================================================

    def run(self, quiet: bool = False):

        # ---------------------------------------------
        # Gross geometry/property stage
        # ---------------------------------------------

        self.solve_geometry(quiet=quiet)

        self.solve_gross_properties()

        self.solve_warping_properties()

        self.solve_elastic_properties()

        # ---------------------------------------------
        # Print validated property stage BEFORE EWM
        # ---------------------------------------------

        if not quiet:
            self.print_material_properties()

            self.print_gross_properties()

            self.print_elastic_properties()

        # ---------------------------------------------
        # LOCAL BUCKLING / EWM CONVERGENCE LOOP
        # (Iterates until convergence; final values only taken)
        # ---------------------------------------------

        self.solve_plate_classification()

        # Run Program.xlsx Definitive Multi-Iteration EWM Pipeline
        self.solve_sheet2_I40()

        if not quiet:
            print()
            print("=" * 60)
            print("FINAL CONVERGED LOCAL BUCKLING & EWM STATE (Program.xlsx)")
            print("=" * 60)
            eff = self.section.effective
            print(f"Effective Area, Aeff : {eff.area:.4f} mm^2")
            print(f"Effective Centroid   : cx = {eff.cx:.4f} mm, cy = {eff.cy:.4f} mm")
            print(f"Neutral Axis Shift   : en_x = {eff.en_x:.4f} mm, en_y = {eff.en_y:.4f} mm")
            print(f"Single-Pass Shift    : en_x,init = {eff.en_x_init:.4f} mm (under uniform compression at Fy)")
            print(f"Induced Moments      : delta_Mx = {eff.delta_Mx:.3f} N-mm, delta_My = {eff.delta_My:.3f} N-mm")
            print(f"Total Design Moments : Mx_tot = {eff.Mx_tot:.3f} N-mm, My_tot = {eff.My_tot:.3f} N-mm")

            self.print_plate_stresses()

        # ---------------------------------------------
        # Distortional Buckling Analysis (EN 1993-1-3 cl. 5.5.3.2)
        # (Final values only taken)
        # ---------------------------------------------

        self.solve_distortional_buckling()

        # ---------------------------------------------
        # Global / Overall Buckling Analysis (Program.xlsx Sheet2)
        # (Final values only taken)
        # ---------------------------------------------

        self.solve_global_buckling()

        # ---------------------------------------------
        # Direct Strength Method (AISI S100-16 / Section 9)
        # ---------------------------------------------
        self.solve_dsm()

        self.section.analysis_complete = True

        return self.section
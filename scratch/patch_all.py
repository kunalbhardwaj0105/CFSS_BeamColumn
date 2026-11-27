"""
patch_all.py - Implements Program.xlsx EWM, Distortional, and Global Buckling calculations
"""
import re
import sys

# ==========================================================
# 1. PATCH core/analysis_pipeline.py
# ==========================================================
with open('core/analysis_pipeline.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace solve_sheet2_I40
target_method_start = '    def solve_sheet2_I40(self):'
target_method_end = '    # =====================================================\n    # DISTORTIONAL BUCKLING'

idx_start = text.find(target_method_start)
idx_end = text.find(target_method_end, idx_start)

if idx_start == -1 or idx_end == -1:
    print(f"Error finding solve_sheet2_I40 in core/analysis_pipeline.py: start={idx_start}, end={idx_end}")
    sys.exit(1)

new_method = '''    def solve_sheet2_I40(self):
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

        # Program.xlsx Gross section properties & dimensions
        b_flange = b - (2.0 * r1 + t)
        b_web = h - (2.0 * r1 + t)
        b_lip = (lip - (r1 * (1.0 - 0.707107) + t / 2.0)) if lip > 0.0 else 0.0

        cx_gross = float(s.gross.cx) if hasattr(s.gross, "cx") and s.gross.cx > 0.0 else b / 2.0
        Ixx_gross = float(s.gross.Ix) if hasattr(s.gross, "Ix") and s.gross.Ix > 0.0 else 1.0

        # -----------------------------------------------------
        # ITERATION 1 (Sheet3 Col C, rows 13-23; Sheet1 rows 15-22)
        # Always k = 4 for flange and web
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
            rho_l1 = 1.0
            beff_l1 = 0.0
        E23 = beff_l1

        Aeff_1 = t * (2.0 * beff_f1 + beff_w1 + 2.0 * beff_l1)

        # Centroid after Iteration 1 (Sheet1 rows 15-22)
        F_iter1 = [0.0, E21 / 2.0, b_flange - E21 / 2.0, b - t, b - t, b_flange - E21 / 2.0, E21 / 2.0, 0.0]
        L_iter1 = [t * beff_w1, t * beff_f1, t * beff_w1, t * beff_l1, t * beff_l1, t * beff_w1, t * beff_f1, t * beff_w1]
        den1 = sum(L_iter1)
        cx_1 = sum(f * l for f, l in zip(F_iter1, L_iter1)) / den1 if den1 > 0.0 else cx_gross
        en_1 = cx_1 - cx_gross

        # -----------------------------------------------------
        # ITERATION 2 (Sheet3 Col H, rows 11-24; Sheet1 rows 24-31)
        # Stress-dependent k_sigma from eccentricity en_1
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

        # Centroid & Effective Inertia after Iteration 2 (Sheet1 rows 24-31)
        F_iter2 = [0.0, be1_2 / 2.0, b_flange - be2_2 / 2.0, b - t, b - t, b_flange - be2_2 / 2.0, be1_2 / 2.0, 0.0]
        L_iter2 = [t * beff_w1, t * be1_2, t * be2_2, t * beff_l1, t * beff_l1, t * be2_2, t * be1_2, t * beff_w1]
        den2 = sum(L_iter2)
        cx_2 = sum(f * l for f, l in zip(F_iter2, L_iter2)) / den2 if den2 > 0.0 else cx_gross
        en_2 = cx_2 - cx_gross

        P_iter2 = [
            (beff_w1 ** 3 * t) / 12.0,
            (be1_2 * (t ** 3)) / 12.0,
            (be2_2 * (t ** 3)) / 12.0,
            (beff_l1 ** 3 * t) / 12.0,
            (beff_l1 ** 3 * t) / 12.0,
            (be2_2 * (t ** 3)) / 12.0,
            (be1_2 * (t ** 3)) / 12.0,
            (beff_w1 ** 3 * t) / 12.0
        ]
        S27 = sum(p + l * (f ** 2) for p, l, f in zip(P_iter2, L_iter2, F_iter2))

        # -----------------------------------------------------
        # ITERATION 3 (Sheet3 Col M, rows 11-24)
        # Refined flange effective width used for distortional buckling
        # -----------------------------------------------------
        Aeff_2 = (beff_w1 + 2.0 * beff_f2 + 2.0 * beff_l1) * t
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

        converged_Aeff = Aeff_2

        # Store properties for downstream distortional & global buckling solvers
        s.effective.Aeff_sheet_I40 = converged_Aeff
        s.buckling.Aeff_sheet_I40 = converged_Aeff
        s.effective.Aeff_local = converged_Aeff
        s.effective.area = converged_Aeff
        s.effective.cx = cx_2
        s.effective.en_x = en_2
        s.effective._Ieff_iter2 = S27
        s.effective._cx_iter2 = cx_2
        s.effective._beff_f1 = beff_f1
        s.effective._beff_w1 = beff_w1
        s.effective._beff_l1 = beff_l1
        s.effective._E21 = E21
        s.effective._beff_f_dist = beff_f3
        s.effective._be1_3 = be1_3
        s.effective._be2_3 = be2_3
        return converged_Aeff\n\n'''

text = text[:idx_start] + new_method + text[idx_end:]
with open('core/analysis_pipeline.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Updated core/analysis_pipeline.py successfully!")


# ==========================================================
# 2. PATCH core/distortional_buckling.py
# ==========================================================
with open('core/distortional_buckling.py', 'r', encoding='utf-8') as f:
    db_text = f.read()

# Replace the solve method in DistortionalBucklingSolver
db_solve_start = '    def solve(self):'
db_solve_end = '        return res'

idx_db_s = db_text.find(db_solve_start)
idx_db_e = db_text.find(db_solve_end, idx_db_s)

if idx_db_s == -1 or idx_db_e == -1:
    print(f"Error finding DistortionalBucklingSolver.solve: start={idx_db_s}, end={idx_db_e}")
    sys.exit(1)

new_db_solve = '''    def solve(self):
        s = self.section
        m = s.material
        eff = s.effective
        res = s.buckling

        h = float(s.h)
        b = float(s.b)
        lip = float(s.lip)
        t = float(s.t)

        Fy = float(m.Fy)
        E = float(m.E)
        nu = float(m.nu)

        r1 = getattr(s, "r_i", 0.0)
        b_web = h - (2.0 * r1 + t)
        b_flange = b - (2.0 * r1 + t)
        b_lip = (lip - (r1 * (1.0 - 0.707107) + t / 2.0)) if lip > 0.0 else 0.0
        epsilon = math.sqrt(235.0 / Fy) if Fy > 0.0 else 1.0

        # Find plates
        flange = self.find_plate("Top Flange") or self.find_plate("Bottom Flange")
        web = self.find_plate("Web")

        # -----------------------------------------------------
        # 1. Edge fold ratio and lip reduction (Program.xlsx Sheet3 C28, R7-R9)
        # -----------------------------------------------------
        bpc_over_bp = b_lip / b_web if b_web > 0.0 else 0.0

        if lip > 0.0 and t > 0.0:
            denom_lambda = 28.4 * epsilon * math.sqrt(0.5)
            R7 = (lip / t) / denom_lambda if denom_lambda > 0.0 else 0.0
            lambda_lip = R7
            rho_lip = 1.0 if R7 <= 0.673 else min(1.0, max(0.0, (R7 - 0.22) / (R7 ** 2)))
            Ceff = b_lip * rho_lip
            k_sigma = 0.5
        else:
            k_sigma = 0.5
            lambda_lip = 0.0
            rho_lip = 1.0
            Ceff = 0.0

        # -----------------------------------------------------
        # 2. Stiffener area and centroid (Program.xlsx Sheet3 R12, R14, R15, R16)
        # -----------------------------------------------------
        beff_f_dist = getattr(eff, "_beff_f_dist", b_flange)
        if beff_f_dist <= 0.0:
            beff_f_dist = b_flange

        As = (Ceff + beff_f_dist) * t + ((math.pi / 2.0) * r1 * t)

        U14 = beff_f_dist * t
        U15 = Ceff * t
        denom_u = U14 + U15
        Cent_aa = (U14 * 0.0 + U15 * (Ceff / 2.0)) / denom_u if denom_u > 0.0 else 0.0
        R16 = (U14 * (beff_f_dist / 2.0)) / denom_u if denom_u > 0.0 else 0.0
        b1 = b_flange - R16

        # -----------------------------------------------------
        # 3. Spring stiffness K (Program.xlsx Sheet3 R18)
        #    K = (E*t^3)/(4*(1-nu^2)) * (1/(b1^2*h + b1^3 + 0.5*b1^2*h))
        # -----------------------------------------------------
        denom_k = (b1 ** 2) * h + (b1 ** 3) + 0.5 * (b1 ** 2) * h
        if denom_k > 0.0 and (1.0 - nu ** 2) > 0.0:
            K = ((E * (t ** 3)) / (4.0 * (1.0 - nu ** 2))) * (1.0 / denom_k)
        else:
            K = 0.0
        k1 = K

        # -----------------------------------------------------
        # 4. Stiffener second moment of area Is (Program.xlsx Sheet3 U13)
        # -----------------------------------------------------
        E21 = getattr(eff, "_E21", beff_f_dist)
        term_is1 = ((E21 ** 3) * t) / 12.0
        term_is2 = t * beff_f_dist * (Cent_aa ** 2)
        term_is3 = ((t ** 3) * Ceff) / 12.0
        term_is4 = t * Ceff * ((((Ceff + t) / 2.0) - Cent_aa) ** 2)
        Is = term_is1 + term_is2 + term_is3 + term_is4

        # -----------------------------------------------------
        # 5. Distortional buckling stress (Program.xlsx Sheet3 R19)
        # -----------------------------------------------------
        if As > 0.0 and K > 0.0 and Is > 0.0:
            sigma_cr_s = 2.0 * math.sqrt(K * E * Is) / As
        else:
            sigma_cr_s = 0.0

        # -----------------------------------------------------
        # 6. Effective Properties & Local Resistance (Program.xlsx AF12, AF13, AF14)
        # -----------------------------------------------------
        y_last = float(getattr(eff, "_cx_iter2", eff.cx)) if hasattr(eff, "cx") and eff.cx > 0.0 else b_flange / 2.0
        I_last = float(getattr(eff, "_Ieff_iter2", eff.Iy)) if hasattr(eff, "Iy") and eff.Iy > 0.0 else float(s.gross.Iy)
        e_last = abs(float(eff.en_x)) if hasattr(eff, "en_x") else 0.0

        if hasattr(eff, "Aeff_sheet_I40") and eff.Aeff_sheet_I40 > 0.0:
            Aeff_last = float(eff.Aeff_sheet_I40)
        elif hasattr(eff, "area") and eff.area > 0.0:
            Aeff_last = float(eff.area)
        else:
            Aeff_last = float(s.gross.area)

        Weff = I_last / y_last if y_last > 0.0 else 0.0
        denom_ned = (1.0 / (Fy * Aeff_last)) + (e_last / (Fy * Weff)) if Weff > 0.0 else (1.0 / (Fy * Aeff_last))
        Ned = 1.0 / denom_ned if denom_ned > 0.0 else 0.0

        Sigma_com = Fy

        # -----------------------------------------------------
        # 7. Distortional Slenderness & Reduction Factor (Program.xlsx Sheet3 R20, R21)
        # -----------------------------------------------------
        if sigma_cr_s > 0.0 and Fy > 0.0:
            lambda_d = math.sqrt(Fy / sigma_cr_s)
        else:
            lambda_d = 1.0

        if lambda_d <= 0.65:
            xi_d = 1.0
        elif lambda_d < 1.38:
            xi_d = 1.47 - 0.723 * lambda_d
        else:
            xi_d = 0.66 / lambda_d
        xi_d = min(1.0, max(0.0, xi_d))
        chi_d = xi_d
        total_xi_d = xi_d

        # -----------------------------------------------------
        # 8. Reduced Stiffener Area & Distortional Aeff (Program.xlsx Sheet3 R22, R23, R24)
        # -----------------------------------------------------
        As_red = xi_d * As
        as_red_calc = As_red
        t_red = min((As_red / As) * t, t) if As > 0.0 else t

        U22 = max(0.0, (r1 - t / 2.0) * (math.pi / 2.0) * t * 2.0)
        U23 = max(0.0, (r1 - t / 2.0) * (math.pi / 2.0) * t_red * 2.0)

        beff_f1 = getattr(eff, "_beff_f1", beff_f_dist)
        beff_w1 = getattr(eff, "_beff_w1", b_web)
        beff_l1 = getattr(eff, "_beff_l1", Ceff)

        Aeff_distortional_calc = ((beff_f1 + beff_w1) * t + (beff_f1 + 2.0 * beff_l1) * t_red) + U22 + U23

        is_as_red_le_as = (As_red < As - 1e-6)
        as_red_le_as_str = "Yes" if is_as_red_le_as else "No"

        if lip <= 0.0 or not is_as_red_le_as:
            distortional_status = "No Distortional Buckling"
            Aeff_distortional = Aeff_last
            Aeff_governing = Aeff_last
        else:
            distortional_status = "Distortional Buckling Occurs"
            Aeff_distortional = Aeff_distortional_calc
            Aeff_governing = min(Aeff_last, Aeff_distortional)

        Pcrd = Aeff_distortional * Fy
        Mcrd = Weff * Fy if Weff > 0.0 else 0.0

        # Update Section Effective Properties with the governing Aeff
        eff.Aeff_local = Aeff_last
        eff.area = Aeff_governing
        eff.EA = float(m.E) * eff.area

        # -----------------------------------------------------
        # Store in BucklingResults
        # -----------------------------------------------------
        res.bpc_over_bp = bpc_over_bp
        res.k_sigma_distortional = k_sigma
        res.lambda_lip = lambda_lip
        res.rho_lip = rho_lip
        res.Ceff = Ceff
        res.As_stiffener = As
        res.centroid_stiffener = b1
        res.Cent_stiffener_y = Cent_aa
        res.k1 = K
        res.K_spring = K
        res.Is_stiffener = Is
        res.sigma_cr_s = sigma_cr_s

        res.Weff_distortional = Weff
        res.Ned_distortional = Ned
        res.Ned_local = Ned
        res.Ned_local_kN = Ned / 1000.0
        if hasattr(eff, "Ned_local"):
            eff.Ned_local = Ned
            eff.Ned_local_kN = Ned / 1000.0
        res.Sigma_com = Sigma_com
        res.lambda_d = lambda_d
        res.chi_d = chi_d
        res.total_xi_d = total_xi_d
        res.as_red_calc = as_red_calc
        res.as_red_le_as = as_red_le_as_str
        res.distortional_status = distortional_status
        res.As_red = As_red
        res.t_red = t_red
        res.Aeff_distortional = Aeff_distortional
        res.Aeff_distortional_calc = Aeff_distortional_calc
        res.Aeff_local = Aeff_last
        res.Aeff_sheet_I40 = getattr(eff, "Aeff_sheet_I40", Aeff_last)
        res.Aeff_governing = Aeff_governing

        # Single-pass EC3 centroid shift
        cx_EC3 = float(getattr(eff, "_cx_iter2", eff.cx))
        en_x_EC3 = cx_EC3 - float(s.gross.cx)
        eff.cx_EC3 = cx_EC3
        eff.en_x_EC3 = en_x_EC3
        res.cx_EC3 = cx_EC3
        res.en_x_EC3 = en_x_EC3

        res.Pcrd = Pcrd
        res.Mcrd = Mcrd\n'''

db_text = db_text[:idx_db_s] + new_db_solve + db_text[idx_db_e:]
with open('core/distortional_buckling.py', 'w', encoding='utf-8') as f:
    f.write(db_text)
print("Updated core/distortional_buckling.py successfully!")


# ==========================================================
# 3. PATCH core/global_buckling.py
# ==========================================================
with open('core/global_buckling.py', 'r', encoding='utf-8') as f:
    gb_text = f.read()

gb_solve_start = '    def solve(self):'
gb_solve_end = '        return res'

idx_gb_s = gb_text.find(gb_solve_start)
idx_gb_e = gb_text.find(gb_solve_end, idx_gb_s)

if idx_gb_s == -1 or idx_gb_e == -1:
    print(f"Error finding GlobalBucklingSolver.solve: start={idx_gb_s}, end={idx_gb_e}")
    sys.exit(1)

new_gb_solve = '''    def solve(self):
        s = self.section
        m = s.material
        g = s.gross
        eff = s.effective
        res = s.buckling

        if not hasattr(g, "Cw") or g.Cw <= 0.0 or not hasattr(g, "xo"):
            WarpingPropertySolver(s).solve()

        length = float(s.length) if float(s.length) > 0.0 else 1500.0

        E = float(m.E)
        nu = float(m.nu)
        Fy = float(m.Fy)

        # -----------------------------------------------------
        # 1. Properties Taken from Previously Calculated Gross Section Properties
        #    (Program.xlsx Sheet3 Z1-Z8)
        # -----------------------------------------------------
        g_shear = (E / 2.0) * (1.0 + nu)

        Iw = float(g.Cw) if hasattr(g, "Cw") and g.Cw > 0.0 else 0.0
        It = float(g.J) if hasattr(g, "J") and g.J > 0.0 else 0.0
        if It <= 0.0:
            h_val = float(s.h)
            b_val = float(s.b)
            lip_val = float(s.lip)
            t_val = float(s.t)
            It = ((2.0 * (b_val + lip_val) + h_val - 4.0 * t_val) / 3.0) * (t_val ** 3)

        Ag = float(res.Aeff_governing) if hasattr(res, "Aeff_governing") and res.Aeff_governing > 0.0 else (
            float(eff.area) if hasattr(eff, "area") and eff.area > 0.0 else float(g.area)
        )

        Ixx = float(g.Ix) if hasattr(g, "Ix") and g.Ix > 0.0 else 0.0
        Izz = float(g.Iy) if hasattr(g, "Iy") and g.Iy > 0.0 else 0.0

        iy2 = Izz / Ag if Ag > 0.0 else 0.0
        iz2 = Ixx / Ag if Ag > 0.0 else 0.0

        Xs = float(g.xo) if hasattr(g, "xo") else 0.0
        Xcg = float(g.cx) if hasattr(g, "cx") else 0.0
        Zs = float(g.yo) if hasattr(g, "yo") and g.yo > 0.0 else float(s.h) / 2.0
        Zcg = float(g.cy) if hasattr(g, "cy") and g.cy > 0.0 else float(s.h) / 2.0

        Yo = Xs - Xcg
        Zo = Zs - Zcg

        io2 = iy2 + iz2 + (Yo ** 2) + (Zo ** 2)
        beta = 1.0 - ((Yo ** 2) / io2) if io2 > 0.0 else 1.0
        alpha_class_b = 0.49

        Lt = length
        Lt_eff = Lt / 2.0

        # -----------------------------------------------------
        # 2. Elastic Global Buckling Loads (Program.xlsx Sheet3 AC8-AC14)
        # -----------------------------------------------------
        if io2 > 0.0 and Lt_eff > 0.0:
            Ncr_T = (1.0 / io2) * (g_shear * It + ((math.pi ** 2) * E * Iw) / (Lt_eff ** 2))
        else:
            Ncr_T = 0.0

        Ncr_y = ((math.pi ** 2) * E * Izz) / (Lt ** 2) if Lt > 0.0 else 0.0
        Ncr_z = ((math.pi ** 2) * E * Ixx) / (Lt ** 2) if Lt > 0.0 else 0.0

        if beta > 0.0 and Ncr_z > 0.0 and Ncr_T > 0.0:
            ratio_t_z = Ncr_T / Ncr_z
            discriminant = max(0.0, ((1.0 + ratio_t_z) ** 2) - 4.0 * beta * ratio_t_z)
            Ncr_FT = (Ncr_z / (2.0 * beta)) * (1.0 + ratio_t_z - math.sqrt(discriminant))
        else:
            Ncr_FT = min(Ncr_y, Ncr_z)

        valid_loads = [load for load in [Ncr_y, Ncr_z, Ncr_FT, Ncr_T] if load > 0.0]
        Ncr_min = min(valid_loads) if valid_loads else Ncr_y

        # -----------------------------------------------------
        # 3. Compressive Member Buckling Resistance (Program.xlsx Sheet3 AF5-AF8)
        # -----------------------------------------------------
        if Ncr_min > 0.0 and Ag > 0.0 and Fy > 0.0:
            lambda_dash = math.sqrt(Ag * Fy / Ncr_min)
            Phi = 0.5 * (1.0 + alpha_class_b * (lambda_dash - 0.2) + (lambda_dash ** 2))
            disc = max(0.0, (Phi ** 2) - (lambda_dash ** 2))
            chi_global = 1.0 / (Phi + math.sqrt(disc))
            chi_global = min(1.0, max(0.0, chi_global))
            NbRd = chi_global * Ag * Fy
        else:
            lambda_dash = 0.0
            Phi = 0.0
            chi_global = 1.0
            NbRd = Ag * Fy

        # -----------------------------------------------------
        # 4. Lateral Torsional Buckling Resistance (Program.xlsx Sheet3 AI15-AI20, AF13, AF14)
        # -----------------------------------------------------
        Ieff_iter2 = float(getattr(eff, "_Ieff_iter2", eff.Iy))
        cx_iter2 = float(getattr(eff, "_cx_iter2", eff.cx))
        Weff = Ieff_iter2 / cx_iter2 if cx_iter2 > 0.0 else (Ixx / (float(s.h) / 2.0))
        Mcrd = Weff * Fy

        if Lt > 0.0 and Izz > 0.0 and E > 0.0:
            term1 = E * Izz * g_shear * It
            term2 = ((math.pi * E / Lt) ** 2) * Izz * Iw
            Mcr = (math.pi / Lt) * math.sqrt(max(0.0, term1 + term2))
        else:
            Mcr = 0.0

        if Mcr > 0.0 and Weff > 0.0 and Fy > 0.0:
            Lambda_lt = math.sqrt(Weff * Fy / Mcr)
            Phi_lt = 0.5 * (1.0 + 0.34 * (Lambda_lt - 0.2) + (Lambda_lt ** 2))
            disc_lt = max(0.0, (Phi_lt ** 2) - (Lambda_lt ** 2))
            chi_lt = 1.0 / (Phi_lt + math.sqrt(disc_lt))
            chi_lt = min(1.0, max(0.0, chi_lt))
            MbRd = chi_lt * Weff * Fy
        else:
            Lambda_lt = 0.0
            Phi_lt = 0.0
            chi_lt = 1.0
            MbRd = Weff * Fy

        # -----------------------------------------------------
        # 5. Combined Beam-Column Global Resistance (Program.xlsx Sheet3 AF15)
        #    Ned = ((1/NbRd)^0.8 + (1/MbRd)^0.8)^(-1.25)
        # -----------------------------------------------------
        if NbRd > 0.0 and MbRd > 0.0:
            term_n = (1.0 / NbRd) ** 0.8
            term_m = (1.0 / MbRd) ** 0.8
            Ned_global = (term_n + term_m) ** (-1.25)
        else:
            Ned_global = NbRd

        # -----------------------------------------------------
        # Store in BucklingResults
        # -----------------------------------------------------
        res.Pcrx = Ncr_z
        res.Pcry = Ncr_y
        res.Pcrt = Ncr_T
        res.Pcrft = Ncr_FT

        res.g_shear = g_shear
        res.It_torsion = It
        res.Ag_gross = float(g.area)
        res.Lt = Lt
        res.Lt_eff = Lt_eff
        res.Iw_warping = Iw
        res.Ixx_minor = Izz
        res.Izz_major = Ixx
        res.iy2 = iy2
        res.iz2 = iz2

        res.Xs = Xs
        res.Xcg = Xcg
        res.Zs = Zs
        res.Zcg = Zcg
        res.Yo = Yo
        res.Zo = Zo
        res.io2 = io2
        res.beta = beta
        res.alpha_class_b = alpha_class_b

        res.Ncr_T = Ncr_T
        res.Ncr_y = Ncr_y
        res.Ncr_z = Ncr_z
        res.Ncr_FT = Ncr_FT
        res.Ncr_min = Ncr_min

        res.lambda_dash = lambda_dash
        res.Phi = Phi
        res.chi_global = chi_global
        res.NbRd = NbRd

        res.Aeff_used = Ag

        res.Wel = Weff
        res.Mcr = Mcr
        res.Lambda_lt = Lambda_lt
        res.Phi_lt = Phi_lt
        res.chi_lt = chi_lt
        res.MbRd = MbRd
        res.McRd_y = Mcrd

        res.Ned_global = Ned_global\n'''

gb_text = gb_text[:idx_gb_s] + new_gb_solve + gb_text[idx_gb_e:]
with open('core/global_buckling.py', 'w', encoding='utf-8') as f:
    f.write(gb_text)
print("Updated core/global_buckling.py successfully!")


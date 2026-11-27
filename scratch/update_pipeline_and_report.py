# update_pipeline_and_report.py
with open("core/analysis_pipeline.py", "r", encoding="utf-8") as f:
    code_pipe = f.read()

old_solver_start = "    def solve_sheet2_I40(self):"
idx_start = code_pipe.find(old_solver_start)
idx_end = code_pipe.find("    # =====================================================\n    # DISTORTIONAL BUCKLING", idx_start)

new_solver = '''    def solve_sheet2_I40(self):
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
            lam_l1 = 0.0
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

        Aeff_2 = (beff_w1 + 2.0 * beff_f2 + 2.0 * beff_l1) * t

        # Centroid after Iteration 2 (Sheet1 rows 24-31)
        F_iter2 = [0.0, be1_2 / 2.0, b_flange - be2_2 / 2.0, b - t, b - t, b_flange - be2_2 / 2.0, be1_2 / 2.0, 0.0]
        L_iter2 = [t * beff_w1, t * be1_2, t * be2_2, t * beff_l1, t * beff_l1, t * be2_2, t * be1_2, t * beff_w1]
        den2 = sum(L_iter2)
        cx_2 = sum(f * l for f, l in zip(F_iter2, L_iter2)) / den2 if den2 > 0.0 else cx_gross
        en_2 = cx_2 - cx_gross

        # -----------------------------------------------------
        # ITERATION 3 (Sheet3 Col M, rows 11-24)
        # Refined flange effective width used for distortional buckling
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

        Aeff_3 = (beff_w1 + 2.0 * beff_f3 + 2.0 * beff_l1) * t

        # Effective Inertia S27 (Sheet1 rows 24-31 using Sheet3!M21, M22)
        P_iter2 = [
            (beff_w1 ** 3 * t) / 12.0,
            (be1_3 * (t ** 3)) / 12.0,
            (be2_3 * (t ** 3)) / 12.0,
            (beff_l1 ** 3 * t) / 12.0,
            (beff_l1 ** 3 * t) / 12.0,
            (be2_3 * (t ** 3)) / 12.0,
            (be1_3 * (t ** 3)) / 12.0,
            (beff_w1 ** 3 * t) / 12.0
        ]
        S27 = sum(p + l * (f ** 2) for p, l, f in zip(P_iter2, L_iter2, F_iter2))

        converged_Aeff = Aeff_2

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
            p_web.effective_width = beff_w1
            p_web.be1 = beff_w1 / 2.0
            p_web.be2 = beff_w1 / 2.0
            p_web.rho = rho_w1
            p_web.lambda_p = lam_w1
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
            p_tl.effective_width = beff_l1
            p_tl.rho = rho_l1
            p_tl.lambda_p = lam_l1
            p_tl.k = 0.43
            p_tl.psi = 1.0
            p_tl.sigma1 = sigma2_3
            p_tl.sigma2 = sigma2_3
            p_tl.Fcr = (pi_sq * E_mod / (12.0 * (1.0 - nu_val ** 2))) * ((t / b_lip) ** 2) * 0.43 if b_lip > 0 else 0.0

        if p_bl:
            p_bl.effective_width = beff_l1
            p_bl.rho = rho_l1
            p_bl.lambda_p = lam_l1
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
        s.effective.cx = cx_2
        s.effective.cy = float(s.gross.cy) if hasattr(s.gross, "cy") else h / 2.0
        s.effective.en_x = en_2
        s.effective.en_y = 0.0
        s.effective.en_x_init = en_1
        s.effective.cx_init = cx_1
        s.effective.Ix = float(s.gross.Ix) if hasattr(s.gross, "Ix") else 1.0
        s.effective.Iy = S27
        s.effective.Sx = (float(s.gross.Ix) / s.effective.cy) if s.effective.cy > 0 else 0.0
        s.effective.Sy = (S27 / cx_2) if cx_2 > 0 else 0.0
        s.effective.delta_Mx = 0.0
        s.effective.delta_My = P * en_2
        s.effective.Mx_tot = getattr(s.load, "Mx", 0.0)
        s.effective.My_tot = getattr(s.load, "My", 0.0) + s.effective.delta_My

        s.effective._Ieff_iter2 = S27
        s.effective._cx_iter2 = cx_2
        s.effective._beff_f1 = beff_f1
        s.effective._beff_w1 = beff_w1
        s.effective._beff_l1 = beff_l1
        s.effective._E21 = E21
        s.effective._beff_f_dist = beff_f3
        s.effective._be1_3 = be1_3
        s.effective._be2_3 = be2_3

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
        s.effective._Aeff_3 = Aeff_3

        s.effective._yeff = cx_2
        s.effective._Weff = S27 / cx_2 if cx_2 > 0 else 0.0
        s.effective._Mcrd = s.effective._Weff * Fy
        return converged_Aeff\n\n'''

if idx_start != -1 and idx_end != -1:
    code_pipe = code_pipe[:idx_start] + new_solver + code_pipe[idx_end:]
    with open("core/analysis_pipeline.py", "w", encoding="utf-8") as f:
        f.write(code_pipe)
    print("core/analysis_pipeline.py updated successfully!")
else:
    print(f"Could not find marker in core/analysis_pipeline.py (idx_start={idx_start}, idx_end={idx_end})")

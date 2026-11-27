"""
distortional_buckling.py

Distortional buckling analysis for cold-formed steel lipped C-sections
according to EN 1993-1-3 cl. 5.5.3.2 and benchmark reference Program.xlsx.

Computes:
    1. Edge stiffener slenderness & effective lip length (Ceff)
    2. Effective stiffener area (As) and centroid
    3. Spring stiffness per unit length (k1 / K)
    4. Stiffener second moment of area (Is)
    5. Distortional elastic buckling stress (sigma_cr,s)
    6. Effective section modulus and design load (Weff, Ned, Sigma_com)
    7. Relative distortional slenderness (lambda_d) and reduction factor (chi_d, total_xi_d)
    8. Reduced stiffener area and thickness (As_red, t_red)
    9. Final distortional effective area and resistance (Aeff_distortional, Pcrd)
"""

import math


class DistortionalBucklingSolver:

    TOL = 1e-12

    def __init__(self, section):
        if section is None:
            raise ValueError("DistortionalBucklingSolver requires a section.")
        self.section = section

    def find_plate(self, target_name):
        for plate in self.section.plates:
            if plate.name.strip().upper() == target_name.strip().upper():
                return plate
        return None

    def solve(self):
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
        # 6. Effective Properties & Local Resistance (Sheet2!U8-U12)
        # -----------------------------------------------------
        beff_w3 = float(getattr(eff, "_beff_w3", getattr(eff, "_beff_w1", b_web)))
        beff_l3 = float(getattr(eff, "_beff_l3", getattr(eff, "_beff_l1", Ceff)))
        beff_f3 = float(getattr(eff, "_beff_f3", beff_f_dist))
        Aeff_3 = float(getattr(eff, "_Aeff_3", getattr(eff, "Aeff_sheet_I40", float(s.gross.area))))
        cx_3 = float(getattr(eff, "_cx_3", eff.cx)) if hasattr(eff, "cx") and eff.cx > 0.0 else b_flange / 2.0
        en_3 = float(getattr(eff, "_en_3", getattr(eff, "en_x", 0.0)))

        h_c = max(1e-6, h - t)
        I_eff_u8 = (
            2.0 * (t * ((beff_w3 / 2.0) ** 3) / 12.0 + t * (beff_w3 / 2.0) * (((h_c / 2.0) - (beff_w3 / 4.0)) ** 2))
            + 4.0 * t * beff_f3 * ((h_c / 2.0) ** 2)
            + 2.0 * (t * (beff_l3 ** 3) / 12.0 + t * beff_l3 * (((h_c / 2.0) - (beff_l3 / 2.0)) ** 2))
        )
        Y_eff_u9 = cx_3
        W_eff_u10 = I_eff_u8 / Y_eff_u9 if Y_eff_u9 > 0.0 else 0.0
        denom_ned = (1.0 / (Fy * Aeff_3)) + (abs(en_3) / (Fy * W_eff_u10)) if W_eff_u10 > 0.0 else (1.0 / (Fy * Aeff_3))
        Ned = 1.0 / denom_ned if denom_ned > 0.0 else 0.0
        Sigma_com = (Ned / Aeff_3) - (Ned * en_3 * Y_eff_u9) / I_eff_u8 if (Aeff_3 > 0.0 and I_eff_u8 > 0.0) else Fy
        if Sigma_com <= 0.0:
            Sigma_com = Fy

        Aeff_last = Aeff_3

        # -----------------------------------------------------
        # 7. Distortional Slenderness & Reduction Factor (Sheet2!R20, R21)
        # -----------------------------------------------------
        if sigma_cr_s > 0.0 and Sigma_com > 0.0:
            lambda_d = math.sqrt(Sigma_com / sigma_cr_s)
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
        # 8. Reduced Stiffener Area & Distortional Aeff (Sheet2!R22, R23, R24)
        # -----------------------------------------------------
        As_red = xi_d * As
        as_red_calc = As_red
        t_red = min((As_red / As) * t, t) if As > 0.0 else t

        Rm = max(0.0, r1 - t / 2.0)
        U22 = max(0.0, Rm * (math.pi / 2.0) * t * 2.0)
        U23 = max(0.0, Rm * (math.pi / 2.0) * t_red * 2.0)

        Aeff_distortional_calc = ((beff_f3 + beff_w3) * t + (beff_f3 + 2.0 * beff_l3) * t_red) + U22 + U23

        is_as_red_le_as = (As_red < As - 1e-6)
        as_red_le_as_str = "Yes" if is_as_red_le_as else "No"

        if lip <= 0.0 or not is_as_red_le_as:
            distortional_status = "No Distortional Buckling"
            Aeff_distortional = Aeff_last
            Aeff_governing = Aeff_last
            t_red_eff = t
            U23_eff = U22
            Aeff_for_geom = Aeff_last
        else:
            distortional_status = "Distortional Buckling Occurs"
            Aeff_distortional = Aeff_distortional_calc
            Aeff_governing = min(Aeff_last, Aeff_distortional)
            t_red_eff = t_red
            U23_eff = U23
            Aeff_for_geom = Aeff_distortional_calc

        # Distortional effective centroid R26 & minor-axis effective inertia AF9 (Sheet2!R26, AF9, AF12, AF13, AF14)
        if lip > 0.0 and is_as_red_le_as and Aeff_for_geom > 0.0:
            eff_cent_dist = (
                U22 * (Rm * (1.0 - 2.0 / math.pi))
                + 2.0 * (beff_f3 / 2.0) * t * (Rm + (beff_f3 / 2.0) / 2.0)
                + 2.0 * (beff_f3 / 2.0) * t_red_eff * ((b - t) - Rm - (beff_f3 / 2.0) / 2.0)
                + U23_eff * ((b - t) - Rm * (1.0 - 2.0 / math.pi))
                + 2.0 * beff_l3 * t_red_eff * (b - t)
            ) / Aeff_for_geom
            Ieff_minor_dist = (
                (beff_w3 / 2.0) * (t ** 3) / 6.0
                + 2.0 * (math.pi / 8.0 - 1.0 / math.pi) * (Rm ** 3) * t
                + U22 * ((Rm * (1.0 - 2.0 / math.pi)) ** 2)
                + 2.0 * (t * ((beff_f3 / 2.0) ** 3) / 12.0 + t * (beff_f3 / 2.0) * ((Rm + (beff_f3 / 2.0) / 2.0) ** 2))
                + 2.0 * (t_red_eff * ((beff_f3 / 2.0) ** 3) / 12.0 + t_red_eff * (beff_f3 / 2.0) * (((b - t) - Rm - (beff_f3 / 2.0) / 2.0) ** 2))
                + 2.0 * (math.pi / 8.0 - 1.0 / math.pi) * (Rm ** 3) * t_red_eff
                + U23_eff * (((b - t) - Rm * (1.0 - 2.0 / math.pi)) ** 2)
                + 2.0 * (beff_l3 * (t_red_eff ** 3) / 12.0 + t_red_eff * beff_l3 * ((b - t) ** 2))
            ) - Aeff_for_geom * (eff_cent_dist ** 2)
            yeff_dist = eff_cent_dist
            Weff = Ieff_minor_dist / yeff_dist if yeff_dist > 0.0 else 0.0
        else:
            eff_cent_dist = cx_3
            Ieff_minor_dist = float(getattr(eff, "_Ieff_iter2", eff.Iy))
            yeff_dist = cx_3
            Weff = Ieff_minor_dist / yeff_dist if yeff_dist > 0.0 else 0.0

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
        res.R16_dist = R16
        res.centroid_stiffener = b1
        res.Cent_stiffener_y = Cent_aa
        res.k1 = K
        res.K_spring = K
        res.Is_stiffener = Is
        res.sigma_cr_s = sigma_cr_s

        res.Weff_distortional = Weff
        res.Ieff_distortional = Ieff_minor_dist
        res.yeff_distortional = yeff_dist
        res.eff_cent_distortional = eff_cent_dist
        cx_gross_s1 = float(getattr(eff, "_cx_gross_sheet1", getattr(s.gross, "cx", 0.0)))
        res.en_distortional = eff_cent_dist - cx_gross_s1
        res.U22_corner = U22
        res.U23_corner = U23
        res.Ieff_u8 = I_eff_u8
        res.Weff_u10 = W_eff_u10
        eff._Weff_dist = Weff
        eff._Mcrd_dist = Mcrd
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
        res.Mcrd = Mcrd
        return res

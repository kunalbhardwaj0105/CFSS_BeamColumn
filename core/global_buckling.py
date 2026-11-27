"""
global_buckling.py

Overall / Global buckling analysis for cold-formed steel beam-columns
according to EN 1993-1-3 / EN 1993-1-1 and benchmark reference Program.xlsx.

All gross section properties (Cw/Iw, J/It, Ag, Ix, Iy, rx, ry, ro, cx, cy, xo, yo,
ex, ey, Sx/Wel) are taken directly from the previously calculated gross section
and warping properties.

Computes:
    1. Torsional section properties (g, It, Iw/Cw) directly from gross properties
    2. Gross buckling geometry (Ag, iy^2, iz^2, Xs, Xcg, Yo, Zo, io^2, beta)
    3. Elastic critical global buckling loads:
       - Pure torsional (Ncr,T)
       - Major flexural (Ncr,y)
       - Minor flexural (Ncr,z)
       - Flexural-torsional (Ncr,FT)
    4. Member axial compressive resistance (lambda_dash, Phi, chi, NbRd)
    5. Lateral-torsional buckling resistance (Wel, Mcr, Lambda_lt, Phi_lt, chi_lt, MbRd)
    6. Beam-column combined buckling resistance load (Ned_global)
"""

import math
from core.warping_properties import WarpingPropertySolver


class GlobalBucklingSolver:

    TOL = 1e-9

    def __init__(self, section):
        if section is None:
            raise ValueError("GlobalBucklingSolver requires a section.")
        self.section = section

    def solve(self):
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
        # 1. Properties Taken from Sheet1 & Sheet2 (2iteration each (version 1).xlsx)
        # -----------------------------------------------------
        g_shear = (E / 2.0) * (1.0 + nu)

        h_val = float(s.h)
        b_val = float(s.b)
        lip_val = float(s.lip)
        t_val = float(s.t)
        r1 = float(getattr(s, "r_i", 0.0))

        It = ((2.0 * (b_val + lip_val) + h_val - 4.0 * t_val) / 3.0) * (t_val ** 3)

        Ag = float(res.Aeff_governing) if hasattr(res, "Aeff_governing") and res.Aeff_governing > 0.0 else (
            float(eff.area) if hasattr(eff, "area") and eff.area > 0.0 else float(g.area)
        )

        Ixx = float(getattr(eff, "_Ixx_gross_sheet1", g.Ix)) if hasattr(g, "Ix") else 0.0
        Izz = float(getattr(eff, "_Iyy_gross_sheet1", g.Iy)) if hasattr(g, "Iy") else 0.0

        iy2 = Izz / Ag if Ag > 0.0 else 0.0
        iz2 = Ixx / Ag if Ag > 0.0 else 0.0

        C7 = max(1e-6, b_val - (2.0 * r1 + t_val))
        C8 = max(1e-6, h_val - (2.0 * r1 + t_val))
        C9 = max(0.0, lip_val - (r1 * (1.0 - 0.707107) + t_val / 2.0)) if lip_val > 0.0 else 0.0

        if Ixx > 0.0:
            Xs = -(t_val * C7 / (12.0 * Ixx)) * (3.0 * C7 * (C8 ** 2) + 6.0 * C9 * (C8 ** 2) - 8.0 * (C9 ** 3))
            Iw = (
                t_val * (C8 ** 3) * ((-Xs) ** 2) / 12.0
                + t_val * C7 * (C8 ** 2) * (3.0 * ((-Xs) ** 2) - 3.0 * C7 * (-Xs) + (C7 ** 2)) / 6.0
                + 2.0 * t_val * C9 * (
                    3.0 * (((-Xs - C7) * C8 / 2.0) ** 2)
                    - 1.5 * C8 * C9 * (((-Xs) ** 2) - (C7 ** 2))
                    + (C9 ** 2) * (((-Xs + C7) ** 2))
                ) / 3.0
            )
        else:
            Xs = float(g.xo) if hasattr(g, "xo") else 0.0
            Iw = float(g.Cw) if hasattr(g, "Cw") and g.Cw > 0.0 else 0.0

        Xcg = float(getattr(eff, "_cx_gross_sheet1", g.cx)) if hasattr(g, "cx") else 0.0
        Zs = float(getattr(eff, "_cy_gross_sheet1", g.cy)) if hasattr(g, "cy") and g.cy > 0.0 else (h_val - t_val) / 2.0
        Zcg = Zs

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
        Weff_dist = float(getattr(eff, "_Weff_dist", getattr(res, "Weff_distortional", 0.0)))
        if Weff_dist > 0.0:
            Weff = Weff_dist
        else:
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

        res.Ned_global = Ned_global
        return res

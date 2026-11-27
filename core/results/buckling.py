"""
buckling.py

Stores buckling analysis results for the cold-formed steel section.

Fields include:
    - Elastic flexural buckling loads (Pcrx, Pcry)
    - Torsional buckling load (Pcrt)
    - Flexural-torsional buckling load (Pcrft)
    - Distortional buckling load (Pcrd)
    - Distortional buckling stress, parameters and reduction factor
      (EN 1993-1-3 cl. 5.5.3.2 / Program.xlsx reference)
    - Global / Overall member buckling resistances and loads
      (EN 1993-1-3 / EN 1993-1-1 / Program.xlsx reference)
"""

from dataclasses import dataclass


@dataclass
class BucklingResults:

    # =====================================================
    # Elastic Buckling Loads
    # =====================================================

    Pcrx: float = 0.0
    Pcry: float = 0.0
    Pcrt: float = 0.0
    Pcrft: float = 0.0
    Pcrd: float = 0.0

    # Distortional buckling moment resistance (N-mm)
    Mcrd: float = 0.0

    # =====================================================
    # Distortional Buckling (EN 1993-1-3 cl. 5.5.3.2 / Program.xlsx)
    # =====================================================

    bpc_over_bp: float = 0.0
    k_sigma_distortional: float = 0.0
    lambda_lip: float = 0.0
    rho_lip: float = 0.0

    # Effective lip length after distortional check (mm)
    Ceff: float = 0.0

    # Effective stiffener area (mm^2)
    As_stiffener: float = 0.0

    # Stiffener centroid and geometry (mm)
    centroid_stiffener: float = 0.0
    Cent_stiffener_y: float = 0.0

    # Unit spring stiffness k1 (N/mm^2)
    k1: float = 0.0
    K_spring: float = 0.0

    # Effective stiffener second moment of area (mm^4)
    Is_stiffener: float = 0.0

    # Distortional elastic buckling stress (MPa)
    sigma_cr_s: float = 0.0

    # Distortional section properties and design load
    Weff_distortional: float = 0.0
    Ned_distortional: float = 0.0
    Ned_local: float = 0.0       # Axial resistance after local buckling (N) [Sheet2 C54]
    Ned_local_kN: float = 0.0    # Axial resistance after local buckling (kN)
    Sigma_com: float = 0.0

    # Relative distortional slenderness
    lambda_d: float = 0.0

    # Distortional buckling reduction factor
    chi_d: float = 1.0
    total_xi_d: float = 1.0

    # Reduced stiffener properties
    as_red_calc: float = 0.0
    as_red_le_as: str = "No"
    distortional_status: str = "No Distortional Buckling"
    As_red: float = 0.0
    t_red: float = 0.0
    Aeff_distortional: float = 0.0
    Aeff_distortional_calc: float = 0.0
    Aeff_local: float = 0.0
    Aeff_sheet_I40: float = 0.0
    Aeff_governing: float = 0.0

    # Eurocode 3 Distortional Centroid Shift (EN 1993-1-3 cl. 5.5.3.2)
    en_x_EC3: float = 0.0
    cx_EC3: float = 0.0

    # =====================================================
    # Global / Overall Buckling (Program.xlsx Sheet2)
    # =====================================================

    g_shear: float = 0.0
    It_torsion: float = 0.0
    Ag_gross: float = 0.0
    Lt: float = 0.0
    Lt_eff: float = 0.0
    Iw_warping: float = 0.0

    Ixx_minor: float = 0.0
    Izz_major: float = 0.0
    iy2: float = 0.0
    iz2: float = 0.0

    Xs: float = 0.0
    Xcg: float = 0.0
    Zs: float = 0.0
    Zcg: float = 0.0
    Yo: float = 0.0
    Zo: float = 0.0
    io2: float = 0.0
    beta: float = 0.0
    alpha_class_b: float = 0.34

    # Elastic global buckling loads (N)
    Ncr_T: float = 0.0
    Ncr_y: float = 0.0
    Ncr_z: float = 0.0
    Ncr_FT: float = 0.0
    Ncr_min: float = 0.0

    # Compressive axial resistance (Aeff-based, EN 1993-1-3 cl. 6.2.2)
    Aeff_used: float = 0.0
    lambda_dash: float = 0.0
    Phi: float = 0.0
    chi_global: float = 0.0
    NbRd: float = 0.0

    # Old Ag-based compressive resistance (for comparison with original Program.xlsx)
    lambda_dash_Ag: float = 0.0
    chi_global_Ag: float = 0.0
    NbRd_Ag: float = 0.0

    # Lateral torsional buckling (LTB) resistance
    Wel: float = 0.0
    Mcr: float = 0.0
    Lambda_lt: float = 0.0
    Phi_lt: float = 0.0
    chi_lt: float = 0.0
    MbRd: float = 0.0

    # Minor-axis bending resistance (EN 1993-1-3)
    McRd_y: float = 0.0

    # Beam-column combined global resistance (N)
    Ned_global: float = 0.0

    # Old (Ag + MbRd based) beam-column resistance for comparison
    Ned_global_Ag: float = 0.0
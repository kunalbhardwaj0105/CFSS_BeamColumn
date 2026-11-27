"""
core/results/dsm.py

Stores Direct Strength Method (DSM) results according to:
AISI S100-16 (2020) Chapter E / Appendix 1
and research paper Section 9 (Ye, Hajirasouliha, & Becque 2018).
"""

from dataclasses import dataclass


@dataclass
class DSMResults:
    # -------------------------------------------------------------------------
    # 1. Member Yield Capacity
    # -------------------------------------------------------------------------
    Py: float = 0.0               # Yield load: Ag * Fy (N)

    # -------------------------------------------------------------------------
    # 2. Elastic Global Buckling (AISI S100-16 cl. E2)
    # -------------------------------------------------------------------------
    Pcre_x: float = 0.0           # Major-axis flexural buckling load (N)
    Pcre_y: float = 0.0           # Minor-axis flexural buckling load (N)
    Pcre_t: float = 0.0           # Torsional buckling load (N)
    Pcre_FT: float = 0.0          # Flexural-torsional buckling load (N)
    Pcre: float = 0.0             # Governing elastic global buckling load (N)
    lambda_c: float = 0.0         # Column slenderness: sqrt(Py / Pcre)
    Pne: float = 0.0              # Nominal global compressive resistance (N)

    # -------------------------------------------------------------------------
    # 3. Local Buckling with Interaction (AISI S100-16 cl. E3.2)
    # -------------------------------------------------------------------------
    Pcrl: float = 0.0             # Elastic local buckling load (N)
    lambda_l: float = 0.0         # Local slenderness: sqrt(Pne / Pcrl)
    Pnl: float = 0.0              # Nominal local buckling resistance (N)

    # -------------------------------------------------------------------------
    # 4. Distortional Buckling (AISI S100-16 cl. E4.1)
    # -------------------------------------------------------------------------
    Pcrd: float = 0.0             # Elastic distortional buckling load (N)
    lambda_d: float = 0.0         # Distortional slenderness: sqrt(Py / Pcrd)
    Pnd: float = 0.0              # Nominal distortional buckling resistance (N)

    # -------------------------------------------------------------------------
    # 5. Governing DSM Compressive Resistance
    # -------------------------------------------------------------------------
    P_DSM: float = 0.0            # Governing DSM capacity = min(Pne, Pnl, Pnd) (N)
    Pnl_over_Pne: float = 0.0     # Local reduction ratio: Pnl / Pne
    P_DSM_over_Py: float = 0.0    # DSM efficiency ratio: P_DSM / Py


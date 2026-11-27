"""
effective.py

Stores calculated effective section properties according to EN 1993-1-5 & EN 1993-1-3.

Units:
    area             : mm²
    cx, cy           : mm
    en_x, en_y       : mm (neutral axis shift)
    Ix, Iy, Ixy      : mm⁴
    I1, I2           : mm⁴
    theta_p          : degrees
    rx, ry, r1, r2   : mm
    Sx, Sy           : mm³
    EA               : N
    EIx, EIy, EI1, 2 : N-mm²
    delta_Mx, delta_My: N-mm
    Mx_tot, My_tot   : N-mm
"""

from dataclasses import dataclass


@dataclass
class EffectiveProperties:

    # =====================================================
    # Area
    # =====================================================

    area: float = 0.0
    Aeff_local: float = 0.0
    Aeff_sheet_I40: float = 0.0
    Ned_local: float = 0.0       # Axial resistance after local buckling (N) [Sheet2 C54]
    Ned_local_kN: float = 0.0    # Axial resistance after local buckling (kN)

    # =====================================================
    # Centroid
    # =====================================================

    cx: float = 0.0
    cy: float = 0.0

    # Shift of neutral axis / centroid from gross section
    en_x: float = 0.0
    en_y: float = 0.0

    # Alternative / Standard Eurocode centroid shifts
    en_x_init: float = 0.0  # Centroid shift at Iteration 1 under uniform compression at Fy (mm)
    cx_init: float = 0.0    # Centroid X at Iteration 1 (mm)
    en_x_EC3: float = 0.0   # Centroid shift with distortional stiffener reduction chi_d (EN 1993-1-3) (mm)
    cx_EC3: float = 0.0     # Centroid X with distortional stiffener reduction chi_d (mm)

    # =====================================================
    # Second Moments of Area
    # =====================================================

    Ix: float = 0.0
    Iy: float = 0.0
    Ixy: float = 0.0

    # Principal inertias
    I1: float = 0.0
    I2: float = 0.0
    theta_p: float = 0.0

    # =====================================================
    # Radii of Gyration
    # =====================================================

    rx: float = 0.0
    ry: float = 0.0
    r1: float = 0.0
    r2: float = 0.0

    # =====================================================
    # Elastic Section Modulus
    # =====================================================

    Sx: float = 0.0
    Sy: float = 0.0

    # =====================================================
    # Effective Elastic Rigidities
    # =====================================================

    EA: float = 0.0
    EIx: float = 0.0
    EIy: float = 0.0
    EI1: float = 0.0
    EI2: float = 0.0

    # =====================================================
    # Induced & Total Moments (Eurocode EN 1993-1-3 cl. 6.1.3)
    # =====================================================

    delta_Mx: float = 0.0
    delta_My: float = 0.0

    Mx_tot: float = 0.0
    My_tot: float = 0.0

    # =====================================================
    # Convenience Aliases
    # =====================================================

    @property
    def Ae(self) -> float:
        """Effective area."""
        return self.area

    @property
    def Ixe(self) -> float:
        """Effective Ix."""
        return self.Ix

    @property
    def Iye(self) -> float:
        """Effective Iy."""
        return self.Iy

    @property
    def Sxe(self) -> float:
        """Effective Sx."""
        return self.Sx

    @property
    def Sye(self) -> float:
        """Effective Sy."""
        return self.Sy

    @property
    def rxe(self) -> float:
        """Effective radius of gyration about x-axis."""
        return self.rx

    @property
    def rye(self) -> float:
        """Effective radius of gyration about y-axis."""
        return self.ry

    # =====================================================
    # Reset
    # =====================================================

    def reset(self) -> None:
        """Reset all calculated effective properties."""
        prev_en_x_init = getattr(self, "en_x_init", 0.0)
        prev_cx_init = getattr(self, "cx_init", 0.0)
        prev_en_x_EC3 = getattr(self, "en_x_EC3", 0.0)
        prev_cx_EC3 = getattr(self, "cx_EC3", 0.0)

        self.area = 0.0
        self.cx = 0.0
        self.cy = 0.0
        self.en_x = 0.0
        self.en_y = 0.0
        self.en_x_init = prev_en_x_init
        self.cx_init = prev_cx_init
        self.en_x_EC3 = prev_en_x_EC3
        self.cx_EC3 = prev_cx_EC3

        self.Ix = 0.0
        self.Iy = 0.0
        self.Ned_local = 0.0
        self.Ned_local_kN = 0.0
        self.Ixy = 0.0
        self.I1 = 0.0
        self.I2 = 0.0
        self.theta_p = 0.0

        self.rx = 0.0
        self.ry = 0.0
        self.r1 = 0.0
        self.r2 = 0.0

        self.Sx = 0.0
        self.Sy = 0.0

        self.EA = 0.0
        self.EIx = 0.0
        self.EIy = 0.0
        self.EI1 = 0.0
        self.EI2 = 0.0

        self.delta_Mx = 0.0
        self.delta_My = 0.0
        self.Mx_tot = 0.0
        self.My_tot = 0.0
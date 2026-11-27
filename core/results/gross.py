"""
gross.py

Stores gross geometric properties of a thin-walled section.

Internal units:
    Length            : mm
    Area              : mm²
    Second moment     : mm⁴
    Section modulus   : mm³
    Warping constant  : mm⁶
    Angle             : degrees
"""

from dataclasses import dataclass


@dataclass
class GrossProperties:

    # =====================================================
    # AREA
    # =====================================================

    area: float = 0.0
    area_sharp: float = 0.0
    area_rounded: float = 0.0
    area_program: float = 0.0

    # =====================================================
    # CENTROID
    # =====================================================

    cx: float = 0.0
    cy: float = 0.0

    # =====================================================
    # SECOND MOMENTS OF AREA
    # =====================================================

    Ix: float = 0.0
    Iy: float = 0.0
    Ixy: float = 0.0

    # =====================================================
    # PRINCIPAL PROPERTIES
    # =====================================================

    I1: float = 0.0
    I2: float = 0.0

    theta_p: float = 0.0

    # =====================================================
    # RADII OF GYRATION
    # =====================================================

    rx: float = 0.0
    ry: float = 0.0

    r1: float = 0.0
    r2: float = 0.0

    # =====================================================
    # ELASTIC SECTION MODULUS
    # =====================================================

    Sx: float = 0.0
    Sy: float = 0.0

    # =====================================================
    # TORSIONAL PROPERTIES
    # =====================================================

    J: float = 0.0

    # =====================================================
    # SHEAR CENTER
    # =====================================================

    xo: float = 0.0
    yo: float = 0.0

    # Offsets from centroid to shear center
    ex: float = 0.0
    ey: float = 0.0

    # =====================================================
    # WARPING
    # =====================================================

    Cw: float = 0.0

    # =====================================================
    # POLAR RADIUS ABOUT SHEAR CENTER
    # =====================================================

    ro: float = 0.0

    # =====================================================
    # ELASTIC SECTION RIGIDITIES
    # =====================================================

    EA: float = 0.0

    EIx: float = 0.0
    EIy: float = 0.0

    EI1: float = 0.0
    EI2: float = 0.0

    GJ: float = 0.0

    ECw: float = 0.0

    # =====================================================
    # CONVENIENCE ALIASES
    # =====================================================

    @property
    def Ag(self) -> float:
        return self.area

    @property
    def Ixg(self) -> float:
        return self.Ix

    @property
    def Iyg(self) -> float:
        return self.Iy

    @property
    def Sxg(self) -> float:
        return self.Sx

    @property
    def Syg(self) -> float:
        return self.Sy

    # =====================================================
    # RESET
    # =====================================================

    def reset(self) -> None:

        self.area = 0.0
        self.area_sharp = 0.0
        self.area_rounded = 0.0
        self.area_program = 0.0

        self.cx = 0.0
        self.cy = 0.0

        self.Ix = 0.0
        self.Iy = 0.0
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

        self.J = 0.0

        self.xo = 0.0
        self.yo = 0.0

        self.ex = 0.0
        self.ey = 0.0

        self.Cw = 0.0

        self.ro = 0.0

        self.EA = 0.0

        self.EIx = 0.0
        self.EIy = 0.0

        self.EI1 = 0.0
        self.EI2 = 0.0

        self.GJ = 0.0

        self.ECw = 0.0

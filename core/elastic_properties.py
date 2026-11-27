"""
elastic_properties.py

Calculates elastic section rigidities and quantities
required for later elastic buckling analysis.

Requires:
    - Material properties
    - Gross geometric properties
    - Torsional constant J
    - Shear-center offsets
    - Warping constant Cw

Units:
    EA      : N
    EI      : N-mm^2
    GJ      : N-mm^2
    ECw     : N-mm^4
    ro      : mm
"""

import math


class ElasticPropertySolver:

    TOL = 1e-12

    def __init__(self, section):

        if section is None:

            raise ValueError(
                "ElasticPropertySolver requires a section."
            )

        self.section = section

        self.material = section.material
        self.gross = section.gross

    # =====================================================
    # VALIDATION
    # =====================================================

    def validate(self):

        if self.material is None:

            raise ValueError(
                f"{self.section.name}: material is missing."
            )

        if self.gross.area <= self.TOL:

            raise ValueError(
                f"{self.section.name}: gross section "
                "properties must be calculated first."
            )

        if self.material.E <= 0.0:

            raise ValueError(
                "Elastic modulus E must be positive."
            )

        if self.material.G <= 0.0:

            raise ValueError(
                "Shear modulus G must be positive."
            )

        if self.gross.J < 0.0:

            raise ValueError(
                "Torsional constant J cannot be negative."
            )

        if self.gross.Cw < 0.0:

            raise ValueError(
                "Warping constant Cw cannot be negative."
            )

    # =====================================================
    # POLAR RADIUS ABOUT SHEAR CENTER
    # =====================================================

    def calculate_polar_radius(self):

        g = self.gross

        ro_squared = (
            g.rx ** 2
            + g.ry ** 2
            + g.ex ** 2
            + g.ey ** 2
        )

        g.ro = math.sqrt(
            max(
                ro_squared,
                0.0
            )
        )

    # =====================================================
    # AXIAL RIGIDITY
    # =====================================================

    def calculate_axial_rigidity(self):

        g = self.gross
        E = self.material.E

        g.EA = (
            E * g.area
        )

    # =====================================================
    # FLEXURAL RIGIDITIES
    # =====================================================

    def calculate_flexural_rigidities(self):

        g = self.gross
        E = self.material.E

        g.EIx = (
            E * g.Ix
        )

        g.EIy = (
            E * g.Iy
        )

        g.EI1 = (
            E * g.I1
        )

        g.EI2 = (
            E * g.I2
        )

    # =====================================================
    # TORSIONAL RIGIDITY
    # =====================================================

    def calculate_torsional_rigidity(self):

        g = self.gross
        G = self.material.G

        g.GJ = (
            G * g.J
        )

    # =====================================================
    # WARPING RIGIDITY
    # =====================================================

    def calculate_warping_rigidity(self):

        g = self.gross
        E = self.material.E

        g.ECw = (
            E * g.Cw
        )

    # =====================================================
    # SOLVE
    # =====================================================

    def solve(self):

        self.validate()

        self.calculate_polar_radius()

        self.calculate_axial_rigidity()

        self.calculate_flexural_rigidities()

        self.calculate_torsional_rigidity()

        self.calculate_warping_rigidity()

        return self.gross
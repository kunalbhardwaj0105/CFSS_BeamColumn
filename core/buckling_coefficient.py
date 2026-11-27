"""
buckling_coefficient.py

Determines the elastic local buckling coefficient (k_sigma)
for cold-formed steel plate elements according to EN 1993-1-5 (Tables 4.1 & 4.2).
"""

import math


class BucklingCoefficientSolver:

    def __init__(self, section):
        self.section = section

    # =====================================================
    # Internal Element (EN 1993-1-5 Table 4.1)
    # Both longitudinal edges supported (e.g. Web)
    # =====================================================

    def internal_element_k(self, psi: float) -> float:
        # Uniform compression
        if math.isclose(psi, 1.0, abs_tol=1e-6):
            return 4.0

        # Stress gradient (both edges in compression)
        elif 0.0 < psi < 1.0:
            return 8.2 / (1.05 + psi)

        elif math.isclose(psi, 0.0, abs_tol=1e-6):
            return 7.81

        # One edge in tension, one in compression
        elif -1.0 < psi < 0.0:
            return 7.81 - 6.29 * psi + 9.78 * (psi ** 2)

        elif math.isclose(psi, -1.0, abs_tol=1e-6):
            return 23.9

        # Tension dominates
        elif psi < -1.0:
            return 5.98 * ((1.0 - psi) ** 2)

        return 4.0

    # =====================================================
    # Edge-Stiffened Element (Flanges with lip stiffeners)
    # Follows EN 1993-1-5 / EN 1993-1-3 Table 4.1
    # =====================================================

    def edge_stiffened_element_k(self, psi: float) -> float:
        if math.isclose(psi, 1.0, abs_tol=1e-6):
            return 4.0

        elif 0.0 < psi < 1.0:
            return 8.2 / (1.05 + psi)

        elif math.isclose(psi, 0.0, abs_tol=1e-6):
            return 7.81

        elif -1.0 < psi < 0.0:
            return 7.81 - 6.29 * psi + 9.78 * (psi ** 2)

        elif math.isclose(psi, -1.0, abs_tol=1e-6):
            return 23.9

        elif psi < -1.0:
            return 5.98 * ((1.0 - psi) ** 2)

        return 4.0

    # =====================================================
    # Unstiffened / Outstand Element (EN 1993-1-5 Table 4.2)
    # One longitudinal edge free (e.g. Lip)
    # =====================================================

    def unstiffened_element_k(self, psi: float) -> float:
        if math.isclose(psi, 1.0, abs_tol=1e-6):
            return 0.43

        elif 0.0 < psi < 1.0:
            return 0.578 / (psi + 0.34)

        elif math.isclose(psi, 0.0, abs_tol=1e-6):
            return 1.70

        elif -1.0 < psi < 0.0:
            return 1.70 - 5.0 * psi + 17.1 * (psi ** 2)

        elif math.isclose(psi, -1.0, abs_tol=1e-6):
            return 23.8

        elif psi < -1.0:
            return 23.8

        return 0.43

    # =====================================================
    # Calculate One Plate
    # =====================================================

    def calculate(self, plate):
        psi = plate.psi

        if plate.element_type == "INTERNAL":
            plate.k = self.internal_element_k(psi)

        elif plate.element_type == "EDGE_STIFFENED":
            plate.k = self.edge_stiffened_element_k(psi)

        elif plate.element_type == "UNSTIFFENED":
            plate.k = self.unstiffened_element_k(psi)

        else:
            raise ValueError(
                f"Unknown element type : {plate.element_type}"
            )

    # =====================================================
    # Solve
    # =====================================================

    def solve(self):
        for plate in self.section.plates:
            self.calculate(plate)
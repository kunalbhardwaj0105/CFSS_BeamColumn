"""
reduction_factor.py

Computes the reduction factor (rho) for cold-formed steel plate elements
according to EN 1993-1-5 cl. 4.4(2).
"""

import math


class ReductionFactorSolver:

    def __init__(self, section):
        self.section = section

    # =====================================================
    # Internal Element (EN 1993-1-5 Table 4.1)
    # =====================================================

    def internal_plate(self, lam: float, psi: float = 1.0) -> float:
        arg = max(0.0, 0.085 - 0.055 * psi)
        limit = 0.5 + math.sqrt(arg)

        if lam <= limit:
            return 1.0

        rho = (lam - 0.055 * (3.0 + psi)) / (lam ** 2)
        return max(0.0, min(1.0, rho))

    # =====================================================
    # Outstand Element (EN 1993-1-5 Table 4.2)
    # =====================================================

    def outstand_plate(self, lam: float) -> float:
        limit = 0.748

        if lam <= limit:
            return 1.0

        rho = (lam - 0.188) / (lam ** 2)
        return max(0.0, min(1.0, rho))

    # =====================================================
    # Calculate Reduction Factor
    # =====================================================

    def calculate(self, plate):
        lam = plate.lambda_p
        psi = getattr(plate, "psi", 1.0)
        element_type = plate.element_type.strip().upper()

        if element_type in ("INTERNAL", "EDGE_STIFFENED"):
            plate.rho = self.internal_plate(lam, psi)
        else:
            plate.rho = self.outstand_plate(lam)

    # =====================================================
    # Solve
    # =====================================================

    def solve(self):
        for plate in self.section.plates:
            self.calculate(plate)
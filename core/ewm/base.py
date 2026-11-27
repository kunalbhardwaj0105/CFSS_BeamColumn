"""
base.py

Common utilities for the Effective Width Method (EWM)
according to EN 1993-1-5 and EN 1993-1-3.
"""

import math


class EWMBase:

    def __init__(self, section):
        self.section = section

    # =====================================================
    # Validation
    # =====================================================

    def validate_plate(self, plate):
        if plate.flat_width <= 0:
            raise ValueError("Plate flat width must be greater than zero.")

        if plate.t <= 0:
            raise ValueError("Plate thickness must be greater than zero.")

        if self.section.material.E <= 0:
            raise ValueError("Elastic modulus must be positive.")

        if self.section.material.Fy <= 0:
            raise ValueError("Yield strength must be positive.")

    # =====================================================
    # Steel Epsilon Parameter (EN 1993-1-1 / EN 1993-1-5)
    # =====================================================

    @property
    def epsilon(self) -> float:
        fy = self.section.material.Fy
        return math.sqrt(235.0 / fy)

    # =====================================================
    # Critical Local Buckling Stress
    # =====================================================

    def critical_stress(self, plate) -> float:
        self.validate_plate(plate)

        E = self.section.material.E
        nu = self.section.material.nu
        k = max(plate.k, 1e-4)

        return (
            k
            * (math.pi ** 2)
            * E
            / (12.0 * (1.0 - (nu ** 2)))
            * ((plate.t / plate.flat_width) ** 2)
        )

    # =====================================================
    # Plate Slenderness (EN 1993-1-5 cl. 4.4 / Program.xlsx)
    # λp = (b/t) / (28.4 * ε * sqrt(k_sigma))
    # In iterations i >= 2, b is taken as the previous effective width.
    # =====================================================

    def plate_slenderness(self, plate, use_effective_width: bool = False) -> float:
        self.validate_plate(plate)

        k = max(plate.k, 1e-4)
        b = getattr(plate, "effective_width", plate.flat_width) if use_effective_width else plate.flat_width
        if b <= 0.0:
            b = plate.flat_width
        b_over_t = b / plate.t
        eps = self.epsilon

        lambda_p = b_over_t / (28.4 * eps * math.sqrt(k))
        return max(0.0, lambda_p)

    # =====================================================
    # Reduction Factor for Internal Elements (EN 1993-1-5 cl. 4.4(2))
    # =====================================================

    def internal_reduction_factor(self, lambda_p: float, psi: float = 1.0) -> float:
        # Limit slenderness: 0.5 + sqrt(0.085 - 0.055*psi)
        arg = max(0.0, 0.085 - 0.055 * psi)
        limit = 0.5 + math.sqrt(arg)

        if lambda_p <= limit:
            return 1.0

        rho = (lambda_p - 0.055 * (3.0 + psi)) / (lambda_p ** 2)
        return max(0.0, min(1.0, rho))

    # =====================================================
    # Reduction Factor for Outstand Elements (EN 1993-1-5 cl. 4.4(2))
    # =====================================================

    def unstiffened_reduction_factor(self, lambda_p: float) -> float:
        limit = 0.748

        if lambda_p <= limit:
            return 1.0

        rho = (lambda_p - 0.188) / (lambda_p ** 2)
        return max(0.0, min(1.0, rho))

    # =====================================================
    # Generic Reduction Factor Dispatcher
    # =====================================================

    def reduction_factor(self, lambda_p: float, psi: float = 1.0, is_internal: bool = True) -> float:
        if is_internal:
            return self.internal_reduction_factor(lambda_p, psi)
        else:
            return self.unstiffened_reduction_factor(lambda_p)

    # =====================================================
    # Effective Width
    # In iterations i >= 2, beff = rho * beff_prev per Program.xlsx
    # =====================================================

    def effective_width(self, plate, use_effective_width: bool = False) -> float:
        b = getattr(plate, "effective_width", plate.flat_width) if use_effective_width else plate.flat_width
        if b <= 0.0:
            b = plate.flat_width
        return b * plate.rho

    # =====================================================
    # Ineffective Width
    # =====================================================

    def ineffective_width(self, plate) -> float:
        return plate.flat_width - plate.effective_width
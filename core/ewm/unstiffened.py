"""
unstiffened.py

Effective Width Method solver for an unstiffened
plate element.

Typical use in the current lipped C-section model:
    - Top lip
    - Bottom lip

The solver:
    1. Determines the plate buckling coefficient
    2. Calculates elastic local buckling stress
    3. Calculates plate slenderness
    4. Calculates reduction factor
    5. Calculates effective width
    6. Stores the effective-width distribution
"""

from core.ewm.base import EWMBase
from core.buckling_coefficient import BucklingCoefficientSolver
from core.effective_width_distribution import EffectiveWidthDistributionSolver


class UnstiffenedElementSolver(EWMBase):

    TOL = 1e-9

    def solve(self, plate, use_effective_width: bool = False):

        # =================================================
        # Validation
        # =================================================

        if plate is None:
            raise ValueError(
                "UnstiffenedElementSolver requires a plate."
            )

        if plate.t <= 0.0:
            raise ValueError(
                f"{plate.name}: thickness must be "
                "greater than zero."
            )

        if plate.flat_width <= self.TOL:
            raise ValueError(
                f"{plate.name}: flat width must be "
                "greater than zero."
            )

        # =================================================
        # Stress Ratio
        # =================================================

        psi = plate.psi

        # =================================================
        # Buckling Coefficient
        # =================================================

        solver_k = BucklingCoefficientSolver(self.section)
        plate.k = solver_k.unstiffened_element_k(psi)

        # =================================================
        # Critical Local Buckling Stress
        # =================================================

        plate.Fcr = self.critical_stress(
            plate
        )

        # =================================================
        # Plate Slenderness
        # =================================================

        plate.lambda_p = self.plate_slenderness(
            plate,
            use_effective_width=use_effective_width
        )

        # =================================================
        # Reduction Factor
        # =================================================

        plate.rho = self.reduction_factor(
            plate.lambda_p,
            psi=psi,
            is_internal=False
        )

        # =================================================
        # Effective Width
        # =================================================

        plate.effective_width = self.effective_width(
            plate,
            use_effective_width=use_effective_width
        )

        # Keep width within physical limits.

        plate.effective_width = max(
            0.0,
            min(
                plate.effective_width,
                plate.flat_width
            )
        )

        # =================================================
        # Ineffective Width
        # =================================================

        plate.ineffective_width = max(
            0.0,
            plate.flat_width
            - plate.effective_width
        )

        # =================================================
        # Effective Width Distribution
        # =================================================

        # Current model retains the effective portion
        # adjacent to the supported edge.

        plate.be1 = plate.effective_width
        plate.be2 = 0.0

        # =================================================
        # Analysis Status
        # =================================================

        plate.analysis_complete = True

        return plate
"""
stiffened.py

Effective Width Method solver for a stiffened/internal
plate element.

Typical use in the current C-section model:
    - Web

Current sequence:
    1. Validate plate
    2. Determine buckling coefficient
    3. Calculate critical local buckling stress
    4. Calculate plate slenderness
    5. Calculate reduction factor
    6. Calculate effective width
    7. Distribute effective width
"""

from core.ewm.base import EWMBase
from core.buckling_coefficient import BucklingCoefficientSolver
from core.effective_width_distribution import EffectiveWidthDistributionSolver


class StiffenedElementSolver(EWMBase):

    TOL = 1e-9

    # =====================================================
    # Validation
    # =====================================================

    def validate(self, plate):

        if plate is None:
            raise ValueError(
                "StiffenedElementSolver requires a plate."
            )

        self.validate_plate(plate)

        if not hasattr(plate, "psi"):
            raise AttributeError(
                f"{plate.name}: stress ratio psi is missing."
            )

    # =====================================================
    # Buckling Coefficient
    # =====================================================

    def calculate_k(self, plate):

        solver = BucklingCoefficientSolver(self.section)
        plate.k = solver.internal_element_k(plate.psi)

        if plate.k <= 0.0:
            raise ValueError(
                f"{plate.name}: calculated buckling "
                f"coefficient k = {plate.k:.6f} is invalid."
            )

    # =====================================================
    # Critical Stress
    # =====================================================

    def calculate_critical_stress(self, plate):

        plate.Fcr = self.critical_stress(
            plate
        )

        if plate.Fcr <= 0.0:
            raise ValueError(
                f"{plate.name}: calculated critical "
                "stress must be positive."
            )

    # =====================================================
    # Slenderness
    # =====================================================

    def calculate_slenderness(self, plate, use_effective_width: bool = False):

        plate.lambda_p = self.plate_slenderness(
            plate,
            use_effective_width=use_effective_width
        )

    # =====================================================
    # Reduction Factor
    # =====================================================

    def calculate_reduction_factor(self, plate):
        psi = getattr(plate, "psi", 1.0)
        plate.rho = self.reduction_factor(
            plate.lambda_p,
            psi=psi,
            is_internal=True
        )

        # Keep rho within physical limits.
        plate.rho = max(
            0.0,
            min(1.0, plate.rho)
        )

    # =====================================================
    # Effective Width
    # =====================================================

    def calculate_effective_width(self, plate, use_effective_width: bool = False):

        plate.effective_width = self.effective_width(
            plate,
            use_effective_width=use_effective_width
        )

        plate.effective_width = max(
            0.0,
            min(
                plate.flat_width,
                plate.effective_width
            )
        )

        plate.ineffective_width = max(
            0.0,
            plate.flat_width - plate.effective_width
        )

    # =====================================================
    # Effective Width Distribution
    # =====================================================

    def distribute_effective_width(self, plate):

        solver = EffectiveWidthDistributionSolver(self.section)
        solver.internal_element(plate)

    # =====================================================
    # Solve
    # =====================================================

    def solve(self, plate, use_effective_width: bool = False):

        self.validate(
            plate
        )

        self.calculate_k(
            plate
        )

        self.calculate_critical_stress(
            plate
        )

        self.calculate_slenderness(
            plate,
            use_effective_width=use_effective_width
        )

        self.calculate_reduction_factor(
            plate
        )

        self.calculate_effective_width(
            plate,
            use_effective_width=use_effective_width
        )

        self.distribute_effective_width(
            plate
        )

        plate.analysis_complete = True

        return plate
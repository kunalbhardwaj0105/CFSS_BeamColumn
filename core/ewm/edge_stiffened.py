"""
edge_stiffened.py

Effective Width Method solver for an edge-stiffened plate element (such as flanges).
"""

from core.ewm.base import EWMBase
from core.buckling_coefficient import BucklingCoefficientSolver
from core.effective_width_distribution import EffectiveWidthDistributionSolver


class EdgeStiffenedElementSolver(EWMBase):

    TOL = 1e-9

    def validate(self, plate):
        if plate is None:
            raise ValueError(
                "EdgeStiffenedElementSolver requires a plate."
            )

        self.validate_plate(plate)

        if not hasattr(plate, "psi"):
            raise AttributeError(
                f"{plate.name}: stress ratio psi is missing."
            )

    def calculate_k(self, plate):
        solver = BucklingCoefficientSolver(self.section)
        plate.k = solver.edge_stiffened_element_k(plate.psi)

    def calculate_critical_stress(self, plate):
        plate.Fcr = self.critical_stress(plate)

        if plate.Fcr <= 0.0:
            raise ValueError(
                f"{plate.name}: calculated critical stress must be positive."
            )

    def calculate_slenderness(self, plate, use_effective_width: bool = False):
        plate.lambda_p = self.plate_slenderness(plate, use_effective_width=use_effective_width)

    def calculate_reduction_factor(self, plate):
        psi = getattr(plate, "psi", 1.0)
        plate.rho = self.reduction_factor(
            plate.lambda_p,
            psi=psi,
            is_internal=True
        )

        plate.rho = max(
            0.0,
            min(1.0, plate.rho)
        )

    def calculate_effective_width(self, plate, use_effective_width: bool = False):
        plate.effective_width = self.effective_width(plate, use_effective_width=use_effective_width)

        plate.effective_width = max(
            0.0,
            min(plate.flat_width, plate.effective_width)
        )

        plate.ineffective_width = max(
            0.0,
            plate.flat_width - plate.effective_width
        )

    def distribute_effective_width(self, plate):
        solver = EffectiveWidthDistributionSolver(self.section)
        solver.edge_stiffened_element(plate)

    def solve(self, plate, use_effective_width: bool = False):
        self.validate(plate)

        self.calculate_k(plate)

        self.calculate_critical_stress(plate)

        self.calculate_slenderness(plate, use_effective_width=use_effective_width)

        self.calculate_reduction_factor(plate)

        self.calculate_effective_width(plate, use_effective_width=use_effective_width)

        self.distribute_effective_width(plate)

        plate.analysis_complete = True

        return plate

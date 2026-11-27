"""
solver.py

Dispatcher for the Effective Width Method.

Current supported elements:

    INTERNAL
        -> StiffenedElementSolver

    UNSTIFFENED
        -> UnstiffenedElementSolver

Edge-stiffened flange EWM analysis is intentionally
kept separate until its dedicated solver is implemented.
"""

from core.ewm.stiffened import StiffenedElementSolver
from core.ewm.unstiffened import UnstiffenedElementSolver
from core.ewm.edge_stiffened import EdgeStiffenedElementSolver


class EWMSolver:

    def __init__(self, section):

        if section is None:
            raise ValueError(
                "EWMSolver requires a section."
            )

        self.section = section

        self.internal_solver = (
            StiffenedElementSolver(section)
        )

        self.unstiffened_solver = (
            UnstiffenedElementSolver(section)
        )

        self.edge_stiffened_solver = (
            EdgeStiffenedElementSolver(section)
        )

    # =====================================================
    # Validation
    # =====================================================

    def validate(self):

        if not hasattr(self.section, "plates"):

            raise AttributeError(
                "Section has no attribute 'plates'."
            )

        if not self.section.plates:

            raise ValueError(
                f"{self.section.name}: section "
                "contains no plates."
            )

    # =====================================================
    # Solve One Plate
    # =====================================================

    def solve_plate(self, plate, use_effective_width: bool = False):

        element = (
            plate.element_type
            .strip()
            .upper()
        )

        # -------------------------------------------------
        # Internal / Stiffened
        # -------------------------------------------------

        if element == "INTERNAL":

            return self.internal_solver.solve(
                plate,
                use_effective_width=use_effective_width
            )

        # -------------------------------------------------
        # Unstiffened
        # -------------------------------------------------

        if element == "UNSTIFFENED":

            return self.unstiffened_solver.solve(
                plate,
                use_effective_width=use_effective_width
            )

        # -------------------------------------------------
        # Edge-Stiffened
        # -------------------------------------------------

        if element == "EDGE_STIFFENED":

            return self.edge_stiffened_solver.solve(
                plate,
                use_effective_width=use_effective_width
            )

        # -------------------------------------------------
        # Unknown
        # -------------------------------------------------

        raise ValueError(
            f"{plate.name}: unsupported element type "
            f"'{plate.element_type}'."
        )

    # =====================================================
    # Solve Complete Section
    # =====================================================

    def solve(self, use_effective_width: bool = False):

        self.validate()

        for plate in self.section.plates:

            self.solve_plate(
                plate,
                use_effective_width=use_effective_width
            )

        self.section.ewm_complete = True

        return self.section
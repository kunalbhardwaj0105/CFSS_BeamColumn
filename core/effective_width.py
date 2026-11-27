"""
effective_width.py

Computes effective width of each plate.
"""

class EffectiveWidthSolver:

    def __init__(self, section):

        self.section = section

    # =====================================================
    # Calculate Effective Width
    # In iterations i >= 2, beff = rho * beff_prev per Program.xlsx
    # =====================================================

    def calculate(self, plate, use_effective_width: bool = False):
        prev_w = getattr(plate, "effective_width", plate.flat_width) if use_effective_width else plate.flat_width
        if prev_w <= 0.0:
            prev_w = plate.flat_width

        plate.effective_width = (
            plate.rho * prev_w
        )

        plate.ineffective_width = (
            plate.flat_width -
            plate.effective_width
        )

    # =====================================================
    # Solve
    # =====================================================

    def solve(self, use_effective_width: bool = False):

        for plate in self.section.plates:

            self.calculate(plate, use_effective_width=use_effective_width)
"""
local_buckling.py

Computes elastic local buckling stress (Fcr) and plate slenderness
according to EN 1993-1-5.
"""

import math


class LocalBucklingSolver:

    def __init__(self, section):
        self.section = section
        self.E = section.material.E
        self.nu = section.material.nu
        self.Fy = section.material.Fy

    @property
    def epsilon(self) -> float:
        return math.sqrt(235.0 / self.Fy)

    def calculate(self, plate, use_effective_width: bool = False):
        b = getattr(plate, "effective_width", plate.flat_width) if use_effective_width else plate.flat_width
        if b <= 0:
            b = plate.flat_width
            if b <= 0:
                b = plate.length
                plate.flat_width = b

        t = plate.t
        k = max(plate.k, 1e-4)

        # ------------------------------
        # Elastic Buckling Stress
        # ------------------------------
        plate.Fcr = (
            k
            * (math.pi ** 2)
            * self.E
            / (12.0 * (1.0 - (self.nu ** 2)))
            * ((t / b) ** 2)
        )

        # ------------------------------
        # Plate Slenderness (EN 1993-1-5 / Program.xlsx)
        # λp = (b/t) / (28.4 * ε * sqrt(k))
        # ------------------------------
        eps = self.epsilon
        plate.lambda_p = (b / t) / (28.4 * eps * math.sqrt(k))

    def solve(self, use_effective_width: bool = False):
        for plate in self.section.plates:
            self.calculate(plate, use_effective_width=use_effective_width)
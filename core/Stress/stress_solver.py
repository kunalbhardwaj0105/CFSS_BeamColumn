"""
Master Stress Solver
"""

from core.stress.uniform import UniformCompression
from core.stress.major_bending import MajorAxisBending
from core.stress.minor_bending import MinorAxisBending
from core.stress.beam_column import BeamColumnStress


class StressSolver:

    def __init__(self, section):
        self.section = section

    def solve(self, load_case="compression"):

        if load_case == "compression":
            UniformCompression(self.section).solve()

        elif load_case == "major_bending":
            MajorAxisBending(self.section).solve()

        elif load_case == "minor_bending":
            MinorAxisBending(self.section).solve()

        elif load_case == "beam_column":
            BeamColumnStress(self.section).solve()

        else:
            raise ValueError(
                f"Unknown load case: {load_case}"
            )
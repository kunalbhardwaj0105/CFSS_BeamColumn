"""
Uniform Compression
"""


class UniformCompression:

    def __init__(self, section):
        self.section = section

    def solve(self):

        Fy = self.section.material.Fy

        for plate in self.section.plates:

            plate.sigma1 = Fy
            plate.sigma2 = Fy
            plate.psi = 1.0
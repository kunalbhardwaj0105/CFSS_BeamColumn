"""
stress_analysis.py

Computes stresses in each plate due to applied axial loads and bending moments
according to EN 1993-1-5 & EN 1993-1-3.

Supports:
    - Gross section stress analysis (Iteration 1)
    - Effective section stress analysis with neutral axis shift and induced moments (Iteration 2)
"""


class StressAnalysis:

    def __init__(self, section, use_effective: bool = False):
        self.section = section
        self.use_effective = use_effective

    # =====================================================
    # Axial Stress
    # =====================================================

    def axial_stress(self) -> float:
        props = self.section.effective if self.use_effective else self.section.gross
        if abs(props.area) < 1e-12:
            return 0.0
        return self.section.load.P / props.area

    # =====================================================
    # Major Axis Bending Stress
    # =====================================================

    def major_bending(self, y: float) -> float:
        props = self.section.effective if self.use_effective else self.section.gross
        if abs(props.Ix) < 1e-12:
            return 0.0

        Mx = self.section.load.Mx
        if self.use_effective:
            Mx += self.section.effective.delta_Mx

        return Mx * (y - props.cy) / props.Ix

    # =====================================================
    # Minor Axis Bending Stress
    # =====================================================

    def minor_bending(self, x: float) -> float:
        props = self.section.effective if self.use_effective else self.section.gross
        if abs(props.Iy) < 1e-12:
            return 0.0

        My = self.section.load.My
        if self.use_effective:
            My += self.section.effective.delta_My

        return My * (x - props.cx) / props.Iy

    # =====================================================
    # Total Stress at a Point (Compression is positive)
    # =====================================================

    def point_stress(self, x: float, y: float) -> float:
        return self.axial_stress() + self.major_bending(y) + self.minor_bending(x)

    # =====================================================
    # Stress Ratio (EN 1993-1-5 Table 4.1 / 4.2)
    # psi = sigma2 / sigma1
    # where sigma1 is the maximum compressive stress
    # =====================================================

    @staticmethod
    def stress_ratio(s1: float, s2: float) -> float:
        # Determine larger compressive stress
        # If one or both in compression (positive):
        if max(s1, s2) > 1e-6:
            if s1 >= s2:
                sigma_max_comp = s1
                sigma_other = s2
            else:
                sigma_max_comp = s2
                sigma_other = s1

            if abs(sigma_max_comp) < 1e-12:
                return 1.0
            return sigma_other / sigma_max_comp

        # Entire element in tension
        elif min(s1, s2) < -1e-6:
            return 1.0

        return 1.0

    # =====================================================
    # Plate Stress
    # =====================================================

    def calculate_plate(self, plate):
        s_end1 = self.point_stress(plate.x1, plate.y1)
        s_end2 = self.point_stress(plate.x2, plate.y2)

        plate.sigma1 = s_end1
        plate.sigma2 = s_end2
        plate.psi = self.stress_ratio(s_end1, s_end2)

    # =====================================================
    # Solve
    # =====================================================

    def solve(self):
        for plate in self.section.plates:
            self.calculate_plate(plate)
        if not self.use_effective:
            self.section.stress_analysis_complete = True
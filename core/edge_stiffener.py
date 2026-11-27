"""
edge_stiffener.py

Preliminary edge-stiffener analysis.

Determines whether a lip is associated with a flange and
stores preliminary stiffener properties.

IMPORTANT:
    The required inertia calculation is currently a
    placeholder. Therefore stiffener_ok must not yet be
    treated as a final design-code adequacy check.
"""
"""from core.edge_stiffener import EdgeStiffenerSolver"""

class EdgeStiffenerSolver:

    TOL = 1e-12

    def __init__(self, section):

        self.section = section

    # =====================================================
    # Find Associated Lip
    # =====================================================

    def find_lip(self, flange):

        flange_name = flange.name.strip().upper()

        if flange_name == "TOP FLANGE":
            target = "TOP LIP"

        elif flange_name == "BOTTOM FLANGE":
            target = "BOTTOM LIP"

        else:
            return None

        for plate in self.section.plates:

            if plate.name.strip().upper() == target:
                return plate

        return None

    # =====================================================
    # Calculate One Flange
    # =====================================================

    def calculate_flange(self, flange):

        lip = self.find_lip(flange)

        # Reset results first
        flange.Is = 0.0
        flange.Ia = 0.0

        flange.stiffener_ratio = 0.0
        flange.stiffener_ok = False

        if lip is None:
            return

        c = lip.length
        t = lip.t
        b = flange.length

        if c <= self.TOL:
            return

        if t <= self.TOL:
            raise ValueError(
                f"{lip.name}: thickness must be positive."
            )

        if b <= self.TOL:
            raise ValueError(
                f"{flange.name}: flange width must be positive."
            )

        # =================================================
        # Actual Lip Inertia
        # =================================================

        flange.Is = (
            t * c ** 3 / 12.0
        )

        # =================================================
        # Temporary Required Inertia
        # =================================================
        #
        # PLACEHOLDER ONLY.
        # Replace this when the validated engineering
        # formulation is implemented.
        # =================================================

        flange.Ia = (
            0.25
            * t
            * b ** 3
            / 12.0
        )

        # =================================================
        # Ratio
        # =================================================

        if flange.Ia > self.TOL:

            flange.stiffener_ratio = (
                flange.Is / flange.Ia
            )

            flange.stiffener_ok = (
                flange.stiffener_ratio >= 1.0
            )

    # =====================================================
    # Calculate Complete Section
    # =====================================================

    def calculate(self):

        if not self.section.plates:

            raise ValueError(
                f"{self.section.name}: no plates available "
                "for edge-stiffener analysis."
            )

        for plate in self.section.plates:

            if plate.plate_type.upper() != "FLANGE":
                continue

            self.calculate_flange(
                plate
            )

    # =====================================================
    # Solve
    # =====================================================

    def solve(self):

        self.calculate()

        return self.section
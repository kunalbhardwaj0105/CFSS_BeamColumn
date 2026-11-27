"""
effective_width_distribution.py

Effective-width distribution for cold-formed steel
plate elements.

Determines:

    be1 = effective width adjacent to edge 1
    be2 = effective width adjacent to edge 2

Supports:
    - Uniform compression
    - Compression stress gradients
    - Partially compressed internal elements
    - Edge-stiffened elements
    - Unstiffened elements

Stress convention used by the current program:
    psi = sigma2 / sigma1

IMPORTANT:
For stress-gradient equations, edge 1 is treated as the
more highly compressed edge. If edge 2 is more highly
compressed, the distribution is calculated in the
compression-edge coordinate system and then mapped back
to the original plate orientation.
"""

import math


class EffectiveWidthDistributionSolver:

    TOL = 1e-9

    def __init__(self, section):

        if section is None:
            raise ValueError(
                "EffectiveWidthDistributionSolver "
                "requires a section."
            )

        self.section = section

    # =====================================================
    # BASIC VALIDATION
    # =====================================================

    def validate_plate(self, plate):

        if plate.flat_width <= self.TOL:

            raise ValueError(
                f"{plate.name}: flat width must "
                "be positive."
            )

        if plate.effective_width < 0.0:

            raise ValueError(
                f"{plate.name}: effective width "
                "cannot be negative."
            )

        if not math.isfinite(plate.psi):

            raise ValueError(
                f"{plate.name}: invalid stress "
                f"ratio psi = {plate.psi}."
            )

    # =====================================================
    # STRESS STATE
    # =====================================================

    def compression_state(self, plate):
        """
        Determine which edge has the larger compressive
        stress.

        The current stress-analysis implementation uses
        positive stress for compression.

        Returns:
            sigma_high
            sigma_low
            reverse

        reverse = False:
            original edge 1 is the high-compression edge

        reverse = True:
            original edge 2 is the high-compression edge
        """

        s1 = plate.sigma1
        s2 = plate.sigma2

        if s1 >= s2:

            return (
                s1,
                s2,
                False
            )

        return (
            s2,
            s1,
            True
        )

    # =====================================================
    # STORE WIDTHS
    # =====================================================

    @staticmethod
    def store_widths(
        plate,
        be_high,
        be_low,
        reverse
    ):
        """
        Map compression-edge widths back to the original
        plate edge numbering.
        """

        be_high = max(
            0.0,
            be_high
        )

        be_low = max(
            0.0,
            be_low
        )

        if reverse:

            plate.be1 = be_low
            plate.be2 = be_high

        else:

            plate.be1 = be_high
            plate.be2 = be_low

    # =====================================================
    # INTERNAL / STIFFENED ELEMENT
    # =====================================================

    def internal_element(self, plate):
        """
        Effective-width distribution for a stiffened
        element such as the web.

        For uniform compression:

            be1 = be2 = be / 2

        For a stress gradient, the effective compressed
        width is distributed according to psi.

        For psi <= -1, only one side of the element is
        in compression and the effective width is placed
        adjacent to the compression edge.
        """

        be = min(
            plate.effective_width,
            plate.flat_width
        )

        # -------------------------------------------------
        # No effective width
        # -------------------------------------------------

        if be <= self.TOL:

            plate.be1 = 0.0
            plate.be2 = 0.0

            return

        (
            sigma_high,
            sigma_low,
            reverse
        ) = self.compression_state(
            plate
        )

        # -------------------------------------------------
        # Entire plate in tension
        # -------------------------------------------------
        #
        # Positive stress = compression in this project.
        # If the maximum stress is <= 0, there is no
        # compressed portion requiring width reduction.
        #
        # For geometry purposes retain the complete plate.
        # -------------------------------------------------

        if sigma_high <= self.TOL:

            self.store_widths(
                plate,
                plate.flat_width,
                0.0,
                reverse
            )

            return

        # -------------------------------------------------
        # Normalized stress ratio
        #
        # psi_c = lower stress / higher compression stress
        #
        # Therefore psi_c <= 1.
        # -------------------------------------------------

        psi = (
            sigma_low
            / sigma_high
        )

        # -------------------------------------------------
        # Uniform compression
        # -------------------------------------------------

        if math.isclose(
            psi,
            1.0,
            abs_tol=1e-6
        ):

            be_high = (
                be / 2.0
            )

            be_low = (
                be / 2.0
            )

            self.store_widths(
                plate,
                be_high,
                be_low,
                reverse
            )

            return

        # -------------------------------------------------
        # BOTH EDGES IN COMPRESSION (0 <= psi < 1)
        # EN 1993-1-5 Table 4.1:
        # be1 = 2 / (5 - psi) * be
        # be2 = be - be1
        # -------------------------------------------------

        if psi >= 0.0:
            be_high = (2.0 / (5.0 - psi)) * be
            be_low = be - be_high

            self.store_widths(
                plate,
                be_high,
                be_low,
                reverse
            )
            return

        # -------------------------------------------------
        # COMPRESSION + TENSION (psi < 0)
        # EN 1993-1-5 Table 4.1:
        # bc = b / (1 - psi)
        # be = rho * bc
        # be1 = 0.4 * be (adjacent to compression edge)
        # be2 = 0.6 * be (adjacent to neutral axis) + tension zone (bt = b - bc)
        # -------------------------------------------------

        compression_width = plate.flat_width / (1.0 - psi)
        compression_width = max(0.0, min(plate.flat_width, compression_width))
        tension_width = max(0.0, plate.flat_width - compression_width)

        # Effective width of compression zone
        be_comp = min(plate.rho * compression_width, compression_width)

        be_high = 0.4 * be_comp
        be_low = 0.6 * be_comp + tension_width

        plate.effective_width = be_high + be_low
        plate.ineffective_width = max(0.0, plate.flat_width - plate.effective_width)

        self.store_widths(
            plate,
            be_high,
            be_low,
            reverse
        )

    # =====================================================
    # EDGE-STIFFENED ELEMENT (Flange supported by Web & Lip)
    # =====================================================

    def edge_stiffened_element(self, plate):
        """
        Flange supported by web at edge 1 and stiffened by lip at edge 2.
        Follows EN 1993-1-5 Table 4.1 / EN 1993-1-3.
        """
        self.internal_element(plate)

    # =====================================================
    # UNSTIFFENED ELEMENT
    # =====================================================

    def unstiffened_element(self, plate):
        """
        Unstiffened element such as the lip.

        The effective width is retained adjacent to its
        supported edge.
        """

        be = min(
            plate.effective_width,
            plate.flat_width
        )

        if be <= self.TOL:

            plate.be1 = 0.0
            plate.be2 = 0.0

            return

        # -------------------------------------------------
        # Entire element in tension
        # -------------------------------------------------

        sigma_max = max(
            plate.sigma1,
            plate.sigma2
        )

        if sigma_max <= self.TOL:

            plate.be1 = (
                plate.flat_width
            )

            plate.be2 = 0.0

            return

        # -------------------------------------------------
        # Effective width adjacent to supported edge
        # -------------------------------------------------

        plate.be1 = be
        plate.be2 = 0.0

    # =====================================================
    # DISPATCHER
    # =====================================================

    def calculate(self, plate):

        self.validate_plate(
            plate
        )

        element_type = (
            plate.element_type
            .strip()
            .upper()
        )

        if element_type == "INTERNAL":

            self.internal_element(
                plate
            )

        elif element_type == "EDGE_STIFFENED":

            self.edge_stiffened_element(
                plate
            )

        elif element_type == "UNSTIFFENED":

            self.unstiffened_element(
                plate
            )

        else:

            raise ValueError(
                f"{plate.name}: unknown element type "
                f"'{plate.element_type}'."
            )

    # =====================================================
    # SOLVE
    # =====================================================

    def solve(self):

        if not self.section.plates:

            raise ValueError(
                f"{self.section.name}: no plates are "
                "available for effective-width "
                "distribution."
            )

        for plate in self.section.plates:

            self.calculate(
                plate
            )

        return self.section
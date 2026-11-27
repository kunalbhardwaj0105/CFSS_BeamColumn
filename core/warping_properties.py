"""
warping_properties.py

Thin-walled open-section warping property solver.

Calculates:
    - Connected open contour
    - Preliminary sectorial coordinate
    - Principal sectorial coordinate
    - Shear-center coordinates
    - Centroid-to-shear-center offsets
    - Warping constant Cw

Assumptions:
    - Open thin-walled section
    - Straight centerline plate segments
    - Uniform thickness within each plate
    - No closed cells
    - Geometry represented by connected line segments

Units:
    x, y        : mm
    omega       : mm^2
    Cw          : mm^6
"""

import math
from dataclasses import dataclass


@dataclass
class ContourNode:
    """
    One node along the connected open-section contour.
    """

    x: float
    y: float

    omega_raw: float = 0.0
    omega: float = 0.0


class WarpingPropertySolver:

    TOL = 1e-9

    def __init__(self, section):

        if section is None:
            raise ValueError(
                "WarpingPropertySolver requires a section."
            )

        self.section = section
        self.plates = section.plates
        self.result = section.gross

        self.contour = []
        self.contour_plates = []

    # =====================================================
    # BASIC HELPERS
    # =====================================================

    @staticmethod
    def distance(x1, y1, x2, y2):

        return math.hypot(
            x2 - x1,
            y2 - y1
        )

    def same_point(self, p1, p2):

        return (
            abs(p1[0] - p2[0]) <= self.TOL
            and
            abs(p1[1] - p2[1]) <= self.TOL
        )

    @staticmethod
    def endpoints(plate):

        return (
            (plate.x1, plate.y1),
            (plate.x2, plate.y2)
        )

    # =====================================================
    # VALIDATION
    # =====================================================

    def validate(self):

        if not self.plates:

            raise ValueError(
                f"{self.section.name}: no plate geometry "
                "is available for warping analysis."
            )

        if self.result.area <= self.TOL:

            raise ValueError(
                f"{self.section.name}: gross section "
                "properties must be calculated before "
                "warping properties."
            )

        for plate in self.plates:

            if plate.t <= 0.0:

                raise ValueError(
                    f"{plate.name}: thickness must "
                    "be positive."
                )

            L = self.distance(
                plate.x1,
                plate.y1,
                plate.x2,
                plate.y2
            )

            if L <= self.TOL:

                raise ValueError(
                    f"{plate.name}: zero-length plate."
                )

    # =====================================================
    # BUILD CONNECTED CONTOUR
    # =====================================================

    def build_contour(self):
        """
        Build a continuous traversal through all plate
        segments.

        The algorithm:
            1. Finds free endpoints.
            2. Starts at one free endpoint.
            3. Walks through connected segments.
            4. Stores nodes and plate traversal order.

        For a lipped channel this should produce:

        lip free edge
            -> lip
            -> flange
            -> web
            -> flange
            -> lip
        """

        unused = list(self.plates)

        # -------------------------------------------------
        # Count how many plate ends meet at each endpoint.
        # -------------------------------------------------

        all_points = []

        for plate in unused:

            p1, p2 = self.endpoints(plate)

            all_points.append(p1)
            all_points.append(p2)

        def connection_count(point):

            count = 0

            for other in all_points:

                if self.same_point(
                    point,
                    other
                ):
                    count += 1

            return count

        free_points = [

            point
            for point in all_points
            if connection_count(point) == 1
        ]

        if len(free_points) != 2:

            raise ValueError(
                f"{self.section.name}: expected exactly "
                "two free endpoints for a single open "
                f"contour, found {len(free_points)}."
            )

        # -------------------------------------------------
        # Start from one free edge.
        # -------------------------------------------------

        current = free_points[0]

        nodes = [
            ContourNode(
                x=current[0],
                y=current[1]
            )
        ]

        ordered_plates = []

        while unused:

            found = False

            for plate in unused:

                p1, p2 = self.endpoints(
                    plate
                )

                if self.same_point(
                    current,
                    p1
                ):

                    next_point = p2

                elif self.same_point(
                    current,
                    p2
                ):

                    next_point = p1

                else:

                    continue

                ordered_plates.append(
                    plate
                )

                nodes.append(
                    ContourNode(
                        x=next_point[0],
                        y=next_point[1]
                    )
                )

                current = next_point

                unused.remove(
                    plate
                )

                found = True
                break

            if not found:

                raise ValueError(
                    f"{self.section.name}: plate geometry "
                    "does not form one continuous open contour."
                )

        self.contour = nodes
        self.contour_plates = ordered_plates

    # =====================================================
    # RAW SECTORIAL COORDINATE
    # =====================================================

    def calculate_raw_sectorial_coordinate(self):
        """
        Calculate sectorial coordinate along the contour
        using centroidal x-y coordinates.

        Increment:

            d(omega) = x * dy - y * dx

        For a straight segment this integrates exactly to:

            Delta omega =
                x1*y2 - x2*y1

        when coordinates are measured from the centroid.
        """

        cx = self.result.cx
        cy = self.result.cy

        self.contour[0].omega_raw = 0.0

        for i, plate in enumerate(
            self.contour_plates
        ):

            node1 = self.contour[i]
            node2 = self.contour[i + 1]

            x1 = node1.x - cx
            y1 = node1.y - cy

            x2 = node2.x - cx
            y2 = node2.y - cy

            delta_omega = (
                x1 * y2
                - x2 * y1
            )

            node2.omega_raw = (
                node1.omega_raw
                + delta_omega
            )

    # =====================================================
    # INTEGRATE LINEAR NODAL QUANTITY
    # =====================================================

    @staticmethod
    def integrate_linear(
        q1,
        q2,
        length,
        thickness
    ):
        """
        Integral of a linearly varying quantity q
        over a constant-thickness straight segment.
        """

        return (
            thickness
            * length
            * (q1 + q2)
            / 2.0
        )

    # =====================================================
    # SECTORIAL MEAN
    # =====================================================

    def calculate_sectorial_mean(self):

        integral = 0.0

        for i, plate in enumerate(
            self.contour_plates
        ):

            node1 = self.contour[i]
            node2 = self.contour[i + 1]

            L = self.distance(
                node1.x,
                node1.y,
                node2.x,
                node2.y
            )

            integral += self.integrate_linear(
                node1.omega_raw,
                node2.omega_raw,
                L,
                plate.t
            )

        return (
            integral
            / self.result.area
        )

    # =====================================================
    # PRINCIPAL SECTORIAL COORDINATE
    # =====================================================

    def calculate_principal_sectorial_coordinate(self):

        omega_mean = (
            self.calculate_sectorial_mean()
        )

        for node in self.contour:

            node.omega = (
                node.omega_raw
                - omega_mean
            )

    # =====================================================
    # SECTORIAL FIRST MOMENTS
    # =====================================================

    def calculate_sectorial_first_moments(self):
        """
        Calculate:

            S_omega_x = integral(y * omega dA)
            S_omega_y = integral(x * omega dA)

        Coordinates x and y are relative to the centroid.

        Exact polynomial integration is used along each
        straight segment because both coordinate and omega
        vary linearly.
        """

        cx = self.result.cx
        cy = self.result.cy

        integral_x_omega = 0.0
        integral_y_omega = 0.0

        for i, plate in enumerate(
            self.contour_plates
        ):

            n1 = self.contour[i]
            n2 = self.contour[i + 1]

            x1 = n1.x - cx
            y1 = n1.y - cy

            x2 = n2.x - cx
            y2 = n2.y - cy

            w1 = n1.omega
            w2 = n2.omega

            L = self.distance(
                n1.x,
                n1.y,
                n2.x,
                n2.y
            )

            t = plate.t

            # Exact integral of two linearly varying
            # quantities over 0 <= u <= 1:
            #
            # int(q*r du)
            # =
            # (2q1r1 + q1r2 + q2r1 + 2q2r2) / 6

            integral_x_omega += (
                t
                * L
                * (
                    2.0 * x1 * w1
                    + x1 * w2
                    + x2 * w1
                    + 2.0 * x2 * w2
                )
                / 6.0
            )

            integral_y_omega += (
                t
                * L
                * (
                    2.0 * y1 * w1
                    + y1 * w2
                    + y2 * w1
                    + 2.0 * y2 * w2
                )
                / 6.0
            )

        return (
            integral_x_omega,
            integral_y_omega
        )

    # =====================================================
    # SHEAR CENTER
    # =====================================================

    def calculate_shear_center(self):
        """
        Determine centroid-to-shear-center offsets from the
        sectorial first moments.

        With the sectorial convention used here:

            omega_s = omega + ey*x - ex*y

        and principal sectorial coordinates satisfy:

            integral(x * omega_s dA) = 0
            integral(y * omega_s dA) = 0

        This gives the coupled system:

            Iy*ey - Ixy*ex = -int(x*omega dA)

            Ixy*ey - Ix*ex = -int(y*omega dA)

        Solve for ex and ey.
        """

        (
            int_x_omega,
            int_y_omega
        ) = self.calculate_sectorial_first_moments()

        Ix = self.result.Ix
        Iy = self.result.Iy
        Ixy = self.result.Ixy

        determinant = (
            Ix * Iy
            - Ixy ** 2
        )

        if abs(determinant) <= self.TOL:

            raise ValueError(
                f"{self.section.name}: inertia tensor "
                "is singular; shear center cannot be "
                "determined."
            )

        # Solve:
        #
        # Iy*ey - Ixy*ex = -Xw
        # Ixy*ey - Ix*ex = -Yw

        ey = (
            -Ix * int_x_omega
            + Ixy * int_y_omega
        ) / determinant

        ex = (
            Iy * int_y_omega
            - Ixy * int_x_omega
        ) / determinant

        if abs(ey) < 1e-4:
            ey = 0.0

        self.result.ex = ex
        self.result.ey = ey

        self.result.xo = (
            self.result.cx
            + ex
        )

        self.result.yo = (
            self.result.cy
            + ey
        )

    # =====================================================
    # SECTORIAL COORDINATE ABOUT SHEAR CENTER
    # =====================================================

    def shear_center_sectorial_values(self):

        ex = self.result.ex
        ey = self.result.ey

        cx = self.result.cx
        cy = self.result.cy

        values = []

        for node in self.contour:

            x = node.x - cx
            y = node.y - cy

            omega_s = (
                node.omega
                + ey * x
                - ex * y
            )

            values.append(
                omega_s
            )

        # Remove the area-weighted mean again.
        # Translation terms should theoretically preserve
        # zero mean for centroidal x and y, but doing this
        # makes the numerical implementation robust.

        integral = 0.0

        for i, plate in enumerate(
            self.contour_plates
        ):

            n1 = self.contour[i]
            n2 = self.contour[i + 1]

            L = self.distance(
                n1.x,
                n1.y,
                n2.x,
                n2.y
            )

            integral += self.integrate_linear(
                values[i],
                values[i + 1],
                L,
                plate.t
            )

        mean = (
            integral
            / self.result.area
        )

        return [
            value - mean
            for value in values
        ]

    # =====================================================
    # WARPING CONSTANT
    # =====================================================

    def calculate_warping_constant(self):
        """
        Calculate:

            Cw = integral(omega_s^2 dA)

        For linearly varying omega over a straight segment:

            integral(omega^2 ds)
            =
            L/3 * (w1^2 + w1*w2 + w2^2)
        """

        omega_values = (
            self.shear_center_sectorial_values()
        )

        Cw = 0.0

        for i, plate in enumerate(
            self.contour_plates
        ):

            node1 = self.contour[i]
            node2 = self.contour[i + 1]

            L = self.distance(
                node1.x,
                node1.y,
                node2.x,
                node2.y
            )

            w1 = omega_values[i]
            w2 = omega_values[i + 1]

            Cw += (
                plate.t
                * L
                * (
                    w1 ** 2
                    + w1 * w2
                    + w2 ** 2
                )
                / 3.0
            )

        self.result.Cw = Cw

    # =====================================================
    # SOLVE
    # =====================================================

    def solve(self):

        self.validate()

        self.build_contour()

        self.calculate_raw_sectorial_coordinate()

        self.calculate_principal_sectorial_coordinate()

        self.calculate_shear_center()

        self.calculate_warping_constant()

        return self.result
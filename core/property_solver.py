"""
property_solver.py

Calculates geometric properties of a thin-walled section
represented by straight centerline plate segments.

Works with:
    - Gross geometry
    - Effective geometry

Calculates:
    Area
    Centroid
    Ix
    Iy
    Ixy

    Principal inertias:
        I1
        I2

    Principal-axis angle:
        theta_p

    Radii of gyration:
        rx
        ry
        r1
        r2

    Elastic section modulus:
        Sx
        Sy

    Saint-Venant torsion constant:
        J

Notes
-----
The solver works from the actual centerline coordinates
stored in each Plate object.

Therefore geometry.py must first convert the overall
section dimensions into the required centerline geometry.

Internal units:
    Length   = mm
    Area     = mm^2
    Inertia  = mm^4
    Modulus  = mm^3
"""

import math


class PropertySolver:

    TOL = 1e-12

    # =====================================================
    # INITIALIZATION
    # =====================================================

    def __init__(
        self,
        section,
        use_effective=False
    ):

        if section is None:

            raise ValueError(
                "PropertySolver requires a section."
            )

        self.section = section
        self.use_effective = use_effective

        # -------------------------------------------------
        # Select geometry and result object
        # -------------------------------------------------

        if use_effective:

            if not hasattr(
                section,
                "effective_plates"
            ):

                raise AttributeError(
                    "Section does not contain "
                    "'effective_plates'."
                )

            self.plates = section.effective_plates
            self.result = section.effective

        else:

            self.plates = section.plates
            self.result = section.gross

    # =====================================================
    # VALIDATION
    # =====================================================

    def validate(self):

        if not self.plates:

            geometry_type = (
                "effective"
                if self.use_effective
                else "gross"
            )

            raise ValueError(
                f"{self.section.name}: no "
                f"{geometry_type} plates are available."
            )

        for plate in self.plates:

            if plate.t <= 0.0:

                raise ValueError(
                    f"{plate.name}: thickness "
                    "must be positive."
                )

            L = self.plate_length(
                plate
            )

            if L <= self.TOL:

                raise ValueError(
                    f"{plate.name}: plate length "
                    "must be positive."
                )

    # =====================================================
    # RESET RESULT
    # =====================================================

    def reset_result(self):

        if hasattr(
            self.result,
            "reset"
        ):

            self.result.reset()

    # =====================================================
    # PLATE LENGTH
    # =====================================================

    @staticmethod
    def plate_length(plate):

        dx = (
            plate.x2
            - plate.x1
        )

        dy = (
            plate.y2
            - plate.y1
        )

        return math.hypot(
            dx,
            dy
        )

    # =====================================================
    # PLATE AREA
    # =====================================================

    def plate_area(self, plate):

        """
        Thin-wall centerline plate area:

            A_i = L_i * t_i
        """

        L = self.plate_length(
            plate
        )

        return (
            plate.t
            * L
        )

    # =====================================================
    # PLATE CENTROID
    # =====================================================

    @staticmethod
    def plate_centroid(plate):

        """
        Centroid of a straight centerline segment.
        """

        x = (
            plate.x1
            + plate.x2
        ) / 2.0

        y = (
            plate.y1
            + plate.y2
        ) / 2.0

        return (
            x,
            y
        )

    # =====================================================
    # TOTAL AREA
    # =====================================================

    def calculate_area(self):

        s = self.section
        t = float(s.t)
        h = float(s.h)
        b = float(s.b)
        lip = float(s.lip)
        r_i = float(getattr(s, "r_i", 0.0))

        # Sharp centerline area
        L_sharp = (h - t) + 2.0 * (b - t) + 2.0 * (lip - t / 2.0) if lip > 0.0 else (h - t) + 2.0 * (b - t)
        area_sharp = max(0.0, L_sharp * t)

        # Rounded corner area if corner radius is given (r_i > 0)
        if r_i > 0.0 and not self.use_effective:
            r_m = r_i + t / 2.0
            b_flat_web = max(0.0, h - 2.0 * (r_i + t))
            b_flat_flange = max(0.0, b - 2.0 * (r_i + t))
            b_flat_lip = max(0.0, lip - (r_i + t)) if lip > 0.0 else 0.0
            L_rounded = b_flat_web + 2.0 * b_flat_flange + 2.0 * b_flat_lip + 4.0 * (math.pi / 2.0 * r_m)
            area_rounded = L_rounded * t
            area = area_rounded
        else:
            area = 0.0
            for plate in self.plates:
                area += self.plate_area(plate)
            area_rounded = area

        if not self.use_effective:
            self.result.area_sharp = area_sharp
            self.result.area_rounded = area_rounded
            self.result.area_program = t * (2.0 * b + h + 2.0 * lip) - (math.pi / 2.0 * r_i * t)

        if area <= self.TOL:

            raise ValueError(
                f"{self.section.name}: calculated "
                "section area is zero."
            )

        self.result.area = area

    # =====================================================
    # CENTROID
    # =====================================================

    def calculate_centroid(self):

        A = self.result.area

        if A <= self.TOL:

            raise ValueError(
                f"{self.section.name}: cannot calculate "
                "centroid because area is zero."
            )

        sum_Ax = 0.0
        sum_Ay = 0.0

        for plate in self.plates:

            Ai = self.plate_area(
                plate
            )

            xi, yi = self.plate_centroid(
                plate
            )

            sum_Ax += (
                Ai * xi
            )

            sum_Ay += (
                Ai * yi
            )

        self.result.cx = (
            sum_Ax / A
        )

        self.result.cy = (
            sum_Ay / A
        )

    # =====================================================
    # CENTROIDAL INERTIA OF ONE PLATE
    # =====================================================

    def plate_centroidal_inertia(
        self,
        plate
    ):

        """
        Calculates the centroidal inertia of a rectangular
        thin-walled plate and transforms it into global
        x-y coordinates.

        This allows horizontal, vertical and inclined
        plates to be handled by the same equation.
        """

        dx = (
            plate.x2
            - plate.x1
        )

        dy = (
            plate.y2
            - plate.y1
        )

        L = math.hypot(
            dx,
            dy
        )

        if L <= self.TOL:

            raise ValueError(
                f"{plate.name}: zero-length plate."
            )

        t = plate.t

        # -------------------------------------------------
        # Unit vector along plate
        # -------------------------------------------------

        ux = (
            dx / L
        )

        uy = (
            dy / L
        )

        # -------------------------------------------------
        # Unit normal vector
        # -------------------------------------------------

        nx = (
            -uy
        )

        ny = ux

        # -------------------------------------------------
        # Rectangle local inertias
        #
        # u = axis along plate
        # v = axis normal to plate
        # -------------------------------------------------

        Iu = (
            L
            * t ** 3
            / 12.0
        )

        Iv = (
            t
            * L ** 3
            / 12.0
        )

        # -------------------------------------------------
        # Transform local inertias to global x-y
        # -------------------------------------------------

        Ix_local = (
            Iu * ux ** 2
            + Iv * nx ** 2
        )

        Iy_local = (
            Iu * uy ** 2
            + Iv * ny ** 2
        )

        Ixy_local = (
            (Iu - Iv)
            * ux
            * uy
        )

        return (
            Ix_local,
            Iy_local,
            Ixy_local
        )

    # =====================================================
    # SECTION INERTIA
    # =====================================================

    def calculate_inertia(self):

        cx = self.result.cx
        cy = self.result.cy

        Ix = 0.0
        Iy = 0.0
        Ixy = 0.0

        for plate in self.plates:

            # ---------------------------------------------
            # Plate area
            # ---------------------------------------------

            Ai = self.plate_area(
                plate
            )

            # ---------------------------------------------
            # Plate centroid
            # ---------------------------------------------

            xi, yi = self.plate_centroid(
                plate
            )

            # ---------------------------------------------
            # Plate local inertia
            # ---------------------------------------------

            (
                Ix_local,
                Iy_local,
                Ixy_local
            ) = self.plate_centroidal_inertia(
                plate
            )

            # ---------------------------------------------
            # Distance from section centroid
            # ---------------------------------------------

            dx = (
                xi - cx
            )

            dy = (
                yi - cy
            )

            # ---------------------------------------------
            # Parallel-axis theorem
            # ---------------------------------------------

            Ix += (
                Ix_local
                + Ai * dy ** 2
            )

            Iy += (
                Iy_local
                + Ai * dx ** 2
            )

            Ixy += (
                Ixy_local
                + Ai * dx * dy
            )

        self.result.Ix = Ix
        self.result.Iy = Iy
        self.result.Ixy = Ixy

    # =====================================================
    # PRINCIPAL PROPERTIES
    # =====================================================

    def calculate_principal_properties(self):

        Ix = self.result.Ix
        Iy = self.result.Iy
        Ixy = self.result.Ixy

        # -------------------------------------------------
        # Mean inertia
        # -------------------------------------------------

        average = (
            Ix + Iy
        ) / 2.0

        # -------------------------------------------------
        # Mohr-circle radius
        # -------------------------------------------------

        radius = math.sqrt(

            (
                (Ix - Iy)
                / 2.0
            ) ** 2

            + Ixy ** 2
        )

        # -------------------------------------------------
        # Principal inertias
        # -------------------------------------------------

        self.result.I1 = (
            average
            + radius
        )

        self.result.I2 = (
            average
            - radius
        )

        # -------------------------------------------------
        # Principal-axis angle
        # -------------------------------------------------

        theta_rad = (

            0.5

            * math.atan2(

                -2.0 * Ixy,

                Ix - Iy
            )
        )

        self.result.theta_p = (
            math.degrees(
                theta_rad
            )
        )

    # =====================================================
    # RADII OF GYRATION
    # =====================================================

    def calculate_radius_of_gyration(self):

        A = self.result.area

        if A <= self.TOL:

            return

        # -------------------------------------------------
        # Global x radius
        # -------------------------------------------------

        self.result.rx = math.sqrt(

            max(

                self.result.Ix
                / A,

                0.0
            )
        )

        # -------------------------------------------------
        # Global y radius
        # -------------------------------------------------

        self.result.ry = math.sqrt(

            max(

                self.result.Iy
                / A,

                0.0
            )
        )

        # -------------------------------------------------
        # Principal radii
        # -------------------------------------------------

        if hasattr(
            self.result,
            "I1"
        ):

            self.result.r1 = math.sqrt(

                max(

                    self.result.I1
                    / A,

                    0.0
                )
            )

        if hasattr(
            self.result,
            "I2"
        ):

            self.result.r2 = math.sqrt(

                max(

                    self.result.I2
                    / A,

                    0.0
                )
            )

    # =====================================================
    # GEOMETRIC EXTREME DISTANCES
    # =====================================================

    def extreme_distances(self):

        """
        Determines the actual limits of the centerline
        geometry.

        IMPORTANT:
        We do NOT use section.h or section.b here because
        those are overall dimensions.

        Section properties are currently based on the
        centerline model generated by geometry.py.
        """

        cx = self.result.cx
        cy = self.result.cy

        x_values = []
        y_values = []

        for plate in self.plates:

            x_values.extend(
                [
                    plate.x1,
                    plate.x2
                ]
            )

            y_values.extend(
                [
                    plate.y1,
                    plate.y2
                ]
            )

        if not x_values or not y_values:

            raise ValueError(
                f"{self.section.name}: cannot determine "
                "section geometry limits."
            )

        x_min = min(
            x_values
        )

        x_max = max(
            x_values
        )

        y_min = min(
            y_values
        )

        y_max = max(
            y_values
        )

        # -------------------------------------------------
        # Distances from centroid
        # -------------------------------------------------

        c_left = (
            cx - x_min
        )

        c_right = (
            x_max - cx
        )

        c_bottom = (
            cy - y_min
        )

        c_top = (
            y_max - cy
        )

        return (
            c_left,
            c_right,
            c_bottom,
            c_top
        )

    # =====================================================
    # SECTION MODULUS
    # =====================================================

    def calculate_section_modulus(self):

        """
        Elastic section modulus based on the actual
        centerline geometry limits.

        Sx = Ix / c_y

        Sy = Iy / c_x

        The smaller modulus from the two extreme sides
        is stored.
        """

        (
            c_left,
            c_right,
            c_bottom,
            c_top
        ) = self.extreme_distances()

        # =================================================
        # X AXIS
        # =================================================

        Sx_values = []

        if c_top > self.TOL:

            Sx_values.append(

                self.result.Ix
                / c_top
            )

        if c_bottom > self.TOL:

            Sx_values.append(

                self.result.Ix
                / c_bottom
            )

        self.result.Sx = (

            min(Sx_values)

            if Sx_values

            else 0.0
        )

        # =================================================
        # Y AXIS
        # =================================================

        Sy_values = []

        if c_left > self.TOL:

            Sy_values.append(

                self.result.Iy
                / c_left
            )

        if c_right > self.TOL:

            Sy_values.append(

                self.result.Iy
                / c_right
            )

        self.result.Sy = (

            min(Sy_values)

            if Sy_values

            else 0.0
        )

    # =====================================================
    # SAINT-VENANT TORSION CONSTANT
    # =====================================================

    def calculate_torsion_constant(self):

        """
        Saint-Venant torsion constant for an open
        thin-walled section:

            J = sum(L_i * t_i^3 / 3)

        For uniform thickness:

            J = t^3 / 3 * sum(L_i)
        """

        J = 0.0

        for plate in self.plates:

            L = self.plate_length(
                plate
            )

            t = plate.t

            J += (

                L
                * t ** 3
                / 3.0
            )

        # GrossProperties contains J.
        # EffectiveProperties may or may not contain J.

        if hasattr(
            self.result,
            "J"
        ):

            self.result.J = J

    # =====================================================
    # SOLVE
    # =====================================================

    def solve(self):

        # -------------------------------------------------
        # Validate input
        # -------------------------------------------------

        self.validate()

        # -------------------------------------------------
        # Clear old results where reset() exists
        # -------------------------------------------------

        self.reset_result()

        # -------------------------------------------------
        # Check corner radius:
        # If r_i == 0 (or not specified), proceed with sharp corner sequence.
        # If r_i > 0, calculate rounded corner section properties.
        # -------------------------------------------------
        r_i = getattr(self.section, "r_i", 0.0)

        if not self.use_effective and r_i > 0.1:
            return self.solve_rounded_corner(r_i)

        # -------------------------------------------------
        # Area
        # -------------------------------------------------

        self.calculate_area()

        # -------------------------------------------------
        # Centroid
        # -------------------------------------------------

        self.calculate_centroid()

        # -------------------------------------------------
        # Inertias
        # -------------------------------------------------

        self.calculate_inertia()

        # -------------------------------------------------
        # Principal properties
        # -------------------------------------------------

        if hasattr(
            self.result,
            "I1"
        ):

            self.calculate_principal_properties()

        # -------------------------------------------------
        # Radius of gyration
        # -------------------------------------------------

        self.calculate_radius_of_gyration()

        # -------------------------------------------------
        # Section modulus
        # -------------------------------------------------

        self.calculate_section_modulus()

        # -------------------------------------------------
        # Saint-Venant torsion constant
        # -------------------------------------------------

        self.calculate_torsion_constant()

        # -------------------------------------------------
        # Effective-specific properties: shift, induced moments, rigidities
        # -------------------------------------------------

        if self.use_effective:

            # Neutral axis shift from gross centroid
            self.result.en_x = self.result.cx - self.section.gross.cx
            self.result.en_y = self.result.cy - self.section.gross.cy

            # Induced bending moments due to neutral axis shift under axial load P
            P = getattr(self.section.load, "P", 0.0)
            Mx = getattr(self.section.load, "Mx", 0.0)
            My = getattr(self.section.load, "My", 0.0)

            # Under axial compression (P > 0), when centroid shifts by en > 0,
            # the line of action of P is at -en relative to effective centroid,
            # inducing an eccentric moment that increases compression on the web
            self.result.delta_Mx = - P * self.result.en_y
            self.result.delta_My = - P * self.result.en_x

            self.result.Mx_tot = Mx + self.result.delta_Mx
            self.result.My_tot = My + self.result.delta_My

            # Effective elastic rigidities
            E = self.section.material.E
            self.result.EA = E * self.result.area
            self.result.EIx = E * self.result.Ix
            self.result.EIy = E * self.result.Iy
            self.result.EI1 = E * self.result.I1
            self.result.EI2 = E * self.result.I2

            self.section.effective_properties_complete = True

        else:

            self.section.gross_properties_complete = True

        return self.result

    # =====================================================
    # ROUNDED CORNER SECTION PROPERTIES SOLVER
    # =====================================================

    def solve_rounded_corner(self, r_i: float):
        """
        Calculates geometric properties of a lipped C-section with rounded
        corners using numerical quadrature for the four 90-degree corner arcs
        and exact thin-walled formulations for the straight segments.

        Parameters
        ----------
        r_i : float
            Internal bend radius (mm).
        """
        s = self.section
        h = float(s.h)
        b = float(s.b)
        lip = float(s.lip)
        t = float(s.t)

        # 1. Calculate bend radii
        r_o = r_i + t
        r_m = r_i + t / 2.0

        # 2. Calculate straight lengths between tangent points
        L_web = h - 2.0 * r_o
        L_flange = b - 2.0 * r_o
        L_lip = (lip - r_o - t / 2.0) if lip > self.TOL else 0.0

        if L_web <= self.TOL:
            raise ValueError(
                f"{s.name}: calculated straight web length ({L_web:.4f} mm) must be positive. "
                f"Corner radius r_i={r_i:.2f} mm is too large for height {h:.2f} mm."
            )

        if L_flange <= self.TOL:
            raise ValueError(
                f"{s.name}: calculated straight flange length ({L_flange:.4f} mm) must be positive. "
                f"Corner radius r_i={r_i:.2f} mm is too large for width {b:.2f} mm."
            )

        if lip > self.TOL and L_lip < 0.0:
            raise ValueError(
                f"{s.name}: calculated straight lip length ({L_lip:.4f} mm) cannot be negative. "
                f"Corner radius r_i={r_i:.2f} mm is too large for lip {lip:.2f} mm."
            )

        # 3. Define straight centerline segments
        # Centerline coordinates (consistent with GeometrySolver: web at x=0, bottom flange at y=0)
        straight_segments = [
            ("WEB", 0.0, r_m, 0.0, h - t - r_m),
            ("TOP FLANGE", r_m, h - t, b - t - r_m, h - t),
            ("BOTTOM FLANGE", r_m, 0.0, b - t - r_m, 0.0),
        ]

        if lip > self.TOL and L_lip > self.TOL:
            straight_segments.extend([
                ("TOP LIP", b - t, h - t - r_m, b - t, h - t - r_m - L_lip),
                ("BOTTOM LIP", b - t, r_m, b - t, r_m + L_lip),
            ])

        # Define 90-degree corner arcs (name, xc, yc, rm, theta1, theta2)
        arcs = [
            ("BOTTOM WEB-FLANGE", r_m, r_m, r_m, math.pi, 1.5 * math.pi),
            ("TOP WEB-FLANGE", r_m, h - t - r_m, r_m, 0.5 * math.pi, math.pi),
        ]

        if lip > self.TOL:
            arcs.extend([
                ("TOP FLANGE-LIP", b - t - r_m, h - t - r_m, r_m, 0.0, 0.5 * math.pi),
                ("BOTTOM FLANGE-LIP", b - t - r_m, r_m, r_m, 1.5 * math.pi, 2.0 * math.pi),
            ])

        # 4 & 5. Integrate area and first moments of straight segments
        Area = 0.0
        sum_Ax = 0.0
        sum_Ay = 0.0

        for name, x1, y1, x2, y2 in straight_segments:
            L = math.hypot(x2 - x1, y2 - y1)
            A_i = t * L
            xm = (x1 + x2) / 2.0
            ym = (y1 + y2) / 2.0

            Area += A_i
            sum_Ax += A_i * xm
            sum_Ay += A_i * ym

        # 6. Integrate curved segments
        n_quad = 100
        for name, xc, yc, rm, th1, th2 in arcs:
            dtheta_total = abs(th2 - th1)
            dtheta = dtheta_total / n_quad
            step_sign = 1.0 if th2 >= th1 else -1.0
            dtheta_signed = step_sign * dtheta

            for k in range(n_quad):
                theta = th1 + (k + 0.5) * dtheta_signed
                x = xc + rm * math.cos(theta)
                y = yc + rm * math.sin(theta)
                dA = t * rm * dtheta

                Area += dA
                sum_Ax += x * dA
                sum_Ay += y * dA

        # 7. Centroid
        cx = sum_Ax / Area
        cy = sum_Ay / Area

        # 8 & 9. Straight segment inertias
        Ix = 0.0
        Iy = 0.0
        Ixy = 0.0

        for name, x1, y1, x2, y2 in straight_segments:
            dx = x2 - x1
            dy = y2 - y1
            L = math.hypot(dx, dy)
            ux = dx / L
            uy = dy / L
            nx = -uy
            ny = ux

            A_i = L * t
            xm = (x1 + x2) / 2.0
            ym = (y1 + y2) / 2.0

            Iu = L * (t ** 3) / 12.0
            Iv = t * (L ** 3) / 12.0

            Ix_local = Iu * (ux ** 2) + Iv * (nx ** 2)
            Iy_local = Iu * (uy ** 2) + Iv * (ny ** 2)
            Ixy_local = (Iu - Iv) * ux * uy

            Ix += Ix_local + A_i * ((ym - cy) ** 2)
            Iy += Iy_local + A_i * ((xm - cx) ** 2)
            Ixy += Ixy_local + A_i * (xm - cx) * (ym - cy)

        # 10. Curved segment inertias
        for name, xc, yc, rm, th1, th2 in arcs:
            dtheta_total = abs(th2 - th1)
            dtheta = dtheta_total / n_quad
            step_sign = 1.0 if th2 >= th1 else -1.0
            dtheta_signed = step_sign * dtheta

            for k in range(n_quad):
                theta = th1 + (k + 0.5) * dtheta_signed
                x = xc + rm * math.cos(theta)
                y = yc + rm * math.sin(theta)

                ux = -math.sin(theta)
                uy = math.cos(theta)
                nx = -uy
                ny = ux

                dA = t * rm * dtheta

                Ix += ((y - cy) ** 2) * dA + ((t ** 3) / 12.0) * (ny ** 2) * rm * dtheta
                Iy += ((x - cx) ** 2) * dA + ((t ** 3) / 12.0) * (nx ** 2) * rm * dtheta
                Ixy += (x - cx) * (y - cy) * dA + ((t ** 3) / 12.0) * nx * ny * rm * dtheta

        # 11. Principal inertias
        I_avg = (Ix + Iy) / 2.0
        radius = math.sqrt(max(((Ix - Iy) / 2.0) ** 2 + Ixy ** 2, 0.0))
        I1 = I_avg + radius
        I2 = I_avg - radius
        theta_rad = 0.5 * math.atan2(-2.0 * Ixy, Ix - Iy)
        theta_deg = math.degrees(theta_rad)

        # 12. Radii of gyration
        rx = math.sqrt(max(Ix / Area, 0.0))
        ry = math.sqrt(max(Iy / Area, 0.0))
        r1 = math.sqrt(max(I1 / Area, 0.0))
        r2 = math.sqrt(max(I2 / Area, 0.0))

        # 13. Elastic section modulus (from centroid to extreme outer fibers)
        c_left = cx + t / 2.0
        c_right = (b - t / 2.0) - cx
        c_bottom = cy + t / 2.0
        c_top = (h - t / 2.0) - cy

        Sx_vals = []
        if c_top > self.TOL:
            Sx_vals.append(Ix / c_top)
        if c_bottom > self.TOL:
            Sx_vals.append(Ix / c_bottom)
        Sx = min(Sx_vals) if Sx_vals else 0.0

        Sy_vals = []
        if c_left > self.TOL:
            Sy_vals.append(Iy / c_left)
        if c_right > self.TOL:
            Sy_vals.append(Iy / c_right)
        Sy = min(Sy_vals) if Sy_vals else 0.0

        # 14. Saint-Venant torsion constant
        TotalLength = sum(math.hypot(x2 - x1, y2 - y1) for _, x1, y1, x2, y2 in straight_segments)
        for _, _, _, rm, th1, th2 in arcs:
            TotalLength += rm * abs(th2 - th1)
        J = (t ** 3 / 3.0) * TotalLength

        # Store in result
        L_sharp = (h - t) + 2.0 * (b - t) + 2.0 * (lip - t / 2.0) if lip > 0.0 else (h - t) + 2.0 * (b - t)
        self.result.area = Area
        self.result.area_rounded = Area
        self.result.area_sharp = max(0.0, L_sharp * t)
        self.result.area_program = t * (2.0 * b + h + 2.0 * lip) - (math.pi / 2.0 * r_i * t)
        self.result.cx = cx
        self.result.cy = cy
        self.result.Ix = Ix
        self.result.Iy = Iy
        self.result.Ixy = Ixy
        self.result.I1 = I1
        self.result.I2 = I2
        self.result.theta_p = theta_deg
        self.result.rx = rx
        self.result.ry = ry
        self.result.r1 = r1
        self.result.r2 = r2
        self.result.Sx = Sx
        self.result.Sy = Sy
        self.result.J = J

        self.section.gross_properties_complete = True
        return self.result
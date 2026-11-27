"""
geometry.py

Creates the centerline geometry of a sharp-corner
lipped C-section compatible with the CUFSM geometry
convention currently being used for comparison.

Input dimensions:
    h   = overall section height
    b   = overall flange width
    lip = overall lip depth
    t   = thickness

Centerline dimensions:
    web    = h - t
    flange = b - t
    lip    = lip - t/2

Example:
    h   = 150 mm
    b   = 60 mm
    lip = 20 mm
    t   = 2 mm

Centerline:
    web    = 148 mm
    flange = 58 mm
    lip    = 19 mm
"""

from core.plate import Plate


class GeometrySolver:

    TOL = 1e-12

    def __init__(self, section):

        if section is None:
            raise ValueError(
                "GeometrySolver requires a section."
            )

        self.section = section

    # =====================================================
    # INPUT VALIDATION
    # =====================================================

    def validate(self):

        s = self.section

        if s.h <= 0.0:
            raise ValueError(
                "Section height h must be positive."
            )

        if s.b <= 0.0:
            raise ValueError(
                "Section flange width b must be positive."
            )

        if s.t <= 0.0:
            raise ValueError(
                "Section thickness t must be positive."
            )

        if s.lip < 0.0:
            raise ValueError(
                "Lip dimension cannot be negative."
            )

        if s.h <= s.t:
            raise ValueError(
                "Section height must be greater "
                "than thickness."
            )

        if s.b <= s.t:
            raise ValueError(
                "Flange width must be greater "
                "than thickness."
            )

        if (
            s.lip > 0.0
            and s.lip <= s.t / 2.0
        ):
            raise ValueError(
                "Lip dimension is too small for "
                "the centerline geometry."
            )

    # =====================================================
    # CREATE PLATE
    # =====================================================

    @staticmethod
    def create_plate(
        name,
        x1,
        y1,
        x2,
        y2,
        t,
        plate_type,
        element_type,
        supported_edge=True,
        free_edge=False,
    ):

        # IMPORTANT:
        # Plate uses the field "t", NOT "thickness".

        plate = Plate(
            name=name,

            x1=x1,
            y1=y1,

            x2=x2,
            y2=y2,

            t=t,
        )

        # -------------------------------------------------
        # Classification
        # -------------------------------------------------

        plate.plate_type = plate_type
        plate.element_type = element_type

        plate.supported_edge = supported_edge
        plate.free_edge = free_edge

        # -------------------------------------------------
        # Flat width
        # -------------------------------------------------

        plate.flat_width = plate.length

        return plate

    # =====================================================
    # SOLVE
    # =====================================================

    def solve(self, quiet: bool = False):

        self.validate()

        s = self.section

        h = float(s.h)
        b = float(s.b)
        c = float(s.lip)
        t = float(s.t)

        # =================================================
        # CENTERLINE DIMENSIONS
        # =================================================

        web_length = (
            h - t
        )

        flange_length = (
            b - t
        )

        if c > 0.0:

            lip_length = (
                c - t / 2.0
            )

        else:

            lip_length = 0.0

        # -------------------------------------------------
        # Safety checks
        # -------------------------------------------------

        if web_length <= self.TOL:
            raise ValueError(
                "Calculated web centerline length "
                "must be positive."
            )

        if flange_length <= self.TOL:
            raise ValueError(
                "Calculated flange centerline length "
                "must be positive."
            )

        if (
            c > 0.0
            and lip_length <= self.TOL
        ):
            raise ValueError(
                "Calculated lip centerline length "
                "must be positive."
            )

        # =================================================
        # CLEAR PREVIOUS GEOMETRY
        # =================================================

        s.plates = []

        # =================================================
        # WEB
        #
        #        (0, web_length)
        #              |
        #              |
        #              |
        #              |
        #           (0, 0)
        #
        # =================================================

        web = self.create_plate(

            name="WEB",

            x1=0.0,
            y1=0.0,

            x2=0.0,
            y2=web_length,

            t=t,

            plate_type="WEB",

            element_type="INTERNAL",

            supported_edge=True,

            free_edge=False,
        )

        s.plates.append(
            web
        )

        # =================================================
        # TOP FLANGE
        # =================================================

        top_flange = self.create_plate(

            name="TOP FLANGE",

            x1=0.0,
            y1=web_length,

            x2=flange_length,
            y2=web_length,

            t=t,

            plate_type="FLANGE",

            element_type="EDGE_STIFFENED",

            supported_edge=True,

            free_edge=True,
        )

        s.plates.append(
            top_flange
        )

        # =================================================
        # BOTTOM FLANGE
        # =================================================

        bottom_flange = self.create_plate(

            name="BOTTOM FLANGE",

            x1=0.0,
            y1=0.0,

            x2=flange_length,
            y2=0.0,

            t=t,

            plate_type="FLANGE",

            element_type="EDGE_STIFFENED",

            supported_edge=True,

            free_edge=True,
        )

        s.plates.append(
            bottom_flange
        )

        # =================================================
        # TOP LIP
        # =================================================

        if lip_length > self.TOL:

            top_lip = self.create_plate(

                name="TOP LIP",

                x1=flange_length,
                y1=web_length,

                x2=flange_length,
                y2=web_length - lip_length,

                t=t,

                plate_type="LIP",

                element_type="UNSTIFFENED",

                supported_edge=True,

                free_edge=True,
            )

            s.plates.append(
                top_lip
            )

        # =================================================
        # BOTTOM LIP
        # =================================================

        if lip_length > self.TOL:

            bottom_lip = self.create_plate(

                name="BOTTOM LIP",

                x1=flange_length,
                y1=0.0,

                x2=flange_length,
                y2=lip_length,

                t=t,

                plate_type="LIP",

                element_type="UNSTIFFENED",

                supported_edge=True,

                free_edge=True,
            )

            s.plates.append(
                bottom_lip
            )

        # =================================================
        # CORNER RADIUS FLAT WIDTH ADJUSTMENT (EN 1993-1-3 cl. 5.1)
        # If r_i > 0.1, run corner radius pipeline with flat widths
        # between bend tangent points. If r_i <= 0.1 (sharp corners),
        # flat widths equal centerline lengths.
        # =================================================

        r_i = getattr(s, "r_i", 0.0)

        if r_i > 0.1:
            r_o = r_i + t
            L_web = max(0.0, h - 2.0 * r_o)
            L_flange = max(0.0, b - 2.0 * r_o)
            L_lip = max(0.0, c - r_o - t / 2.0) if c > self.TOL else 0.0

            web.flat_width = L_web
            top_flange.flat_width = L_flange
            bottom_flange.flat_width = L_flange

            if lip_length > self.TOL:
                top_lip.flat_width = L_lip
                bottom_lip.flat_width = L_lip
        else:
            # Sharp corner pipeline
            s.r_i = 0.0

        # =================================================
        # STORE CENTERLINE DIMENSIONS
        # =================================================

        s.h_centerline = web_length

        s.b_centerline = flange_length

        s.lip_centerline = lip_length

        s.geometry_complete = True

        # =================================================
        # DEBUG / VALIDATION OUTPUT
        # =================================================
        #
        # Keep this temporarily while comparing against
        # CUFSM.
        # =================================================

        if not quiet:
            print()
            print("CENTERLINE GEOMETRY")
            print("-" * 60)

            print(
                f"Overall height     = {h:.4f} mm"
            )

            print(
                f"Overall width      = {b:.4f} mm"
            )

            print(
                f"Overall lip        = {c:.4f} mm"
            )

            print(
                f"Thickness          = {t:.4f} mm"
            )

            print()

            print(
                f"Web centerline     = "
                f"{web_length:.4f} mm"
            )

            print(
                f"Flange centerline  = "
                f"{flange_length:.4f} mm"
            )

            print(
                f"Lip centerline     = "
                f"{lip_length:.4f} mm"
            )

            print()

            total_length = 0.0

            for plate in s.plates:

                L = plate.length

                total_length += L

                print(
                    f"{plate.name:<16}"
                    f"L = {L:>10.4f} mm    "
                    f"({plate.x1:>8.3f}, "
                    f"{plate.y1:>8.3f}) -> "
                    f"({plate.x2:>8.3f}, "
                    f"{plate.y2:>8.3f})"
                )

            # -------------------------------------------------
            # Expected thin-wall area
            # -------------------------------------------------

            expected_area = (
                total_length * t
            )

            # -------------------------------------------------
            # Expected thin-wall J
            # -------------------------------------------------

            expected_J = (
                total_length
                * t ** 3
                / 3.0
            )

            print()
            print(
                f"Total centerline   = "
                f"{total_length:.4f} mm"
            )

            print(
                f"Expected Area      = "
                f"{expected_area:.4f} mm^2"
            )

            print(
                f"Expected J         = "
                f"{expected_J:.4f} mm^4"
            )

            print("-" * 60)
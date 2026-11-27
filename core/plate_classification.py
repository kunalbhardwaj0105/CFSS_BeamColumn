"""
plate_classification.py

Classifies the plate elements generated for a lipped
cold-formed steel C-section.

Expected geometry names:
    - Web
    - Top Flange
    - Bottom Flange
    - Top Lip
    - Bottom Lip

The classification solver assigns software-level element
categories used by the EWM dispatcher.

It does NOT perform local buckling calculations.
"""


class PlateClassificationSolver:

    VALID_ELEMENT_TYPES = {
        "INTERNAL",
        "EDGE_STIFFENED",
        "UNSTIFFENED",
    }

    def __init__(self, section):

        self.section = section

    # =====================================================
    # Reset Classification
    # =====================================================

    @staticmethod
    def reset_plate(plate):

        plate.plate_type = ""
        plate.element_type = ""

        plate.boundary_condition = ""

        plate.supported_edge = False
        plate.free_edge = False

    # =====================================================
    # Web
    # =====================================================

    @staticmethod
    def classify_web(plate):

        plate.plate_type = "WEB"

        # Web has longitudinal support at both edges.
        plate.element_type = "INTERNAL"

        plate.boundary_condition = "SUPPORTED-SUPPORTED"

        plate.supported_edge = True
        plate.free_edge = False

    # =====================================================
    # Flange
    # =====================================================

    @staticmethod
    def classify_flange(plate):

        plate.plate_type = "FLANGE"

        # In a lipped C-section, the flange is treated as
        # an edge-stiffened compression element.
        plate.element_type = "EDGE_STIFFENED"

        # The web supports one longitudinal edge and the
        # lip stiffens the opposite longitudinal edge.
        plate.boundary_condition = "SUPPORTED-STIFFENED"

        # Do NOT mark the lip side as a free edge.
        plate.supported_edge = True
        plate.free_edge = False

    # =====================================================
    # Lip
    # =====================================================

    @staticmethod
    def classify_lip(plate):

        plate.plate_type = "LIP"

        # Lip acts as an unstiffened element connected
        # to the flange along one longitudinal edge.
        plate.element_type = "UNSTIFFENED"

        plate.boundary_condition = "SUPPORTED-FREE"

        plate.supported_edge = True
        plate.free_edge = True

    # =====================================================
    # Classify One Plate
    # =====================================================

    def classify(self, plate):

        self.reset_plate(plate)

        name = plate.name.strip().upper()

        # -------------------------------------------------
        # Web
        # -------------------------------------------------

        if name == "WEB":

            self.classify_web(plate)

        # -------------------------------------------------
        # Flange
        # -------------------------------------------------

        elif "FLANGE" in name:

            self.classify_flange(plate)

        # -------------------------------------------------
        # Lip
        # -------------------------------------------------

        elif "LIP" in name:

            self.classify_lip(plate)

        # -------------------------------------------------
        # Unknown
        # -------------------------------------------------

        else:

            raise ValueError(
                f"{plate.name}: plate classification failed. "
                "Expected WEB, FLANGE, or LIP."
            )

    # =====================================================
    # Validate Classification
    # =====================================================

    def validate_plate(self, plate):

        if not plate.plate_type:

            raise ValueError(
                f"{plate.name}: plate_type was not assigned."
            )

        if plate.element_type not in self.VALID_ELEMENT_TYPES:

            raise ValueError(
                f"{plate.name}: invalid element type "
                f"'{plate.element_type}'."
            )

        if not plate.boundary_condition:

            raise ValueError(
                f"{plate.name}: boundary condition "
                "was not assigned."
            )

    # =====================================================
    # Solve Complete Section
    # =====================================================

    def solve(self):

        if not self.section.plates:

            raise ValueError(
                f"{self.section.name}: no plates are "
                "available for classification."
            )

        for plate in self.section.plates:

            self.classify(plate)

            self.validate_plate(plate)

        return self.section.plates
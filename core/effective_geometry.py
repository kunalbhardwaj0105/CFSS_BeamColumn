"""
effective_geometry.py

Generates effective plate geometry from the effective-width
results produced by the EWM solver.

Important:
    - Gross geometry is never modified.
    - Effective geometry is stored separately.
    - One gross plate may generate one or two effective segments.
"""

from copy import deepcopy
import math


class EffectiveGeometrySolver:

    TOL = 1e-9

    def __init__(self, section):
        self.section = section

    # =====================================================
    # Validation
    # =====================================================

    def validate_plate(self, plate):

        if plate.length <= self.TOL:
            raise ValueError(
                f"{plate.name}: plate length must be greater than zero."
            )

        if plate.t <= 0.0:
            raise ValueError(
                f"{plate.name}: plate thickness must be greater than zero."
            )

        if plate.be1 < 0.0 or plate.be2 < 0.0:
            raise ValueError(
                f"{plate.name}: effective widths cannot be negative."
            )

        if plate.effective_width < -self.TOL:
            raise ValueError(
                f"{plate.name}: effective width cannot be negative."
            )

        if plate.effective_width > plate.length + self.TOL:
            raise ValueError(
                f"{plate.name}: effective width "
                f"({plate.effective_width:.3f}) exceeds plate length "
                f"({plate.length:.3f})."
            )

    # =====================================================
    # Point Along Plate
    # =====================================================

    def point_at_distance(self, plate, distance):
        """
        Return a point located 'distance' from plate endpoint 1,
        measured along the plate centerline.

        Works for horizontal, vertical, and inclined plates.
        """

        L = plate.length

        if L <= self.TOL:
            raise ValueError(
                f"{plate.name}: cannot locate point on zero-length plate."
            )

        distance = max(0.0, min(distance, L))

        ratio = distance / L

        x = plate.x1 + ratio * (plate.x2 - plate.x1)
        y = plate.y1 + ratio * (plate.y2 - plate.y1)

        return x, y

    # =====================================================
    # Create Effective Segment
    # =====================================================

    def create_segment(
        self,
        plate,
        start_distance,
        end_distance,
        suffix=""
    ):
        """
        Create a new effective plate segment between two
        distances measured from original endpoint 1.
        """

        L = plate.length

        start_distance = max(
            0.0,
            min(float(start_distance), L)
        )

        end_distance = max(
            0.0,
            min(float(end_distance), L)
        )

        if end_distance < start_distance:
            start_distance, end_distance = (
                end_distance,
                start_distance
            )

        if end_distance - start_distance <= self.TOL:
            return None

        x1, y1 = self.point_at_distance(
            plate,
            start_distance
        )

        x2, y2 = self.point_at_distance(
            plate,
            end_distance
        )

        new_plate = deepcopy(plate)

        if suffix:
            new_plate.name = f"{plate.name} {suffix}"

        new_plate.x1 = x1
        new_plate.y1 = y1

        new_plate.x2 = x2
        new_plate.y2 = y2

        # This object represents actual effective geometry,
        # therefore its geometric width is its new length.
        new_plate.flat_width = new_plate.length

        # Effective segment itself is fully retained.
        new_plate.effective_width = new_plate.length
        new_plate.ineffective_width = 0.0

        # Clear values that describe the parent gross plate's
        # effective-width distribution.
        new_plate.be1 = 0.0
        new_plate.be2 = 0.0

        return new_plate

    # =====================================================
    # Full Plate
    # =====================================================

    def create_full_plate(self, plate):

        new_plate = deepcopy(plate)

        new_plate.flat_width = new_plate.length

        new_plate.effective_width = new_plate.length
        new_plate.ineffective_width = 0.0

        new_plate.be1 = 0.0
        new_plate.be2 = 0.0

        return [new_plate]

    # =====================================================
    # Two-Edge Effective Geometry
    # =====================================================

    def create_two_edge_segments(self, plate):
        """
        Creates:

        endpoint 1 ---- be1 ---- ineffective ---- be2 ---- endpoint 2

        This preserves the location of the ineffective region.
        """

        L = plate.length

        be1 = max(0.0, plate.be1)
        be2 = max(0.0, plate.be2)

        total = be1 + be2

        if total >= L - self.TOL:
            return self.create_full_plate(plate)

        segments = []

        # Effective width adjacent to endpoint 1
        if be1 > self.TOL:

            segment_1 = self.create_segment(
                plate,
                0.0,
                be1,
                suffix="[E1]"
            )

            if segment_1 is not None:
                segments.append(segment_1)

        # Effective width adjacent to endpoint 2
        if be2 > self.TOL:

            segment_2 = self.create_segment(
                plate,
                L - be2,
                L,
                suffix="[E2]"
            )

            if segment_2 is not None:
                segments.append(segment_2)

        return segments

    # =====================================================
    # Single-Edge Effective Geometry
    # =====================================================

    def create_single_edge_segment(self, plate):
        """
        Creates one retained segment adjacent to the designated
        supported edge.

        The element-specific EWM solver is responsible for
        determining the effective width before this stage.
        """

        L = plate.length

        be = plate.effective_width

        be = max(
            0.0,
            min(be, L)
        )

        if be >= L - self.TOL:
            return self.create_full_plate(plate)

        if be <= self.TOL:
            return []

        # Current geometry model uses supported_edge=True
        # to mean endpoint 1 is the retained/reference edge.
        if plate.supported_edge:

            segment = self.create_segment(
                plate,
                0.0,
                be,
                suffix="[E]"
            )

        else:

            segment = self.create_segment(
                plate,
                L - be,
                L,
                suffix="[E]"
            )

        if segment is None:
            return []

        return [segment]

    # =====================================================
    # Create Effective Geometry for One Gross Plate
    # =====================================================

    def create_plate(self, plate):

        self.validate_plate(plate)

        # No reduction
        if (
            plate.effective_width >= plate.length - self.TOL
        ):
            return self.create_full_plate(plate)

        # -------------------------------------------------
        # Internal / stiffened element
        # -------------------------------------------------

        if plate.element_type == "INTERNAL":

            return self.create_two_edge_segments(
                plate
            )

        # -------------------------------------------------
        # Edge-stiffened element
        # -------------------------------------------------

        if plate.element_type == "EDGE_STIFFENED":

            # If the EWM solver provides two retained
            # edge widths, preserve both.
            if (
                plate.be1 > self.TOL
                and plate.be2 > self.TOL
            ):

                return self.create_two_edge_segments(
                    plate
                )

            return self.create_single_edge_segment(
                plate
            )

        # -------------------------------------------------
        # Unstiffened element
        # -------------------------------------------------

        if plate.element_type == "UNSTIFFENED":

            return self.create_single_edge_segment(
                plate
            )

        raise ValueError(
            f"{plate.name}: unsupported element type "
            f"'{plate.element_type}'."
        )

    # =====================================================
    # Solve Complete Section
    # =====================================================

    def solve(self):

        if not self.section.plates:

            raise ValueError(
                f"{self.section.name}: no gross plates "
                "are available."
            )

        effective_plates = []

        for plate in self.section.plates:

            segments = self.create_plate(
                plate
            )

            effective_plates.extend(
                segments
            )

        self.section.effective_plates = (
            effective_plates
        )

        self.section.effective_geometry_complete = True

        return effective_plates
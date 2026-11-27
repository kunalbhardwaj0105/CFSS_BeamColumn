"""
plate.py

Plate element data model for the cold-formed steel solver.

Stores:
- Original centerline geometry
- Derived geometric properties
- Element classification
- Stress state
- Local buckling results
- Effective-width results
- Edge-stiffener results
- Effective geometry information
"""

from dataclasses import dataclass
import math


@dataclass
class Plate:

    # =====================================================
    # Original Geometry
    # =====================================================

    name: str

    x1: float
    y1: float

    x2: float
    y2: float

    t: float

    # Flat width used in plate calculations.
    # If zero, it can be initialized from the centerline
    # length by initialize_geometry().
    flat_width: float = 0.0

    # =====================================================
    # Classification
    # =====================================================

    plate_type: str = ""
    element_type: str = ""

    boundary_condition: str = ""

    # Explicit edge information
    supported_edge: bool = False
    free_edge: bool = False

    # =====================================================
    # Stress State
    # =====================================================

    sigma1: float = 0.0
    sigma2: float = 0.0

    psi: float = 1.0

    # =====================================================
    # Local Buckling
    # =====================================================

    k: float = 0.0

    Fcr: float = 0.0

    lambda_p: float = 0.0

    # =====================================================
    # Effective Width
    # =====================================================

    rho: float = 1.0

    effective_width: float = 0.0
    ineffective_width: float = 0.0

    be1: float = 0.0
    be2: float = 0.0

    # =====================================================
    # Edge Stiffener
    # =====================================================

    Is: float = 0.0
    Ia: float = 0.0

    stiffener_ratio: float = 0.0
    stiffener_ok: bool = False

    # =====================================================
    # Effective Geometry
    # =====================================================

    ex1: float = 0.0
    ey1: float = 0.0

    ex2: float = 0.0
    ey2: float = 0.0

    # =====================================================
    # Traceability
    # =====================================================

    aisi_section: str = ""

    analysis_complete: bool = False

    # =====================================================
    # Compatibility
    # =====================================================

    @property
    def thickness(self) -> float:
        """
        Compatibility alias.

        Some older project files use plate.thickness,
        while newer files use plate.t.
        """

        return self.t

    @thickness.setter
    def thickness(self, value: float) -> None:

        self.t = value

    # =====================================================
    # Derived Geometry
    # =====================================================

    @property
    def dx(self) -> float:

        return self.x2 - self.x1

    @property
    def dy(self) -> float:

        return self.y2 - self.y1

    @property
    def length(self) -> float:
        """
        Centerline length of the plate.
        """

        return math.hypot(
            self.dx,
            self.dy
        )

    @property
    def area(self) -> float:
        """
        Gross centerline plate area.
        """

        return self.length * self.t

    @property
    def cx(self) -> float:
        """
        Plate centerline centroid x-coordinate.
        """

        return (self.x1 + self.x2) / 2.0

    @property
    def cy(self) -> float:
        """
        Plate centerline centroid y-coordinate.
        """

        return (self.y1 + self.y2) / 2.0

    # =====================================================
    # Orientation
    # =====================================================

    @property
    def horizontal(self) -> bool:

        return math.isclose(
            self.y1,
            self.y2,
            abs_tol=1e-9
        )

    @property
    def vertical(self) -> bool:

        return math.isclose(
            self.x1,
            self.x2,
            abs_tol=1e-9
        )

    @property
    def orientation(self) -> str:

        if self.horizontal:
            return "HORIZONTAL"

        if self.vertical:
            return "VERTICAL"

        return "INCLINED"

    # =====================================================
    # Geometry Initialization
    # =====================================================

    def initialize_geometry(self) -> None:
        """
        Initialize quantities that depend on the original
        plate geometry.
        """

        self.validate_geometry()

        if self.flat_width <= 0.0:
            self.flat_width = self.length

        # Effective geometry initially equals gross geometry.

        self.ex1 = self.x1
        self.ey1 = self.y1

        self.ex2 = self.x2
        self.ey2 = self.y2

        # Before EWM reduction, full width is effective.

        self.effective_width = self.flat_width
        self.ineffective_width = 0.0

        self.be1 = self.flat_width / 2.0
        self.be2 = self.flat_width / 2.0

    # =====================================================
    # Geometry Validation
    # =====================================================

    def validate_geometry(self) -> None:

        if self.t <= 0.0:

            raise ValueError(
                f"{self.name}: plate thickness must "
                "be greater than zero."
            )

        if self.length <= 1e-12:

            raise ValueError(
                f"{self.name}: plate length must "
                "be greater than zero."
            )

        if self.flat_width < 0.0:

            raise ValueError(
                f"{self.name}: flat width cannot be negative."
            )

    # =====================================================
    # Reset Stress Results
    # =====================================================

    def reset_stress(self) -> None:

        self.sigma1 = 0.0
        self.sigma2 = 0.0

        self.psi = 1.0

    # =====================================================
    # Reset EWM Results
    # =====================================================

    def reset_ewm(self) -> None:
        """
        Reset Effective Width Method results without
        changing the original plate geometry.
        """

        self.k = 0.0

        self.Fcr = 0.0
        self.lambda_p = 0.0

        self.rho = 1.0

        self.effective_width = self.flat_width
        self.ineffective_width = 0.0

        self.be1 = self.flat_width / 2.0
        self.be2 = self.flat_width / 2.0

        self.Is = 0.0
        self.Ia = 0.0

        self.stiffener_ratio = 0.0
        self.stiffener_ok = False

        self.ex1 = self.x1
        self.ey1 = self.y1

        self.ex2 = self.x2
        self.ey2 = self.y2

        self.aisi_section = ""

        self.analysis_complete = False
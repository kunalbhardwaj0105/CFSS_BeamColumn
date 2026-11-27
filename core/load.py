"""
load.py

Stores the applied member loads.

Internal units:
    Force  : N
    Moment : N-mm

Current section stress analysis uses:
    P   - Axial force
    Mx  - Bending moment about x-axis
    My  - Bending moment about y-axis

Reserved for later analysis:
    Vx  - Shear force in x-direction
    Vy  - Shear force in y-direction
    T   - Torsional moment
"""

from dataclasses import dataclass
import math


@dataclass
class Load:

    # =====================================================
    # Axial Load
    # =====================================================

    P: float = 0.0

    # =====================================================
    # Bending Moments
    # =====================================================

    Mx: float = 0.0
    My: float = 0.0

    # =====================================================
    # Shear Forces
    # =====================================================

    Vx: float = 0.0
    Vy: float = 0.0

    # =====================================================
    # Torsion
    # =====================================================

    T: float = 0.0

    # =====================================================
    # Load Case
    # =====================================================

    case: str = "User"

    # =====================================================
    # Validation
    # =====================================================

    def validate(self) -> None:

        values = {
            "P": self.P,
            "Mx": self.Mx,
            "My": self.My,
            "Vx": self.Vx,
            "Vy": self.Vy,
            "T": self.T,
        }

        for name, value in values.items():

            if not isinstance(value, (int, float)):

                raise TypeError(
                    f"Load {name} must be numeric."
                )

            if not math.isfinite(value):

                raise ValueError(
                    f"Load {name} must be finite."
                )

        if not isinstance(self.case, str):

            raise TypeError(
                "Load case name must be a string."
            )

        if not self.case.strip():

            raise ValueError(
                "Load case name cannot be empty."
            )

    # =====================================================
    # Convenience Checks
    # =====================================================

    @property
    def has_axial(self) -> bool:

        return abs(self.P) > 1e-12

    @property
    def has_bending(self) -> bool:

        return (
            abs(self.Mx) > 1e-12
            or abs(self.My) > 1e-12
        )

    @property
    def has_shear(self) -> bool:

        return (
            abs(self.Vx) > 1e-12
            or abs(self.Vy) > 1e-12
        )

    @property
    def has_torsion(self) -> bool:

        return abs(self.T) > 1e-12
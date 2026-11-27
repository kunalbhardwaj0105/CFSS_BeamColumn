"""
material.py

Material properties for cold-formed steel.

Units:
    E, G, Fy, Fu : MPa = N/mm²
    density      : kg/m³
"""

from dataclasses import dataclass


@dataclass
class Material:

    name: str = "Grade 250"

    # Elastic modulus
    E: float = 200000.0

    # Yield strength
    Fy: float = 250.0

    # Ultimate tensile strength
    Fu: float = 410.0

    # Poisson's ratio
    nu: float = 0.30

    # Density
    density: float = 7850.0

    # =====================================================
    # Shear Modulus
    # =====================================================

    @property
    def G(self) -> float:

        return self.E / (
            2.0 * (1.0 + self.nu)
        )

    # =====================================================
    # Validation
    # =====================================================

    def validate(self) -> None:

        if not self.name.strip():
            raise ValueError(
                "Material name cannot be empty."
            )

        if self.E <= 0.0:
            raise ValueError(
                "Elastic modulus E must be greater than zero."
            )

        if self.Fy <= 0.0:
            raise ValueError(
                "Yield strength Fy must be greater than zero."
            )

        if self.Fu <= 0.0:
            raise ValueError(
                "Ultimate strength Fu must be greater than zero."
            )

        if self.Fu < self.Fy:
            raise ValueError(
                "Ultimate strength Fu cannot be less than Fy."
            )

        if not 0.0 <= self.nu < 0.5:
            raise ValueError(
                "Poisson's ratio must satisfy 0 <= nu < 0.5."
            )

        if self.density <= 0.0:
            raise ValueError(
                "Density must be greater than zero."
            )
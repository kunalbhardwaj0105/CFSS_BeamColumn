"""
Effective Section Strength Utilities

Computes

- Effective Radius of Gyration
- Effective Elastic Section Modulus
"""

import math


# ---------------------------------------------------------
# Effective Radius of Gyration
# ---------------------------------------------------------

def effective_radius(section):

    if section.effective.area <= 0:
        return

    section.effective.rx = math.sqrt(

        section.effective.Ix /

        section.effective.area

    )

    section.effective.ry = math.sqrt(

        section.effective.Iy /

        section.effective.area

    )


# ---------------------------------------------------------
# Effective Elastic Section Modulus
# ---------------------------------------------------------

def effective_section_modulus(section):

    # Distance from effective centroid
    # to extreme fibres

    top = section.h - section.effective.cy

    bottom = section.effective.cy

    right = section.b - section.effective.cx

    left = section.effective.cx

    # Prevent divide by zero

    if top <= 0 or bottom <= 0:
        section.effective.Sx = 0.0
    else:

        section.effective.Sx = min(

            section.effective.Ix / top,

            section.effective.Ix / bottom

        )

    if left <= 0 or right <= 0:
        section.effective.Sy = 0.0
    else:

        section.effective.Sy = min(

            section.effective.Iy / left,

            section.effective.Iy / right

        )
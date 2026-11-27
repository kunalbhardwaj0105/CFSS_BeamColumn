"""
Gross Section Strength Utilities

Computes

- Radius of Gyration
- Elastic Section Modulus
"""

import math


# ---------------------------------------------------------
# Radius of Gyration
# ---------------------------------------------------------

def radius_of_gyration(section):

    if section.gross.area <= 0:
        return

    section.gross.rx = math.sqrt(

        section.gross.Ix /

        section.gross.area

    )

    section.gross.ry = math.sqrt(

        section.gross.Iy /

        section.gross.area

    )


# ---------------------------------------------------------
# Elastic Section Modulus
# ---------------------------------------------------------

def section_modulus(section):

    # Distance to extreme fibres

    top = section.h - section.gross.cy

    bottom = section.gross.cy

    right = section.b - section.gross.cx

    left = section.gross.cx

    # Avoid divide-by-zero

    section.gross.Sx = min(

        section.gross.Ix / top,

        section.gross.Ix / bottom

    )

    section.gross.Sy = min(

        section.gross.Iy / left,

        section.gross.Iy / right

    )
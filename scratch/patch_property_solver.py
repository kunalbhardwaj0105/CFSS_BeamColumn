with open("core/property_solver.py", "r", encoding="utf-8") as f:
    text = f.read()

target = """    def calculate_area(self):

        area = 0.0

        for plate in self.plates:

            area += self.plate_area(
                plate
            )

        if area <= self.TOL:

            raise ValueError(
                f"{self.section.name}: calculated "
                "section area is zero."
            )

        self.result.area = area"""

replacement = """    def calculate_area(self):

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

        self.result.area = area"""

text_norm = text.replace("\r\n", "\n")
target_norm = target.replace("\r\n", "\n")
replacement_norm = replacement.replace("\r\n", "\n")

if target_norm in text_norm:
    text_norm = text_norm.replace(target_norm, replacement_norm)
    with open("core/property_solver.py", "w", encoding="utf-8") as f:
        f.write(text_norm)
    print("core/property_solver.py patched successfully!")
else:
    print("Target not found in core/property_solver.py!")


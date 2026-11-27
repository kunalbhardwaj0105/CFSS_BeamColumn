from copy import deepcopy


class EffectiveSectionGenerator:

    def __init__(self, section):

        self.section = section

    def generate(self):

        effective = deepcopy(self.section)

        effective.plates.clear()

        for plate in self.section.plates:

            p = deepcopy(plate)

            effective.plates.append(p)

        return effective
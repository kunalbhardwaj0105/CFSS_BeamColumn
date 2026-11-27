class PlateClassifier:

    def __init__(self, section):

        self.section = section

    def classify(self):

        for plate in self.section.plates:

            if plate.plate_type == "WEB":

                # Supported by flanges on both sides
                plate.support = "STIFFENED"

                plate.k = 4.0

            elif plate.plate_type == "FLANGE":

                # One edge connected to web
                # Other edge stiffened by lip
                plate.support = "EDGE_STIFFENED"

                # Temporary value
                plate.k = 4.0

            elif plate.plate_type == "LIP":

                # One free edge
                plate.support = "UNSTIFFENED"

                plate.k = 0.43
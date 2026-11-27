"""
main.py

Cold-Formed Steel Beam-Column Analysis

Main program workflow:
    1. Read section data from Excel
    2. Create material
    3. Create load
    4. Create section
    5. Run analysis pipeline
    6. Display console report
    7. Store results for Excel report
    8. Export all successful analyses to Excel

Internal Units:
    Length  = mm
    Force   = N
    Stress  = MPa
    Moment  = N-mm
"""

import os
import subprocess
import pandas as pd

from core.material import Material
from core.load import Load
from core.section import CSection
from core.analysis_pipeline import AnalysisPipeline
from core.report import ReportGenerator
from core.excel_report import ExcelReportGenerator


# ==========================================================
# FILE PATHS
# ==========================================================

INPUT_FILE = "data/input.xlsx"

OUTPUT_FILE = "output/analysis_results.xlsx"


# ==========================================================
# PROGRAM HEADER
# ==========================================================

print()
print("=" * 80)
print("COLD-FORMED STEEL BEAM-COLUMN ANALYSIS")
print("=" * 80)


# ==========================================================
# READ INPUT EXCEL FILE
# ==========================================================

try:
    df = pd.read_excel(
        INPUT_FILE
    )

except PermissionError:
    # If Excel currently has INPUT_FILE open and locked, copy to a temp file and read
    temp_input = os.path.join(os.path.dirname(INPUT_FILE), "_temp_input_read.xlsx")
    subprocess.run(
        ["powershell", "-Command", f"Copy-Item -Path '{INPUT_FILE}' -Destination '{temp_input}' -Force"],
        capture_output=True
    )
    if os.path.exists(temp_input):
        df = pd.read_excel(temp_input)
        try:
            os.remove(temp_input)
        except Exception:
            pass
    else:
        raise PermissionError(
            f"Permission denied accessing '{INPUT_FILE}'. Please close Excel if it is open."
        )

except FileNotFoundError:

    raise FileNotFoundError(
        f"Input file not found:\n"
        f"{INPUT_FILE}"
    )

except Exception as error:

    raise RuntimeError(
        f"Unable to read input Excel file:\n"
        f"{error}"
    )


# ==========================================================
# REQUIRED INPUT COLUMNS
# ==========================================================

required_columns = [

    "Section",

    "Height",
    "Width",
    "Thickness",
    "Lip",
    "Length",

    "P",
    "Mx",
    "My",
]


# ==========================================================
# CHECK MISSING COLUMNS
# ==========================================================

missing_columns = [

    column

    for column in required_columns

    if column not in df.columns
]


if missing_columns:

    raise ValueError(

        "Input Excel file is missing "
        "the following required columns:\n"

        f"{missing_columns}"
    )


# ==========================================================
# CHECK INPUT DATA
# ==========================================================

if df.empty:

    raise ValueError(
        "Input Excel file contains no section data."
    )
# Prepend Program_Benchmark dynamically reading inputs from Excel Format workbook
prog_candidates = [
    "Excel Format/2iteration each (version 1).xlsx",
    "Excel Format/Program.xlsx",
]
prog_path = next((p for p in prog_candidates if os.path.exists(p)), prog_candidates[0])
prog_b = 64.79
prog_h = 174.94
prog_c = 17.965
prog_t = 1.52
prog_fy = 447.8
prog_P = 1.0
prog_E = 195706.0
prog_nu = 0.3
prog_r = 4.2
prog_L = 1000.2
if os.path.exists(prog_path):
    try:
        import openpyxl
        wb_prog_in = openpyxl.load_workbook(prog_path, data_only=True)
        ws_p1 = wb_prog_in["Sheet1"]
        prog_b = float(ws_p1["B2"].value) if ws_p1["B2"].value is not None else prog_b
        prog_h = float(ws_p1["B3"].value) if ws_p1["B3"].value is not None else prog_h
        prog_c = float(ws_p1["B4"].value) if ws_p1["B4"].value is not None else prog_c
        prog_t = float(ws_p1["B5"].value) if ws_p1["B5"].value is not None else prog_t
        prog_fy = float(ws_p1["B6"].value) if ws_p1["B6"].value is not None else prog_fy
        prog_P = float(ws_p1["B7"].value) if ws_p1["B7"].value is not None else prog_P
        prog_E = float(ws_p1["B8"].value) if ws_p1["B8"].value is not None else prog_E
        prog_nu = float(ws_p1["B9"].value) if ws_p1["B9"].value is not None else prog_nu
        prog_r = float(ws_p1["B13"].value) if ws_p1["B13"].value is not None else prog_r
        prog_L = float(ws_p1["B14"].value) if ws_p1["B14"].value is not None else prog_L
    except Exception:
        pass

benchmark_row = pd.DataFrame([{
    "Section": "Program_Benchmark",
    "Height": prog_h,
    "Width": prog_b,
    "Thickness": prog_t,
    "Lip": prog_c,
    "Radius": prog_r,
    "Length": prog_L,
    "P": prog_P,
    "Mx": 0.0,
    "My": 0.0,
    "Fy": prog_fy,
    "E": prog_E,
    "nu": prog_nu,
    "Fu": 410.0
}])
df = df.dropna(subset=["Section"])
if "Program_Benchmark" not in df["Section"].values:
    df = pd.concat([benchmark_row, df], ignore_index=True)



# ==========================================================
# CREATE EXCEL REPORT GENERATOR
# ==========================================================
#
# Results from each successfully analysed section will
# first be stored inside this object.
#
# At the end of the program they will all be written into:
#
# output/analysis_results.xlsx
#
# ==========================================================

excel_report = ExcelReportGenerator(
    OUTPUT_FILE
)


# ==========================================================
# ANALYSIS COUNTERS
# ==========================================================

total_sections = len(df)

successful_analyses = 0

failed_analyses = 0


def safe_float(val, default=0.0):
    if pd.isna(val):
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


# ==========================================================
# ANALYSE EACH SECTION
# ==========================================================

for index, row in df.iterrows():

    # ------------------------------------------------------
    # SECTION NAME
    # ------------------------------------------------------

    section_name = str(
        row["Section"]
    )

    print()
    print("=" * 80)
    print(
        f"RUNNING ANALYSIS : {section_name}"
    )
    print("=" * 80)

    try:

        # ==================================================
        # MATERIAL
        # ==================================================

        fy_val = safe_float(row.get("Fy", row.get("fy", row.get("Yield", 0.0))), 0.0)
        E_val = safe_float(row.get("E", row.get("e", row.get("Modulus", 0.0))), 0.0)
        Fu_val = safe_float(row.get("Fu", row.get("fu", 0.0)), 0.0)
        nu_val = safe_float(row.get("nu", row.get("Nu", row.get("v", 0.30))), 0.30)

        # Default if not specified in row
        if fy_val <= 0.0:
            fy_val = prog_fy
            E_val = prog_E
            Fu_val = 410.0
            mat_name = f"Program.xlsx Material (Fy={fy_val:.1f})"
        else:
            E_val = prog_E if E_val <= 0.0 else E_val
            Fu_val = fy_val * 1.2 if Fu_val <= 0.0 else Fu_val
            mat_name = f"Paper Material (Fy={fy_val:.1f})"

        material = Material(
            name=mat_name,
            Fy=fy_val,
            Fu=Fu_val,
            E=E_val,
            nu=nu_val,
        )

        # ==================================================
        # APPLIED LOADS
        # ==================================================

        load = Load(

            P=safe_float(
                row["P"], 0.0
            ),

            Mx=safe_float(
                row["Mx"], 0.0
            ),

            My=safe_float(
                row["My"], 0.0
            ),
        )

        # ==================================================
        # CREATE SECTION
        # ==================================================

        section = CSection(

            name=section_name,

            h=safe_float(
                row["Height"]
            ),

            b=safe_float(
                row["Width"]
            ),

            t=safe_float(
                row["Thickness"]
            ),

            lip=safe_float(
                row["Lip"], 0.0
            ),

            length=safe_float(
                row["Length"]
            ),

            material=material,

            load=load,

            r_i=safe_float(
                row.get("Radius", row.get("r_i", row.get("Corner_Radius", row.get("R", 0.0)))), 0.0
            ),
        )

        if section.r_i > 0.1:
            print(f"Corner Model : Rounded Corners Pipeline (r_i = {section.r_i:.2f} mm)")
        else:
            section.r_i = 0.0
            print("Corner Model : Sharp Corners Pipeline (r_i = 0.0 mm)")

        # ==================================================
        # VALIDATE SECTION INPUT
        # ==================================================

        if hasattr(
            section,
            "validate"
        ):

            section.validate()

        # ==================================================
        # RUN COMPLETE ANALYSIS
        # ==================================================

        pipeline = AnalysisPipeline(
            section
        )

        pipeline.run()

        # ==================================================
        # CONSOLE REPORT
        # ==================================================

        report = ReportGenerator(
            section
        )

        report.console()

        # ==================================================
        # ADD RESULTS TO EXCEL REPORT
        # ==================================================
        #
        # IMPORTANT:
        # We add the section only AFTER the analysis
        # has completed successfully.
        #
        # ==================================================

        excel_report.add_section(
            section
        )



        # ==================================================
        # SUCCESS
        # ==================================================

        successful_analyses += 1

        print()
        print("-" * 80)
        print(
            f"ANALYSIS SUCCESSFUL : {section_name}"
        )
        print("-" * 80)

    # ======================================================
    # ANALYSIS ERROR
    # ======================================================

    except Exception as error:

        failed_analyses += 1

        print()
        print("-" * 80)
        print(
            f"ANALYSIS FAILED : {section_name}"
        )
        print("-" * 80)

        print(
            f"{type(error).__name__}: {error}"
        )

        print("-" * 80)


# ==========================================================
# SAVE EXCEL REPORT
# ==========================================================
#
# Save only when at least one section completed successfully.
#
# save() is intentionally OUTSIDE the section loop so that
# all sections are written into one workbook.
#
# ==========================================================

if successful_analyses > 0:

    try:

        excel_report.save()

    except PermissionError:

        fallback_file = "output/analysis_results_updated.xlsx"

        print()
        print("=" * 80)
        print(f"NOTICE: {OUTPUT_FILE} is currently open.")
        print(f"Saving transposed Excel report to: {fallback_file}")
        print("=" * 80)

        try:
            excel_report.output_file = fallback_file
            excel_report.save()
            OUTPUT_FILE = fallback_file
        except Exception as error:
            print(f"{type(error).__name__}: {error}")
            print("=" * 80)

    except Exception as error:

        print()
        print("=" * 80)
        print("EXCEL EXPORT FAILED")
        print("=" * 80)

        print(
            f"{type(error).__name__}: {error}"
        )

        print("=" * 80)

else:

    print()
    print("=" * 80)
    print("EXCEL REPORT NOT GENERATED")
    print("=" * 80)

    print(
        "No section completed the analysis successfully."
    )

    print("=" * 80)


# ==========================================================
# ANALYSIS SUMMARY
# ==========================================================

print()
print("=" * 80)
print("ANALYSIS SUMMARY")
print("=" * 80)

print(
    f"Total sections       : {total_sections}"
)

print(
    f"Successful analyses  : {successful_analyses}"
)

print(
    f"Failed analyses      : {failed_analyses}"
)

print("=" * 80)


# ==========================================================
# FINAL STATUS
# ==========================================================

if failed_analyses == 0:

    print(
        "ALL SECTIONS ANALYSED SUCCESSFULLY"
    )

else:

    print(
        "ANALYSIS COMPLETED WITH ERRORS"
    )

print("=" * 80)


# ==========================================================
# EXCEL OUTPUT LOCATION
# ==========================================================

if successful_analyses > 0:

    print()
    print(
        f"Excel Results : {OUTPUT_FILE}"
    )

print()
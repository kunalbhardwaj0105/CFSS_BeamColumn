# SPEC.md — Project Specification

> **Status**: `FINALIZED`

## Vision
Build a modern web application backed by the existing Eurocode 3 (`EN 1993-1-1`, `EN 1993-1-3`, `EN 1993-1-5`) Cold-Formed Steel Beam-Column Analysis Python pipeline (`AnalysisPipeline`). Users enter C-section dimensions, member length, loads, and material properties through an interactive web form and receive all calculated section properties, effective C-section dimensions and CAD diagrams after each buckling mode (Gross, Local, Distortional), and downloadable Excel (`.xlsx`) and image/PDF reports.

## Goals
1. **Pipeline Finalization & Refinements**: Incorporate the user's remaining 2–3 calculation/pipeline adjustments and expose `AnalysisPipeline` cleanly as a reusable, thread-safe Python service without breaking CLI parity with `2iteration each (version 1).xlsx`.
2. **FastAPI Backend Integration**: Build a FastAPI REST API wrapping `AnalysisPipeline`, `section_plotter`, and `ExcelReportGenerator` to return structured JSON results, in-memory CAD diagrams, and downloadable `.xlsx` workbooks.
3. **Interactive Web Frontend**: Provide a clean, responsive HTML/CSS/JS frontend with a single-section input form (`h`, `b`, `c`, `t`, `r1`, `L`, `P`, `Mx`, `My`, `Fy`, `E`, `nu`, `Fu`), organized output tables matching `output/analysis_results.xlsx`, effective C-section dimensions per buckling mode, embedded CAD diagrams, and one-click Excel/PNG/PDF downloads.

## Non-Goals (Out of Scope)
- User authentication, accounts, or multi-tenant cloud database storage.
- Batch `.xlsx` upload UI in v1.0 (CLI `main.py` continues to handle batch `data/input.xlsx` runs).
- Modifying core Eurocode methodology away from `2iteration each (version 1).xlsx` unless explicitly requested in Phase 1.

## Users
Structural engineers, researchers, and students analyzing cold-formed steel lipped/unlipped C-section beam-columns who want instant browser-based calculations, visual effective-width/buckling-mode diagrams, and Excel-compatible reports without running Python scripts manually.

## Constraints
- **Backend Stack**: Python + FastAPI (integrating existing `core/` modules, `pandas`, `openpyxl`, `matplotlib`, `numpy`).
- **Frontend Stack**: Clean HTML/CSS/Vanilla JS served by FastAPI (no heavy build toolchain required).
- **Numerical Parity**: Web outputs must match `output/analysis_results.xlsx` and `2iteration each (version 1).xlsx` (`Sheet1` & `Sheet2`) to full precision.
- **Environment**: Windows PowerShell; headless `matplotlib` (`Agg` backend) for concurrent-safe in-memory diagram generation.

## Success Criteria
- [ ] User's remaining 2–3 pipeline refinements are implemented and verified against the Excel benchmark.
- [ ] FastAPI server starts cleanly and `/api/analyze` returns all 5 property groups, effective dimensions per buckling mode (Gross, Local Iter 1–3, Distortional), and `Ned` matching `analysis_results.xlsx`.
- [ ] Web UI displays interactive tables, Gross/Local/Distortional CAD diagrams, and working `.xlsx` / PNG / PDF downloads for any valid C-section input.

# ROADMAP.md

> **Current Phase**: Phase 4 (Verification & Polish)
> **Milestone**: v1.0

## Must-Haves (from SPEC)
- [x] ~~Remaining 2–3 pipeline refinements~~ (deferred by user)
- [x] FastAPI backend wrapping `AnalysisPipeline`, `section_plotter`, and `ExcelReportGenerator`
- [x] Interactive HTML/CSS/JS web UI with input form, all calculated properties, buckling-mode effective dimensions, CAD diagrams, and `.xlsx`/PNG/PDF downloads
- [x] 100% numerical parity with `2iteration each (version 1).xlsx` and `output/analysis_results.xlsx`

## Phases

### Phase 1: Pipeline Refinements & Service Layer
**Status**: ✅ Complete
**Objective**: Apply the user's remaining 2–3 pipeline/calculation changes, create `requirements.txt`, and expose a clean, reusable Python service returning structured results (all properties + effective dimensions after Gross, Local, and Distortional buckling).
**Requirements**: REQ-01 (deferred), REQ-02

### Phase 2: FastAPI REST Backend & Export Endpoints
**Status**: ✅ Complete
**Objective**: Build the FastAPI application with `/api/analyze`, in-memory CAD diagram endpoints (Summary & Iterations PNG), and downloadable `.xlsx` report generation matching `output/analysis_results.xlsx`.
**Requirements**: REQ-03, REQ-04

### Phase 3: Interactive Web Frontend
**Status**: ✅ Complete
**Objective**: Create the responsive HTML/CSS/JS frontend featuring the single-section input form, grouped output tables, buckling-mode effective dimensions breakdown, embedded CAD diagrams, and `.xlsx`/PNG/PDF download controls.
**Requirements**: REQ-05, REQ-06

### Phase 4: Verification, Testing & Polish
**Status**: ✅ Complete
**Objective**: Add automated pytest verification for the solver and API, verify 100% numerical parity with `2iteration each (version 1).xlsx`, and test the full web UI in the browser.
**Requirements**: REQ-07

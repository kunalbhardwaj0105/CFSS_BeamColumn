# REQUIREMENTS.md

| ID | Requirement | Source | Status |
|----|-------------|--------|--------|
| REQ-01 | Incorporate user's remaining 2–3 calculation/pipeline refinements while preserving 100% parity with `2iteration each (version 1).xlsx` | SPEC Goal 1 | Deferred (awaiting user details) |
| REQ-02 | Add `requirements.txt` and decouple `AnalysisPipeline` from stdout/disk side effects so it can be called cleanly from a web API | SPEC Goal 1 | Complete |
| REQ-03 | Implement FastAPI backend (`POST /api/analyze`) accepting C-section geometry (`h`, `b`, `c`, `t`, `r1`, `L`), loads (`P`, `Mx`, `My`), and material (`Fy`, `E`, `nu`, `Fu`) and returning all calculated properties + effective dimensions per buckling mode | SPEC Goal 2 | Complete |
| REQ-04 | Implement FastAPI endpoints for in-memory CAD diagrams (Gross, Local, Distortional summary + 5-panel iterations) and downloadable `.xlsx` report matching `output/analysis_results.xlsx` | SPEC Goal 2 | Complete |
| REQ-05 | Build responsive HTML/CSS/JS frontend with single-section input form, preset loader, validation, and grouped results tables matching `Section Results` | SPEC Goal 3 | Complete |
| REQ-06 | Display effective C-section dimensions (`beff_f`, `beff_w`, `beff_l`, `Ceff`, `t_red`, centroids) after each buckling mode alongside CAD diagrams and Excel/PNG/PDF download buttons | SPEC Goal 3 | Complete |
| REQ-07 | Verify end-to-end numerical parity between web UI, `main.py` CLI, and `2iteration each (version 1).xlsx`, and add automated tests | Success Criteria | Complete |

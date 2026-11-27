# DECISIONS.md — Architecture Decision Records

| ID | Date | Decision | Rationale |
|----|------|----------|-----------|
| ADR-01 | 2026-11-27 | Use FastAPI + vanilla HTML/CSS/JS | Keeps the entire stack in Python alongside `core/`, requires no Node build step, and serves REST JSON + binary PNG/XLSX streams cleanly. |
| ADR-02 | 2026-11-27 | Keep `AnalysisPipeline` & `2iteration each (version 1).xlsx` as single source of truth | Ensures 100% numerical parity between CLI Excel reports and web UI results. |

## Phase 1 Decisions

**Date:** 2026-11-27

### Scope
- **Defer 2–3 calculation refinements**: Proceed with the current validated pipeline logic (100% parity with `2iteration each (version 1).xlsx`) for Phase 1; apply the user's 2–3 calculation changes later when provided.
- **Create `requirements.txt`**: Pin/list all runtime and web dependencies (`numpy`, `pandas`, `openpyxl`, `matplotlib`, `pypdf`, `fastapi`, `uvicorn[standard]`, `pydantic`).
- **Expose API-ready Python service layer**: Build `core/service.py` wrapping `AnalysisPipeline`, `section_plotter`, and `ExcelReportGenerator` without modifying existing `main.py` CLI behavior.

### Approach
- **Chose**: Facade/service module (`core/service.py`) that constructs `Material`, `Load`, `CSection`, runs `AnalysisPipeline(sec).run(quiet=True)`, and extracts structured JSON-serializable dicts (all 5 property groups + effective dimensions after Gross, Local Iter 1–3, and Distortional buckling) plus in-memory PNG/XLSX byte streams.
- **Reason**: Keeps `core/` solver math untouched while giving FastAPI a clean, fast, stateless, and thread-safe interface.

### Constraints
- `matplotlib` must use the headless `Agg` backend when rendering in-memory diagrams from web requests.
- Service outputs must maintain 100% numerical parity with `output/analysis_results.xlsx` (`Section Results`).

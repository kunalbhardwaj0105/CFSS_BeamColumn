# DECISIONS.md — Architecture Decision Records

| ID | Date | Decision | Rationale |
|----|------|----------|-----------|
| ADR-01 | 2026-11-27 | Use FastAPI + vanilla HTML/CSS/JS | Keeps the entire stack in Python alongside `core/`, requires no Node build step, and serves REST JSON + binary PNG/XLSX streams cleanly. |
| ADR-02 | 2026-11-27 | Keep `AnalysisPipeline` & `2iteration each (version 1).xlsx` as single source of truth | Ensures 100% numerical parity between CLI Excel reports and web UI results. |

"""
web/app.py

FastAPI application for the CFSS Beam-Column analysis web interface.
Endpoints:
  POST /api/analyze        – Run full analysis, return JSON results
  GET  /api/diagram/{kind} – Return PNG diagram (summary or iterations)
  GET  /api/download/xlsx  – Download in-memory .xlsx report
  GET  /                   – Serve the main web UI
"""

from __future__ import annotations

import base64
from collections import OrderedDict
import io
import os
import re
import sys
import threading
import traceback
import uuid

# Ensure project root is on sys.path so `core.*` imports work
_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.service import (
    run_section_analysis,
    render_section_diagrams_bytes,
    export_section_excel_bytes,
    export_section_pdf_bytes,
    load_preset_sections,
    build_input_template_excel_bytes,
    run_batch_excel_analysis,
)

app = FastAPI(
    title="CFSS Beam-Column Analyzer",
    description="Cold-Formed Steel Section Beam-Column Analysis per EN 1993-1-1/1-3/1-5",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Pydantic request / response models
# ---------------------------------------------------------------------------

class SectionInput(BaseModel):
    """Input geometry, loads, and material properties for a single C-section."""
    name: str = Field(default="Custom_Section", description="Section label")
    h: float = Field(..., description="Overall section height (mm)")
    b: float = Field(..., description="Flange width (mm)")
    lip: float = Field(default=0.0, ge=0, description="Lip depth (mm), 0 for unlipped channel")
    t: float = Field(..., gt=0, description="Thickness (mm)")
    r_i: float = Field(default=0.0, ge=0, description="Inner corner radius (mm)")
    L: float = Field(default=1000.0, gt=0, description="Member length (mm)")
    P: float = Field(default=1.0, description="Axial load (N)")
    Mx: float = Field(default=0.0, description="Major-axis moment (N·mm)")
    My: float = Field(default=0.0, description="Minor-axis moment (N·mm)")
    Fy: float = Field(default=447.8, gt=0, description="Yield strength (MPa)")
    E: float = Field(default=195706.0, gt=0, description="Elastic modulus (MPa)")
    nu: float = Field(default=0.3, ge=0, lt=0.5, description="Poisson's ratio")
    Fu: float = Field(default=525.4, gt=0, description="Ultimate tensile strength (MPa)")


# ---------------------------------------------------------------------------
# Bounded per-session in-memory cache for multi-user download isolation
# ---------------------------------------------------------------------------
_MAX_SESSIONS = 100
_CACHE_LOCK = threading.Lock()
_single_sessions: OrderedDict[str, object] = OrderedDict()
_batch_sessions: OrderedDict[str, bytes] = OrderedDict()


def _put_session(store: OrderedDict, key: str, value: object) -> None:
    with _CACHE_LOCK:
        store[key] = value
        store.move_to_end(key)
        while len(store) > _MAX_SESSIONS:
            store.popitem(last=False)


def _get_session(store: OrderedDict, sid: str | None):
    with _CACHE_LOCK:
        if sid:
            val = store.get(sid)
            if val is not None:
                store.move_to_end(sid)
            return val
        if store:
            last_key = next(reversed(store))
            return store[last_key]
        return None


# ---------------------------------------------------------------------------
# API endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health")
async def health():
    """Health check endpoint for cloud deployment platforms."""
    return {"status": "ok"}


@app.get("/api/presets")
async def get_presets():
    """Return C-section presets loaded from data/input.xlsx."""
    try:
        return {"presets": load_preset_sections()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load presets: {e}")


@app.post("/api/analyze")
async def analyze(inp: SectionInput):
    """Run the full CFS beam-column analysis and return structured results."""
    try:
        section, result = run_section_analysis(
            h=inp.h,
            b=inp.b,
            lip=inp.lip,
            t=inp.t,
            r_i=inp.r_i,
            length=inp.L,
            P=inp.P,
            Mx=inp.Mx,
            My=inp.My,
            Fy=inp.Fy,
            E=inp.E,
            nu=inp.nu,
            Fu=inp.Fu,
            name=inp.name,
        )
        analysis_id = uuid.uuid4().hex[:12]
        _put_session(_single_sessions, analysis_id, section)
        result["analysis_id"] = analysis_id

        # Also generate diagrams as base64 for embedding directly in JSON
        diagrams = render_section_diagrams_bytes(section)
        result["diagrams"] = {
            "summary_png_b64": base64.b64encode(diagrams["summary_png"]).decode(),
            "iterations_png_b64": base64.b64encode(diagrams["iterations_png"]).decode(),
        }
        return result

    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Analysis failed: {e}")


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name or "section")).strip("_")
    return cleaned or "section"


@app.get("/api/diagram/{kind}")
async def get_diagram(
    kind: str,
    sid: str | None = Query(default=None),
    inline: bool = Query(default=False),
):
    """Return a PNG diagram: 'summary' or 'iterations'."""
    section = _get_session(_single_sessions, sid)
    if section is None:
        raise HTTPException(status_code=404, detail="No analysis found for this session. Submit inputs first.")
    if kind not in ("summary", "iterations"):
        raise HTTPException(status_code=400, detail="kind must be 'summary' or 'iterations'.")
    try:
        diagrams = render_section_diagrams_bytes(section)
        key = f"{kind}_png"
        disp = "inline" if inline else "attachment"
        fname = f"{_safe_filename(section.name)}_{kind}.png"
        return StreamingResponse(
            io.BytesIO(diagrams[key]),
            media_type="image/png",
            headers={"Content-Disposition": f'{disp}; filename="{fname}"'},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/download/xlsx")
async def download_xlsx(sid: str | None = Query(default=None)):
    """Generate and download the full Excel report for the requested analysis session."""
    section = _get_session(_single_sessions, sid)
    if section is None:
        raise HTTPException(status_code=404, detail="No analysis found for this session. Submit inputs first.")
    try:
        xlsx_bytes = export_section_excel_bytes(section)
        fname = f"{_safe_filename(section.name)}_report.xlsx"
        return StreamingResponse(
            io.BytesIO(xlsx_bytes),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="{fname}"'
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/download/pdf")
async def download_pdf(
    sid: str | None = Query(default=None),
    inline: bool = Query(default=False),
):
    """Generate and download/preview the multi-page PDF report for the requested analysis session."""
    section = _get_session(_single_sessions, sid)
    if section is None:
        raise HTTPException(status_code=404, detail="No analysis found for this session. Submit inputs first.")
    try:
        pdf_bytes = export_section_pdf_bytes(section)
        disp = "inline" if inline else "attachment"
        fname = f"{_safe_filename(section.name)}_report.pdf"
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'{disp}; filename="{fname}"'
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/template/xlsx")
async def download_input_template():
    """Download the standardized .xlsx input template with columns in exact order."""
    try:
        tpl_bytes = build_input_template_excel_bytes()
        return StreamingResponse(
            io.BytesIO(tpl_bytes),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=cfss_input_template.xlsx"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze-batch")
async def analyze_batch(request: Request):
    """Accept raw .xlsx bytes, run batch analysis across all rows, cache output workbook."""
    try:
        xlsx_bytes = await request.body()
        summary, out_bytes = run_batch_excel_analysis(xlsx_bytes)
        batch_id = uuid.uuid4().hex[:12]
        _put_session(_batch_sessions, batch_id, out_bytes)
        summary["batch_id"] = batch_id
        return summary
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Batch analysis failed: {e}")


@app.get("/api/download/batch-xlsx")
async def download_batch_xlsx(sid: str | None = Query(default=None)):
    """Download the multi-section .xlsx report from the requested batch Excel run."""
    batch_bytes = _get_session(_batch_sessions, sid)
    if batch_bytes is None:
        raise HTTPException(status_code=404, detail="No batch analysis found for this session. Upload an .xlsx file first.")
    return StreamingResponse(
        io.BytesIO(batch_bytes),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=cfss_batch_results.xlsx"},
    )


# ---------------------------------------------------------------------------
# Serve the static frontend
# ---------------------------------------------------------------------------

_static_dir = os.path.join(os.path.dirname(__file__), "static")

@app.get("/", response_class=HTMLResponse)
async def serve_index():
    """Serve the main index.html."""
    index_path = os.path.join(_static_dir, "index.html")
    if not os.path.isfile(index_path):
        raise HTTPException(status_code=404, detail="index.html not found in web/static/")
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


# Mount static files for CSS, JS, etc.
if os.path.isdir(_static_dir):
    app.mount("/static", StaticFiles(directory=_static_dir), name="static")

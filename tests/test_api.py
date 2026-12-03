"""
tests/test_api.py

Integration tests for the FastAPI web application (web/app.py).
Uses httpx.AsyncClient with ASGI transport — no live server needed.
"""

import io
import json

import httpx
import openpyxl
import pytest

from web.app import app

BENCHMARK_INPUT = {
    "name": "Benchmark_C175",
    "h": 174.94,
    "b": 64.79,
    "lip": 17.965,
    "t": 1.52,
    "r_i": 4.2,
    "L": 1000.2,
    "P": 1.0,
    "Mx": 0.0,
    "My": 0.0,
    "Fy": 447.8,
    "E": 195706.0,
    "nu": 0.3,
    "Fu": 525.4,
}


@pytest.fixture
def client():
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://test")


@pytest.mark.anyio
async def test_analyze_benchmark(client):
    """POST /api/analyze returns correct benchmark values."""
    r = await client.post("/api/analyze", json=BENCHMARK_INPUT)
    assert r.status_code == 200
    data = r.json()

    assert data["section_name"] == "Benchmark_C175"

    s = data["summary"]
    assert s["Ag"] == pytest.approx(487.4001, abs=1e-3)
    assert s["Aeff"] == pytest.approx(231.6394, abs=1e-3)
    assert s["NbRd_kN"] == pytest.approx(91.4949, abs=1e-3)
    assert s["Ned_kN"] == pytest.approx(84.2484, abs=1e-2)
    assert s["distortional_status"] == "Distortional Buckling Occurs"

    assert len(data["groups"]) == 5
    assert "diagrams" in data
    assert "summary_png_b64" in data["diagrams"]
    assert "iterations_png_b64" in data["diagrams"]

    modes = data["buckling_modes"]
    assert list(modes.keys()) == [
        "gross", "local_iter1", "local_iter2", "local_iter3", "distortional"
    ]

    # Confirm JSON-safe
    json.dumps(data, allow_nan=False)


@pytest.mark.anyio
async def test_analyze_invalid_input(client):
    """POST with invalid geometry returns 422."""
    bad = {**BENCHMARK_INPUT, "t": 0.0}
    r = await client.post("/api/analyze", json=bad)
    assert r.status_code == 422


@pytest.mark.anyio
async def test_download_xlsx(client):
    """Run analysis then download .xlsx — verify it's a valid workbook."""
    # First analyze
    r1 = await client.post("/api/analyze", json=BENCHMARK_INPUT)
    assert r1.status_code == 200

    # Then download
    r2 = await client.get("/api/download/xlsx")
    assert r2.status_code == 200
    assert "spreadsheetml" in r2.headers.get("content-type", "")
    wb = openpyxl.load_workbook(io.BytesIO(r2.content), data_only=True)
    assert "Section Results" in wb.sheetnames


@pytest.mark.anyio
async def test_diagram_endpoints(client):
    """Run analysis then fetch summary and iterations PNGs."""
    r1 = await client.post("/api/analyze", json=BENCHMARK_INPUT)
    assert r1.status_code == 200

    for kind in ("summary", "iterations"):
        r = await client.get(f"/api/diagram/{kind}")
        assert r.status_code == 200
        assert r.content[:8] == b"\x89PNG\r\n\x1a\n"


@pytest.mark.anyio
async def test_diagram_before_analysis(client):
    """Diagram endpoint returns 404 when no analysis has been run."""
    import web.app as wa
    wa._single_sessions.clear()
    r = await client.get("/api/diagram/summary")
    assert r.status_code == 404


@pytest.mark.anyio
async def test_health_endpoint(client):
    """GET /api/health returns 200 ok for cloud health checks."""
    r = await client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


@pytest.mark.anyio
async def test_multi_user_isolation(client):
    """Two concurrent users get isolated sid tokens and downloads don't overwrite."""
    user_a = {**BENCHMARK_INPUT, "name": "User_A_Section"}
    user_b = {**BENCHMARK_INPUT, "name": "User_B_Section", "h": 150.0, "b": 60.0, "lip": 0.0, "r_i": 0.0}

    ra = await client.post("/api/analyze", json=user_a)
    rb = await client.post("/api/analyze", json=user_b)
    assert ra.status_code == 200 and rb.status_code == 200

    sid_a = ra.json()["analysis_id"]
    sid_b = rb.json()["analysis_id"]
    assert sid_a != sid_b

    dl_a = await client.get(f"/api/download/xlsx?sid={sid_a}")
    dl_b = await client.get(f"/api/download/xlsx?sid={sid_b}")
    assert dl_a.status_code == 200 and dl_b.status_code == 200
    assert "User_A_Section_report.xlsx" in dl_a.headers.get("content-disposition", "")
    assert "User_B_Section_report.xlsx" in dl_b.headers.get("content-disposition", "")


@pytest.mark.anyio
async def test_index_page(client):
    """GET / returns the HTML frontend."""
    r = await client.get("/")
    assert r.status_code == 200
    assert "CFSS Beam-Column" in r.text
    assert "Cad Diagrams" in r.text
    assert "downloadPdf()" in r.text


@pytest.mark.anyio
async def test_get_presets(client):
    """GET /api/presets returns preset sections including Program_Benchmark."""
    r = await client.get("/api/presets")
    assert r.status_code == 200
    data = r.json()
    presets = data["presets"]
    assert len(presets) >= 1
    first = presets[0]
    for key in ("name", "h", "b", "lip", "t", "r_i", "L", "P", "Mx", "My", "Fy", "E", "nu", "Fu"):
        assert key in first


@pytest.mark.anyio
async def test_download_pdf(client):
    """Run analysis then download & inline-preview PDF — verify valid multi-page PDF via pypdf."""
    from pypdf import PdfReader

    r1 = await client.post("/api/analyze", json=BENCHMARK_INPUT)
    assert r1.status_code == 200
    sid = r1.json()["analysis_id"]

    r2 = await client.get(f"/api/download/pdf?sid={sid}")
    assert r2.status_code == 200
    assert r2.headers.get("content-type", "").startswith("application/pdf")
    assert "attachment;" in r2.headers.get("content-disposition", "")
    assert r2.content[:5] == b"%PDF-"
    assert len(r2.content) > 10000

    reader = PdfReader(io.BytesIO(r2.content))
    assert len(reader.pages) >= 4
    page1_text = reader.pages[0].extract_text() or ""
    assert "CFSS Beam-Column Analysis Report" in page1_text

    r3 = await client.get(f"/api/download/pdf?sid={sid}&inline=true")
    assert r3.status_code == 200
    assert "inline;" in r3.headers.get("content-disposition", "")


@pytest.mark.anyio
async def test_batch_excel_pipeline(client):
    """Download input template, upload it to /api/analyze-batch, and download output .xlsx."""
    r_tpl = await client.get("/api/template/xlsx")
    assert r_tpl.status_code == 200
    assert r_tpl.content[:2] == b"PK"

    r_batch = await client.post(
        "/api/analyze-batch",
        content=r_tpl.content,
        headers={"Content-Type": "application/octet-stream"},
    )
    assert r_batch.status_code == 200
    bdata = r_batch.json()
    assert bdata["total"] == 2
    assert bdata["succeeded"] == 2
    assert bdata["failed"] == 0
    assert bdata["rows"][0]["summary"]["Ag"] == pytest.approx(487.4001, abs=1e-3)

    r_dl = await client.get("/api/download/batch-xlsx")
    assert r_dl.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(r_dl.content), data_only=True)
    assert "Section Results" in wb.sheetnames
    assert "Section Diagrams" in wb.sheetnames

"""
Unit and Excel benchmark parity tests for core/service.py.
"""

import io
import json
import math
import os

import openpyxl
import pytest

from core.service import (
    export_section_excel_bytes,
    render_section_diagrams_bytes,
    run_section_analysis,
)


def _run_benchmark():
    """Run the 2iteration each (version 1).xlsx benchmark section."""
    return run_section_analysis(
        h=174.94,
        b=64.79,
        lip=17.965,
        t=1.52,
        r_i=4.2,
        length=1000.2,
        P=1.0,
        Mx=0.0,
        My=0.0,
        Fy=447.8,
        E=195706.0,
        nu=0.3,
        Fu=525.4,
        name="Benchmark_C175",
    )


def test_benchmark_parity_with_excel():
    """Verify full numerical parity against 2iteration each (version 1).xlsx."""
    section, data = _run_benchmark()

    assert section.analysis_complete is True
    assert data["section_name"] == "Benchmark_C175"

    summary = data["summary"]
    assert summary["Ag"] == pytest.approx(487.4001, abs=1e-3)
    assert summary["Aeff"] == pytest.approx(231.6394, abs=1e-3)
    assert summary["NbRd_kN"] == pytest.approx(91.4949, abs=1e-3)
    assert summary["Ned_kN"] == pytest.approx(84.2484, abs=1e-2)
    assert summary["distortional_status"] == "Distortional Buckling Occurs"

    assert len(data["groups"]) == 5
    for group in data["groups"]:
        assert group["title"]
        assert len(group["items"]) > 0

    modes = data["buckling_modes"]
    assert list(modes.keys()) == [
        "gross",
        "local_iter1",
        "local_iter2",
        "local_iter3",
        "distortional",
    ]
    assert modes["gross"]["Ag"] == pytest.approx(487.4001, abs=1e-3)
    assert modes["local_iter1"]["Aeff"] == pytest.approx(276.8884, abs=1e-3)
    assert modes["local_iter2"]["Aeff"] == pytest.approx(257.0388, abs=1e-3)
    assert modes["local_iter3"]["Aeff"] == pytest.approx(250.0789, abs=1e-3)
    assert modes["distortional"]["Aeff"] == pytest.approx(231.6394, abs=1e-3)
    assert modes["distortional"]["Ceff"] == pytest.approx(14.3384, abs=1e-3)
    assert modes["distortional"]["t_red"] == pytest.approx(0.9252, abs=1e-3)

    # Confirm strict JSON serializability with zero NaN/Inf values
    dumped = json.dumps(data, allow_nan=False)
    assert len(dumped) > 0


def test_unlipped_channel_no_distortional():
    """Plain unlipped channel (lip=0.0) must skip distortional buckling."""
    _, data = run_section_analysis(
        h=150.0,
        b=60.0,
        lip=0.0,
        t=1.5,
        r_i=0.0,
        length=1000.0,
        P=1.0,
        Fy=350.0,
        E=200000.0,
        nu=0.3,
        Fu=450.0,
        name="Plain_Channel",
    )

    assert data["summary"]["distortional_status"] == "No Distortional Buckling"
    assert data["buckling_modes"]["distortional"]["status"] == "No Distortional Buckling"
    assert data["buckling_modes"]["distortional"]["Ceff"] == 0.0
    assert data["buckling_modes"]["distortional"]["Aeff"] == pytest.approx(
        data["buckling_modes"]["local_iter3"]["Aeff"], abs=1e-6
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"t": 0.0},
        {"t": -1.5},
        {"h": 1.5, "t": 1.5},
        {"h": 1.0, "t": 1.5},
        {"b": 1.5, "t": 1.5},
        {"length": 0.0},
        {"E": 0.0},
        {"E": -200000.0},
        {"Fy": 0.0},
        {"nu": 0.5},
        {"nu": -0.1},
        {"r_i": -1.0},
        {"lip": -2.0},
        {"h": math.nan},
    ],
)
def test_invalid_geometry_raises_value_error(overrides):
    """Invalid geometry, material, or non-finite inputs must raise ValueError."""
    params = dict(
        h=150.0,
        b=60.0,
        lip=15.0,
        t=1.5,
        r_i=2.0,
        length=1000.0,
        P=1.0,
        Fy=350.0,
        E=200000.0,
        nu=0.3,
        Fu=450.0,
        name="Invalid_Test",
    )
    params.update(overrides)
    with pytest.raises(ValueError):
        run_section_analysis(**params)


def test_diagram_and_excel_exports():
    """Verify PNG diagrams and in-memory XLSX workbook generation without output/ writes."""
    output_dir = "output"
    before_files = set(os.listdir(output_dir)) if os.path.isdir(output_dir) else set()

    section, _ = _run_benchmark()

    diagrams = render_section_diagrams_bytes(section)
    assert set(diagrams.keys()) == {"summary_png", "iterations_png"}
    assert diagrams["summary_png"].startswith(b"\x89PNG\r\n\x1a\n")
    assert diagrams["iterations_png"].startswith(b"\x89PNG\r\n\x1a\n")
    assert len(diagrams["summary_png"]) > 10000
    assert len(diagrams["iterations_png"]) > 10000

    xlsx_bytes = export_section_excel_bytes(section)
    assert xlsx_bytes[:2] == b"PK"

    wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=True)
    assert "Section Results" in wb.sheetnames
    assert "Excel Benchmark Match" not in wb.sheetnames
    assert "Section Diagrams" in wb.sheetnames

    ws_results = wb["Section Results"]
    assert ws_results.freeze_panes == "B2"

    aeff_cell_value = None
    for row in ws_results.iter_rows(min_col=1, max_col=2, values_only=True):
        label, val = row
        if isinstance(label, str) and "Final Effective Area, Aeff" in label:
            aeff_cell_value = val
            break
    assert aeff_cell_value is not None
    assert float(aeff_cell_value) == pytest.approx(231.6394, abs=1e-4)

    ws_diagrams = wb["Section Diagrams"]
    assert len(ws_diagrams._images) == 2

    after_files = set(os.listdir(output_dir)) if os.path.isdir(output_dir) else set()
    assert after_files == before_files

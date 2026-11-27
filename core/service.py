"""
service.py

Stateless, API-ready Python service layer wrapping AnalysisPipeline,
section_plotter, and ExcelReportGenerator for single C-section analysis.
"""

from __future__ import annotations

import math
import os
import tempfile
from typing import Any

from core.analysis_pipeline import AnalysisPipeline
from core.excel_report import ExcelReportGenerator
from core.load import Load
from core.material import Material
from core.section import CSection
from core.section_plotter import plot_c_section_iterations, plot_c_section_summary


def _require_finite_float(value: Any, field_name: str) -> float:
    """Convert numeric input to a finite float or raise ValueError."""
    if isinstance(value, bool):
        raise ValueError(f"{field_name} must be a finite number, not bool.")
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a valid number.") from exc
    if not math.isfinite(num):
        raise ValueError(f"{field_name} must be finite (not NaN or Inf).")
    return num


def _clean_json_value(value: Any) -> float | str:
    """Normalize a property value into a JSON-safe float or string (no NaN/Inf)."""
    if value is None:
        return "N/A"
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, str):
        return value
    if hasattr(value, "item") and not isinstance(value, (bytes, bytearray)):
        value = value.item()
    if isinstance(value, (int, float)):
        num = float(value)
        return num if math.isfinite(num) else "N/A"
    return str(value)


def _validate_inputs(
    h: float,
    b: float,
    lip: float,
    t: float,
    r_i: float,
    length: float,
    P: float,
    Mx: float,
    My: float,
    Fy: float,
    E: float,
    nu: float,
    Fu: float,
    name: str,
) -> dict[str, Any]:
    """Validate raw section, load, and material inputs and return normalized values."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Section name must be a non-empty string.")

    h_val = _require_finite_float(h, "h")
    b_val = _require_finite_float(b, "b")
    lip_val = _require_finite_float(lip, "lip")
    t_val = _require_finite_float(t, "t")
    r_i_val = _require_finite_float(r_i, "r_i")
    length_val = _require_finite_float(length, "length")
    p_val = _require_finite_float(P, "P")
    mx_val = _require_finite_float(Mx, "Mx")
    my_val = _require_finite_float(My, "My")
    fy_val = _require_finite_float(Fy, "Fy")
    e_val = _require_finite_float(E, "E")
    nu_val = _require_finite_float(nu, "nu")
    fu_val = _require_finite_float(Fu, "Fu")

    if t_val <= 0.0:
        raise ValueError("Thickness t must be greater than zero.")
    if h_val <= t_val:
        raise ValueError("Section height h must be greater than thickness t.")
    if b_val <= t_val:
        raise ValueError("Flange width b must be greater than thickness t.")
    if lip_val < 0.0:
        raise ValueError("Lip depth lip cannot be negative.")
    if lip_val > 0.0 and lip_val <= t_val / 2.0:
        raise ValueError("Lip depth must be greater than t / 2 when lip > 0.")
    if r_i_val < 0.0:
        raise ValueError("Inner corner radius r_i cannot be negative.")
    if length_val <= 0.0:
        raise ValueError("Member length must be greater than zero.")
    if e_val <= 0.0:
        raise ValueError("Elastic modulus E must be greater than zero.")
    if fy_val <= 0.0:
        raise ValueError("Yield strength Fy must be greater than zero.")
    if fu_val <= 0.0:
        raise ValueError("Ultimate strength Fu must be greater than zero.")
    if not (0.0 <= nu_val < 0.5):
        raise ValueError("Poisson's ratio nu must satisfy 0 <= nu < 0.5.")

    return {
        "name": name.strip(),
        "h": h_val,
        "b": b_val,
        "lip": lip_val,
        "t": t_val,
        "r_i": r_i_val,
        "length": length_val,
        "P": p_val,
        "Mx": mx_val,
        "My": my_val,
        "Fy": fy_val,
        "E": e_val,
        "nu": nu_val,
        "Fu": fu_val,
    }


def _extract_groups(section: CSection) -> list[dict[str, Any]]:
    """Extract all 5 property groups from ExcelReportGenerator into JSON-safe dicts."""
    report_gen = ExcelReportGenerator()
    report_gen.add_section(section)

    groups_out: list[dict[str, Any]] = []
    for group_title, props in report_gen.get_groups():
        items = []
        for prop_name, getter in props:
            try:
                raw_val = getter(section)
            except Exception:
                raw_val = "N/A"
            items.append(
                {
                    "label": prop_name,
                    "value": _clean_json_value(raw_val),
                    "starred": prop_name.startswith("★"),
                }
            )
        groups_out.append({"title": group_title, "items": items})
    return groups_out


def _extract_buckling_modes(section: CSection) -> dict[str, dict[str, Any]]:
    """Extract explicit effective C-section dimensions and centroids per buckling stage."""
    eff = section.effective
    bk = section.buckling
    gr = section.gross

    h = float(section.h)
    b = float(section.b)
    lip = float(section.lip)
    t = float(section.t)
    r_i = float(getattr(section, "r_i", 0.0))

    rm = max(0.0, r_i - t / 2.0)
    b_flange = max(0.0, b - (2.0 * r_i + t))
    b_web = max(0.0, h - (2.0 * r_i + t))
    b_lip = max(0.0, lip - (r_i * (1.0 - 0.707107) + t / 2.0)) if lip > 0.0 else 0.0

    beff_f3 = _clean_json_value(getattr(eff, "_beff_f3", 0.0))
    beff_w3 = _clean_json_value(getattr(eff, "_beff_w3", 0.0))
    beff_l3 = _clean_json_value(getattr(eff, "_beff_l3", 0.0))

    return {
        "gross": {
            "h": _clean_json_value(h),
            "b": _clean_json_value(b),
            "lip": _clean_json_value(lip),
            "t": _clean_json_value(t),
            "r_i": _clean_json_value(r_i),
            "b_flange": _clean_json_value(b_flange),
            "b_web": _clean_json_value(b_web),
            "b_lip": _clean_json_value(b_lip),
            "Rm": _clean_json_value(rm),
            "Ag": _clean_json_value(getattr(eff, "_Ag_sheet1", gr.area)),
            "cx": _clean_json_value(getattr(eff, "_cx_gross_sheet1", gr.cx)),
            "cy": _clean_json_value(getattr(eff, "_cy_gross_sheet1", gr.cy)),
        },
        "local_iter1": {
            "beff_f": _clean_json_value(getattr(eff, "_beff_f1", 0.0)),
            "beff_w": _clean_json_value(getattr(eff, "_beff_w1", 0.0)),
            "beff_l": _clean_json_value(getattr(eff, "_beff_l1", 0.0)),
            "Aeff": _clean_json_value(getattr(eff, "_Aeff_1", 0.0)),
            "cx": _clean_json_value(getattr(eff, "_cx_1", 0.0)),
            "en_x": _clean_json_value(getattr(eff, "_en_1", 0.0)),
        },
        "local_iter2": {
            "beff_f": _clean_json_value(getattr(eff, "_beff_f2", 0.0)),
            "beff_w": _clean_json_value(getattr(eff, "_beff_w2", 0.0)),
            "beff_l": _clean_json_value(getattr(eff, "_beff_l2", 0.0)),
            "be1": _clean_json_value(getattr(eff, "_be1_2", 0.0)),
            "be2": _clean_json_value(getattr(eff, "_be2_2", 0.0)),
            "Aeff": _clean_json_value(getattr(eff, "_Aeff_2", 0.0)),
            "cx": _clean_json_value(getattr(eff, "_cx_2", 0.0)),
            "en_x": _clean_json_value(getattr(eff, "_en_2", 0.0)),
            "psi": _clean_json_value(getattr(eff, "_psi_2", 1.0)),
            "k": _clean_json_value(getattr(eff, "_k_2", 4.0)),
        },
        "local_iter3": {
            "beff_f": beff_f3,
            "beff_w": beff_w3,
            "beff_l": beff_l3,
            "be1": _clean_json_value(getattr(eff, "_be1_3", 0.0)),
            "be2": _clean_json_value(getattr(eff, "_be2_3", 0.0)),
            "Aeff": _clean_json_value(getattr(eff, "_Aeff_3", eff.area)),
            "cx": _clean_json_value(getattr(eff, "_cx_3", eff.cx)),
            "en_x": _clean_json_value(getattr(eff, "_en_3", eff.en_x)),
            "psi": _clean_json_value(getattr(eff, "_psi_3", 1.0)),
            "k": _clean_json_value(getattr(eff, "_k_3", 4.0)),
        },
        "distortional": {
            "Ceff": _clean_json_value(getattr(bk, "Ceff", 0.0)),
            "As": _clean_json_value(getattr(bk, "As_stiffener", 0.0)),
            "As_red": _clean_json_value(getattr(bk, "As_red", 0.0)),
            "t_red": _clean_json_value(getattr(bk, "t_red", t)),
            "beff_f": beff_f3,
            "beff_w": beff_w3,
            "beff_l": beff_l3,
            "Aeff": _clean_json_value(getattr(bk, "Aeff_distortional", eff.area)),
            "eff_cent": _clean_json_value(getattr(bk, "eff_cent_distortional", eff.cx)),
            "en_dist": _clean_json_value(getattr(bk, "en_distortional", eff.en_x)),
            "status": str(getattr(bk, "distortional_status", "")),
        },
    }


def run_section_analysis(
    h: float,
    b: float,
    lip: float,
    t: float,
    r_i: float = 0.0,
    length: float = 1000.0,
    P: float = 1.0,
    Mx: float = 0.0,
    My: float = 0.0,
    Fy: float = 447.8,
    E: float = 195706.0,
    nu: float = 0.3,
    Fu: float = 525.4,
    name: str = "Custom_Section",
) -> tuple[CSection, dict[str, Any]]:
    """
    Validate inputs, run AnalysisPipeline quietly, and return (section, result_dict).
    """
    clean = _validate_inputs(
        h=h,
        b=b,
        lip=lip,
        t=t,
        r_i=r_i,
        length=length,
        P=P,
        Mx=Mx,
        My=My,
        Fy=Fy,
        E=E,
        nu=nu,
        Fu=Fu,
        name=name,
    )

    material = Material(
        name=f"Material (Fy={clean['Fy']:.1f})",
        E=clean["E"],
        Fy=clean["Fy"],
        Fu=clean["Fu"],
        nu=clean["nu"],
    )
    load = Load(
        P=clean["P"],
        Mx=clean["Mx"],
        My=clean["My"],
    )
    load.validate()

    section = CSection(
        name=clean["name"],
        h=clean["h"],
        b=clean["b"],
        t=clean["t"],
        lip=clean["lip"],
        length=clean["length"],
        material=material,
        load=load,
        r_i=clean["r_i"],
    )
    section.validate()

    AnalysisPipeline(section).run(quiet=True)

    eff = section.effective
    bk = section.buckling
    gr = section.gross

    result: dict[str, Any] = {
        "section_name": section.name,
        "inputs": clean,
        "groups": _extract_groups(section),
        "summary": {
            "Ag": _clean_json_value(getattr(eff, "_Ag_sheet1", gr.area)),
            "Aeff": _clean_json_value(getattr(bk, "Aeff_distortional", eff.area)),
            "NbRd_kN": _clean_json_value(float(bk.NbRd) / 1000.0),
            "MbRd_kNm": _clean_json_value(float(bk.MbRd) / 1e6),
            "Ned_kN": _clean_json_value(float(bk.Ned_global) / 1000.0),
            "Ncr_min_N": _clean_json_value(bk.Ncr_min),
            "chi_global": _clean_json_value(bk.chi_global),
            "chi_lt": _clean_json_value(bk.chi_lt),
            "distortional_status": str(getattr(bk, "distortional_status", "")),
        },
        "buckling_modes": _extract_buckling_modes(section),
    }
    return section, result


def render_section_diagrams_bytes(section: CSection) -> dict[str, bytes]:
    """Render 3-stage summary and 5-panel iteration PNG diagrams in memory."""
    if section is None:
        raise ValueError("Section cannot be None.")

    buf_summary = plot_c_section_summary(section, output_target=None)
    buf_iterations = plot_c_section_iterations(section, output_target=None)
    try:
        summary_png = buf_summary.getvalue()
        iterations_png = buf_iterations.getvalue()
    finally:
        buf_summary.close()
        buf_iterations.close()

    return {
        "summary_png": summary_png,
        "iterations_png": iterations_png,
    }


def export_section_excel_bytes(section: CSection) -> bytes:
    """
    Generate an in-memory .xlsx workbook matching ExcelReportGenerator without
    writing any files into output/.
    """
    if section is None:
        raise ValueError("Section cannot be None.")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = os.path.join(tmpdir, "section_report.xlsx")
        generator = ExcelReportGenerator(output_file=tmp_path)
        generator.add_section(section)
        generator.save()
        with open(tmp_path, "rb") as fh:
            return fh.read()

"""
service.py

Stateless, API-ready Python service layer wrapping AnalysisPipeline,
section_plotter, and ExcelReportGenerator for single C-section analysis.
"""

from __future__ import annotations

import io
import math
import os
import tempfile
from typing import Any

import pandas as pd
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
import matplotlib.image as mpimg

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


def load_preset_sections(input_excel_path: str = "data/input.xlsx") -> list[dict[str, Any]]:
    """
    Load C-section presets from data/input.xlsx using the same column/default
    conventions as main.py, prepending Program_Benchmark if not present.
    """
    presets: list[dict[str, Any]] = [
        {
            "name": "Program_Benchmark (C175x65x18)",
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
    ]

    if not os.path.isfile(input_excel_path):
        return presets

    df = pd.read_excel(input_excel_path)
    if df.empty or "Section" not in df.columns:
        return presets

    df = df.dropna(subset=["Section"])

    def _safe_float(val: Any, default: float = 0.0) -> float:
        if val is None or pd.isna(val):
            return default
        try:
            num = float(val)
            return num if math.isfinite(num) else default
        except (TypeError, ValueError):
            return default

    for _, row in df.iterrows():
        sec_name = str(row["Section"]).strip()
        if not sec_name or sec_name == "Program_Benchmark":
            continue

        fy_val = _safe_float(row.get("Fy", row.get("fy", row.get("Yield", 0.0))), 0.0)
        e_val = _safe_float(row.get("E", row.get("e", row.get("Modulus", 0.0))), 0.0)
        fu_val = _safe_float(row.get("Fu", row.get("fu", 0.0)), 0.0)
        nu_val = _safe_float(row.get("nu", row.get("Nu", row.get("v", 0.30))), 0.30)

        if fy_val <= 0.0:
            fy_val = 447.8
            e_val = 195706.0
            fu_val = 525.4
        else:
            e_val = 195706.0 if e_val <= 0.0 else e_val
            fu_val = fy_val * 1.2 if fu_val <= 0.0 else fu_val

        r_val = _safe_float(
            row.get("Radius", row.get("r_i", row.get("Corner_Radius", row.get("R", 0.0)))),
            0.0,
        )
        if r_val <= 0.1:
            r_val = 0.0

        presets.append(
            {
                "name": sec_name,
                "h": _safe_float(row.get("Height"), 150.0),
                "b": _safe_float(row.get("Width"), 60.0),
                "lip": _safe_float(row.get("Lip"), 0.0),
                "t": _safe_float(row.get("Thickness"), 1.5),
                "r_i": r_val,
                "L": _safe_float(row.get("Length"), 1000.0),
                "P": _safe_float(row.get("P"), 1.0),
                "Mx": _safe_float(row.get("Mx"), 0.0),
                "My": _safe_float(row.get("My"), 0.0),
                "Fy": fy_val,
                "E": e_val,
                "nu": nu_val,
                "Fu": fu_val,
            }
        )

    return presets


def _fmt_pdf_val(val: Any) -> str:
    """Format a scalar value cleanly for PDF tables."""
    if isinstance(val, (int, float)):
        return f"{val:.4f}"
    return str(val)


def _clean_pdf_text(text: Any) -> str:
    """Normalize text for crisp PDF rendering without missing-glyph boxes."""
    s = str(text)
    return (
        s.replace("★", "*")
        .replace("→", "->")
        .replace("—", "-")
        .replace("·", "*")
        .replace("²", "^2")
        .replace("³", "^3")
        .replace("⁴", "^4")
        .replace("⁶", "^6")
        .strip()
    )


def export_section_pdf_bytes(section: CSection) -> bytes:
    """
    Generate a clean, multi-page A4/landscape PDF engineering report in memory
    with structured tables, alternating row shading, and embedded CAD diagrams.
    """
    if section is None:
        raise ValueError("Section cannot be None.")

    from matplotlib.backends.backend_pdf import FigureCanvasPdf
    import matplotlib.patches as mpatches

    eff = section.effective
    bk = section.buckling
    gr = section.gross
    groups = _extract_groups(section)
    modes = _extract_buckling_modes(section)
    diagrams = render_section_diagrams_bytes(section)

    pdf_buf = io.BytesIO()
    with PdfPages(pdf_buf) as pdf:
        # ------------------------------------------------------------------
        # Page 1: Header Banner, Inputs, Key Resistances & Buckling Modes
        # ------------------------------------------------------------------
        fig1 = Figure(figsize=(8.27, 11.69), dpi=150)
        FigureCanvasPdf(fig1)
        ax1 = fig1.add_axes([0.05, 0.04, 0.90, 0.92])
        ax1.set_xlim(0, 1)
        ax1.set_ylim(0, 1)
        ax1.axis("off")

        # Top Banner
        ax1.add_patch(mpatches.Rectangle((0.0, 0.92), 1.0, 0.075, facecolor="#181c24", edgecolor="none"))
        ax1.add_patch(mpatches.Rectangle((0.0, 0.916), 1.0, 0.004, facecolor="#d97706", edgecolor="none"))
        ax1.text(0.025, 0.968, "CFSS Beam-Column Analysis Report", fontsize=15, fontweight="bold", color="#ffffff", va="top")
        ax1.text(
            0.025,
            0.938,
            _clean_pdf_text(f"Section: {section.name}   |   Standard: EN 1993-1-1 / 1-3 / 1-5"),
            fontsize=9.5,
            color="#d1d5db",
            va="top",
        )

        y = 0.895
        # Section Inputs Box
        ax1.add_patch(mpatches.Rectangle((0.0, y - 0.105), 1.0, 0.105, facecolor="#f8fafc", edgecolor="#cbd5e1", lw=0.8))
        ax1.text(0.02, y - 0.012, "INPUT PARAMETERS", fontsize=9, fontweight="bold", color="#0f766e", va="top")
        input_rows = [
            f"Geometry (mm):  h = {section.h:.2f}   b = {section.b:.2f}   c = {section.lip:.3f}   t = {section.t:.2f}   r_i = {getattr(section, 'r_i', 0.0):.2f}   L = {section.length:.2f}",
            f"Material:       Fy = {section.material.Fy:.2f} MPa   E = {section.material.E:.1f} MPa   nu = {section.material.nu:.2f}   Fu = {section.material.Fu:.2f} MPa",
            f"Applied Loads:  P = {section.load.P:.2f} N   Mx = {section.load.Mx:.2f} N*mm   My = {section.load.My:.2f} N*mm",
        ]
        for idx, line in enumerate(input_rows):
            ax1.text(0.02, y - 0.036 - idx * 0.022, line, fontsize=8.0, family="monospace", color="#1e293b", va="top")
        y -= 0.125

        # Key Summary Cards (2 rows of 3 boxes)
        ax1.text(0.0, y, "KEY CAPACITY & BUCKLING SUMMARY", fontsize=9.5, fontweight="bold", color="#181c24", va="top")
        y -= 0.022
        cards = [
            ("Gross Area, Ag", f"{_fmt_pdf_val(getattr(eff, '_Ag_sheet1', gr.area))} mm^2"),
            ("Final Effective Area, Aeff", f"{_fmt_pdf_val(getattr(bk, 'Aeff_distortional', eff.area))} mm^2"),
            ("Compression Res., Nb,Rd", f"{_fmt_pdf_val(float(bk.NbRd) / 1000.0)} kN"),
            ("Design Load, Ned", f"{_fmt_pdf_val(float(bk.Ned_global) / 1000.0)} kN"),
            ("Bending Res., Mb,Rd", f"{_fmt_pdf_val(float(bk.MbRd) / 1e6)} kN*m"),
            ("Distortional Status", _clean_pdf_text(getattr(bk, "distortional_status", ""))),
        ]
        cw, ch = 0.32, 0.052
        for idx, (lbl, val) in enumerate(cards):
            col = idx % 3
            row = idx // 3
            cx0 = col * 0.34
            cy0 = y - row * (ch + 0.012) - ch
            ax1.add_patch(mpatches.Rectangle((cx0, cy0), cw, ch, facecolor="#ffffff", edgecolor="#d1d5e0", lw=0.8))
            ax1.add_patch(mpatches.Rectangle((cx0, cy0 + ch - 0.005), cw, 0.005, facecolor="#d97706", edgecolor="none"))
            ax1.text(cx0 + 0.012, cy0 + ch - 0.012, lbl, fontsize=7.5, color="#64748b", va="top")
            ax1.text(cx0 + 0.012, cy0 + 0.012, val, fontsize=8.8, fontweight="bold", family="monospace", color="#0f766e", va="bottom")

        y -= 2 * (ch + 0.012) + 0.020
        ax1.text(0.0, y, "EFFECTIVE DIMENSIONS AFTER EACH BUCKLING MODE", fontsize=9.5, fontweight="bold", color="#181c24", va="top")
        y -= 0.022

        mode_titles = {
            "gross": "1. Gross Section",
            "local_iter1": "2. Local Buckling - Iteration 1",
            "local_iter2": "3. Local Buckling - Iteration 2",
            "local_iter3": "4. Local Buckling - Iteration 3",
            "distortional": "5. Distortional Buckling",
        }
        for key, title in mode_titles.items():
            m = modes[key]
            ax1.add_patch(mpatches.Rectangle((0.0, y - 0.021), 1.0, 0.021, facecolor="#181c24", edgecolor="none"))
            ax1.text(0.015, y - 0.0105, title, fontsize=8.2, fontweight="bold", color="#f59e0b", va="center")
            y -= 0.025
            pairs = [f"{k}: {_fmt_pdf_val(v)}" for k, v in m.items()]
            for i in range(0, len(pairs), 3):
                row_txt = "   |   ".join(pairs[i : i + 3])
                ax1.text(0.015, y, _clean_pdf_text(row_txt), fontsize=7.6, family="monospace", color="#1e293b", va="top")
                y -= 0.018
            y -= 0.008

        ax1.text(0.5, 0.005, "Page 1", fontsize=8, color="#94a3b8", ha="center", va="bottom")
        pdf.savefig(fig1)

        # ------------------------------------------------------------------
        # Pages 2+: All 5 Property Groups (Clean Table Formatting)
        # ------------------------------------------------------------------
        page_num = 2

        def _new_prop_page(pnum: int):
            fp = Figure(figsize=(8.27, 11.69), dpi=150)
            FigureCanvasPdf(fp)
            ap = fp.add_axes([0.05, 0.04, 0.90, 0.92])
            ap.set_xlim(0, 1)
            ap.set_ylim(0, 1)
            ap.axis("off")
            ap.add_patch(mpatches.Rectangle((0.0, 0.955), 1.0, 0.04, facecolor="#181c24", edgecolor="none"))
            ap.text(0.02, 0.975, _clean_pdf_text(f"Calculated Section Properties - {section.name}"), fontsize=11, fontweight="bold", color="#ffffff", va="center")
            ap.text(0.5, 0.005, f"Page {pnum}", fontsize=8, color="#94a3b8", ha="center", va="bottom")
            return fp, ap, 0.935

        fig_p, ax_p, yp = _new_prop_page(page_num)

        for g in groups:
            if yp < 0.14:
                pdf.savefig(fig_p)
                page_num += 1
                fig_p, ax_p, yp = _new_prop_page(page_num)

            ax_p.add_patch(mpatches.Rectangle((0.0, yp - 0.024), 1.0, 0.024, facecolor="#0f766e", edgecolor="none"))
            ax_p.text(0.015, yp - 0.012, _clean_pdf_text(g["title"]), fontsize=8.8, fontweight="bold", color="#ffffff", va="center")
            yp -= 0.026

            for r_idx, item in enumerate(g["items"]):
                if yp < 0.05:
                    pdf.savefig(fig_p)
                    page_num += 1
                    fig_p, ax_p, yp = _new_prop_page(page_num)

                row_h = 0.0185
                bg = "#f0fdfa" if item["starred"] else ("#f8fafc" if r_idx % 2 == 0 else "#ffffff")
                ax_p.add_patch(mpatches.Rectangle((0.0, yp - row_h), 1.0, row_h, facecolor=bg, edgecolor="#e2e8f0", lw=0.4))
                color = "#0f766e" if item["starred"] else "#1e293b"
                ax_p.text(0.015, yp - row_h / 2.0, _clean_pdf_text(item["label"]), fontsize=7.6, color=color, va="center")
                ax_p.text(0.985, yp - row_h / 2.0, _clean_pdf_text(_fmt_pdf_val(item["value"])), fontsize=7.6, family="monospace", fontweight="bold", color=color, ha="right", va="center")
                yp -= row_h
            yp -= 0.014

        pdf.savefig(fig_p)

        # ------------------------------------------------------------------
        # Final Pages: Embedded Summary & Iteration CAD Diagrams
        # ------------------------------------------------------------------
        for title, png_bytes in [
            ("3-Stage Summary Diagram (Gross -> Local -> Distortional)", diagrams["summary_png"]),
            ("5-Panel Buckling Iteration Progression", diagrams["iterations_png"]),
        ]:
            page_num += 1
            img = mpimg.imread(io.BytesIO(png_bytes), format="png")
            fig_d = Figure(figsize=(11.69, 8.27), dpi=150)
            FigureCanvasPdf(fig_d)
            fig_d.suptitle(_clean_pdf_text(f"{section.name} - {title}"), fontsize=12, fontweight="bold", color="#181c24", y=0.96)
            ax_d = fig_d.add_axes([0.03, 0.05, 0.94, 0.87])
            ax_d.imshow(img)
            ax_d.axis("off")
            fig_d.text(0.5, 0.015, f"Page {page_num}", fontsize=8, color="#94a3b8", ha="center")
            pdf.savefig(fig_d)

    return pdf_buf.getvalue()


BATCH_INPUT_COLUMNS = [
    "Section",
    "Height",
    "Width",
    "Thickness",
    "Lip",
    "Radius",
    "Length",
    "P",
    "Mx",
    "My",
    "Fy",
    "E",
    "nu",
    "Fu",
]

BATCH_REQUIRED_COLUMNS = [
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


def build_input_template_excel_bytes() -> bytes:
    """
    Generate a clean .xlsx input template with columns in the exact order
    expected by main.py and the batch analyzer, including two sample rows.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Input_Sections"

    header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=11)

    for col_idx, col_name in enumerate(BATCH_INPUT_COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.column_dimensions[openpyxl.utils.get_column_letter(col_idx)].width = 14

    ws.column_dimensions["A"].width = 22

    sample_rows = [
        ["Benchmark_C175", 174.94, 64.79, 1.52, 17.965, 4.2, 1000.2, 1.0, 0.0, 0.0, 447.8, 195706.0, 0.3, 525.4],
        ["Sample_C150x60x15", 150.0, 60.0, 1.5, 15.0, 2.0, 1000.0, 1.0, 0.0, 0.0, 350.0, 200000.0, 0.3, 450.0],
    ]
    for r_idx, row_vals in enumerate(sample_rows, start=2):
        for c_idx, val in enumerate(row_vals, start=1):
            ws.cell(row=r_idx, column=c_idx, value=val)

    ws.freeze_panes = "B2"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def run_batch_excel_analysis(xlsx_bytes: bytes) -> tuple[dict[str, Any], bytes]:
    """
    Parse an uploaded .xlsx input workbook, run AnalysisPipeline on each row,
    build a multi-section ExcelReportGenerator workbook in memory, and return
    (batch_summary_dict, output_xlsx_bytes).
    """
    if not xlsx_bytes:
        raise ValueError("Uploaded Excel file is empty.")

    try:
        df = pd.read_excel(io.BytesIO(xlsx_bytes))
    except Exception as exc:
        raise ValueError(f"Unable to read Excel file: {exc}") from exc

    missing = [col for col in BATCH_REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Input Excel is missing required columns: {missing}")

    df = df.dropna(subset=["Section"])
    if df.empty:
        raise ValueError("Input Excel contains no section rows.")

    def _safe_num(val: Any, default: float = 0.0) -> float:
        if val is None or pd.isna(val):
            return default
        try:
            num = float(val)
            return num if math.isfinite(num) else default
        except (TypeError, ValueError):
            return default

    rows_report: list[dict[str, Any]] = []
    succeeded = 0
    failed = 0

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = os.path.join(tmpdir, "batch_analysis_results.xlsx")
        generator = ExcelReportGenerator(output_file=tmp_path)

        for idx, (_, row) in enumerate(df.iterrows(), start=1):
            sec_name = str(row["Section"]).strip()
            fy_val = _safe_num(row.get("Fy", row.get("fy", row.get("Yield", 0.0))), 0.0)
            e_val = _safe_num(row.get("E", row.get("e", row.get("Modulus", 0.0))), 0.0)
            fu_val = _safe_num(row.get("Fu", row.get("fu", 0.0)), 0.0)
            nu_val = _safe_num(row.get("nu", row.get("Nu", row.get("v", 0.30))), 0.30)

            if fy_val <= 0.0:
                fy_val = 447.8
                e_val = 195706.0 if e_val <= 0.0 else e_val
                fu_val = 410.0 if fu_val <= 0.0 else fu_val
            else:
                e_val = 195706.0 if e_val <= 0.0 else e_val
                fu_val = fy_val * 1.2 if fu_val <= 0.0 else fu_val

            r_val = _safe_num(
                row.get("Radius", row.get("r_i", row.get("Corner_Radius", row.get("R", 0.0)))),
                0.0,
            )
            if r_val <= 0.1:
                r_val = 0.0

            inputs_dict = {
                "name": sec_name,
                "h": _safe_num(row.get("Height"), 0.0),
                "b": _safe_num(row.get("Width"), 0.0),
                "lip": _safe_num(row.get("Lip"), 0.0),
                "t": _safe_num(row.get("Thickness"), 0.0),
                "r_i": r_val,
                "L": _safe_num(row.get("Length"), 0.0),
                "P": _safe_num(row.get("P"), 0.0),
                "Mx": _safe_num(row.get("Mx"), 0.0),
                "My": _safe_num(row.get("My"), 0.0),
                "Fy": fy_val,
                "E": e_val,
                "nu": nu_val,
                "Fu": fu_val,
            }

            try:
                section, result = run_section_analysis(
                    h=inputs_dict["h"],
                    b=inputs_dict["b"],
                    lip=inputs_dict["lip"],
                    t=inputs_dict["t"],
                    r_i=inputs_dict["r_i"],
                    length=inputs_dict["L"],
                    P=inputs_dict["P"],
                    Mx=inputs_dict["Mx"],
                    My=inputs_dict["My"],
                    Fy=inputs_dict["Fy"],
                    E=inputs_dict["E"],
                    nu=inputs_dict["nu"],
                    Fu=inputs_dict["Fu"],
                    name=inputs_dict["name"],
                )
                generator.add_section(section)
                succeeded += 1
                rows_report.append(
                    {
                        "row": idx,
                        "section_name": sec_name,
                        "status": "PASS",
                        "error": "",
                        "inputs": inputs_dict,
                        "summary": result["summary"],
                    }
                )
            except Exception as exc:
                failed += 1
                rows_report.append(
                    {
                        "row": idx,
                        "section_name": sec_name,
                        "status": "FAIL",
                        "error": str(exc),
                        "inputs": inputs_dict,
                        "summary": None,
                    }
                )

        if succeeded == 0:
            raise ValueError("All sections in the uploaded Excel file failed validation/analysis.")

        generator.save()
        with open(tmp_path, "rb") as fh:
            out_bytes = fh.read()

    summary_payload = {
        "total": len(rows_report),
        "succeeded": succeeded,
        "failed": failed,
        "rows": rows_report,
    }
    return summary_payload, out_bytes

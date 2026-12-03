"""
core/section_plotter.py

Generates CAD-style cross-section diagrams for cold-formed steel lipped channels:
  1. GROSS section with outer dimensions (h, b, c, t), gross centroid cx, and Ag.
  2. LOCAL BUCKLING effective section showing removed buckled sub-regions,
     dash-dot centerlines, effective sub-widths (be1, be2, bew, bel),
     shifted centroid cx_eff, and Aeff.
  3. DISTORTIONAL BUCKLING effective section with reduced stiffener thickness tred,
     normal thickness t, distortional centroid, and Aeff_dist.

Also supports multi-iteration panel visualization (Gross -> Iter 1 -> Iter 2 -> Iter 3 -> Distortional).
"""

import os
import io
import math
import threading
import matplotlib
if matplotlib.get_backend().lower() != "agg":
    matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

_PLOT_LOCK = threading.Lock()


def draw_cad_dim_h(ax, x1, x2, y, text, offset=12, tick_len=3, text_offset=2, fontsize=8):
    """Draws a CAD-style horizontal dimension line with extension lines and 45° ticks."""
    y_dim = y + offset
    ext_gap = 1.5 if offset > 0 else -1.5
    ext_over = 2.0 if offset > 0 else -2.0
    # Extension lines
    ax.plot([x1, x1], [y + ext_gap, y_dim + ext_over], color='black', lw=0.7)
    ax.plot([x2, x2], [y + ext_gap, y_dim + ext_over], color='black', lw=0.7)
    # Dimension line
    ax.plot([x1, x2], [y_dim, y_dim], color='black', lw=0.7)
    # 45-degree ticks
    d = tick_len * 0.707
    ax.plot([x1 - d, x1 + d], [y_dim - d, y_dim + d], color='black', lw=0.8)
    ax.plot([x2 - d, x2 + d], [y_dim - d, y_dim + d], color='black', lw=0.8)
    # Centered dimension text
    va = 'bottom' if offset > 0 else 'top'
    y_text = y_dim + (text_offset if offset > 0 else -text_offset)
    ax.text((x1 + x2) / 2.0, y_text, str(text), ha='center', va=va, fontsize=fontsize, fontname='DejaVu Sans')


def draw_cad_dim_v(ax, x, y1, y2, text, offset=-12, tick_len=3, text_offset=2, fontsize=8):
    """Draws a CAD-style vertical dimension line with extension lines and 45° ticks."""
    x_dim = x + offset
    ext_gap = 1.5 if offset > 0 else -1.5
    ext_over = 2.0 if offset > 0 else -2.0
    # Extension lines
    ax.plot([x + ext_gap, x_dim + ext_over], [y1, y1], color='black', lw=0.7)
    ax.plot([x + ext_gap, x_dim + ext_over], [y2, y2], color='black', lw=0.7)
    # Dimension line
    ax.plot([x_dim, x_dim], [y1, y2], color='black', lw=0.7)
    # 45-degree ticks
    d = tick_len * 0.707
    ax.plot([x_dim - d, x_dim + d], [y1 - d, y1 + d], color='black', lw=0.8)
    ax.plot([x_dim - d, x_dim + d], [y2 - d, y2 + d], color='black', lw=0.8)
    # Text rotated vertically
    ha = 'right' if offset < 0 else 'left'
    x_text = x_dim + (-text_offset if offset < 0 else text_offset)
    ax.text(x_text, (y1 + y2) / 2.0, str(text), ha=ha, va='center', fontsize=fontsize, fontname='DejaVu Sans', rotation=90)


def draw_thickness_callout(ax, x, y, t_val, dx=12, dy=-10, fontsize=8):
    """Draws a leader arrow with thickness callout value."""
    ax.annotate(
        f"{t_val:.4g}",
        xy=(x, y), xycoords='data',
        xytext=(x + dx, y + dy), textcoords='data',
        arrowprops=dict(arrowstyle="->", color="black", lw=0.7),
        ha='left' if dx > 0 else 'right', va='center',
        fontsize=fontsize, fontname='DejaVu Sans'
    )


def draw_centroid_marker(ax, cx, cy, size=3.5):
    """Draws the standard cross-section centroid marker: circle with inscribed cross (X)."""
    circle = patches.Circle((cx, cy), radius=size, edgecolor='black', facecolor='white', lw=0.8, zorder=5)
    ax.add_patch(circle)
    d = size * 0.707
    ax.plot([cx - d, cx + d], [cy - d, cy + d], color='black', lw=0.8, zorder=6)
    ax.plot([cx - d, cx + d], [cy + d, cy - d], color='black', lw=0.8, zorder=6)


def plot_c_section_summary(section, output_target=None):
    """
    Generates the exact 3-stage CAD comparison diagram matching user specification:
      Panel 1: GROSS
      Panel 2: LOCAL BUCKLING
      Panel 3: DISTORTIONAL BUCKLING

    If output_target is None, returns an in-memory io.BytesIO buffer without writing to disk.
    If output_target is a filepath string, saves to that path.
    """
    return_buffer = False
    if output_target is None:
        return_buffer = True
        output_target = io.BytesIO()
    elif isinstance(output_target, str):
        os.makedirs(os.path.dirname(output_target) or ".", exist_ok=True)

    h = float(section.h)
    b = float(section.b)
    c = float(section.lip)
    t = float(section.t)

    eff = section.effective
    bk = section.buckling
    gr = section.gross

    # Effective sub-widths
    be1_w = getattr(eff, "_E22", (h - 2*t)/2.0)
    be2_w = be1_w
    be1_f = getattr(eff, "_be1_3", getattr(eff, "_be1_2", getattr(eff, "_E21", (b - 2*t)/2.0)))
    be2_f = getattr(eff, "_be2_3", getattr(eff, "_be2_2", getattr(eff, "_E21", (b - 2*t)/2.0)))
    be_l = getattr(bk, "Ceff", getattr(eff, "_beff_l1", c - t))
    t_red = getattr(bk, "t_red", t)

    ag_val = getattr(eff, "_Ag_sheet1", getattr(gr, "area", t * (2*b + h + 2*c - 4*t)))
    aeff_loc = getattr(eff, "_Aeff_3", getattr(eff, "area", 0.0))
    aeff_dist = getattr(bk, "Aeff_distortional", getattr(eff, "area", 0.0))

    cx_gross = getattr(eff, "_cx_gross_sheet1", getattr(gr, "cx", 0.0))
    cy_gross = getattr(eff, "_cy_gross_sheet1", h / 2.0)
    cx_loc = getattr(eff, "_cx_2", getattr(eff, "cx", cx_gross))
    cy_loc = cy_gross

    # Distortional Centroid
    A_web_d = (be1_w + be2_w) * t
    A_f1_d = 2.0 * be1_f * t
    A_f2_d = 2.0 * be2_f * t_red
    A_lip_d = 2.0 * be_l * t_red
    total_A_d = A_web_d + A_f1_d + A_f2_d + A_lip_d
    if total_A_d > 0:
        cx_dist = (A_web_d * (t/2.0) + A_f1_d * (t + be1_f/2.0) + A_f2_d * (b - be2_f/2.0) + A_lip_d * (b - t_red/2.0)) / total_A_d
    else:
        cx_dist = cx_loc
    cy_dist = cy_gross

    x_margin = max(28.0, b * 0.55)
    y_margin_top = max(32.0, h * 0.24)
    y_margin_bot = max(40.0, h * 0.28)
    xlims = (-x_margin, b + x_margin)
    ylims = (-y_margin_bot, h + y_margin_top)
    dim_x_off = max(11.0, b * 0.18)
    dim_y_top = max(10.0, h * 0.065)
    dim_y_top_hi = dim_y_top + max(13.0, h * 0.085)
    dim_y_bot = max(11.0, h * 0.075)
    f2_off = dim_y_top_hi if (b - (t + be1_f + be2_f) < b * 0.42) else dim_y_top

    with _PLOT_LOCK:
        fig = Figure(figsize=(15, 7.5), dpi=300)
        FigureCanvasAgg(fig)
        axes = fig.subplots(1, 3)
        fig.subplots_adjust(left=0.05, right=0.97, top=0.88, bottom=0.14, wspace=0.42)

        # 1. GROSS PANEL
        ax = axes[0]
        ax.set_title("GROSS", fontsize=13, fontweight='bold', pad=15, fontname='DejaVu Sans')
        ax.set_xlim(xlims)
        ax.set_ylim(ylims)
        ax.set_aspect('equal')
        ax.axis('off')

        gross_poly = [
            (0, 0), (b, 0), (b, c), (b - t, c), (b - t, t), (t, t),
            (t, h - t), (b - t, h - t), (b - t, h - c), (b, h - c),
            (b, h), (0, h), (0, 0)
        ]
        ax.add_patch(patches.Polygon(gross_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

        draw_centroid_marker(ax, cx_gross, cy_gross)
        draw_cad_dim_v(ax, 0, 0, h, f"{h:.4g}", offset=-dim_x_off)
        draw_cad_dim_h(ax, 0, b, h, f"{b:.4g}", offset=dim_y_top)
        draw_cad_dim_v(ax, b, h - c, h, f"{c:.4g}", offset=dim_x_off)

        ax.plot([cx_gross, cx_gross], [0, cy_gross - 5], color='black', lw=0.6, linestyle='--')
        draw_cad_dim_h(ax, 0, cx_gross, 0, f"{cx_gross:.4g}", offset=-dim_y_bot)
        draw_thickness_callout(ax, b - t, c / 2.0, t, dx=dim_x_off * 0.95, dy=0)
        ax.text(b / 2.0, -y_margin_bot * 0.80, f"Agross = {ag_val:.4g} mm$^2$", ha='center', va='top', fontsize=11, fontname='DejaVu Sans')

        # 2. LOCAL BUCKLING PANEL
        ax = axes[1]
        ax.set_title("LOCAL BUCKLING", fontsize=13, fontweight='bold', pad=15, fontname='DejaVu Sans')
        ax.set_xlim(xlims)
        ax.set_ylim(ylims)
        ax.set_aspect('equal')
        ax.axis('off')

        ax.plot([t/2.0, t/2.0], [t + be2_w, h - (t + be1_w)], color='black', lw=0.8, linestyle='-.')
        ax.plot([t + be1_f, b - (t + be2_f)], [h - t/2.0, h - t/2.0], color='black', lw=0.8, linestyle='-.')
        ax.plot([t + be1_f, b - (t + be2_f)], [t/2.0, t/2.0], color='black', lw=0.8, linestyle='-.')

        tl_poly = [
            (0, h - (t + be1_w)), (0, h), (t + be1_f, h), (t + be1_f, h - t),
            (t, h - t), (t, h - (t + be1_w)), (0, h - (t + be1_w))
        ]
        ax.add_patch(patches.Polygon(tl_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

        bl_poly = [
            (0, 0), (t + be1_f, 0), (t + be1_f, t), (t, t),
            (t, t + be2_w), (0, t + be2_w), (0, 0)
        ]
        ax.add_patch(patches.Polygon(bl_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

        tr_poly = [
            (b - (t + be2_f), h), (b, h), (b, h - (t + be_l)), (b - t, h - (t + be_l)),
            (b - t, h - t), (b - (t + be2_f), h - t), (b - (t + be2_f), h)
        ]
        ax.add_patch(patches.Polygon(tr_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

        br_poly = [
            (b - (t + be2_f), 0), (b, 0), (b, t + be_l), (b - t, t + be_l),
            (b - t, t), (b - (t + be2_f), t), (b - (t + be2_f), 0)
        ]
        ax.add_patch(patches.Polygon(br_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

        draw_centroid_marker(ax, cx_loc, cy_loc)
        draw_cad_dim_h(ax, t, t + be1_f, h, f"{be1_f:.4g}", offset=dim_y_top)
        draw_cad_dim_h(ax, b - (t + be2_f), b - t, h, f"{be2_f:.4g}", offset=f2_off)
        draw_cad_dim_v(ax, 0, 0, t + be2_w, f"{be2_w:.4g}", offset=-dim_x_off)
        draw_cad_dim_v(ax, b, h - (t + be_l), h, f"{be_l:.4g}", offset=dim_x_off)

        ax.plot([cx_loc, cx_loc], [0, cy_loc - 5], color='black', lw=0.6, linestyle='--')
        draw_cad_dim_h(ax, 0, cx_loc, 0, f"{cx_loc:.4g}", offset=-dim_y_bot)
        draw_thickness_callout(ax, b - t, (t + be_l)/2.0, t, dx=dim_x_off * 0.95, dy=0)
        ax.text(b / 2.0, -y_margin_bot * 0.80, f"Aeff = {aeff_loc:.4g} mm$^2$", ha='center', va='top', fontsize=11, fontname='DejaVu Sans')

        # 3. DISTORTIONAL BUCKLING PANEL
        ax = axes[2]
        ax.set_title("DISTORTIONAL BUCKLING", fontsize=13, fontweight='bold', pad=15, fontname='DejaVu Sans')
        ax.set_xlim(xlims)
        ax.set_ylim(ylims)
        ax.set_aspect('equal')
        ax.axis('off')

        ax.plot([t/2.0, t/2.0], [t + be2_w, h - (t + be1_w)], color='black', lw=0.8, linestyle='-.')
        ax.plot([t + be1_f, b - (t_red + be2_f)], [h - t/2.0, h - t/2.0], color='black', lw=0.8, linestyle='-.')
        ax.plot([t + be1_f, b - (t_red + be2_f)], [t/2.0, t/2.0], color='black', lw=0.8, linestyle='-.')

        ax.add_patch(patches.Polygon(tl_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))
        ax.add_patch(patches.Polygon(bl_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

        tr_red_poly = [
            (b - (t_red + be2_f), h), (b, h), (b, h - (t_red + be_l)), (b - t_red, h - (t_red + be_l)),
            (b - t_red, h - t_red), (b - (t_red + be2_f), h - t_red), (b - (t_red + be2_f), h)
        ]
        ax.add_patch(patches.Polygon(tr_red_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

        br_red_poly = [
            (b - (t_red + be2_f), 0), (b, 0), (b, t_red + be_l), (b - t_red, t_red + be_l),
            (b - t_red, t_red), (b - (t_red + be2_f), t_red), (b - (t_red + be2_f), 0)
        ]
        ax.add_patch(patches.Polygon(br_red_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

        draw_centroid_marker(ax, cx_dist, cy_dist)
        draw_cad_dim_h(ax, t, t + be1_f, h, f"{be1_f:.4g}", offset=dim_y_top)
        draw_cad_dim_h(ax, b - (t_red + be2_f), b - t_red, h, f"{be2_f:.4g}", offset=f2_off)
        draw_cad_dim_v(ax, 0, 0, t + be2_w, f"{be2_w:.4g}", offset=-dim_x_off)
        draw_cad_dim_v(ax, b, h - (t_red + be_l), h, f"{be_l:.4g}", offset=dim_x_off)

        ax.plot([cx_dist, cx_dist], [0, cy_dist - 5], color='black', lw=0.6, linestyle='--')
        draw_cad_dim_h(ax, 0, cx_dist, 0, f"{cx_dist:.4g}", offset=-dim_y_bot)
        draw_thickness_callout(ax, 0, h - (t + be1_w/2.0), t, dx=-dim_x_off * 0.95, dy=0)
        draw_thickness_callout(ax, b - t_red, (t_red + be_l)/2.0, t_red, dx=dim_x_off * 0.95, dy=0)
        ax.text(b / 2.0, -y_margin_bot * 0.80, f"Aeff = {aeff_dist:.4g} mm$^2$", ha='center', va='top', fontsize=11, fontname='DejaVu Sans')

        fig.text(0.5, 0.04, "All dimensions in mm", ha='center', va='center', fontsize=11, fontname='DejaVu Sans')
        fig.savefig(output_target, bbox_inches='tight', dpi=300, format='png')
        fig.clear()
    if return_buffer:
        output_target.seek(0)
    return output_target


def plot_c_section_iterations(section, output_target=None):
    """
    Generates a comprehensive 5-panel diagram showing the complete iteration progression:
      1. GROSS
      2. LOCAL BUCKLING (ITERATION 1)
      3. LOCAL BUCKLING (ITERATION 2)
      4. LOCAL BUCKLING (ITERATION 3 / FINAL)
      5. DISTORTIONAL BUCKLING

    If output_target is None, returns an in-memory io.BytesIO buffer without writing to disk.
    If output_target is a filepath string, saves to that path.
    """
    return_buffer = False
    if output_target is None:
        return_buffer = True
        output_target = io.BytesIO()
    elif isinstance(output_target, str):
        os.makedirs(os.path.dirname(output_target) or ".", exist_ok=True)

    h = float(section.h)
    b = float(section.b)
    c = float(section.lip)
    t = float(section.t)

    eff = section.effective
    bk = section.buckling
    gr = section.gross

    # Iteration 1 values
    be1_w1 = getattr(eff, "_E22", (h - 2*t)/2.0)
    be2_w1 = be1_w1
    be1_f1 = getattr(eff, "_E21", getattr(eff, "_beff_f1", (b - 2*t))/2.0)
    be2_f1 = be1_f1
    be_l1 = getattr(eff, "_beff_l1", c - t)
    aeff_1 = getattr(eff, "_Aeff_1", 0.0)
    cx_1 = getattr(eff, "_cx_1", gr.cx)

    # Iteration 2 values
    be1_f2 = getattr(eff, "_be1_2", be1_f1)
    be2_f2 = getattr(eff, "_be2_2", be2_f1)
    aeff_2 = getattr(eff, "_Aeff_2", 0.0)
    cx_2 = getattr(eff, "_cx_2", cx_1)

    # Iteration 3 / Final Local values
    be1_f3 = getattr(eff, "_be1_3", be1_f2)
    be2_f3 = getattr(eff, "_be2_3", be2_f2)
    aeff_3 = getattr(eff, "_Aeff_3", aeff_2)
    cx_3 = getattr(eff, "cx", cx_2)

    # Distortional values
    be_ld = getattr(bk, "Ceff", be_l1)
    t_red = getattr(bk, "t_red", t)
    aeff_d = getattr(bk, "Aeff_distortional", 0.0)

    # Distortional centroid
    A_web_d = (be1_w1 + be2_w1) * t
    A_f1_d = 2.0 * be1_f3 * t
    A_f2_d = 2.0 * be2_f3 * t_red
    A_lip_d = 2.0 * be_ld * t_red
    total_A_d = A_web_d + A_f1_d + A_f2_d + A_lip_d
    cx_d = (A_web_d * (t/2.0) + A_f1_d * (t + be1_f3/2.0) + A_f2_d * (b - be2_f3/2.0) + A_lip_d * (b - t_red/2.0)) / total_A_d if total_A_d > 0 else cx_3

    ag_val = getattr(eff, "_Ag_sheet1", gr.area)
    cx_gross = getattr(eff, "_cx_gross_sheet1", gr.cx)
    cy = getattr(eff, "_cy_gross_sheet1", h / 2.0)

    stages = [
        ("GROSS", ag_val, cx_gross, None, None, None, None, t, False),
        ("LOCAL ITERATION 1", aeff_1, cx_1, be1_w1, be1_f1, be2_f1, be_l1, t, False),
        ("LOCAL ITERATION 2", aeff_2, cx_2, be1_w1, be1_f2, be2_f2, be_l1, t, False),
        ("LOCAL ITERATION 3 (FINAL)", aeff_3, cx_3, be1_w1, be1_f3, be2_f3, be_l1, t, False),
        ("DISTORTIONAL BUCKLING", aeff_d, cx_d, be1_w1, be1_f3, be2_f3, be_ld, t_red, True),
    ]

    x_margin = max(28.0, b * 0.55)
    y_margin_top = max(32.0, h * 0.24)
    y_margin_bot = max(40.0, h * 0.28)
    xlims = (-x_margin, b + x_margin)
    ylims = (-y_margin_bot, h + y_margin_top)
    dim_x_off = max(11.0, b * 0.18)
    dim_y_top = max(10.0, h * 0.065)
    dim_y_top_hi = dim_y_top + max(13.0, h * 0.085)
    dim_y_bot = max(11.0, h * 0.075)

    with _PLOT_LOCK:
        fig = Figure(figsize=(23, 7.5), dpi=300)
        FigureCanvasAgg(fig)
        axes = fig.subplots(1, 5)
        fig.subplots_adjust(left=0.04, right=0.98, top=0.88, bottom=0.14, wspace=0.38)

        for idx, (title, area_v, cx_v, w_w, f1, f2, l_v, t_stiff, is_dist) in enumerate(stages):
            ax = axes[idx]
            ax.set_title(title, fontsize=11, fontweight='bold', pad=15, fontname='DejaVu Sans')
            ax.set_xlim(xlims)
            ax.set_ylim(ylims)
            ax.set_aspect('equal')
            ax.axis('off')

            if idx == 0:
                # Gross full polygon
                gross_poly = [
                    (0, 0), (b, 0), (b, c), (b - t, c), (b - t, t), (t, t),
                    (t, h - t), (b - t, h - t), (b - t, h - c), (b, h - c),
                    (b, h), (0, h), (0, 0)
                ]
                ax.add_patch(patches.Polygon(gross_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))
                draw_cad_dim_v(ax, 0, 0, h, f"{h:.4g}", offset=-dim_x_off)
                draw_cad_dim_h(ax, 0, b, h, f"{b:.4g}", offset=dim_y_top)
                draw_cad_dim_v(ax, b, h - c, h, f"{c:.4g}", offset=dim_x_off)
                draw_thickness_callout(ax, b - t, c / 2.0, t, dx=dim_x_off * 0.95, dy=0)
                label_pref = "Agross"
            else:
                # Effective polygon with removed buckled zones
                ax.plot([t/2.0, t/2.0], [t + w_w, h - (t + w_w)], color='black', lw=0.8, linestyle='-.')
                t_curr = t_stiff if is_dist else t
                ax.plot([t + f1, b - (t_curr + f2)], [h - t/2.0, h - t/2.0], color='black', lw=0.8, linestyle='-.')
                ax.plot([t + f1, b - (t_curr + f2)], [t/2.0, t/2.0], color='black', lw=0.8, linestyle='-.')

                # Left pieces
                tl = [
                    (0, h - (t + w_w)), (0, h), (t + f1, h), (t + f1, h - t),
                    (t, h - t), (t, h - (t + w_w)), (0, h - (t + w_w))
                ]
                bl = [
                    (0, 0), (t + f1, 0), (t + f1, t), (t, t),
                    (t, t + w_w), (0, t + w_w), (0, 0)
                ]
                ax.add_patch(patches.Polygon(tl, closed=True, edgecolor='black', facecolor='none', lw=1.2))
                ax.add_patch(patches.Polygon(bl, closed=True, edgecolor='black', facecolor='none', lw=1.2))

                # Right pieces
                tr = [
                    (b - (t_curr + f2), h), (b, h), (b, h - (t_curr + l_v)), (b - t_curr, h - (t_curr + l_v)),
                    (b - t_curr, h - t_curr), (b - (t_curr + f2), h - t_curr), (b - (t_curr + f2), h)
                ]
                br = [
                    (b - (t_curr + f2), 0), (b, 0), (b, t_curr + l_v), (b - t_curr, t_curr + l_v),
                    (b - t_curr, t_curr), (b - (t_curr + f2), t_curr), (b - (t_curr + f2), 0)
                ]
                ax.add_patch(patches.Polygon(tr, closed=True, edgecolor='black', facecolor='none', lw=1.2))
                ax.add_patch(patches.Polygon(br, closed=True, edgecolor='black', facecolor='none', lw=1.2))

                f2_off = dim_y_top_hi if (b - (t_curr + f1 + f2) < b * 0.42) else dim_y_top
                draw_cad_dim_h(ax, t, t + f1, h, f"{f1:.4g}", offset=dim_y_top)
                draw_cad_dim_h(ax, b - (t_curr + f2), b - t_curr, h, f"{f2:.4g}", offset=f2_off)
                draw_cad_dim_v(ax, 0, 0, t + w_w, f"{w_w:.4g}", offset=-dim_x_off)
                draw_cad_dim_v(ax, b, h - (t_curr + l_v), h, f"{l_v:.4g}", offset=dim_x_off)

                if is_dist:
                    draw_thickness_callout(ax, 0, h - (t + w_w/2.0), t, dx=-dim_x_off * 0.95, dy=0)
                    draw_thickness_callout(ax, b - t_curr, (t_curr + l_v)/2.0, t_curr, dx=dim_x_off * 0.95, dy=0)
                else:
                    draw_thickness_callout(ax, b - t, (t + l_v)/2.0, t, dx=dim_x_off * 0.95, dy=0)

                label_pref = "Aeff"

            draw_centroid_marker(ax, cx_v, cy)
            ax.plot([cx_v, cx_v], [0, cy - 5], color='black', lw=0.6, linestyle='--')
            draw_cad_dim_h(ax, 0, cx_v, 0, f"{cx_v:.4g}", offset=-dim_y_bot)
            ax.text(b / 2.0, -y_margin_bot * 0.80, f"{label_pref} = {area_v:.4g} mm$^2$", ha='center', va='top', fontsize=10.5, fontname='DejaVu Sans')

        fig.text(0.5, 0.04, "All dimensions in mm", ha='center', va='center', fontsize=11, fontname='DejaVu Sans')
        fig.savefig(output_target, bbox_inches='tight', dpi=300, format='png')
        fig.clear()
    if return_buffer:
        output_target.seek(0)
    return output_target


import os
import sys
import math
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.path import Path

sys.path.insert(0, '.')
from core.section import CSection
from core.material import Material
from core.load import Load
from core.analysis_pipeline import AnalysisPipeline

def draw_cad_dim_h(ax, x1, x2, y, text, offset=12, tick_len=3, text_offset=2, fontsize=8):
    """Draw a CAD-style horizontal dimension line with extension lines."""
    y_dim = y + offset
    ext_gap = 2 if offset > 0 else -2
    ext_over = 2 if offset > 0 else -2
    # Extension lines
    ax.plot([x1, x1], [y + ext_gap, y_dim + ext_over], color='black', lw=0.7)
    ax.plot([x2, x2], [y + ext_gap, y_dim + ext_over], color='black', lw=0.7)
    # Dimension line
    ax.plot([x1, x2], [y_dim, y_dim], color='black', lw=0.7)
    # Ticks at 45 deg
    d = tick_len * 0.707
    ax.plot([x1 - d, x1 + d], [y_dim - d, y_dim + d], color='black', lw=0.8)
    ax.plot([x2 - d, x2 + d], [y_dim - d, y_dim + d], color='black', lw=0.8)
    # Text
    va = 'bottom' if offset > 0 else 'top'
    y_text = y_dim + (text_offset if offset > 0 else -text_offset)
    ax.text((x1 + x2) / 2.0, y_text, str(text), ha='center', va=va, fontsize=fontsize, fontname='DejaVu Sans')

def draw_cad_dim_v(ax, x, y1, y2, text, offset=-12, tick_len=3, text_offset=2, fontsize=8):
    """Draw a CAD-style vertical dimension line with extension lines."""
    x_dim = x + offset
    ext_gap = 2 if offset > 0 else -2
    ext_over = 2 if offset > 0 else -2
    # Extension lines
    ax.plot([x + ext_gap, x_dim + ext_over], [y1, y1], color='black', lw=0.7)
    ax.plot([x + ext_gap, x_dim + ext_over], [y2, y2], color='black', lw=0.7)
    # Dimension line
    ax.plot([x_dim, x_dim], [y1, y2], color='black', lw=0.7)
    # Ticks at 45 deg
    d = tick_len * 0.707
    ax.plot([x_dim - d, x_dim + d], [y1 - d, y1 + d], color='black', lw=0.8)
    ax.plot([x_dim - d, x_dim + d], [y2 - d, y2 + d], color='black', lw=0.8)
    # Text
    ha = 'right' if offset < 0 else 'left'
    x_text = x_dim + (-text_offset if offset < 0 else text_offset)
    ax.text(x_text, (y1 + y2) / 2.0, str(text), ha=ha, va='center', fontsize=fontsize, fontname='DejaVu Sans', rotation=90)

def draw_thickness_callout(ax, x, y, t_val, dx=10, dy=-10, fontsize=8):
    """Draw a leader pointer with thickness value."""
    # Arrow line
    ax.annotate(
        f"{t_val:.4g}",
        xy=(x, y), xycoords='data',
        xytext=(x + dx, y + dy), textcoords='data',
        arrowprops=dict(arrowstyle="->", color="black", lw=0.7),
        ha='left' if dx > 0 else 'right', va='center',
        fontsize=fontsize, fontname='DejaVu Sans'
    )

def draw_centroid_marker(ax, cx, cy, size=3.5):
    """Draw standard cross-section centroid marker: circle with inscribed cross."""
    circle = patches.Circle((cx, cy), radius=size, edgecolor='black', facecolor='white', lw=0.8, zorder=5)
    ax.add_patch(circle)
    d = size * 0.707
    ax.plot([cx - d, cx + d], [cy - d, cy + d], color='black', lw=0.8, zorder=6)
    ax.plot([cx - d, cx + d], [cy + d, cy - d], color='black', lw=0.8, zorder=6)

def plot_c_section_comparison(section, output_png="output/section_diagram.png", show_iterations=False):
    """
    Generate CAD-style C-section diagrams for:
      - GROSS
      - LOCAL BUCKLING (or iterations)
      - DISTORTIONAL BUCKLING
    """
    os.makedirs(os.path.dirname(output_png) or ".", exist_ok=True)
    
    h = float(section.h)
    b = float(section.b)
    c = float(section.lip)
    t = float(section.t)

    eff = section.effective
    bk = section.buckling
    gr = section.gross

    # Effective sub-widths (Final iteration)
    be1_w = getattr(eff, "_E22", (h - 2*t)/2.0)
    be2_w = be1_w
    be1_f = getattr(eff, "_be1_3", getattr(eff, "_be1_2", getattr(eff, "_E21", (b - 2*t)/2.0)))
    be2_f = getattr(eff, "_be2_3", getattr(eff, "_be2_2", getattr(eff, "_E21", (b - 2*t)/2.0)))
    be_l = getattr(bk, "Ceff", getattr(eff, "_beff_l1", c - t))
    t_red = getattr(bk, "t_red", t)

    ag_val = getattr(gr, "area", t * (2*b + h + 2*c - 4*t))
    aeff_loc = getattr(eff, "_Aeff_3", getattr(eff, "area", 0.0))
    aeff_dist = getattr(bk, "Aeff_distortional", getattr(eff, "area", 0.0))

    cx_gross = getattr(gr, "cx", 0.0)
    cy_gross = getattr(gr, "cy", h / 2.0)
    cx_loc = getattr(eff, "_cx_2", getattr(eff, "cx", cx_gross))
    cy_loc = cy_gross
    
    # Calculate Distortional Centroid
    # As_red at flange outer & lip with thickness t_red, web & flange 1 with thickness t
    # A_web = (be1_w + be2_w)*t, x = t/2
    # A_flange1 = 2 * be1_f * t, x = t + be1_f/2
    # A_flange2 = 2 * be2_f * t_red, x = b - be2_f/2
    # A_lip = 2 * be_l * t_red, x = b - t_red/2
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

    # Set up Figure
    panels = 3
    fig, axes = plt.subplots(1, panels, figsize=(14, 7), dpi=300)
    plt.subplots_adjust(left=0.06, right=0.96, top=0.88, bottom=0.14, wspace=0.35)

    x_margin = b * 0.4
    y_margin = h * 0.15
    xlims = (-x_margin, b + x_margin)
    ylims = (-y_margin, h + y_margin)

    # -------------------------------------------------------------
    # 1. GROSS PANEL
    # -------------------------------------------------------------
    ax = axes[0]
    ax.set_title("GROSS", fontsize=13, fontweight='bold', pad=15, fontname='DejaVu Sans')
    ax.set_xlim(xlims)
    ax.set_ylim(ylims)
    ax.set_aspect('equal')
    ax.axis('off')

    # Gross C-section polygon outline
    # Outer path: (0,0) -> (b,0) -> (b,c) -> (b-t,c) -> (b-t,t) -> (t,t) -> (t,h-t) -> (b-t,h-t) -> (b-t,h-c) -> (b,h-c) -> (b,h) -> (0,h) -> close
    gross_poly = [
        (0, 0), (b, 0), (b, c), (b - t, c), (b - t, t), (t, t),
        (t, h - t), (b - t, h - t), (b - t, h - c), (b, h - c),
        (b, h), (0, h), (0, 0)
    ]
    poly_patch = patches.Polygon(gross_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2)
    ax.add_patch(poly_patch)

    # Centroid marker
    draw_centroid_marker(ax, cx_gross, cy_gross)

    # Dimensions
    draw_cad_dim_v(ax, 0, 0, h, f"{h:.4g}", offset=-14)
    draw_cad_dim_h(ax, 0, b, h, f"{b:.4g}", offset=14)
    draw_cad_dim_v(ax, b, h - c, h, f"{c:.4g}", offset=12)
    # Centroid dimension at bottom
    ax.plot([cx_gross, cx_gross], [0, cy_gross - 5], color='black', lw=0.6, linestyle='--')
    draw_cad_dim_h(ax, 0, cx_gross, 0, f"{cx_gross:.4g}", offset=-14)
    # Thickness callout
    draw_thickness_callout(ax, b - t, c / 2.0, t, dx=-18, dy=8)

    # Caption
    ax.text(b / 2.0, -y_margin * 0.75, f"Agross = {ag_val:.4g} mm$^2$", ha='center', va='top', fontsize=11, fontname='DejaVu Sans')

    # -------------------------------------------------------------
    # 2. LOCAL BUCKLING PANEL
    # -------------------------------------------------------------
    ax = axes[1]
    ax.set_title("LOCAL BUCKLING", fontsize=13, fontweight='bold', pad=15, fontname='DejaVu Sans')
    ax.set_xlim(xlims)
    ax.set_ylim(ylims)
    ax.set_aspect('equal')
    ax.axis('off')

    # Centerline phantom lines (where plate buckled out)
    ax.plot([t/2.0, t/2.0], [t + be2_w, h - (t + be1_w)], color='black', lw=0.8, linestyle='-.')
    ax.plot([t + be1_f, b - (t + be2_f)], [h - t/2.0, h - t/2.0], color='black', lw=0.8, linestyle='-.')
    ax.plot([t + be1_f, b - (t + be2_f)], [t/2.0, t/2.0], color='black', lw=0.8, linestyle='-.')

    # Active solid pieces (thickness t)
    # Top-Left L-shape
    tl_poly = [
        (0, h - (t + be1_w)), (0, h), (t + be1_f, h), (t + be1_f, h - t),
        (t, h - t), (t, h - (t + be1_w)), (0, h - (t + be1_w))
    ]
    ax.add_patch(patches.Polygon(tl_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

    # Bottom-Left L-shape
    bl_poly = [
        (0, 0), (t + be1_f, 0), (t + be1_f, t), (t, t),
        (t, t + be2_w), (0, t + be2_w), (0, 0)
    ]
    ax.add_patch(patches.Polygon(bl_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

    # Top-Right corner (Flange 2 + Lip)
    tr_poly = [
        (b - (t + be2_f), h), (b, h), (b, h - (t + be_l)), (b - t, h - (t + be_l)),
        (b - t, h - t), (b - (t + be2_f), h - t), (b - (t + be2_f), h)
    ]
    ax.add_patch(patches.Polygon(tr_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

    # Bottom-Right corner (Flange 2 + Lip)
    br_poly = [
        (b - (t + be2_f), 0), (b, 0), (b, t + be_l), (b - t, t + be_l),
        (b - t, t), (b - (t + be2_f), t), (b - (t + be2_f), 0)
    ]
    ax.add_patch(patches.Polygon(br_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

    # Centroid marker
    draw_centroid_marker(ax, cx_loc, cy_loc)

    # Dimensions
    draw_cad_dim_h(ax, t, t + be1_f, h, f"{be1_f:.4g}", offset=12)
    draw_cad_dim_h(ax, b - (t + be2_f), b - t, h, f"{be2_f:.4g}", offset=12)
    draw_cad_dim_v(ax, 0, 0, t + be2_w, f"{be2_w:.4g}", offset=-12)
    draw_cad_dim_v(ax, b, 0, t + be_l, f"{be_l:.4g}", offset=12)
    # Centroid dimension at bottom
    ax.plot([cx_loc, cx_loc], [0, cy_loc - 5], color='black', lw=0.6, linestyle='--')
    draw_cad_dim_h(ax, 0, cx_loc, 0, f"{cx_loc:.4g}", offset=-14)
    # Thickness callout
    draw_thickness_callout(ax, b - t, (t + be_l)/2.0, t, dx=14, dy=-8)

    # Caption
    ax.text(b / 2.0, -y_margin * 0.75, f"Aeff = {aeff_loc:.4g} mm$^2$", ha='center', va='top', fontsize=11, fontname='DejaVu Sans')

    # -------------------------------------------------------------
    # 3. DISTORTIONAL BUCKLING PANEL
    # -------------------------------------------------------------
    ax = axes[2]
    ax.set_title("DISTORTIONAL BUCKLING", fontsize=13, fontweight='bold', pad=15, fontname='DejaVu Sans')
    ax.set_xlim(xlims)
    ax.set_ylim(ylims)
    ax.set_aspect('equal')
    ax.axis('off')

    # Centerline phantom lines
    ax.plot([t/2.0, t/2.0], [t + be2_w, h - (t + be1_w)], color='black', lw=0.8, linestyle='-.')
    ax.plot([t + be1_f, b - (t_red + be2_f)], [h - t/2.0, h - t/2.0], color='black', lw=0.8, linestyle='-.')
    ax.plot([t + be1_f, b - (t_red + be2_f)], [t/2.0, t/2.0], color='black', lw=0.8, linestyle='-.')

    # Left pieces have normal thickness t
    ax.add_patch(patches.Polygon(tl_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))
    ax.add_patch(patches.Polygon(bl_poly, closed=True, edgecolor='black', facecolor='none', lw=1.2))

    # Right pieces have REDUCED thickness t_red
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

    # Centroid marker
    draw_centroid_marker(ax, cx_dist, cy_dist)

    # Dimensions
    draw_cad_dim_h(ax, t, t + be1_f, h, f"{be1_f:.4g}", offset=12)
    draw_cad_dim_h(ax, b - (t_red + be2_f), b - t_red, h, f"{be2_f:.4g}", offset=12)
    draw_cad_dim_v(ax, 0, 0, t + be2_w, f"{be2_w:.4g}", offset=-12)
    draw_cad_dim_v(ax, b, 0, t_red + be_l, f"{be_l:.4g}", offset=12)
    # Centroid dimension at bottom
    ax.plot([cx_dist, cx_dist], [0, cy_dist - 5], color='black', lw=0.6, linestyle='--')
    draw_cad_dim_h(ax, 0, cx_dist, 0, f"{cx_dist:.4g}", offset=-14)
    # Thickness callouts: both normal t and reduced t_red
    draw_thickness_callout(ax, 0, t + be2_w/2.0, t, dx=-16, dy=10)
    draw_thickness_callout(ax, b - t_red, (t_red + be_l)/2.0, t_red, dx=14, dy=-8)

    # Caption
    ax.text(b / 2.0, -y_margin * 0.75, f"Aeff = {aeff_dist:.4g} mm$^2$", ha='center', va='top', fontsize=11, fontname='DejaVu Sans')

    # Global footer
    fig.text(0.5, 0.04, "All dimensions in mm", ha='center', va='center', fontsize=11, fontname='DejaVu Sans')

    fig.savefig(output_png, bbox_inches='tight', dpi=300)
    plt.close(fig)
    print(f"Diagram saved successfully to: {output_png}")

# Run prototype on Program_Benchmark
m = Material('Custom', Fy=447.0, Fu=410.0, E=208000.0, nu=0.3)
l = Load(1, 0, 0)
s = CSection('Program_Benchmark', 174.94, 64.27, 1.51, 17.96, 1828.8, m, l, r_i=0.0)
p = AnalysisPipeline(s)
p.run()

plot_c_section_comparison(s, "output/section_diagram_Program_Benchmark.png")

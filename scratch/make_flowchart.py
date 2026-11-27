import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, FancyArrowPatch

fig, ax = plt.subplots(figsize=(9, 24), dpi=300)
fig.patch.set_facecolor("#F5F6F8")
ax.set_facecolor("#F5F6F8")
ax.set_xlim(0, 10)
ax.set_ylim(0, 28.5)
ax.axis("off")

def draw_rect(cx, cy, w, h, text, fontsize=11, bold=False):
    x0, y0 = cx - w / 2, cy - h / 2
    box = patches.Rectangle(
        (x0, y0), w, h,
        linewidth=1.5, edgecolor="#222222", facecolor="#FFFFFF", zorder=3
    )
    ax.add_patch(box)
    ax.text(
        cx, cy, text, ha="center", va="center",
        fontsize=fontsize, fontweight="bold" if bold else "normal",
        color="#111111", family="DejaVu Sans", zorder=4
    )

def draw_round_box(cx, cy, w, h, title, body, title_fs=10.5, body_fs=8.2):
    x0, y0 = cx - w / 2, cy - h / 2
    box = FancyBboxPatch(
        (x0, y0), w, h,
        boxstyle="round,pad=0.05,rounding_size=0.25",
        linewidth=1.5, edgecolor="#222222", facecolor="#FFFFFF", zorder=3
    )
    ax.add_patch(box)
    if title and body:
        ax.text(
            cx, cy + h * 0.29, title, ha="center", va="center",
            fontsize=title_fs, fontweight="bold", color="#111111",
            family="DejaVu Sans", zorder=4
        )
        ax.text(
            cx, cy - h * 0.11, body, ha="center", va="center",
            fontsize=body_fs, color="#222222", linespacing=1.32,
            family="DejaVu Sans", zorder=4
        )
    else:
        ax.text(
            cx, cy, title or body, ha="center", va="center",
            fontsize=title_fs, fontweight="bold" if title else "normal",
            color="#111111", linespacing=1.35, family="DejaVu Sans", zorder=4
        )

def draw_diamond(cx, cy, w, h, text, fontsize=9.5):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    poly = Polygon(pts, closed=True, linewidth=1.5, edgecolor="#222222", facecolor="#FFFFFF", zorder=3)
    ax.add_patch(poly)
    ax.text(
        cx, cy, text, ha="center", va="center",
        fontsize=fontsize, fontweight="bold", color="#111111",
        linespacing=1.3, family="DejaVu Sans", zorder=4
    )

def draw_arrow(p1, p2, label=None, label_pos=None):
    arr = FancyArrowPatch(
        p1, p2, arrowstyle="-|>", mutation_scale=13,
        linewidth=1.3, color="#222222", zorder=2
    )
    ax.add_patch(arr)
    if label and label_pos:
        ax.text(
            label_pos[0], label_pos[1], label,
            ha="center", va="center", fontsize=9, color="#111111",
            family="DejaVu Sans", zorder=5
        )

def draw_polyline_arrow(pts, label=None, label_pos=None):
    for i in range(len(pts) - 2):
        ax.plot([pts[i][0], pts[i+1][0]], [pts[i][1], pts[i+1][1]], color="#222222", linewidth=1.3, zorder=2)
    arr = FancyArrowPatch(
        pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=13,
        linewidth=1.3, color="#222222", zorder=2
    )
    ax.add_patch(arr)
    if label and label_pos:
        ax.text(
            label_pos[0], label_pos[1], label,
            ha="center", va="center", fontsize=9, color="#111111",
            family="DejaVu Sans", zorder=5
        )

cx_main = 6.55
w_main = 5.1

# 1. Start
y_start = 27.6
draw_rect(cx_main, y_start, 2.4, 0.85, "Start", fontsize=11, bold=True)

# 2. Inputs (Separated)
y_inp = 25.8
h_inp = 1.45
draw_round_box(
    cx_main, y_inp, w_main, h_inp,
    "Inputs",
    "Read section row from input.xlsx / Excel sheet\n"
    "Geometry: b, h, c, t, r1, L | Applied Load: P\n"
    "Material Properties: fy, E, v"
)

# 3. Section Properties (Separated)
y_gross = 23.25
h_gross = 1.85
draw_round_box(
    cx_main, y_gross, w_main, h_gross,
    "Section Properties",
    "Material Factor: ε = √(235/fy)\n"
    "Gross Properties: Ag, Centroid (cx, cy), Ixx, Iyy\n"
    "Flat Widths: b_flange, b_web, b_lip, Rm = max(0, r1 - t/2)\n"
    "[Ref: EN 1993-1-3 Cl. 5.1 & EN 1993-1-1 Cl. 5.5.2]"
)

# 4. Flange, Web & Lip (Iter 1)
y_iter1 = 20.3
h_iter1 = 1.9
draw_round_box(
    cx_main, y_iter1, w_main, h_iter1,
    "Flange, Web & Lip (Iter 1)",
    "Uniform compression: kσ = 4 (flange, web), kσ = 0.43 (lip)\n"
    "If λp ≤ 0.673 (internal) or λp ≤ 0.748 (lip): ρ = 1; else reduce ρ\n"
    "Compute beff (flange, web, lip) → Aeff,1, Centroid cx,1, Shift eN,1\n"
    "[Ref: EN 1993-1-5 Cl. 4.4(2) & Tables 4.1–4.2]"
)

# 5. Flange, Web & Lip (Iter 2 & 3)
y_iter23 = 17.25
h_iter23 = 1.95
draw_round_box(
    cx_main, y_iter23, w_main, h_iter23,
    "Flange, Web & Lip (Iter 2 & 3)",
    "Stress gradient from shift eN: σ1, σ2 → ψ = σ2/σ1 → kσ(ψ)\n"
    "If ψ ≥ 1: kσ = 4; If 0 < ψ < 1: kσ = 8.2/(1.05+ψ); else ψ ≤ 0 formula\n"
    "Iterate flange, web & lip from prev beff → final local widths, cx,3, eN,3\n"
    "[Ref: EN 1993-1-5 Cl. 4.4(2), Table 4.1 & EN 1993-1-3 Cl. 5.5.2]"
)

# 6. Decision: 3 Iterations Completed?
y_dec1 = 14.65
h_dec1 = 1.4
draw_diamond(cx_main, y_dec1, 3.0, h_dec1, "3 Iterations\nCompleted?")

# Left feedback box 1: Update psi, k_sigma & Shift eN
cx_left1 = 2.35
draw_round_box(
    cx_left1, y_iter23, 2.15, 1.25,
    "Update ψ, kσ\n& Shift eN", None, title_fs=9.5
)

# 7. Stiffener Stress & Reduction (Distortional Buckling)
y_dist = 11.75
h_dist = 2.15
draw_round_box(
    cx_main, y_dist, w_main, h_dist,
    "Stiffener Stress & Reduction",
    "Local Ieff, Weff, NEd → σ_com; Stiffener As, Is, K → σ_cr,s\n"
    "If λd ≤ 0.65: ξd = 1 (No distortional buckling)\n"
    "If λd > 0.65 & As_red < As: reduce stiffener thickness t_red\n"
    "Compute Final Aeff (with corners Ar1, Ar2), Minor Ieff, Weff, Mcrd\n"
    "[Ref: EN 1993-1-3 Cl. 5.5.3.2]"
)

# 8. Global & Member Resistances
y_glob = 8.45
h_glob = 2.15
draw_round_box(
    cx_main, y_glob, w_main, h_glob,
    "Global & Member Resistances",
    "Torsion/Warping: g, It, Iw, Xs, Yo, io², β; Lt_eff = Lt / 2\n"
    "Governing elastic load: Ncr = min(Ncr,T, Ncr,y, Ncr,z, Ncr,TF)\n"
    "Flexural (α = 0.49): λ̄, Φ, χ → NbRd = χ · Aeff · fy\n"
    "LTB (α_LT = 0.34): If λ_LT > 0.2 → reduce χ_LT → MbRd\n"
    "[Ref: EN 1993-1-1 Cl. 6.3.1, 6.3.2 & EN 1993-1-3 Cl. 6.2.3, Table 6.3]"
)

# 9. Interaction, CAD Plots & Export
y_exp = 5.2
h_exp = 2.0
draw_round_box(
    cx_main, y_exp, w_main, h_exp,
    "Interaction, CAD Plots & Export",
    "Combined Capacity: NEd = [(1/NbRd)^0.8 + (1/MbRd)^0.8]^(-1.25)\n"
    "Generate in-memory CAD diagrams (Gross, Local, Distortional)\n"
    "Record Final Aeff, NEd & all properties in analysis_results.xlsx\n"
    "[Ref: EN 1993-1-3 Cl. 6.2.5 / EN 1993-1-1 Cl. 6.3.3]"
)

# 10. Decision: All Sections Evaluated?
y_dec2 = 2.45
h_dec2 = 1.45
draw_diamond(cx_main, y_dec2, 3.0, h_dec2, "All Sections\nEvaluated?")

# Left feedback box 2: Next Section Row (n + 1)
cx_left2 = 0.95
draw_round_box(
    cx_left2, 4.4, 1.75, 1.1,
    "Next Section\nRow (n + 1)", None, title_fs=9.0
)

# 11. End
y_end = 0.65
draw_rect(cx_main, y_end, 2.4, 0.85, "End", fontsize=11, bold=True)

# Vertical main-line arrows
draw_arrow((cx_main, y_start - 0.425), (cx_main, y_inp + h_inp / 2 + 0.05))
draw_arrow((cx_main, y_inp - h_inp / 2 - 0.05), (cx_main, y_gross + h_gross / 2 + 0.05))
draw_arrow((cx_main, y_gross - h_gross / 2 - 0.05), (cx_main, y_iter1 + h_iter1 / 2 + 0.05))
draw_arrow((cx_main, y_iter1 - h_iter1 / 2 - 0.05), (cx_main, y_iter23 + h_iter23 / 2 + 0.05))
draw_arrow((cx_main, y_iter23 - h_iter23 / 2 - 0.05), (cx_main, y_dec1 + h_dec1 / 2))
draw_arrow((cx_main, y_dec1 - h_dec1 / 2), (cx_main, y_dist + h_dist / 2 + 0.05), label="Yes", label_pos=(cx_main + 0.35, y_dec1 - 0.95))
draw_arrow((cx_main, y_dist - h_dist / 2 - 0.05), (cx_main, y_glob + h_glob / 2 + 0.05))
draw_arrow((cx_main, y_glob - h_glob / 2 - 0.05), (cx_main, y_exp + h_exp / 2 + 0.05))
draw_arrow((cx_main, y_exp - h_exp / 2 - 0.05), (cx_main, y_dec2 + h_dec2 / 2))
draw_arrow((cx_main, y_dec2 - h_dec2 / 2), (cx_main, y_end + 0.425), label="Yes", label_pos=(cx_main + 0.35, y_dec2 - 0.95))

# Feedback loop 1: 3 Iterations Completed? (No) -> Update psi -> Iter 2 & 3
draw_polyline_arrow(
    [(cx_main - 1.5, y_dec1), (cx_left1, y_dec1), (cx_left1, y_iter23 - 0.65)],
    label="No", label_pos=(3.8, y_dec1 + 0.22)
)
draw_arrow((cx_left1 + 1.075, y_iter23), (cx_main - w_main / 2 - 0.05, y_iter23))

# Feedback loop 2: All Sections Evaluated? (No) -> Next Section -> Inputs
draw_polyline_arrow(
    [(cx_main - 1.5, y_dec2), (cx_left2, y_dec2), (cx_left2, 4.4 - 0.55)],
    label="No", label_pos=(3.8, y_dec2 + 0.22)
)
draw_polyline_arrow(
    [(cx_left2, 4.4 + 0.55), (cx_left2, y_inp), (cx_main - w_main / 2 - 0.05, y_inp)]
)

out_path = r"C:\Users\H.P\.gemini\antigravity\brain\b097ccdb-f405-461f-aebb-fd0ada2f2f59\pipeline_flowchart.png"
plt.tight_layout(pad=0.3)
plt.savefig(out_path, dpi=300, facecolor=fig.get_facecolor())
print("Saved flowchart to:", out_path)

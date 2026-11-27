from core.section import CSection
from core.material import Material
from core.load import Load
from core.analysis_pipeline import AnalysisPipeline

m = Material('Test', 447, 410, 208000, 0.3)
l = Load(1, 0, 0)
s = CSection('Program_Benchmark', 174.94, 64.27, 1.51, 17.96, 1828.8, m, l, r_i=0.0)
p = AnalysisPipeline(s)
p.run()

eff = s.effective
bk = s.buckling
gr = s.gross

print("Gross:")
print(f"  h={s.h}, b={s.b}, c={s.lip}, t={s.t}, Ag={gr.area:.4f}, cx={gr.cx:.4f}, cy={gr.cy:.4f}")

print("Local Iter 1:")
print(f"  beff_f1={getattr(eff, '_beff_f1', 0):.4f}, beff_w1={getattr(eff, '_beff_w1', 0):.4f}, beff_l1={getattr(eff, '_beff_l1', 0):.4f}")
print(f"  Aeff_1={getattr(eff, '_Aeff_1', 0):.4f}, cx_1={getattr(eff, '_cx_1', 0):.4f}")

print("Local Iter 2:")
print(f"  be1_2={getattr(eff, '_be1_2', 0):.4f}, be2_2={getattr(eff, '_be2_2', 0):.4f}")
print(f"  Aeff_2={getattr(eff, '_Aeff_2', 0):.4f}, cx_2={getattr(eff, '_cx_2', 0):.4f}")

print("Local Iter 3 (Final):")
print(f"  be1_3={getattr(eff, '_be1_3', 0):.4f}, be2_3={getattr(eff, '_be2_3', 0):.4f}, beff_f3={getattr(eff, '_beff_f3', 0):.4f}")
print(f"  Aeff_3={getattr(eff, '_Aeff_3', 0):.4f}, cx_eff={eff.cx:.4f}, cy_eff={eff.cy:.4f}")

print("Distortional:")
print(f"  Ceff={bk.Ceff:.4f}, As={bk.As_stiffener:.4f}, As_red={bk.As_red:.4f}, tred={bk.t_red:.4f}")
print(f"  Aeff_dist={bk.Aeff_distortional:.4f}")


import sys
sys.path.insert(0, '.')
from core.section import CSection
from core.material import Material
from core.load import Load
from core.analysis_pipeline import AnalysisPipeline
from core.property_solver import PropertySolver

mat = Material(name='Steel', Fy=453.9, Fu=550.0, E=210000.0, nu=0.3)
sec = CSection(name='SheetTest', length=1500.0, h=174.94, b=64.27, t=1.51, lip=17.96, material=mat)
sec.load = Load(P=1.0)

orig_solve = PropertySolver.solve

def patched_solve(self):
    res = orig_solve(self)
    if self.use_effective:
        P = getattr(self.section.load, 'P', 0.0)
        Mx = getattr(self.section.load, 'Mx', 0.0)
        My = getattr(self.section.load, 'My', 0.0)
        res.delta_Mx = - P * res.en_y
        res.delta_My = - P * res.en_x
        res.Mx_tot = Mx + res.delta_Mx
        res.My_tot = My + res.delta_My
    return res

PropertySolver.solve = patched_solve

pipeline = AnalysisPipeline(sec)
pipeline.run()

print("\n--- PLATES AFTER CONVERGENCE ---")
for p in sec.plates:
    be1 = getattr(p, 'be1', 0.0)
    be2 = getattr(p, 'be2', 0.0)
    rho = getattr(p, 'rho', 0.0)
    print(f"{p.name:15s}: sigma1={p.sigma1:.6f}, sigma2={p.sigma2:.6f}, psi={p.psi:.4f}, beff={p.effective_width:.4f}, be1={be1:.4f}, be2={be2:.4f}, rho={rho:.4f}")

b = sec.buckling
print("\n--- DISTORTIONAL BUCKLING ---")
print(f"k_sigma: {b.k_sigma_distortional:.4f}")
print(f"lambda_lip: {b.lambda_lip:.4f}")
print(f"rho_lip: {b.rho_lip:.4f}")
print(f"Ceff: {b.Ceff:.4f}")
print(f"As: {b.As_stiffener:.4f}")
print(f"k1: {b.k1:.6f}")
print(f"Is: {b.Is_stiffener:.4f}")
print(f"sigma_cr_s: {b.sigma_cr_s:.4f}")
print(f"Weff: {b.Weff_distortional:.4f}")
print(f"Ned: {b.Ned_distortional:.4f}")
print(f"Sigma_com: {b.Sigma_com:.4f}")
print(f"lambda_d: {b.lambda_d:.4f}")
print(f"chi_d: {b.chi_d:.4f}")
print(f"total_xi_d: {b.total_xi_d:.4f}")
print(f"As_red: {b.as_red_calc:.4f}")
print(f"As_red <= As: {b.as_red_le_as}")
print(f"Distortional status: {b.distortional_status}")
print(f"Aeff_distortional: {b.Aeff_distortional:.4f}")
print(f"Aeff_governing: {b.Aeff_governing:.4f}")

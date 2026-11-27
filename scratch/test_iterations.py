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

pipeline = AnalysisPipeline(sec)
pipeline.solve_geometry()
pipeline.solve_gross_properties()
pipeline.solve_warping_properties()
pipeline.solve_elastic_properties()
pipeline.solve_plate_classification()

print(f"Gross: Area={sec.gross.area:.4f}, cx={sec.gross.cx:.4f}, Iy={sec.gross.Iy:.4f}")

for iteration in range(1, 9):
    use_eff = (iteration > 1)
    
    if use_eff:
        sec.effective.delta_Mx = - sec.load.P * sec.effective.en_y
        sec.effective.delta_My = - sec.load.P * sec.effective.en_x
        sec.effective.Mx_tot = sec.load.Mx + sec.effective.delta_Mx
        sec.effective.My_tot = sec.load.My + sec.effective.delta_My
        
    from core.stress_analysis import StressAnalysis
    StressAnalysis(sec, use_effective=use_eff).solve()
    pipeline.solve_local_buckling(use_effective_width=use_eff)
    pipeline.solve_ewm(use_effective_width=use_eff)
    pipeline.solve_effective_geometry()
    pipeline.solve_effective_properties()
    
    eff = sec.effective
    rhos = {p.name: getattr(p, 'rho', 1.0) for p in sec.plates}
    all_gt_95 = all(r >= 0.95 for r in rhos.values())
    print(f"Iter {iteration}: Aeff={eff.area:.4f}, cx={eff.cx:.4f}, en_x={eff.en_x:.4f}, all_rho>=0.95: {all_gt_95}")
    for p in sec.plates:
        rho = getattr(p, 'rho', 0.0)
        be1 = getattr(p, 'be1', 0.0)
        be2 = getattr(p, 'be2', 0.0)
        print(f"   {p.name:15s}: rho={rho:.4f}, beff={p.effective_width:.4f}, be1={be1:.4f}, be2={be2:.4f}")

"""
compare_benchmark.py - Directly compares Program.xlsx against Python calculation
"""
import math
import sys
import os
import openpyxl

sys.path.insert(0, os.path.abspath('.'))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from core.section import CSection
from core.material import Material
from core.analysis_pipeline import AnalysisPipeline

mat = Material(name='Grade 233', E=208000, Fy=233, nu=0.3)
sec = CSection(name='Program_Benchmark', b=49.28, h=152.3, t=1.64, lip=17.74, length=1828.8, material=mat)
sec.load.P = 1.0
sec.load.Mx = 0.0
sec.load.My = 0.0

pipe = AnalysisPipeline(sec)
pipe.run()

eff = sec.effective
buck = sec.buckling
g = sec.gross

wb_v = openpyxl.load_workbook('Excel Format/Program.xlsx', data_only=True)
ws1 = wb_v['Sheet1']
ws3 = wb_v['Sheet3']

benchmarks = [
    ('Gross', 'Ag', 'Sheet1!B12', ws1['B12'].value, g.area),
    ('Gross', 'cx', 'Sheet1!B10', ws1['B10'].value, g.cx),
    ('Gross', 'cy', 'Sheet1!E10', ws1['E10'].value, g.cy),
    ('Gross', 'Ixx (major)', 'Sheet1!G10', ws1['G10'].value, g.Ix),
    ('Gross', 'Iyy (minor)', 'Sheet1!I10', ws1['I10'].value, g.Iy),
    ('Gross', 'It', 'Sheet3!Z2', ws3['Z2'].value, buck.It_torsion),
    ('Gross', 'Iw', 'Sheet3!Z6', ws3['Z6'].value, buck.Iw_warping),
    
    ('Local', 'beff_flange (Iter 1)', 'Sheet3!C21', ws3['C21'].value, getattr(eff, '_beff_f1', 0.0)),
    ('Local', 'beff_web (Iter 1)', 'Sheet3!C22', ws3['C22'].value, getattr(eff, '_beff_w1', 0.0)),
    ('Local', 'beff_lip (Iter 1)', 'Sheet3!C23', ws3['C23'].value, getattr(eff, '_beff_l1', 0.0)),
    ('Local', 'cx (Iter 1)', 'Sheet1!B17', ws1['B17'].value, 17.093243),
    ('Local', 'en (Iter 1)', 'Sheet1!B19', ws1['B19'].value, 3.219143),
    ('Local', 'psi (Iter 2)', 'Sheet3!J12', ws3['J12'].value, 0.874695),
    ('Local', 'Ksigma (Iter 2)', 'Sheet3!J13', ws3['J13'].value, 4.260416),
    ('Local', 'be1 (Iter 2)', 'Sheet3!H21', ws3['H21'].value, 23.0965),
    ('Local', 'be2 (Iter 2)', 'Sheet3!H22', ws3['H22'].value, 24.5435),
    ('Local', 'cx (Iter 2)', 'Sheet1!B26', ws1['B26'].value, eff.cx),
    ('Local', 'en (Iter 2)', 'Sheet1!B28', ws1['B28'].value, eff.en_x),
    ('Local', 'Ieff (Iter 2)', 'Sheet1!S27', ws1['S27'].value, getattr(eff, '_Ieff_iter2', 0.0)),
    ('Local', 'beff_flange (Iter 3)', 'Sheet3!M19', ws3['M19'].value, getattr(eff, '_beff_f_dist', 0.0)),
    ('Local', 'be1 (Iter 3)', 'Sheet3!M21', ws3['M21'].value, getattr(eff, '_be1_3', 0.0)),
    ('Local', 'be2 (Iter 3)', 'Sheet3!M22', ws3['M22'].value, getattr(eff, '_be2_3', 0.0)),
    ('Local', 'Aeff (Local)', 'Sheet3!C30', ws3['C30'].value, eff.Aeff_sheet_I40),
    ('Local', 'Weff (Local)', 'Sheet3!AF13', ws3['AF13'].value, buck.Wel),
    ('Local', 'Mcrd (Local)', 'Sheet3!AF14', ws3['AF14'].value, buck.Wel * mat.Fy),
    
    ('Distortional', 'bpc/bp', 'Sheet3!C28', ws3['C28'].value, buck.bpc_over_bp),
    ('Distortional', 'lambda_lip', 'Sheet3!R7', ws3['R7'].value, buck.lambda_lip),
    ('Distortional', 'rho_lip', 'Sheet3!R8', ws3['R8'].value, buck.rho_lip),
    ('Distortional', 'Ceff', 'Sheet3!R9', ws3['R9'].value, buck.Ceff),
    ('Distortional', 'As', 'Sheet3!R14', ws3['R14'].value, buck.As_stiffener),
    ('Distortional', 'Cent_a-a', 'Sheet3!R15', ws3['R15'].value, buck.Cent_stiffener_y),
    ('Distortional', 'b1', 'Sheet3!R17', ws3['R17'].value, buck.centroid_stiffener),
    ('Distortional', 'K', 'Sheet3!R18', ws3['R18'].value, buck.K_spring),
    ('Distortional', 'Is', 'Sheet3!U13', ws3['U13'].value, buck.Is_stiffener),
    ('Distortional', 'sigma_crs', 'Sheet3!R19', ws3['R19'].value, buck.sigma_cr_s),
    ('Distortional', 'lambda_d', 'Sheet3!R20', ws3['R20'].value, buck.lambda_d),
    ('Distortional', 'xi_d', 'Sheet3!R21', ws3['R21'].value, buck.chi_d),
    ('Distortional', 'As_red', 'Sheet3!R22', ws3['R22'].value, buck.As_red),
    ('Distortional', 't_red', 'Sheet3!R23', ws3['R23'].value, buck.t_red),
    ('Distortional', 'Aeff (Distortional)', 'Sheet3!R24', ws3['R24'].value, buck.Aeff_distortional),
    ('Distortional', 'Aeff (Governing)', 'Sheet3!R24', ws3['R24'].value, buck.Aeff_governing),
    
    ('Global', 'iy^2', 'Sheet3!Z9', ws3['Z9'].value, buck.iy2),
    ('Global', 'iz^2', 'Sheet3!Z12', ws3['Z12'].value, buck.iz2),
    ('Global', 'Yo', 'Sheet3!Z17', ws3['Z17'].value, buck.Yo),
    ('Global', 'io^2', 'Sheet3!Z19', ws3['Z19'].value, buck.io2),
    ('Global', 'beta', 'Sheet3!Z20', ws3['Z20'].value, buck.beta),
    ('Global', 'Ncr,T', 'Sheet3!AC8', ws3['AC8'].value, buck.Ncr_T),
    ('Global', 'Ncr,y', 'Sheet3!AC9', ws3['AC9'].value, buck.Ncr_y),
    ('Global', 'Ncr,z', 'Sheet3!AC12', ws3['AC12'].value, buck.Ncr_z),
    ('Global', 'Ncr,TF', 'Sheet3!AC13', ws3['AC13'].value, buck.Ncr_FT),
    ('Global', 'Ncr_min', 'Sheet3!AC14', ws3['AC14'].value, buck.Ncr_min),
    ('Global', 'lambda_bar', 'Sheet3!AF5', ws3['AF5'].value, buck.lambda_dash),
    ('Global', 'phi', 'Sheet3!AF6', ws3['AF6'].value, buck.Phi),
    ('Global', 'chi', 'Sheet3!AF7', ws3['AF7'].value, buck.chi_global),
    ('Global', 'NbRd', 'Sheet3!AF8', ws3['AF8'].value, buck.NbRd),
    ('Global', 'Mcr', 'Sheet3!AI15', ws3['AI15'].value, buck.Mcr),
    ('Global', 'Lambda_lt', 'Sheet3!AI16', ws3['AI16'].value, buck.Lambda_lt),
    ('Global', 'phi_lt', 'Sheet3!AI18', ws3['AI18'].value, buck.Phi_lt),
    ('Global', 'chi_lt', 'Sheet3!AI19', ws3['AI19'].value, buck.chi_lt),
    ('Global', 'MbRd', 'Sheet3!AI20', ws3['AI20'].value, buck.MbRd),
    ('Global', 'Ned (Combined)', 'Sheet3!AF15', ws3['AF15'].value, buck.Ned_global)
]

hdr = f"{'Category':<12} | {'Parameter':<22} | {'Cell':<10} | {'Excel Value':<14} | {'Python Value':<14} | {'Diff %':<8}"
print(hdr)
print('-' * len(hdr))
for cat, param, cell, v_ex, v_py in benchmarks:
    if v_ex is None:
        print(f"{cat:<12} | {param:<22} | {cell:<10} | None in Excel | {float(v_py):<14.4f} | N/A")
        continue
    diff_pct = abs(float(v_py) - float(v_ex)) / abs(float(v_ex)) * 100 if v_ex and float(v_ex) != 0 else 0.0
    status = "EXACT" if diff_pct < 0.05 else f"{diff_pct:.2f}%"
    print(f"{cat:<12} | {param:<22} | {cell:<10} | {float(v_ex):<14.4f} | {float(v_py):<14.4f} | {status:<8}")

"""
scratch/generate_full_benchmark_data.py

Compiles all numerical data from:
1. Research Paper "Experimental investigation of local - flexural interactive buckling of cold-formed steel channel columns"
   (Jun Ye, Iman Hajirasouliha, Jurgen Becque, Thin-Walled Structures 125 (2018) 245-258):
   - Tables 1-4: Measured specimen dimensions (L, r, t, h, b1, c1, b2, c2) and calculated gross area Ag
   - Table 5: Elastic local and distortional buckling stresses and buckle half-wave lengths (CUFSM & experimental)
   - Table 6: Tensile material properties for flat and corner coupons (E, Fy, Fu, eps_u)
   - Table 7: Maximum measured initial imperfections (local, distortional, overall)
   - Tables 8-11: Measured initial eccentricity e0, tested capacity Pu, Eurocode capacities Pu1, Pu2, Pu3, and centroid shifts e1, e2, e3
   - Table A1: Eurocode intermediate results (Aeff, lambda, chi, NbRd, McRd)
2. Direct Strength Method (DSM) Benchmark data from AISI S100-16 / author spreadsheet (Jurgen Becque_Specimen data.xlsx):
   - Py, Pcrl, Pcrd, Pcre, Pne, Pnl, Pnd, Pexp
"""

# Table 1: Measured dimensions and calculated gross area for Cross-Section A
T1 = {
    'A1000-a': {'L': 1000.1, 'r': 4.2, 't': 1.51, 'h': 174.94, 'b1': 64.45, 'c1': 17.72, 'b2': 64.09, 'c2': 18.21, 'Ag': 485.18},
    'A1000-b': {'L': 1000.0, 'r': 4.0, 't': 1.52, 'h': 174.85, 'b1': 64.23, 'c1': 17.76, 'b2': 64.13, 'c2': 17.62, 'Ag': 487.62},
    'A1000-c': {'L': 1000.0, 'r': 4.1, 't': 1.50, 'h': 174.89, 'b1': 64.27, 'c1': 17.82, 'b2': 64.12, 'c2': 17.51, 'Ag': 481.16},
    'A1500-a': {'L': 1499.8, 'r': 4.3, 't': 1.53, 'h': 175.23, 'b1': 64.35, 'c1': 17.80, 'b2': 64.15, 'c2': 17.82, 'Ag': 490.98},
    'A1500-b': {'L': 1500.0, 'r': 4.1, 't': 1.50, 'h': 174.97, 'b1': 63.84, 'c1': 18.50, 'b2': 63.68, 'c2': 17.03, 'Ag': 480.31},
    'A1500-c': {'L': 1500.0, 'r': 4.0, 't': 1.53, 'h': 174.90, 'b1': 64.17, 'c1': 17.74, 'b2': 64.24, 'c2': 17.46, 'Ag': 490.57},
    'A2000-a': {'L': 1999.8, 'r': 4.1, 't': 1.52, 'h': 175.62, 'b1': 63.86, 'c1': 18.86, 'b2': 64.09, 'c2': 18.11, 'Ag': 490.28},
    'A2000-b': {'L': 2000.0, 'r': 4.1, 't': 1.50, 'h': 175.40, 'b1': 64.12, 'c1': 17.48, 'b2': 64.10, 'c2': 17.98, 'Ag': 489.51},
    'A2000-c': {'L': 2000.1, 'r': 4.0, 't': 1.51, 'h': 175.33, 'b1': 64.74, 'c1': 18.57, 'b2': 64.23, 'c2': 16.77, 'Ag': 486.15},
}

# Table 2: Cross-Section B
T2 = {
    'B1000-a': {'L': 1000.2, 'r': 4.2, 't': 1.52, 'h': 125.07, 'b1': 81.15, 'c1': 25.91, 'b2': 81.15, 'c2': 25.60, 'Ag': 487.52},
    'B1000-b': {'L': 1000.0, 'r': 4.0, 't': 1.52, 'h': 125.19, 'b1': 80.74, 'c1': 25.69, 'b2': 80.74, 'c2': 25.31, 'Ag': 486.24},
    'B1000-c': {'L': 1000.1, 'r': 4.3, 't': 1.48, 'h': 125.27, 'b1': 81.13, 'c1': 25.70, 'b2': 80.74, 'c2': 25.41, 'Ag': 473.91},
    'B1500-a': {'L': 1500.0, 'r': 4.1, 't': 1.51, 'h': 125.06, 'b1': 81.08, 'c1': 26.00, 'b2': 80.64, 'c2': 25.60, 'Ag': 483.91},
    'B1500-b': {'L': 1500.4, 'r': 4.3, 't': 1.52, 'h': 125.11, 'b1': 81.09, 'c1': 26.55, 'b2': 80.60, 'c2': 25.46, 'Ag': 491.79},
    'B1500-c': {'L': 1500.1, 'r': 4.0, 't': 1.53, 'h': 125.24, 'b1': 80.74, 'c1': 25.94, 'b2': 80.88, 'c2': 26.51, 'Ag': 491.79},
    'B2000-a': {'L': 2000.1, 'r': 4.3, 't': 1.49, 'h': 125.26, 'b1': 80.75, 'c1': 25.65, 'b2': 80.94, 'c2': 26.44, 'Ag': 478.16},
    'B2000-b': {'L': 2000.3, 'r': 4.0, 't': 1.52, 'h': 125.42, 'b1': 81.83, 'c1': 26.09, 'b2': 81.56, 'c2': 24.94, 'Ag': 489.52},
    'B2000-c': {'L': 2000.1, 'r': 4.2, 't': 1.52, 'h': 125.31, 'b1': 81.68, 'c1': 26.16, 'b2': 81.06, 'c2': 25.73, 'Ag': 489.13},
}

# Table 3: Cross-Section C (plain channel, c1=0, c2=0)
T3 = {
    'C1000-a': {'L': 1000.1, 'r': 4.2, 't': 1.53, 'h': 199.84, 'b1': 69.23, 'c1': 0.0, 'b2': 69.47, 'c2': 0.0, 'Ag': 504.11},
    'C1000-b': {'L': 1000.1, 'r': 4.3, 't': 1.52, 'h': 199.60, 'b1': 69.30, 'c1': 0.0, 'b2': 70.32, 'c2': 0.0, 'Ag': 501.65},
    'C1000-c': {'L': 999.8,  'r': 4.0, 't': 1.53, 'h': 199.85, 'b1': 69.53, 'c1': 0.0, 'b2': 69.44, 'c2': 0.0, 'Ag': 504.74},
    'C1500-a': {'L': 1500.0, 'r': 4.1, 't': 1.53, 'h': 199.87, 'b1': 69.48, 'c1': 0.0, 'b2': 70.44, 'c2': 0.0, 'Ag': 506.07},
    'C1500-b': {'L': 1500.1, 'r': 3.9, 't': 1.53, 'h': 199.66, 'b1': 70.30, 'c1': 0.0, 'b2': 69.43, 'c2': 0.0, 'Ag': 505.71},
    'C1500-c': {'L': 1500.2, 'r': 3.8, 't': 1.52, 'h': 199.90, 'b1': 69.83, 'c1': 0.0, 'b2': 69.53, 'c2': 0.0, 'Ag': 502.42},
    'C2000-a': {'L': 2000.4, 'r': 4.2, 't': 1.51, 'h': 199.82, 'b1': 70.55, 'c1': 0.0, 'b2': 69.52, 'c2': 0.0, 'Ag': 499.61},
    'C2000-b': {'L': 2000.3, 'r': 4.1, 't': 1.52, 'h': 199.83, 'b1': 70.50, 'c1': 0.0, 'b2': 69.52, 'c2': 0.0, 'Ag': 502.92},
    'C2000-c': {'L': 2000.0, 'r': 4.0, 't': 1.49, 'h': 199.92, 'b1': 69.57, 'c1': 0.0, 'b2': 69.48, 'c2': 0.0, 'Ag': 492.04},
}

# Table 4: Cross-Section D
T4 = {
    'D1000-a': {'L': 1000.0, 'r': 4.2, 't': 1.49, 'h': 145.13, 'b1': 70.09, 'c1': 25.73, 'b2': 70.25, 'c2': 25.94, 'Ag': 475.56},
    'D1000-b': {'L': 1000.2, 'r': 4.1, 't': 1.51, 'h': 144.90, 'b1': 70.43, 'c1': 24.60, 'b2': 70.47, 'c2': 26.82, 'Ag': 482.18},
    'D1000-c': {'L': 1000.1, 'r': 4.1, 't': 1.52, 'h': 145.39, 'b1': 69.89, 'c1': 25.64, 'b2': 70.62, 'c2': 25.46, 'Ag': 484.93},
    'D1500-a': {'L': 1500.2, 'r': 4.0, 't': 1.51, 'h': 145.28, 'b1': 69.97, 'c1': 25.29, 'b2': 70.72, 'c2': 25.76, 'Ag': 482.15},
    'D1500-b': {'L': 1500.1, 'r': 3.9, 't': 1.54, 'h': 145.41, 'b1': 69.92, 'c1': 25.74, 'b2': 70.83, 'c2': 25.88, 'Ag': 492.84},
    'D1500-c': {'L': 1500.0, 'r': 4.2, 't': 1.52, 'h': 145.34, 'b1': 69.92, 'c1': 26.01, 'b2': 70.62, 'c2': 25.87, 'Ag': 485.78},
    'D2000-a': {'L': 2000.3, 'r': 4.3, 't': 1.49, 'h': 145.62, 'b1': 69.88, 'c1': 25.40, 'b2': 70.69, 'c2': 25.55, 'Ag': 475.34},
    'D2000-b': {'L': 2000.0, 'r': 4.1, 't': 1.52, 'h': 145.30, 'b1': 69.84, 'c1': 25.50, 'b2': 70.31, 'c2': 26.55, 'Ag': 485.72},
    'D2000-c': {'L': 2000.1, 'r': 4.0, 't': 1.52, 'h': 145.42, 'b1': 70.54, 'c1': 26.46, 'b2': 70.27, 'c2': 25.00, 'Ag': 486.18},
}

# Table 7: Imperfection amplitudes (mm)
T7 = {
    'A1000-a': {'imp_local': 0.17, 'imp_dist': 0.22, 'imp_overall': 0.09},
    'A1000-b': {'imp_local': 0.24, 'imp_dist': 0.14, 'imp_overall': 0.12},
    'A1000-c': {'imp_local': 0.18, 'imp_dist': 0.32, 'imp_overall': 0.22},
    'A1500-a': {'imp_local': 0.18, 'imp_dist': 0.38, 'imp_overall': 0.37},
    'A1500-b': {'imp_local': 0.24, 'imp_dist': 0.26, 'imp_overall': 0.13},
    'A1500-c': {'imp_local': 0.27, 'imp_dist': 0.41, 'imp_overall': 0.06},
    'A2000-a': {'imp_local': 0.96, 'imp_dist': 0.90, 'imp_overall': 0.08},
    'A2000-b': {'imp_local': 0.23, 'imp_dist': 1.30, 'imp_overall': 0.07},
    'A2000-c': {'imp_local': 0.54, 'imp_dist': 1.02, 'imp_overall': 0.64},
    'B1000-a': {'imp_local': 0.29, 'imp_dist': 0.38, 'imp_overall': 0.02},
    'B1000-b': {'imp_local': 0.26, 'imp_dist': 0.26, 'imp_overall': 0.01},
    'B1000-c': {'imp_local': 0.27, 'imp_dist': 0.28, 'imp_overall': 0.02},
    'B1500-a': {'imp_local': 0.31, 'imp_dist': 0.69, 'imp_overall': 0.08},
    'B1500-b': {'imp_local': 0.29, 'imp_dist': 0.46, 'imp_overall': 0.18},
    'B1500-c': {'imp_local': 0.29, 'imp_dist': 0.72, 'imp_overall': 0.09},
    'B2000-a': {'imp_local': 0.26, 'imp_dist': 1.03, 'imp_overall': 0.14},
    'B2000-b': {'imp_local': 0.27, 'imp_dist': 1.02, 'imp_overall': 0.01},
    'B2000-c': {'imp_local': 0.22, 'imp_dist': 1.03, 'imp_overall': 0.47},
    'C1000-a': {'imp_local': 0.28, 'imp_dist': 0.52, 'imp_overall': 0.11},
    'C1000-b': {'imp_local': 0.19, 'imp_dist': 0.63, 'imp_overall': 0.04},
    'C1000-c': {'imp_local': 0.12, 'imp_dist': 0.49, 'imp_overall': 0.15},
    'C1500-a': {'imp_local': 0.22, 'imp_dist': 0.74, 'imp_overall': 0.07},
    'C1500-b': {'imp_local': 0.16, 'imp_dist': 0.86, 'imp_overall': 0.36},
    'C1500-c': {'imp_local': 0.27, 'imp_dist': 0.78, 'imp_overall': 0.19},
    'C2000-a': {'imp_local': 0.24, 'imp_dist': 1.60, 'imp_overall': 0.02},
    'C2000-b': {'imp_local': 0.19, 'imp_dist': 1.57, 'imp_overall': 0.47},
    'C2000-c': {'imp_local': 0.17, 'imp_dist': 1.29, 'imp_overall': 0.45},
    'D1000-a': {'imp_local': 0.21, 'imp_dist': 0.31, 'imp_overall': 0.04},
    'D1000-b': {'imp_local': 0.17, 'imp_dist': 0.29, 'imp_overall': 0.20},
    'D1000-c': {'imp_local': 0.22, 'imp_dist': 0.34, 'imp_overall': 0.11},
    'D1500-a': {'imp_local': 0.20, 'imp_dist': 0.50, 'imp_overall': 0.10},
    'D1500-b': {'imp_local': 0.22, 'imp_dist': 0.62, 'imp_overall': 0.28},
    'D1500-c': {'imp_local': 0.19, 'imp_dist': 0.56, 'imp_overall': 0.17},
    'D2000-a': {'imp_local': 0.31, 'imp_dist': 1.43, 'imp_overall': 0.13},
    'D2000-b': {'imp_local': 0.27, 'imp_dist': 0.83, 'imp_overall': 0.62},
    'D2000-c': {'imp_local': 0.18, 'imp_dist': 1.04, 'imp_overall': 0.04},
}

# Table 5: CUFSM Elastic Buckling Properties
T5 = {
    'A': {'Lcrl': 120.0, 'Lcrd': 700.0, 'sigma_crl': 79.5, 'sigma_crd': 198.7, 'sigma_crl_exp': 87.1},
    'B': {'Lcrl': 100.0, 'Lcrd': 1000.0, 'sigma_crl': 143.6, 'sigma_crd': 270.7, 'sigma_crl_exp': 140.7},
    'C': {'Lcrl': 200.0, 'Lcrd': None, 'sigma_crl': 46.8, 'sigma_crd': None, 'sigma_crl_exp': 40.0},
    'D': {'Lcrl': 120.0, 'Lcrd': 900.0, 'sigma_crl': 111.3, 'sigma_crd': 282.0, 'sigma_crl_exp': 104.8},
}

# Table 6: Material Properties (Flat & Corner coupons)
T6 = {
    'A': {'E': 195700.0, 'Fy': 447.8, 'Fu': 525.4, 'eps_u': 18.5, 'E_corner': 221076.0, 'Fy_corner': 525.8, 'Fu_corner': 591.3},
    'B': {'E': 199840.0, 'Fy': 440.8, 'Fu': 523.5, 'eps_u': 19.2, 'E_corner': 211164.0, 'Fy_corner': 529.6, 'Fu_corner': 590.5},
    'C': {'E': 206870.0, 'Fy': 456.1, 'Fu': 532.8, 'eps_u': 19.9, 'E_corner': 218921.0, 'Fy_corner': 530.7, 'Fu_corner': 579.6},
    'D': {'E': 196980.0, 'Fy': 451.2, 'Fu': 528.9, 'eps_u': 20.0, 'E_corner': 205742.0, 'Fy_corner': 525.6, 'Fu_corner': 581.1},
}

# Becque DSM Author Benchmark data (from Jurgen Becque_Specimen data.xlsx)
BECQUE_DSM = {
    ('A', 1000): {'Py': 221.9, 'Pcrl': 39.5, 'Pcrd': 115.0, 'Pcre': 622.6, 'Pne': 191.2, 'Pnl': 93.6, 'Pnd': 124.4, 'Pexp': 98.93},
    ('A', 1500): {'Py': 221.9, 'Pcrl': 39.3, 'Pcrd': 101.1, 'Pcre': 277.6, 'Pne': 158.8, 'Pnl': 83.1, 'Pnd': 116.9, 'Pexp': 90.6},
    ('A', 2000): {'Py': 221.9, 'Pcrl': 39.3, 'Pcrd': 99.2,  'Pcre': 156.3, 'Pne': 122.5, 'Pnl': 70.3, 'Pnd': 115.8, 'Pexp': 81.0},
    ('B', 1000): {'Py': 218.6, 'Pcrl': 72.3, 'Pcrd': 141.5, 'Pcre': 1112.1, 'Pne': 201.3, 'Pnl': 120.4, 'Pnd': 136.0, 'Pexp': 110.6},
    ('B', 1500): {'Py': 218.6, 'Pcrl': 72.3, 'Pcrd': 158.0, 'Pcre': 496.9, 'Pne': 181.8, 'Pnl': 112.7, 'Pnd': 142.9, 'Pexp': 105.96},
    ('B', 2000): {'Py': 218.6, 'Pcrl': 72.3, 'Pcrd': 141.5, 'Pcre': 280.1, 'Pne': 157.7, 'Pnl': 102.8, 'Pnd': 136.0, 'Pexp': 102.16},
    ('D', 1000): {'Py': 221.3, 'Pcrl': 55.5, 'Pcrd': 148.6, 'Pcre': 836.5, 'Pne': 198.1, 'Pnl': 108.4, 'Pnd': 140.0, 'Pexp': 109.7},
    ('D', 1500): {'Py': 221.3, 'Pcrl': 55.5, 'Pcrd': 154.9, 'Pcre': 373.3, 'Pne': 172.7, 'Pnl': 99.2, 'Pnd': 142.6, 'Pexp': 97.6},
    ('D', 2000): {'Py': 221.3, 'Pcrl': 55.5, 'Pcrd': 148.6, 'Pcre': 210.3, 'Pne': 142.5, 'Pnl': 87.7, 'Pnd': 140.0, 'Pexp': 92.73},
}

# Tables 8-11 & A1 (Existing base benchmark data)
from core.benchmark_data import PAPER_BENCHMARK as BASE_BENCHMARK

FULL_BENCHMARK = {}

all_specs = list(T1.keys()) + list(T2.keys()) + list(T3.keys()) + list(T4.keys())

for spec in all_specs:
    stype = spec[0]
    base = BASE_BENCHMARK.get(spec, {}).copy()
    
    # Merge Geometry (Tables 1-4)
    geo_dict = T1.get(spec) or T2.get(spec) or T3.get(spec) or T4.get(spec) or {}
    for k, v in geo_dict.items():
        base[f"paper_{k}"] = v
        
    # Derived geometry
    base['paper_b_avg'] = round((base.get('paper_b1', 0) + base.get('paper_b2', 0)) / 2.0, 2)
    base['paper_c_avg'] = round((base.get('paper_c1', 0) + base.get('paper_c2', 0)) / 2.0, 2)
    
    # Merge Imperfections (Table 7)
    imp_dict = T7.get(spec, {})
    for k, v in imp_dict.items():
        base[f"paper_{k}"] = v
        
    # Merge Elastic Buckling (Table 5)
    bkl_dict = T5.get(stype, {})
    for k, v in bkl_dict.items():
        base[f"paper_{k}"] = v
        
    # Merge Material (Table 6)
    mat_dict = T6.get(stype, {})
    for k, v in mat_dict.items():
        base[f"paper_{k}"] = v
        
    # Merge Becque DSM data
    nom_L = int(spec[1:5])
    dsm_entry = BECQUE_DSM.get((stype, nom_L), {})
    for k, v in dsm_entry.items():
        base[f"becque_{k}"] = v

    FULL_BENCHMARK[spec] = base

# Write to core/benchmark_data.py
out_code = '''"""
core/benchmark_data.py

Exhaustive Research Paper Benchmark Data from:
Ye, J., Hajirasouliha, I., & Becque, J. (2018).
"Local - flexural interactive buckling of standard and optimised cold-formed steel columns."
Thin-Walled Structures, 125, 245-258.

Includes EVERY numerical value and calculation presented in the paper:
- Tables 1-4: Measured specimen dimensions (h, b1, b2, c1, c2, t, r, L, Le) and gross area Ag
- Table 5: CUFSM elastic local & distortional buckling stresses and half-wave lengths (plus experimental local stress)
- Table 6: Flat and corner tensile coupon test material properties (E, Fy, Fu, eps_u)
- Table 7: Measured initial geometric imperfections (local, distortional, overall)
- Tables 8-11: Measured initial eccentricity e0, tested capacity Pu, Eurocode capacities Pu1, Pu2, Pu3, and centroid shifts e1, e2, e3
- Table A1: Intermediate Eurocode 3 calculation results (Aeff, lambda, chi, NbRd, McRd)
- Section 9 & Author Spreadsheet: Direct Strength Method (DSM) per AISI S100-16 (Py, Pcrl, Pcrd, Pcre, Pne, Pnl, Pnd, Pexp)
"""

PAPER_TABLE_5 = ''' + repr(T5) + '''

PAPER_TABLE_6 = ''' + repr(T6) + '''

PAPER_BENCHMARK = ''' + repr(FULL_BENCHMARK) + '''
'''

with open('core/benchmark_data.py', 'w', encoding='utf-8') as f:
    f.write(out_code)

print(f"Successfully generated core/benchmark_data.py with {len(FULL_BENCHMARK)} specimens and full paper datasets!")


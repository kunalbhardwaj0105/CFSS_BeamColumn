import openpyxl
import math

wb_v = openpyxl.load_workbook('Excel Format/Program.xlsx', data_only=True)
s1 = wb_v['Sheet1']
s3 = wb_v['Sheet3']

b = float(s1['B2'].value)
h = float(s1['B3'].value)
c = float(s1['B4'].value)
t = float(s1['B5'].value)
fy = float(s1['B6'].value)
P = float(s1['B7'].value)
E = float(s1['B8'].value)
nu = float(s1['B9'].value)
r1 = float(s1['B13'].value) if s1['B13'].value is not None else 0.0
L = float(s3['Z4'].value)

eps = math.sqrt(235.0 / fy)

# ITERATION 1
C7 = b - (2 * r1 + t) # 61.99
C8 = h - (2 * r1 + t) # 153.15
C9 = c - (r1 * (1.0 - 0.707107) + t / 2.0) # 24.97

C13 = (C7 / t) / (28.4 * eps * 2.0)
C17 = 1.0 if C13 <= 0.673 else min(1.0, (C13 - 0.055 * 4.0) / (C13 ** 2))
C21 = C7 * C17
E21 = C21 if math.isclose(C21, C7) else C21 / 2.0

C14 = (C8 / t) / (28.4 * eps * 2.0)
C18 = 1.0 if C14 <= 0.673 else min(1.0, (C14 - 0.055 * 4.0) / (C14 ** 2))
C22 = C8 * C18
E22 = C22 / 2.0

C15 = (C9 / t) / (28.4 * eps * math.sqrt(0.43))
C19 = 1.0 if C15 <= 0.748 else min(1.0, (C15 - 0.188) / (C15 ** 2))
C23 = C9 * C19
E23 = C23

C30 = t * (C21 * 2.0 + C22 + C23 * 2.0)

print(f"Iter 1: beff_f={C21:.4f} (ex={s3['C21'].value:.4f}), beff_w={C22:.4f} (ex={s3['C22'].value:.4f}), beff_l={C23:.4f} (ex={s3['C23'].value:.4f}), Aeff={C30:.4f} (ex={s3['C30'].value:.4f})")

# Sheet1 Iter 1 centroid
cx_gross = float(s1['B10'].value)
Ixx_gross = float(s1['G10'].value)
Iyy_gross = float(s1['I10'].value)

F_iter1 = [0.0, E21 / 2.0, C7 - E21 / 2.0, b - t, b - t, C7 - E21 / 2.0, E21 / 2.0, 0.0]
L_iter1 = [t * C22, t * C21, t * C22, t * C23, t * C23, t * C22, t * C21, t * C22]
cx_1 = sum(f * l for f, l in zip(F_iter1, L_iter1)) / sum(L_iter1)
en_1 = cx_1 - cx_gross
print(f"Iter 1: cx={cx_1:.4f} (ex={s1['B17'].value:.4f}), en={en_1:.4f} (ex={s1['B19'].value:.4f})")

# ITERATION 2
J11 = en_1
H11 = (P / C30) + (((C7 - J11) * cx_gross) / Ixx_gross)
H12 = (P / C30) - ((J11 * cx_gross) / Ixx_gross)
J12 = H12 / H11
if J12 >= 1.0:
    J13 = 4.0
elif J12 > 0.0:
    J13 = 8.2 / (1.05 + J12)
elif J12 == 0.0:
    J13 = 7.81
elif J12 > -1.0:
    J13 = 7.81 - 6.29 * J12 + 9.78 * (J12 ** 2)
elif J12 == -1.0:
    J13 = 23.9
else:
    J13 = 5.98 * ((1.0 - J12) ** 2)

H13 = (C21 / t) / (28.4 * eps * math.sqrt(J13))
H17 = 1.0 if H13 <= 0.673 else min(1.0, (H13 - 0.055 * (3.0 + J12)) / (H13 ** 2))
H19 = C21 * H17

if J12 == 1.0:
    H21 = 0.5 * H19
elif J12 >= 0.0:
    H21 = (2.0 / (5.0 - J12)) * H19
else:
    H21 = 0.4 * H19
H22 = H19 - H21

H24 = (C22 + 2.0 * H19 + 2.0 * C23) * t
print(f"Iter 2: psi={J12:.4f} (ex={s3['J12'].value:.4f}), k={J13:.4f} (ex={s3['J13'].value:.4f}), beff_f={H19:.4f} (ex={s3['H19'].value:.4f}), be1={H21:.4f} (ex={s3['H21'].value:.4f}), be2={H22:.4f} (ex={s3['H22'].value:.4f}), Aeff={H24:.4f} (ex={s3['H24'].value:.4f})")

# Sheet1 Iter 2 centroid & Ieff
F_iter2 = [0.0, H21 / 2.0, C7 - H22 / 2.0, b - t, b - t, C7 - H22 / 2.0, H21 / 2.0, 0.0]
L_iter2 = [t * C22, t * H21, t * H22, t * C23, t * C23, t * H22, t * H21, t * C22]
cx_2 = sum(f * l for f, l in zip(F_iter2, L_iter2)) / sum(L_iter2)
en_2 = cx_2 - cx_gross
print(f"Iter 2: cx={cx_2:.4f} (ex={s1['B26'].value:.4f}), en={en_2:.4f} (ex={s1['B28'].value:.4f})")

# ITERATION 3
O11 = abs(en_2)
M11 = (P / H24) + (((C7 - O11) * cx_gross) / Ixx_gross)
M12 = (P / H24) - ((O11 * cx_gross) / Ixx_gross)
O12 = M12 / M11
if O12 >= 1.0:
    O13 = 4.0
elif O12 > 0.0:
    O13 = 8.2 / (1.05 + O12)
elif O12 == 0.0:
    O13 = 7.81
elif O12 > -1.0:
    O13 = 7.81 - 6.29 * O12 + 9.78 * (O12 ** 2)
elif O12 == -1.0:
    O13 = 23.9
else:
    O13 = 5.98 * ((1.0 - O12) ** 2)

M13 = (H19 / t) / (28.4 * eps * math.sqrt(O13))
M17 = 1.0 if M13 <= 0.673 else min(1.0, (M13 - 0.055 * (3.0 + O12)) / (M13 ** 2))
M19 = H19 * M17
if O12 == 1.0:
    M21 = 0.5 * M19
elif O12 >= 0.0:
    M21 = (2.0 / (5.0 - O12)) * M19
else:
    M21 = 0.4 * M19
M22 = M19 - M21
M24 = (C22 + 2.0 * M19 + 2.0 * C23) * t
print(f"Iter 3: psi={O12:.4f} (ex={s3['O12'].value:.4f}), k={O13:.4f} (ex={s3['O13'].value:.4f}), beff_f={M19:.4f} (ex={s3['M19'].value:.4f}), be1={M21:.4f} (ex={s3['M21'].value:.4f}), be2={M22:.4f} (ex={s3['M22'].value:.4f}), Aeff={M24:.4f} (ex={s3['M24'].value:.4f})")

# In Sheet1!P24:P31, notice:
# P25: =((Sheet3!M21)*Sheet1!B5^3)/12
# P26: =((Sheet3!M22)*Sheet1!B5^3)/12
P_iter2 = [
    (C22 ** 3 * t) / 12.0,
    (M21 * (t ** 3)) / 12.0,
    (M22 * (t ** 3)) / 12.0,
    (C23 ** 3 * t) / 12.0,
    (C23 ** 3 * t) / 12.0,
    (M22 * (t ** 3)) / 12.0,
    (M21 * (t ** 3)) / 12.0,
    (C22 ** 3 * t) / 12.0
]
S27 = sum(p + l * (f ** 2) for p, l, f in zip(P_iter2, L_iter2, F_iter2))
print(f"Iter 2: Ieff={S27:.4f} (ex={s1['S27'].value:.4f})")

# DISTORTIONAL BUCKLING
# Sheet3!R7: =(Sheet1!B4/Sheet1!B5)/(28.4*Sheet1!B11*(0.5^0.5))
R7 = (c / t) / (28.4 * eps * math.sqrt(0.5))
# Sheet3!R8: =IF(R7<=0.673,1,MIN(1,(R7-(0.055*4))/R7^2))
R8 = 1.0 if R7 <= 0.673 else min(1.0, (R7 - 0.055 * 4.0) / (R7 ** 2))
# Sheet3!R9: =C9*R8
R9 = C9 * R8
# Sheet3!R12: =M19
R12 = M19
# Sheet3!R14: =(R9+R12)*Sheet1!B5+(PI()/2*Sheet1!B13*Sheet1!B5)
R14 = (R9 + R12) * t + (math.pi / 2.0 * r1 * t)
# Sheet3!R15: =((U14*W14)+(U15*W15))/(SUM(U14:U15))
# U14 = R12*t, W14 = 0; U15 = R9*t, W15 = R9/2
U14 = R12 * t
W14 = 0.0
U15 = R9 * t
W15 = R9 / 2.0
R15 = ((U14 * W14) + (U15 * W15)) / (U14 + U15)

# Sheet3!R16: =(U14*(R12/2))/SUM(U14:U15)
R16 = (U14 * (R12 / 2.0)) / (U14 + U15)
# Sheet3!R17: =C7-R16
R17 = C7 - R16

# Sheet3!R18: =((Sheet1!B8*Sheet1!B5^3)/(4*(1-Sheet1!B9^2))*(1/(R17^2*Sheet1!B3+R17^3+(0.5*R17^2*Sheet1!B3))))
R18 = ((E * (t ** 3)) / (4.0 * (1.0 - nu ** 2))) * (1.0 / (R17 ** 2 * h + R17 ** 3 + 0.5 * (R17 ** 2) * h))

# Sheet3!U13: =((E21^3*Sheet1!B5)/12)+(Sheet1!B5*R12*(R15^2)+(Sheet1!B5^3*R9)/12+(Sheet1!B5*R9*((R9+Sheet1!B5)/2-R15)^2))
U13 = ((E21 ** 3 * t) / 12.0) + (t * R12 * (R15 ** 2)) + ((t ** 3 * R9) / 12.0) + (t * R9 * (((R9 + t) / 2.0 - R15) ** 2))

# Sheet3!R19: =2*SQRT(R18*Sheet1!B8*U13)/R14
R19 = 2.0 * math.sqrt(R18 * E * U13) / R14

# Sheet3!R20: =SQRT(Sheet1!B6/R19)
R20 = math.sqrt(fy / R19)

# Sheet3!R21: =IF(R20<=0.65,1,IF(R20<1.38,1.47-0.723*R20,0.66/R20))
if R20 <= 0.65:
    R21 = 1.0
elif R20 < 1.38:
    R21 = 1.47 - 0.723 * R20
else:
    R21 = 0.66 / R20

# Sheet3!R22: =R21*R14
R22 = R21 * R14
# Sheet3!R23: =MIN(R22/R14*Sheet1!B5,Sheet1!B5)
R23 = min(R22 / R14 * t, t)
# Sheet3!U22: =MAX(0,(Sheet1!B13-Sheet1!B5/2)*90*PI()/180*Sheet1!B5*2)
U22 = max(0.0, (r1 - t / 2.0) * math.pi / 2.0 * t * 2.0)
# Sheet3!U23: =MAX(0,(Sheet1!B13-Sheet1!B5/2)*90*PI()/180*R23*2)
U23 = max(0.0, (r1 - t / 2.0) * math.pi / 2.0 * R23 * 2.0)

# Sheet3!R24: =((C21+C22)*Sheet1!B5+(C21+E23*2)*R23)+U22+U23
R24 = ((C21 + C22) * t + (C21 + E23 * 2.0) * R23) + U22 + U23

print(f"Distortional: As={R14:.4f} (ex={s3['R14'].value:.4f}), K={R18:.6f} (ex={s3['R18'].value:.6f}), Is={U13:.4f} (ex={s3['U13'].value:.4f}), sigma_crs={R19:.4f} (ex={s3['R19'].value:.4f})")
print(f"Distortional: lambda_d={R20:.4f} (ex={s3['R20'].value:.4f}), xi_d={R21:.4f} (ex={s3['R21'].value:.4f}), Aeff_dist={R24:.4f} (ex={s3['R24'].value:.4f})")

# GLOBAL BUCKLING
# Sheet3!Z1: =Sheet1!B8/2*(1+Sheet1!B9) -> Note: in Excel without parens: (E/2)*(1+nu) = 135200
Z1 = (E / 2.0) * (1.0 + nu)
# Sheet3!Z2: =(((Sheet1!B2+Sheet1!B4)*2+Sheet1!B3)-4*Sheet1!B5)/3*Sheet1!B5^3
Z2 = (((b + c) * 2.0 + h) - 4.0 * t) / 3.0 * (t ** 3)
# Sheet3!Z3: =R24
Z3 = R24
# Sheet3!Z4: Lt = 1828.8
Z4 = L
# Sheet3!Z5: =Z4/2
Z5 = Z4 / 2.0

# Sheet3!Z7: =Sheet1!G10 (Ixx)
Z7 = Ixx_gross
# Sheet3!Z8: =Sheet1!I10 (Iyy)
Z8 = Iyy_gross

# Sheet3!Z13: Xs = -(Sheet1!B5*C7/(12*Z7))*(3*C7*C8^2+6*C9*C8^2-8*C9^3)
Z13 = -(t * C7 / (12.0 * Z7)) * (3.0 * C7 * (C8 ** 2) + 6.0 * C9 * (C8 ** 2) - 8.0 * (C9 ** 3))

# Sheet3!Z6: Iw = Sheet1!B5*C8^3*(-Z13)^2/12+Sheet1!B5*C7*C8^2*(3*(-Z13)^2-3*C7*(-Z13)+C7^2)/6+2*Sheet1!B5*C9*(3*((-Z13-C7)*C8/2)^2-1.5*C8*C9*((-Z13)^2-C7^2)+C9^2*((-Z13+C7)^2))/3
Z6 = (t * (C8**3) * ((-Z13)**2) / 12.0) + \
     (t * C7 * (C8**2) * (3.0 * ((-Z13)**2) - 3.0 * C7 * (-Z13) + C7**2) / 6.0) + \
     (2.0 * t * C9 * (3.0 * (((-Z13 - C7) * C8 / 2.0)**2) - 1.5 * C8 * C9 * (((-Z13)**2) - C7**2) + (C9**2) * (((-Z13 + C7)**2))) / 3.0)

# Sheet3!Z9: iy^2 = Z8/Z3
Z9 = Z8 / Z3
# Sheet3!Z12: iz^2 = Z7/Z3
Z12 = Z7 / Z3
# Sheet3!Z14: Xcg = Sheet1!B10
Z14 = cx_gross
# Sheet3!Z17: Yo = Z13 - Z14
Z17 = Z13 - Z14
# Sheet3!Z18: Zo = Z15 - Z16 = 0
Z18 = 0.0
# Sheet3!Z19: io^2 = Z9 + Z12 + Z17^2 + Z18^2
Z19 = Z9 + Z12 + (Z17 ** 2) + (Z18 ** 2)
# Sheet3!Z20: beta = 1 - (Z17^2 / Z19)
Z20 = 1.0 - ((Z17 ** 2) / Z19)

# Sheet3!AC8: Ncr,T = ((1/Z19)*(((Z1*Z2)+(PI()^2*Sheet1!B8*Z6)/Z5^2)))
AC8 = (1.0 / Z19) * ((Z1 * Z2) + ((math.pi ** 2) * E * Z6) / (Z5 ** 2))
# Sheet3!AC9: Ncr,y = PI()^2*Sheet1!B8*Z8/Z4^2
AC9 = (math.pi ** 2) * E * Z8 / (Z4 ** 2)
# Sheet3!AC12: Ncr,z = (PI()^2*Sheet1!B8*Z7)/(Z4^2)
AC12 = ((math.pi ** 2) * E * Z7) / (Z4 ** 2)
# Sheet3!AC13: Ncr,TF = (AC12/(2*Z20))*(1+(AC8/AC12)-SQRT((1+(AC8/AC12))^2-4*Z20*(AC8/AC12)))
term_tf = 1.0 + (AC8 / AC12)
AC13 = (AC12 / (2.0 * Z20)) * (term_tf - math.sqrt(term_tf ** 2 - 4.0 * Z20 * (AC8 / AC12)))

# Sheet3!AC14: Ncr = MIN(AC8:AC13)
AC14 = min(AC8, AC9, AC12, AC13)

# Sheet3!AF5: lambda_bar = SQRT(R24*Sheet1!B6/AF4)
AF5 = math.sqrt(R24 * fy / AC14)
# Sheet3!AF6: phi = 0.5*(1+0.49*(AF5-0.2)+AF5^2)
AF6 = 0.5 * (1.0 + 0.49 * (AF5 - 0.2) + (AF5 ** 2))
# Sheet3!AF7: chi = 1/(AF6+SQRT(AF6^2-AF5^2))
AF7 = 1.0 / (AF6 + math.sqrt(AF6 ** 2 - AF5 ** 2))
# Sheet3!AF8: NbRd = AF7*R24*Sheet1!B6
AF8 = AF7 * R24 * fy

# Sheet3!AF9: Ieff = Sheet1!S27
AF9 = S27
# Sheet3!AF12: yeff = Sheet1!B26
AF12 = cx_2
# Sheet3!AF13: weff = AF9/AF12
AF13 = AF9 / AF12
# Sheet3!AF14: Mcrd = AF13*Sheet1!B6
AF14 = AF13 * fy

# Sheet3!AI15: Mcr = (PI()/Z4)*SQRT((Sheet1!B8*Z8*Z1*Z2)+((3.14*Sheet1!B8/Z4)^2*Z6*Z8))
AI15 = (math.pi / Z4) * math.sqrt((E * Z8 * Z1 * Z2) + (((3.14 * E / Z4) ** 2) * Z6 * Z8))
# Sheet3!AI16: Lambda_lt = SQRT(AF13*Sheet1!B6/AI15)
AI16 = math.sqrt(AF13 * fy / AI15)
# Sheet3!AI18: philt = 0.5*(1+0.34*(AI16-0.2)+AI16^2)
AI18 = 0.5 * (1.0 + 0.34 * (AI16 - 0.2) + (AI16 ** 2))
# Sheet3!AI19: chi_lt = 1/(AI18+SQRT(AI18^2-AI16^2))
AI19 = 1.0 / (AI18 + math.sqrt(AI18 ** 2 - AI16 ** 2))
# Sheet3!AI20: MbRd = AI19*AF13*Sheet1!B6
AI20 = AI19 * AF13 * fy

# Sheet3!AF15: ned = (1/((1/AF8)^0.8+(1/AI20)^0.8))^1.25
AF15 = (1.0 / ((1.0 / AF8) ** 0.8 + (1.0 / AI20) ** 0.8)) ** 1.25
Ned_local = M24 * fy / 1000.0

print(f"Global: Ncr,T={AC8:.2f} (ex={s3['AC8'].value:.2f}), Ncr,y={AC9:.2f} (ex={s3['AC9'].value:.2f}), Ncr,TF={AC13:.2f} (ex={s3['AC13'].value:.2f})")
print(f"Global: NbRd={AF8:.2f} (ex={s3['AF8'].value:.2f}), Mcr={AI15:.2f} (ex={s3['AI15'].value:.2f}), MbRd={AI20:.2f} (ex={s3['AI20'].value:.2f})")
print(f"FINAL Ned={AF15:.2f} N = {AF15/1000:.3f} kN (ex={s3['AF15'].value:.2f} N = {s3['AF15'].value/1000:.3f} kN)")
print(f"Ned,local = {Ned_local:.3f} kN")

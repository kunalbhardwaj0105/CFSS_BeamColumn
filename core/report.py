"""
report.py

Console reporting for Cold-Formed Steel Beam-Column Analysis.
"""


class ReportGenerator:

    def __init__(self, section):

        self.section = section

    # =====================================================
    # Header
    # =====================================================

    def header(self):

        print("\n" + "=" * 70)
        print(f"SECTION : {self.section.name}")
        print("=" * 70)

    # =====================================================
    # Loads
    # =====================================================

    def loads(self):

        print("\nAPPLIED LOADS")

        print(f"P  : {self.section.load.P:.3f} N")
        print(f"Mx : {self.section.load.Mx:.3f} N-mm")
        print(f"My : {self.section.load.My:.3f} N-mm")

    # =====================================================
    # Plate Information
    # =====================================================

    def plates(self):

        print("\nPLATE INFORMATION")

        for plate in self.section.plates:

            print("-" * 60)

            print(f"Plate : {plate.name}")
            print(f"Type : {plate.element_type}")

            print(f"Flat Width : {plate.flat_width:.3f} mm")
            print(f"Thickness : {plate.t:.3f} mm")

            print(f"sigma1 : {plate.sigma1:.3f} MPa")
            print(f"sigma2 : {plate.sigma2:.3f} MPa")
            print(f"psi    : {plate.psi:.3f}")

            print(f"k : {plate.k:.3f}")
            print(f"Fcr : {plate.Fcr:.3f} MPa")
            print(f"lambda : {plate.lambda_p:.3f}")

            print(f"rho : {plate.rho:.3f}")

            print(f"be : {plate.effective_width:.3f} mm")
            print(f"be1 : {plate.be1:.3f} mm")
            print(f"be2 : {plate.be2:.3f} mm")

    # =====================================================
    # Gross Geometric Properties
    # =====================================================

    def gross_properties(self):

        g = self.section.gross

        print("\nGROSS GEOMETRIC PROPERTIES")
        print("-" * 60)

        print(f"Area    : {g.area:.3f} mm^2")
        print(f"Cx, Cy  : ({g.cx:.3f}, {g.cy:.3f}) mm")

        print(f"Ix, Iy  : ({g.Ix:.3f}, {g.Iy:.3f}) mm^4")
        print(f"Ixy     : {g.Ixy:.3f} mm^4")
        print(f"I1, I2  : ({g.I1:.3f}, {g.I2:.3f}) mm^4")
        print(f"theta_p : {g.theta_p:.4f} deg")

        print(f"rx, ry  : ({g.rx:.3f}, {g.ry:.3f}) mm")
        print(f"r1, r2  : ({g.r1:.3f}, {g.r2:.3f}) mm")

        print(f"Sx, Sy  : ({g.Sx:.3f}, {g.Sy:.3f}) mm^3")

        print(f"J       : {g.J:.3f} mm^4")
        print(f"xo, yo  : ({g.xo:.3f}, {g.yo:.3f}) mm")
        print(f"ex, ey  : ({g.ex:.3f}, {g.ey:.3f}) mm")
        print(f"Cw      : {g.Cw:.3f} mm^6")
        print("-" * 60)

    # =====================================================
    # Gross Elastic Properties & Rigidities
    # =====================================================

    def elastic_properties(self):

        g = self.section.gross

        print("\nGROSS ELASTIC PROPERTIES & RIGIDITIES")
        print("-" * 60)

        print(f"ro      : {g.ro:.3f} mm")
        print(f"EA      : {g.EA:.4e} N")
        print(f"EIx     : {g.EIx:.4e} N-mm^2")
        print(f"EIy     : {g.EIy:.4e} N-mm^2")
        print(f"EI1     : {g.EI1:.4e} N-mm^2")
        print(f"EI2     : {g.EI2:.4e} N-mm^2")
        print(f"GJ      : {g.GJ:.4e} N-mm^2")
        print(f"ECw     : {g.ECw:.4e} N-mm^4")
        print("-" * 60)

    # =====================================================
    # Effective Properties (EN 1993-1-5 & EN 1993-1-3)
    # =====================================================

    def effective_properties(self):

        e = self.section.effective

        print("\nEFFECTIVE SECTION PROPERTIES (EN 1993-1-5 / EN 1993-1-3)")
        print("-" * 60)

        print(f"Effective Area, Aeff : {e.area:.3f} mm^2")
        print(f"Effective Centroid   : cx = {e.cx:.3f} mm, cy = {e.cy:.3f} mm")
        print(f"Neutral Axis Shift   : en_x = {e.en_x:.3f} mm, en_y = {e.en_y:.3f} mm")

        print(f"Induced Moments      : delta_Mx = {e.delta_Mx:.3f} N-mm, delta_My = {e.delta_My:.3f} N-mm")
        print(f"Total Design Moments : Mx_tot = {e.Mx_tot:.3f} N-mm, My_tot = {e.My_tot:.3f} N-mm")

        print(f"Effective Ix         : {e.Ix:.3f} mm^4")
        print(f"Effective Iy         : {e.Iy:.3f} mm^4")
        print(f"Effective Ixy        : {e.Ixy:.3f} mm^4")

        print(f"Effective I1         : {e.I1:.3f} mm^4")
        print(f"Effective I2         : {e.I2:.3f} mm^4")
        print(f"Effective theta_p    : {e.theta_p:.4f} deg")

        print(f"Effective rx         : {e.rx:.3f} mm")
        print(f"Effective ry         : {e.ry:.3f} mm")
        print(f"Effective r1         : {e.r1:.3f} mm")
        print(f"Effective r2         : {e.r2:.3f} mm")

        print(f"Effective Sx         : {e.Sx:.3f} mm^3")
        print(f"Effective Sy         : {e.Sy:.3f} mm^3")

        print(f"Effective EA         : {e.EA:.4e} N")
        print(f"Effective EIx        : {e.EIx:.4e} N-mm^2")
        print(f"Effective EIy        : {e.EIy:.4e} N-mm^2")
        print(f"Effective EI1        : {e.EI1:.4e} N-mm^2")
        print(f"Effective EI2        : {e.EI2:.4e} N-mm^2")
        print("-" * 60)

    # =====================================================
    # Distortional Buckling (Final Values)
    # =====================================================

    def distortional_buckling(self):

        b = self.section.buckling

        print("\nDISTORTIONAL BUCKLING (FINAL VALUES - EN 1993-1-3 / Program.xlsx)")
        print("-" * 60)
        print(f"bpc / bp (ratio)     : {b.bpc_over_bp:.4f}")
        print(f"k_sigma (distortional): {b.k_sigma_distortional:.4f}")
        print(f"lambda_lip           : {b.lambda_lip:.4f}")
        print(f"rho_lip              : {b.rho_lip:.4f}")
        print(f"Effective Lip, Ceff  : {b.Ceff:.4f} mm")
        print(f"Stiffener Area, As   : {b.As_stiffener:.4f} mm^2")
        print(f"Stiffener Centroid x : {b.centroid_stiffener:.4f} mm")
        print(f"Stiffener Centroid y : {b.Cent_stiffener_y:.4f} mm")
        print(f"Spring Stiffness, k1 : {b.k1:.6f} N/mm^2")
        print(f"Stiffener Inertia, Is: {b.Is_stiffener:.4f} mm^4")
        print(f"Elastic Stress, sigma: {b.sigma_cr_s:.4f} MPa")
        print(f"Effective Modulus Weff: {b.Weff_distortional:.3f} mm^3")
        print(f"Axial Resistance Ned : {b.Ned_distortional:.3f} N")
        print(f"Comp Stress Sigma_com: {b.Sigma_com:.4f} MPa")
        print(f"Slenderness lambda_d : {b.lambda_d:.4f}")
        print(f"Reduction Factor chi : {b.chi_d:.4f}")
        print(f"Total xi_d Factor    : {b.total_xi_d:.4f}")
        print(f"Calculated As_red    : {b.as_red_calc:.4f} mm^2")
        print(f"As_red <= As (C59)   : {b.as_red_le_as}")
        print(f"Distortional Status  : {b.distortional_status}")
        print(f"Reduced Area As_red  : {b.As_red:.4f} mm^2")
        print(f"Reduced Thickness tred: {b.t_red:.4f} mm")
        print(f"Local Buckling Aeff  : {b.Aeff_local:.4f} mm^2")
        print(f"Sheet 2 I40 Aeff     : {b.Aeff_sheet_I40:.4f} mm^2")
        print(f"Distortional Aeff    : {b.Aeff_distortional:.4f} mm^2")
        print(f"Governing Aeff       : {b.Aeff_governing:.4f} mm^2")
        print(f"Distortional Load Pcrd: {b.Pcrd:.3f} N")
        print(f"Distortional Mom. Mcrd: {b.Mcrd:.3f} N-mm")
        print("-" * 60)


    # =====================================================
    # Global / Overall Buckling (Final Values)
    # =====================================================

    def global_buckling(self):

        b = self.section.buckling

        print("\nGLOBAL / OVERALL BUCKLING (FINAL VALUES - EN 1993-1-3 / Program.xlsx)")
        print("-" * 60)
        print(f"Shear Modulus, g     : {b.g_shear:.2f} MPa")
        print(f"Torsion Constant, It : {b.It_torsion:.4f} mm^4")
        print(f"Warping Constant, Iw : {b.Iw_warping:.2e} mm^6")
        print(f"Gross Area, Ag       : {b.Ag_gross:.4f} mm^2")
        print(f"Buckling Length, Lt  : {b.Lt:.2f} mm (Lt_eff = {b.Lt_eff:.2f} mm)")
        print(f"Inertia Ixx (minor)  : {b.Ixx_minor:.3f} mm^4 (iy^2 = {b.iy2:.3f} mm^2)")
        print(f"Inertia Izz (major)  : {b.Izz_major:.3f} mm^4 (iz^2 = {b.iz2:.3f} mm^2)")
        print(f"Shear Center (Xs, Zs): ({b.Xs:.3f}, {b.Zs:.3f}) mm")
        print(f"Centroid (Xcg, Zcg)  : ({b.Xcg:.3f}, {b.Zcg:.3f}) mm")
        print(f"Distance Yo, Zo      : ({b.Yo:.3f}, {b.Zo:.3f}) mm")
        print(f"Polar Radius, io^2   : {b.io2:.4f} mm^2")
        print(f"Beta Factor          : {b.beta:.6f}")
        print(f"Buckling Curve alpha : {b.alpha_class_b:.2f}")
        print(f"Torsional Load Ncr,T : {b.Ncr_T:.3f} N")
        print(f"Major Buckling Ncr,y : {b.Ncr_y:.3f} N")
        print(f"Minor Buckling Ncr,z : {b.Ncr_z:.3f} N")
        print(f"FT Buckling Ncr,FT   : {b.Ncr_FT:.3f} N")
        print(f"Governing Ncr,min    : {b.Ncr_min:.3f} N")
        print(f"Slenderness lambda_d : {b.lambda_dash:.4f}")
        print(f"Phi Factor           : {b.Phi:.4f}")
        print(f"Reduction Factor chi : {b.chi_global:.4f}")
        print(f"Member Comp Res NbRd : {b.NbRd:.3f} N")
        print(f"Elastic Modulus Wel  : {b.Wel:.3f} mm^3")
        print(f"LTB Critical Mom Mcr : {b.Mcr:.3f} N-mm")
        print(f"LTB Slenderness L_lt : {b.Lambda_lt:.4f}")
        print(f"LTB Factor Phi_lt    : {b.Phi_lt:.4f}")
        print(f"LTB Reduction chi_lt : {b.chi_lt:.4f}")
        print(f"LTB Moment Res MbRd  : {b.MbRd:.3f} N-mm")
        print(f"Beam-Column Ned_glob : {b.Ned_global:.3f} N")
        print("-" * 60)

    # =====================================================
    # Complete Report
    # =====================================================

    def console(self):

        self.header()

        self.loads()

        self.plates()

        self.gross_properties()

        self.elastic_properties()

        self.effective_properties()

        self.distortional_buckling()

        self.global_buckling()
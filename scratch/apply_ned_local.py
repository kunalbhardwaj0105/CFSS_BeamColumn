import re

# 1. Update core/results/effective.py
with open('core/results/effective.py', 'r', encoding='utf-8') as f:
    eff_content = f.read()

if 'Ned_local:' not in eff_content:
    target = '    Aeff_sheet_I40: float = 0.0\n'
    replacement = ('    Aeff_sheet_I40: float = 0.0\n'
                   '    Ned_local: float = 0.0       # Axial resistance after local buckling (N) [Sheet2 C54]\n'
                   '    Ned_local_kN: float = 0.0    # Axial resistance after local buckling (kN)\n')
    eff_content = eff_content.replace(target, replacement)
    
    # In reset()
    target_reset = '        self.Ixy = 0.0\n'
    replacement_reset = ('        self.Ned_local = 0.0\n'
                         '        self.Ned_local_kN = 0.0\n'
                         '        self.Ixy = 0.0\n')
    eff_content = eff_content.replace(target_reset, replacement_reset)
    
    with open('core/results/effective.py', 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(eff_content)
    print("Updated core/results/effective.py")
else:
    print("core/results/effective.py already has Ned_local")

# 2. Update core/results/buckling.py
with open('core/results/buckling.py', 'r', encoding='utf-8') as f:
    buck_content = f.read()

if 'Ned_local:' not in buck_content:
    target = '    Ned_distortional: float = 0.0\n'
    replacement = ('    Ned_distortional: float = 0.0\n'
                   '    Ned_local: float = 0.0       # Axial resistance after local buckling (N) [Sheet2 C54]\n'
                   '    Ned_local_kN: float = 0.0    # Axial resistance after local buckling (kN)\n')
    buck_content = buck_content.replace(target, replacement)
    
    with open('core/results/buckling.py', 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(buck_content)
    print("Updated core/results/buckling.py")
else:
    print("core/results/buckling.py already has Ned_local")

# 3. Update core/distortional_buckling.py
with open('core/distortional_buckling.py', 'r', encoding='utf-8') as f:
    dist_content = f.read()

if 'res.Ned_local = Ned' not in dist_content:
    target = '        res.Ned_distortional = Ned\n'
    replacement = ('        res.Ned_distortional = Ned\n'
                   '        res.Ned_local = Ned\n'
                   '        res.Ned_local_kN = Ned / 1000.0\n'
                   '        if hasattr(eff, "Ned_local"):\n'
                   '            eff.Ned_local = Ned\n'
                   '            eff.Ned_local_kN = Ned / 1000.0\n')
    dist_content = dist_content.replace(target, replacement)
    
    with open('core/distortional_buckling.py', 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(dist_content)
    print("Updated core/distortional_buckling.py")
else:
    print("core/distortional_buckling.py already has res.Ned_local")



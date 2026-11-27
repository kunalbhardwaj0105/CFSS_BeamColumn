with open("main.py", "r", encoding="utf-8") as f:
    text = f.read()

target = """    "Section": "Program_Benchmark",
    "Height": 153.95,
    "Width": 62.79,
    "Thickness": 0.8,
    "Lip": 25.37,
    "Radius": 0.0,
    "Length": 1828.8,
    "P": 1.0,
    "Mx": 0.0,
    "My": 0.0,
    "Fy": 242.0,"""

replacement = """    "Section": "Program_Benchmark",
    "Height": 174.94,
    "Width": 64.27,
    "Thickness": 1.51,
    "Lip": 17.96,
    "Radius": 0.0,
    "Length": 1828.8,
    "P": 1.0,
    "Mx": 0.0,
    "My": 0.0,
    "Fy": 447.0,"""

target = target.replace("\r\n", "\n")
replacement = replacement.replace("\r\n", "\n")
text_norm = text.replace("\r\n", "\n")

if target in text_norm:
    text_norm = text_norm.replace(target, replacement)
    with open("main.py", "w", encoding="utf-8") as f:
        f.write(text_norm)
    print("main.py patched successfully to 174.94!")
else:
    print("Target not found in main.py!")


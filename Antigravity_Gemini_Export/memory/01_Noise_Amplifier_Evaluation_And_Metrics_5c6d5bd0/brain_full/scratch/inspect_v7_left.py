from pathlib import Path

asc_p = Path(r"C:\Projects\JEF2140_Noise_Ampilfer\Simulation\No_Virtual_GND\New_3Branch_100k_1M_10M.asc")
lines = asc_p.read_bytes().decode("utf-16-le").splitlines()

print("=== FLAGS touching VIN / Vg / x < -1400 ===")
for l in lines:
    if l.startswith("FLAG "):
        parts = l.split()
        x = int(parts[1])
        if x < -1400 or parts[3].upper() in ("VIN", "VG"):
            print(" ", l)

print("\n=== WIRES with min(x1,x2) < -1400 ===")
for l in lines:
    if l.startswith("WIRE "):
        _, x1, y1, x2, y2 = l.split()
        if min(int(x1), int(x2)) < -1400:
            print(" ", l)

print("\n=== SYMBOLS with x < -1400 ===")
for i, l in enumerate(lines):
    if l.startswith("SYMBOL ") and int(l.split()[2]) < -1400:
        attrs = []
        for j in range(i + 1, min(i + 6, len(lines))):
            if lines[j].startswith(("SYMBOL ", "WIRE ", "FLAG ", "TEXT ")):
                break
            if lines[j].startswith("SYMATTR "):
                attrs.append(lines[j])
        print(" ", l, "|", " | ".join(attrs))

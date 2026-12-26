import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

sc = Path(r"C:\Users\GoodUser\.gemini\antigravity\brain\5c6d5bd0-46ff-4c28-9655-4178169e67e9\scratch")
root = ET.parse(sc / "lna_test_netlist.xml").getroot()

print("=== 1. LNA_Test SHEETS SUMMARY ===")
sheets = {}
for c in root.findall("./components/comp"):
    sp = c.find("sheetpath").attrib.get("names", "")
    sheets.setdefault(sp, []).append((c.attrib["ref"], c.findtext("value") or "", c.findtext("footprint") or ""))
for sp, lst in sorted(sheets.items()):
    print(f"  {sp:<25} ({len(lst):3d} comps)")

print("\n=== 2. COMPOSITE_AMP (Front-end) vs v6 Simulation ===")
for r, v, fp in sorted(sheets.get("/Composite_AMP/", [])):
    print(f"  {r:<6} {v:<22} fp={fp[:45]}")

print("\n=== 3. GAINNET + SALLEN-KEY_FILTER + BIAS ===")
for sp in ("/GainNet/", "/Sallen-Key_Filter/", "/Bias/"):
    print(f"--- {sp} ---")
    for r, v, fp in sorted(sheets.get(sp, [])):
        print(f"  {r:<6} {v:<22} fp={fp[:45]}")

print("\n=== 4. INPUT STAGES (IN1_HighFreq / IN2_LowFreq / Direct) ===")
for sp in ("/IN1_HighFreq/", "/IN2_LowFreq/", "/Direct/"):
    print(f"--- {sp} ---")
    for r, v, fp in sorted(sheets.get(sp, [])):
        print(f"  {r:<6} {v:<22} fp={fp[:45]}")

print("\n=== 5. POWER SHEET ACTIVE/KEY PARTS ===")
for r, v, fp in sorted(sheets.get("/Power/", [])):
    if r[0] in ("U", "Q", "B", "J", "D", "F", "L"):
        print(f"  {r:<6} {v:<26} fp={fp[:45]}")

print("\n=== 6. MCU (U23 STM32G071) CONNECTED PINS ===")
conn_cnt = 0
for n in root.findall("./nets/net"):
    nodes = [(nd.attrib["ref"], nd.attrib["pin"], nd.attrib.get("pinfunction", "")) for nd in n.findall("node")]
    u23 = [x for x in nodes if x[0] == "U23"]
    if u23 and len(nodes) > 1:
        conn_cnt += 1
        others = [f"{r}.{p}" for r, p, _ in nodes if r != "U23"]
        nm = n.attrib["name"]
        print(f"  {nm:<28} U23.{u23[0][1]}({u23[0][2]}) -> {others[:5]}")
print(f"Total connected U23 pins: {conn_cnt} / 48")

print("\n=== 7. TOP ERC ERRORS IN LNA_Test (DETAILS) ===")
erc = json.loads((sc / "erc_lna_test.json").read_text(encoding="utf-8"))
for sh in erc.get("sheets", []):
    es = [v for v in sh.get("violations", []) if v.get("severity") == "error"]
    if not es:
        continue
    print(f"  Sheet {sh.get('path')} ({len(es)} errors):")
    c = Counter(v.get("type") for v in es)
    print("    types:", dict(c))
    for v in es[:5]:
        print("    -", v.get("type"), ":", v.get("description"))

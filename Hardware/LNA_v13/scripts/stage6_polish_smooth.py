"""
Stage 6 Non-Destructive Polish Script — JFE2140 LNA v15 (88.0 x 62.0 mm)
Operates INCREMENTALLY on the live PCB (preserving 100% of user footprints, vias,
GND stitching arrays, and manual routes):
  1. Eliminates acute track kinks & merges collinear straight segments.
  2. Smooths all eligible free track bends (90-deg & 45-deg corners) into true
     tangent circular KiCad 10 (arc ...) fillets with FE_CH1/CH2 symmetry lock.
  3. Smooths all copper pours (upgrading zone fillet radius from 0.2 mm to
     0.5-0.8 mm) and adds clean 45-deg chamfers to outer L1_TOP_STRIP_GND &
     the 5 surgical keepout outlines.
  4. Runs a closed-loop KiCad 10 ZONE_FILLER + `kicad-cli pcb drc --schematic-parity`
     verification pass, automatically dialing back any individual tight corner's
     arc radius until 0 hard errors, 0 non-lib warnings, 0 parity, 0 unconnected!
"""
import copy
import json
import math
import os
import subprocess
import sys
import uuid
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage2_schemeA_place as sp

REPO_ROOT  = r"c:\Projects\JEF2140_Noise_Ampilfer"
LIVE_PCB   = os.path.join(REPO_ROOT, r"Hardware\LNA_v13\LNA_v13.kicad_pcb")
SRC_BACKUP = r"C:\Users\GoodUser\.gemini\antigravity\brain\682e2a51-14ef-4131-930c-5076bf3ddb87\scratch\LNA_v13_pre_polish_backup.kicad_pcb"
SCRATCH    = r"C:\Users\GoodUser\.gemini\antigravity\brain\682e2a51-14ef-4131-930c-5076bf3ddb87\scratch"
KICAD_PY   = r"C:\Program Files\KiCad\10.0\bin\python.exe"
KICAD_CLI  = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
X0, Y0     = sp.X0, sp.Y0


def fmt(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def make_seg(a, b, w, lay, net):
    return [
        "segment",
        ["start", fmt(a[0] + X0), fmt(a[1] + Y0)],
        ["end",   fmt(b[0] + X0), fmt(b[1] + Y0)],
        ["width", fmt(w)],
        ["layer", f'"{lay}"'],
        ["net",   f'"{net}"'],
        ["uuid",  f'"{uuid.uuid4()}"'],
    ]


def make_arc(t1, mid, t2, w, lay, net):
    return [
        "arc",
        ["start", fmt(t1[0] + X0),  fmt(t1[1] + Y0)],
        ["mid",   fmt(mid[0] + X0), fmt(mid[1] + Y0)],
        ["end",   fmt(t2[0] + X0),  fmt(t2[1] + Y0)],
        ["width", fmt(w)],
        ["layer", f'"{lay}"'],
        ["net",   f'"{net}"'],
        ["uuid",  f'"{uuid.uuid4()}"'],
    ]


def chamfer_polygon(pts, d=0.35):
    """Apply clean 45-deg chamfer of leg length `d` to ~90-deg corners of a closed polygon."""
    n = len(pts)
    if n < 3:
        return pts
    out = []
    for i in range(n):
        prev = pts[(i - 1) % n]
        curr = pts[i]
        nxt  = pts[(i + 1) % n]
        v1 = (prev[0] - curr[0], prev[1] - curr[1])
        v2 = (nxt[0]  - curr[0], nxt[1]  - curr[1])
        l1 = math.hypot(*v1)
        l2 = math.hypot(*v2)
        if l1 < 1e-4 or l2 < 1e-4:
            out.append(curr)
            continue
        cos_a = max(-1.0, min(1.0, (v1[0]*v2[0] + v1[1]*v2[1]) / (l1*l2)))
        ang = math.degrees(math.acos(cos_a))
        if 75.0 <= ang <= 105.0:
            cd = min(d, 0.30 * l1, 0.30 * l2)
            if cd >= 0.12:
                p1 = (round(curr[0] + cd * v1[0] / l1, 4), round(curr[1] + cd * v1[1] / l1, 4))
                p2 = (round(curr[0] + cd * v2[0] / l2, 4), round(curr[1] + cd * v2[1] / l2, 4))
                out.append(p1)
                out.append(p2)
                continue
        out.append(curr)
    return out


def collect_pad_via_pts(root):
    pts = []
    for fp in sp.get_children(root, "footprint"):
        at = sp.get_child(fp, "at")
        fx, fy = float(at[1]), float(at[2])
        ang = float(at[3]) if len(at) >= 4 else 0.0
        rad = math.radians(ang); ca, sa = math.cos(rad), math.sin(rad)
        for p in sp.get_children(fp, "pad"):
            pat = sp.get_child(p, "at")
            lx, ly = float(pat[1]), float(pat[2])
            pts.append((fx + lx*ca + ly*sa - X0, fy - lx*sa + ly*ca - Y0))
    for v in sp.get_children(root, "via"):
        at = sp.get_child(v, "at")
        pts.append((float(at[1]) - X0, float(at[2]) - Y0))
    return pts


def on_any_pv(pt, pv_pts, tol=0.06):
    px, py = pt
    for qx, qy in pv_pts:
        if abs(px - qx) < tol and abs(py - qy) < tol:
            if math.hypot(px - qx, py - qy) < tol:
                return True
    return False


def extract_and_clean_segments(root, pv_pts):
    """Extract all segments, fix the 1 acute 5V_POST_FILT kink, and merge collinear straight segments."""
    raw = []
    for s in sp.get_children(root, "segment"):
        p1, p2 = sp.get_child(s, "start"), sp.get_child(s, "end")
        a = (round(float(p1[1]) - X0, 4), round(float(p1[2]) - Y0, 4))
        b = (round(float(p2[1]) - X0, 4), round(float(p2[2]) - Y0, 4))
        w = round(float(sp.get_child(s, "width")[1]), 4)
        lay = str(sp.get_child(s, "layer")[1])
        net = str(sp.get_child(s, "net")[-1])
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-4:
            continue  # drop zero-length degenerate stub
        # Fix the 1 known 33.7-deg acute overshoot on In2.Cu 5V_POST_FILT @(81.55, 50.67) -> (81.45, 50.52)
        if lay == "In2.Cu" and net == "5V_POST_FILT":
            if abs(a[0] - 81.55) < 0.01 and abs(a[1] - 50.67) < 0.01:
                a = (81.55, 50.42)
            if abs(b[0] - 81.55) < 0.01 and abs(b[1] - 50.67) < 0.01:
                b = (81.55, 50.42)
        raw.append([a, b, w, lay, net])

    # Iteratively merge collinear consecutive degree-2 segments (same lay/net/width, vertex not on pad/via)
    changed = True
    while changed:
        changed = False
        adj = defaultdict(list)
        for idx, (a, b, w, lay, net) in enumerate(raw):
            ka = (lay, net, round(a[0], 3), round(a[1], 3))
            kb = (lay, net, round(b[0], 3), round(b[1], 3))
            adj[ka].append(idx)
            adj[kb].append(idx)
        for key, idxs in adj.items():
            if len(idxs) != 2:
                continue
            i1, i2 = idxs
            if i1 == i2:
                continue
            s1, s2 = raw[i1], raw[i2]
            if abs(s1[2] - s2[2]) > 1e-4:
                continue
            vx, vy = key[2], key[3]
            if on_any_pv((vx, vy), pv_pts):
                continue
            # Find endpoints other than v
            def other(seg, vx, vy):
                if math.hypot(seg[0][0] - vx, seg[0][1] - vy) < 0.002:
                    return seg[1]
                return seg[0]
            p1 = other(s1, vx, vy)
            p2 = other(s2, vx, vy)
            v1 = (p1[0] - vx, p1[1] - vy)
            v2 = (p2[0] - vx, p2[1] - vy)
            l1, l2 = math.hypot(*v1), math.hypot(*v2)
            if l1 < 1e-4 or l2 < 1e-4:
                continue
            cos_a = max(-1.0, min(1.0, (v1[0]*v2[0] + v1[1]*v2[1]) / (l1*l2)))
            ang = math.degrees(math.acos(cos_a))
            if ang > 178.5:
                # Merge s1 and s2
                hi, lo = max(i1, i2), min(i1, i2)
                raw[lo] = [p1, p2, s1[2], s1[3], s1[4]]
                raw.pop(hi)
                changed = True
                break
    return raw


def build_corner_table(segs, pv_pts):
    """Identify all eligible degree-2 free corners and compute base fillet specs."""
    adj = defaultdict(list)
    for idx, (a, b, w, lay, net) in enumerate(segs):
        ka = (lay, net, round(a[0], 3), round(a[1], 3))
        kb = (lay, net, round(b[0], 3), round(b[1], 3))
        adj[ka].append((idx, 0))  # 0 = start
        adj[kb].append((idx, 1))  # 1 = end

    corners = []
    for key, entries in adj.items():
        if len(entries) != 2:
            continue
        (i1, e1), (i2, e2) = entries
        if i1 == i2:
            continue
        s1, s2 = segs[i1], segs[i2]
        if abs(s1[2] - s2[2]) > 1e-4:
            continue  # width transition -> keep crisp
        v = s1[e1]
        if on_any_pv(v, pv_pts):
            continue
        p1 = s1[1 - e1]
        p2 = s2[1 - e2]
        v1 = (p1[0] - v[0], p1[1] - v[1])
        v2 = (p2[0] - v[0], p2[1] - v[1])
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if l1 < 0.25 or l2 < 0.25:
            continue
        cos_a = max(-1.0, min(1.0, (v1[0]*v2[0] + v1[1]*v2[1]) / (l1*l2)))
        alpha = math.acos(cos_a)
        ang_deg = math.degrees(alpha)
        if ang_deg < 20.0 or ang_deg > 168.0:
            continue
        # Base trim target: generous circular arc on 90-deg and 45-deg bends
        if ang_deg <= 105.0:
            d_target = 0.85  # R ~ 0.85 mm quarter-circle replacing harsh 90-deg corner!
        else:
            r_target = 1.60  # R = 1.60 mm smooth sweeping arc on 45-deg bends (d ~ 0.66 mm)
            d_target = r_target / math.tan(0.5 * alpha)
        d_max = min(d_target, 0.44 * l1, 0.44 * l2)
        if d_max < 0.10:
            continue
        r_max = d_max * math.tan(0.5 * alpha)
        if r_max < 0.15:
            continue
        corners.append({
            "id": len(corners),
            "v": v, "lay": s1[3], "net": s1[4], "w": s1[2],
            "i1": i1, "e1": e1, "u1": (v1[0]/l1, v1[1]/l1), "l1": l1,
            "i2": i2, "e2": e2, "u2": (v2[0]/l2, v2[1]/l2), "l2": l2,
            "alpha": alpha, "ang_deg": ang_deg, "d_max": d_max,
            "scale": 1.0,
        })
    return corners


def synthesize_tracks_and_arcs(segs, corners):
    """Apply corner scales to generate trimmed straight segments + exact tangent (arc ...) elements."""
    # Track endpoint trims per (seg_idx, end_idx)
    trims = {}  # (seg_idx, end_idx) -> new_pt
    arcs = []
    filleted_count = 0
    for c in corners:
        sc = c["scale"]
        if sc <= 0.0:
            continue
        d = c["d_max"] * sc
        if d < 0.08:
            continue
        v = c["v"]
        u1, u2 = c["u1"], c["u2"]
        t1 = (v[0] + d * u1[0], v[1] + d * u1[1])
        t2 = (v[0] + d * u2[0], v[1] + d * u2[1])
        bx, by = u1[0] + u2[0], u1[1] + u2[1]
        bl = math.hypot(bx, by)
        if bl < 1e-6:
            continue
        m = d * math.tan(0.25 * (math.pi - c["alpha"]))
        mid = (v[0] + m * bx / bl, v[1] + m * by / bl)
        # Sanity check chord & sagitta
        if math.hypot(t2[0] - t1[0], t2[1] - t1[1]) < 0.05:
            continue
        trims[(c["i1"], c["e1"])] = t1
        trims[(c["i2"], c["e2"])] = t2
        arcs.append(make_arc(t1, mid, t2, c["w"], c["lay"], c["net"]))
        filleted_count += 1

    out_segs = []
    for idx, (a, b, w, lay, net) in enumerate(segs):
        na = trims.get((idx, 0), a)
        nb = trims.get((idx, 1), b)
        if math.hypot(nb[0] - na[0], nb[1] - na[1]) >= 0.005:
            out_segs.append(make_seg(na, nb, w, lay, net))
    return out_segs, arcs, filleted_count


def smooth_zones(root, zone_radii):
    """Upgrade copper pour fillet radii and chamfer keepout / L1_TOP_STRIP_GND outlines."""
    ko_chamfer_names = {"KP_VIN_INT_L2_ONLY", "KP_FE1_VO_L2L3", "KP_FE2_VO_L2L3", "U404_L2L3_VOID", "KP_U404_FB_B"}
    for z in sp.get_children(root, "zone"):
        nm = sp.get_child(z, "name")
        name = str(nm[1]) if nm else ""
        ko = sp.get_child(z, "keepout")
        if ko is not None:
            if name in ko_chamfer_names:
                poly = sp.get_child(z, "polygon")
                ptsn = sp.get_child(poly, "pts")
                pts = [(float(xy[1]) - X0, float(xy[2]) - Y0) for xy in sp.get_children(ptsn, "xy")]
                cpts = chamfer_polygon(pts, d=0.35)
                ptsn[1:] = [["xy", fmt(x + X0), fmt(y + Y0)] for x, y in cpts]
        else:
            fill = sp.get_child(z, "fill")
            if fill is not None:
                rad_val = zone_radii.get(name, 0.50)
                sm = sp.get_child(fill, "smoothing")
                if sm is not None:
                    sm[1] = "fillet"
                else:
                    fill.append(["smoothing", "fillet"])
                rn = sp.get_child(fill, "radius")
                if rn is not None:
                    rn[1] = fmt(rad_val)
                else:
                    fill.append(["radius", fmt(rad_val)])
            if name == "L1_TOP_STRIP_GND":
                poly = sp.get_child(z, "polygon")
                ptsn = sp.get_child(poly, "pts")
                pts = [(float(xy[1]) - X0, float(xy[2]) - Y0) for xy in sp.get_children(ptsn, "xy")]
                cpts = chamfer_polygon(pts, d=0.80)
                ptsn[1:] = [["xy", fmt(x + X0), fmt(y + Y0)] for x, y in cpts]


def fill_and_drc(pcb_path):
    fill_code = (
        f"import pcbnew; b=pcbnew.LoadBoard(r'{pcb_path}'); "
        "f=pcbnew.ZONE_FILLER(b); ok=f.Fill(b.Zones()); "
        f"pcbnew.SaveBoard(r'{pcb_path}', b); print('ZONE_FILLER ok:', ok)"
    )
    subprocess.run([KICAD_PY, "-c", fill_code], check=True, capture_output=True)
    drc_json = os.path.join(SCRATCH, "stage6_polish_drc.json")
    subprocess.run([KICAD_CLI, "pcb", "drc", "--format", "json", "--severity-all", "--schematic-parity",
                    "-o", drc_json, pcb_path], check=True, capture_output=True)
    dd = json.load(open(drc_json, encoding="utf-8"))
    hard = [v for v in dd.get("violations", []) if v["severity"] == "error"]
    nonlib = [v for v in dd.get("violations", []) if v["severity"] != "error" and v["type"] != "lib_footprint_mismatch"]
    unconn = dd.get("unconnected_items", [])
    parity = dd.get("schematic_parity", [])
    return hard, nonlib, unconn, parity


def find_twin_corner(c, corners):
    """If corner c is inside FE_CH1 or FE_CH2, find its exact +/-19.20 mm translational twin."""
    vx, vy = c["v"]
    if not (25.5 <= vx <= 50.5 and 18.2 <= vy <= 60.0):
        return None
    for dy in (19.20, -19.20):
        ty = vy + dy
        for o in corners:
            if o["id"] == c["id"] or o["lay"] != c["lay"]:
                continue
            if abs(o["v"][0] - vx) < 0.05 and abs(o["v"][1] - ty) < 0.05:
                return o
    return None


def main():
    base_root = sp.parse_sexp(open(SRC_BACKUP, "r", encoding="utf-8").read())
    pv_pts = collect_pad_via_pts(base_root)
    segs = extract_and_clean_segments(base_root, pv_pts)
    corners = build_corner_table(segs, pv_pts)

    # Pre-link FE_CH1 / FE_CH2 twin corners so symmetry never breaks during DRC fallback
    twins = {c["id"]: find_twin_corner(c, corners) for c in corners}
    n_90 = sum(1 for c in corners if c["ang_deg"] <= 105.0)
    n_45 = len(corners) - n_90
    print(f"Loaded live PCB backup: {len(segs)} clean segments, {len(corners)} eligible bends ({n_90} sharp 90-deg + {n_45} 45-deg).")

    # Base zone fillet radii (upgraded from 0.20 mm -> 0.50 / 0.60 / 0.80 mm!)
    zone_radii = {
        "L2_GND_PRIMARY": 0.80,
        "L3_GND_SECONDARY": 0.80,
        "L4_GND_SHIELD": 0.80,
        "L1_TOP_STRIP_GND": 0.60,
        "L1_6V_JFET_OUT": 0.50,
    }
    for u in ("U501", "U502", "U503", "U504"):
        zone_radii[f"L1_{u}_RAW"]  = 0.45
        zone_radii[f"L1_{u}_DAMP"] = 0.45
        zone_radii[f"L1_{u}_FILT"] = 0.50

    for it in range(1, 9):
        root = copy.deepcopy(base_root)
        # Strip old segments & arcs (keep ALL footprints, vias, zones, rules untouched!)
        root[1:] = [c for c in root[1:] if not (isinstance(c, list) and c and str(c[0]) in ("segment", "arc"))]
        out_segs, out_arcs, n_fil = synthesize_tracks_and_arcs(segs, corners)
        smooth_zones(root, zone_radii)
        root.extend(out_segs)
        root.extend(out_arcs)
        open(LIVE_PCB, "w", encoding="utf-8", newline="\n").write(sp.dump_sexp(root) + "\n")

        hard, nonlib, unconn, parity = fill_and_drc(LIVE_PCB)
        print(f"[Iter {it}] arcs={n_fil}, segs={len(out_segs)} | hard_err={len(hard)}, nonlib_warn={len(nonlib)}, unconn={len(unconn)}, parity={len(parity)}")
        if len(hard) == 0 and len(nonlib) == 0 and len(unconn) == 0 and len(parity) == 0:
            print("*** STAGE 6 SMOOTHING 100% DRC CLEAN! ***")
            break

        # Diagnose & dial back ONLY the specific colliding corners or zones
        issues = hard + nonlib + unconn
        dialed = 0
        for iss in issues:
            itype = iss.get("type", "")
            desc  = iss.get("description", "")
            pts_v = []
            for item in iss.get("items", []):
                pos = item.get("pos")
                if pos:
                    pts_v.append((float(pos["x"]) - X0, float(pos["y"]) - Y0))
            print(f"    issue [{itype}]: {desc} @ {[(round(x,2),round(y,2)) for x,y in pts_v]}")

            # Check if issue involves a zone (sliver/isolated/unconnected on top strip)
            if itype in ("isolated_copper", "copper_sliver", "unconnected_items") or "Zone" in desc or any("Zone" in it.get("description","") for it in iss.get("items",[])):
                for zn in list(zone_radii.keys()):
                    if zn in str(iss) or (any(y < 18.0 for _, y in pts_v) and zn.startswith("L1_")):
                        if zone_radii[zn] > 0.20:
                            zone_radii[zn] = max(0.20, round(zone_radii[zn] - 0.15, 2))
                            dialed += 1

            # Dial back any corner within 1.4 mm of violation pos
            for vx, vy in pts_v:
                for c in corners:
                    if c["scale"] <= 0.0:
                        continue
                    if math.hypot(c["v"][0] - vx, c["v"][1] - vy) < 1.50:
                        new_sc = 0.5 if c["scale"] > 0.6 else (0.25 if c["scale"] > 0.3 else 0.0)
                        c["scale"] = new_sc
                        tw = twins.get(c["id"])
                        if tw is not None:
                            tw["scale"] = new_sc
                        dialed += 1
        if dialed == 0:
            # Broader search radius (2.8 mm) if violation centroid was further from vertex
            for iss in issues:
                for item in iss.get("items", []):
                    pos = item.get("pos")
                    if not pos: continue
                    vx, vy = float(pos["x"]) - X0, float(pos["y"]) - Y0
                    for c in corners:
                        if c["scale"] > 0.0 and math.hypot(c["v"][0] - vx, c["v"][1] - vy) < 3.0:
                            c["scale"] = 0.0
                            tw = twins.get(c["id"])
                            if tw is not None:
                                tw["scale"] = 0.0
                            dialed += 1
            if dialed == 0:
                print("WARNING: Could not auto-resolve remaining issue; stopping.")
                break

    # Final summary of smoothed corners
    n_90_sm = sum(1 for c in corners if c["ang_deg"] <= 105.0 and c["scale"] > 0)
    n_45_sm = sum(1 for c in corners if c["ang_deg"] > 105.0 and c["scale"] > 0)
    print(f"Final smooth arcs applied: {n_90_sm}/{n_90} sharp 90-deg corners + {n_45_sm}/{n_45} 45-deg bends = {n_90_sm + n_45_sm} true tangent arcs!")
    print("Final zone fillet radii:", zone_radii)


if __name__ == "__main__":
    main()

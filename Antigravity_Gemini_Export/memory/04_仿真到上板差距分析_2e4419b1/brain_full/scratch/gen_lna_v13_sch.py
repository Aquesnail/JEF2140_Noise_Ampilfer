"""Generate clean, textbook-grade KiCad 10 hierarchical schematics for JFE2140 LNA v13.

Fixes KiCad 10 auto-repair syntax issues and redraws 02_FE_Channel in the exact
symmetric, continuously-wired analog style of Hardware/LNA_Test/Composite_AMP.kicad_sch,
with clean continuous buses and zero label collisions across all 6 files (7 pages).
"""
from __future__ import annotations

import copy
import json
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT_REPO = Path(r"C:\Projects\JEF2140_Noise_Ampilfer")
PROJ_DIR = ROOT_REPO / "Hardware" / "LNA_v13"
KICAD_SYM_DIR = Path(r"C:\Program Files\KiCad\10.0\share\kicad\symbols")
PROJ_NAME = "LNA_v13"

# Root UUID matches LNA_v13.kicad_pro ("c6ed8377-99a3-5428-b89d-c4db0e824b1d")
_NS = uuid.UUID("a4b2c1d0-2026-4d13-9f00-1a2b3c4d5e6f")


def uid(key: str) -> str:
    return str(uuid.uuid5(_NS, key))


def snap(v: float) -> float:
    return round(round(v / 1.27) * 1.27, 4)


def fmt(v: float) -> str:
    if abs(v - round(v)) < 1e-6:
        return str(int(round(v)))
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


# ---------- Minimal S-expression Parser & Writer ----------
def parse_sexp(text: str) -> list[Any]:
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+', text)
    stack: list[list[Any]] = [[]]
    for tok in tokens:
        if tok == "(":
            lst: list[Any] = []
            stack[-1].append(lst)
            stack.append(lst)
        elif tok == ")":
            stack.pop()
        else:
            stack[-1].append(tok)
    return stack[0]


def unq(s: str) -> str:
    if isinstance(s, str) and len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return str(s)


def q(s: str) -> str:
    esc = str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\r\n", "\\n").replace("\n", "\\n")
    return f'"{esc}"'


def sexp_to_str(node: Any, indent: int = 0) -> str:
    if not isinstance(node, list):
        return str(node)
    if not node:
        return "()"
    if all(not isinstance(c, list) for c in node) and len(node) <= 8:
        return "(" + " ".join(str(c) for c in node) + ")"
    pad = "\t" * indent
    cpad = "\t" * (indent + 1)
    head = str(node[0])
    parts = [f"({head}"]
    idx = 1
    while idx < len(node) and not isinstance(node[idx], list):
        parts.append(f" {node[idx]}")
        idx += 1
    if idx == len(node):
        return "".join(parts) + ")"
    for child in node[idx:]:
        parts.append("\n" + cpad + sexp_to_str(child, indent + 1))
    parts.append("\n" + pad + ")")
    return "".join(parts)


# Upgrade embedded lib_symbol properties to KiCad 10 canonical form (hide yes outside effects)
def normalize_lib_sym(node: Any) -> Any:
    if not isinstance(node, list) or not node:
        return node
    head = node[0]
    if head == "property":
        name_tok = node[1]
        val_tok = node[2]
        out = ["property", name_tok, val_tok]
        hide_flag = False
        has_show = False
        has_dna = False
        for c in node[3:]:
            if isinstance(c, list) and c:
                if c[0] == "hide":
                    hide_flag = (len(c) > 1 and c[1] == "yes")
                    continue
                if c[0] == "show_name":
                    has_show = True
                    out.append(c)
                    continue
                if c[0] == "do_not_autoplace":
                    has_dna = True
                    out.append(c)
                    continue
                if c[0] == "effects":
                    neff = ["effects"]
                    for ec in c[1:]:
                        if isinstance(ec, list) and ec and ec[0] == "hide":
                            hide_flag = (len(ec) > 1 and ec[1] == "yes")
                        elif ec == "hide":
                            hide_flag = True
                        elif isinstance(ec, list) and ec and ec[0] == "font":
                            nf = ["font"]
                            for fc in ec[1:]:
                                if fc == "bold":
                                    nf.append(["bold", "yes"])
                                elif fc == "italic":
                                    nf.append(["italic", "yes"])
                                else:
                                    nf.append(fc)
                            neff.append(nf)
                        else:
                            neff.append(ec)
                    out.append(neff)
                    continue
            out.append(c)
        if hide_flag:
            out.insert(4, ["hide", "yes"])
        if not has_show:
            out.insert(4, ["show_name", "no"])
        if not has_dna:
            out.insert(4, ["do_not_autoplace", "no"])
        return out
    return [normalize_lib_sym(c) if isinstance(c, list) else c for c in node]


# ---------- Symbol Library Loader & Flattener ----------
@dataclass
class PinInfo:
    number: str
    name: str
    etype: str
    x: float
    y: float
    unit: int


class LibManager:
    def __init__(self) -> None:
        self._libs: dict[str, dict[str, list[Any]]] = {}
        self._cache: dict[str, tuple[list[Any], list[PinInfo], dict[str, str]]] = {}

    def _lib_path(self, lib_name: str) -> Path:
        if lib_name == "lcsc_imported":
            return PROJ_DIR / "libs" / "lcsc" / "symbols" / "lcsc_imported.kicad_sym"
        if lib_name == "stm32":
            return PROJ_DIR / "libs" / "project" / "lna_mcu.kicad_sym"
        if lib_name == "lna_v13_parts":
            return PROJ_DIR / "libs" / "project" / "lna_v13_parts.kicad_sym"
        return KICAD_SYM_DIR / f"{lib_name}.kicad_sym"

    def _load_lib(self, lib_name: str) -> dict[str, list[Any]]:
        if lib_name in self._libs:
            return self._libs[lib_name]
        tree = parse_sexp(self._lib_path(lib_name).read_text(encoding="utf-8"))
        syms: dict[str, list[Any]] = {}
        for item in tree[0][1:]:
            if isinstance(item, list) and item and item[0] == "symbol":
                syms[unq(item[1])] = item
        self._libs[lib_name] = syms
        return syms

    def get(self, lib_id: str) -> tuple[list[Any], list[PinInfo], dict[str, str]]:
        if lib_id in self._cache:
            return self._cache[lib_id]
        lib_name, sym_name = lib_id.split(":", 1)
        syms = self._load_lib(lib_name)
        raw = copy.deepcopy(syms[sym_name])
        ext = None
        for item in raw[2:]:
            if isinstance(item, list) and item and item[0] == "extends":
                ext = unq(item[1])
                break
        if ext:
            parent = copy.deepcopy(syms[ext])
            child_props: dict[str, list[Any]] = {}
            for item in raw[2:]:
                if isinstance(item, list) and item and item[0] == "property":
                    child_props[unq(item[1])] = item
            merged: list[Any] = ["symbol", q(lib_id)]
            seen_props: set[str] = set()
            for item in parent[2:]:
                if isinstance(item, list) and item and item[0] == "property":
                    pn = unq(item[1])
                    seen_props.add(pn)
                    merged.append(child_props.get(pn, item))
                elif isinstance(item, list) and item and item[0] == "symbol":
                    sub = copy.deepcopy(item)
                    old_sub = unq(sub[1])
                    sub[1] = q(re.sub(rf"^{re.escape(ext)}_", f"{sym_name}_", old_sub))
                    merged.append(sub)
                else:
                    merged.append(item)
            for pn, pitem in child_props.items():
                if pn not in seen_props:
                    merged.append(pitem)
            sym_node = merged
        else:
            raw[1] = q(lib_id)
            sym_node = raw

        sym_node = normalize_lib_sym(sym_node)
        props: dict[str, str] = {}
        pins: list[PinInfo] = []
        for item in sym_node[2:]:
            if not isinstance(item, list) or not item:
                continue
            if item[0] == "property":
                props[unq(item[1])] = unq(item[2])
            elif item[0] == "symbol":
                sub_name = unq(item[1])
                m_u = re.search(r"_(\d+)_(\d+)$", sub_name)
                unit_num = int(m_u.group(1)) if m_u else 0
                style_num = int(m_u.group(2)) if m_u else 1
                if style_num not in (0, 1):
                    continue
                for g in item[2:]:
                    if isinstance(g, list) and g and g[0] == "pin":
                        etype = str(g[1])
                        px = py = 0.0
                        pname = pnum = ""
                        for attr in g[3:]:
                            if isinstance(attr, list) and attr:
                                if attr[0] == "at":
                                    px, py = float(attr[1]), float(attr[2])
                                elif attr[0] == "name":
                                    pname = unq(attr[1])
                                elif attr[0] == "number":
                                    pnum = unq(attr[1])
                        pins.append(PinInfo(pnum, pname, etype, px, py, unit_num))
        self._cache[lib_id] = (sym_node, pins, props)
        return sym_node, pins, props


LIBS = LibManager()


def pin_world(pin: PinInfo, sx: float, sy: float, angle: int = 0, mirror: str | None = None) -> tuple[float, float]:
    px, py = pin.x, pin.y
    if mirror == "x":
        py = -py
    elif mirror == "y":
        px = -px
    a = angle % 360
    if a == 0:
        rx, ry = px, py
    elif a == 90:
        rx, ry = -py, px
    elif a == 180:
        rx, ry = -px, -py
    elif a == 270:
        rx, ry = py, -px
    else:
        raise ValueError(f"Unsupported angle {angle}")
    return (round(sx + rx, 4), round(sy - ry, 4))


# ---------- Canonical KiCad 10 Schematic Builder ----------
@dataclass
class PlacedSym:
    lib_id: str
    ref: str
    value: str
    footprint: str
    x: float
    y: float
    angle: int = 0
    mirror: str | None = None
    unit: int = 1
    lcsc: str = ""
    desc: str = ""
    datasheet: str = ""
    dnp: bool = False
    in_bom: bool = True
    is_power: bool = False
    instances: list[tuple[str, str]] = field(default_factory=list)
    uuid_str: str = ""
    ref_offset: tuple[float, float] = (0.0, -5.08)
    val_offset: tuple[float, float] = (0.0, 5.08)
    ref_just: str = "center"
    val_just: str = "center"


class SheetBuilder:
    def __init__(self, filename: str, title: str, sheet_path: str, is_root: bool = False,
                 paper: str = "A3", extra_instance_paths: list[str] | None = None) -> None:
        self.filename = filename
        self.title = title
        self.sheet_path = sheet_path
        self.is_root = is_root
        self.paper = paper
        self.extra_instance_paths = extra_instance_paths or []
        self.syms: list[PlacedSym] = []
        self.used_libs: set[str] = set()
        self.wires: list[tuple[float, float, float, float]] = []
        self.junctions: list[tuple[float, float]] = []
        self.no_connects: list[tuple[float, float]] = []
        self.labels: list[tuple[str, float, float, int]] = []
        self.glabels: list[tuple[str, float, float, int, str]] = []
        self.hlabels: list[tuple[str, float, float, int, str]] = []
        self.texts: list[tuple[str, float, float, float, bool]] = []
        self.rects: list[tuple[float, float, float, float]] = []
        self.subsheets: list[dict[str, Any]] = []
        self._pwr_idx = 0
        self._flag_idx = 0
        self._seen_key = 0

    def _next_uid(self, tag: str) -> str:
        self._seen_key += 1
        return uid(f"{self.filename}:{self.sheet_path}:{tag}:{self._seen_key}")

    def box(self, x1: float, y1: float, x2: float, y2: float, title: str) -> None:
        self.rects.append((snap(x1), snap(y1), snap(x2), snap(y2)))
        self.texts.append((title, snap(x1) + 2.54, snap(y1) + 3.81, 1.9, True))

    def note(self, text: str, x: float, y: float, size: float = 1.27, bold: bool = False) -> None:
        self.texts.append((text, round(x, 4), round(y, 4), size, bold))

    def wire(self, x1: float, y1: float, x2: float, y2: float) -> None:
        x1, y1, x2, y2 = round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4)
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        self.wires.append((x1, y1, x2, y2))

    def poly(self, pts: list[tuple[float, float]]) -> None:
        for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
            self.wire(x1, y1, x2, y2)

    def junc(self, x: float, y: float) -> None:
        pt = (round(x, 4), round(y, 4))
        if pt not in self.junctions:
            self.junctions.append(pt)

    def nc(self, x: float, y: float) -> None:
        self.no_connects.append((round(x, 4), round(y, 4)))

    def lbl(self, name: str, x: float, y: float, angle: int = 0) -> None:
        self.labels.append((name, round(x, 4), round(y, 4), angle))

    def glbl(self, name: str, x: float, y: float, angle: int = 0, shape: str = "bidirectional") -> None:
        self.glabels.append((name, round(x, 4), round(y, 4), angle, shape))

    def hlbl(self, name: str, x: float, y: float, angle: int = 0, shape: str = "bidirectional") -> None:
        self.hlabels.append((name, round(x, 4), round(y, 4), angle, shape))

    def add(self, lib_id: str, ref: str, value: str, x: float, y: float, *,
            footprint: str | None = None, angle: int = 0, mirror: str | None = None,
            unit: int = 1, lcsc: str = "", desc: str = "", datasheet: str = "",
            dnp: bool = False, in_bom: bool = True, is_power: bool = False,
            inst_refs: dict[str, str] | None = None,
            ref_offset: tuple[float, float] = (0.0, -5.08),
            val_offset: tuple[float, float] = (0.0, 5.08),
            ref_just: str = "center", val_just: str = "center") -> PlacedSym:
        _, _, dprops = LIBS.get(lib_id)
        fp = footprint if footprint is not None else dprops.get("Footprint", "")
        lc = lcsc or dprops.get("LCSC", "")
        ds = desc or dprops.get("Description", "")
        dsh = datasheet or dprops.get("Datasheet", "")
        if dsh == "~":
            dsh = ""
        x, y = round(x, 4), round(y, 4)
        insts: list[tuple[str, str]] = []
        if inst_refs:
            for pth, rname in inst_refs.items():
                insts.append((pth, rname))
        else:
            insts.append((self.sheet_path, ref))
            for ep in self.extra_instance_paths:
                insts.append((ep, ref))
        ps = PlacedSym(
            lib_id=lib_id, ref=ref, value=value, footprint=fp,
            x=x, y=y, angle=angle, mirror=mirror, unit=unit,
            lcsc=lc, desc=ds, datasheet=dsh, dnp=dnp, in_bom=in_bom, is_power=is_power,
            instances=insts, uuid_str=self._next_uid(f"sym_{ref}_{unit}"),
            ref_offset=ref_offset, val_offset=val_offset,
            ref_just=ref_just, val_just=val_just,
        )
        self.syms.append(ps)
        self.used_libs.add(lib_id)
        return ps

    def pin_xy(self, sym: PlacedSym, pin_num: str) -> tuple[float, float]:
        _, pins, _ = LIBS.get(sym.lib_id)
        matches = [p for p in pins if p.number == str(pin_num) and (p.unit == sym.unit or p.unit == 0)]
        if not matches:
            matches = [p for p in pins if p.number == str(pin_num)]
        if not matches:
            raise KeyError(f"Pin {pin_num} not found on {sym.lib_id} (unit {sym.unit}) for {sym.ref}")
        return pin_world(matches[0], sym.x, sym.y, sym.angle, sym.mirror)

    def net_pin(self, sym: PlacedSym, pin_num: str, net: str, *, dx: float = 0.0, dy: float = 0.0,
                kind: str = "global", shape: str = "bidirectional", angle: int = 0) -> tuple[float, float]:
        px, py = self.pin_xy(sym, pin_num)
        ex, ey = round(px + dx, 4), round(py + dy, 4)
        self.wire(px, py, ex, ey)
        if net == "GND":
            self.gnd_at(ex, ey)
        elif net == "+3V3":
            self.p3v3_at(ex, ey)
        elif kind == "hier":
            self.hlbl(net, ex, ey, angle=angle, shape=shape)
        elif kind == "local":
            self.lbl(net, ex, ey, angle=angle)
        else:
            self.glbl(net, ex, ey, angle=angle, shape=shape)
        return (ex, ey)

    def gnd_at(self, x: float, y: float) -> None:
        self._pwr_idx += 1
        r = f"#PWR{self.filename[:2]}{self._pwr_idx:03d}"
        inst_refs = None
        if self.extra_instance_paths:
            inst_refs = {self.sheet_path: f"#PWR_C1_{self._pwr_idx:03d}"}
            for i, ep in enumerate(self.extra_instance_paths, start=2):
                inst_refs[ep] = f"#PWR_C{i}_{self._pwr_idx:03d}"
        self.add("power:GND", r, "GND", x, y, footprint="", is_power=True, in_bom=False,
                 inst_refs=inst_refs, ref_offset=(0.0, 2.54), val_offset=(0.0, 3.81))

    def p3v3_at(self, x: float, y: float) -> None:
        self._pwr_idx += 1
        r = f"#PWR{self.filename[:2]}{self._pwr_idx:03d}"
        self.add("power:+3V3", r, "+3V3", x, y, footprint="", is_power=True, in_bom=False,
                 ref_offset=(0.0, -2.54), val_offset=(0.0, -3.56))

    def pwr_flag_on(self, net: str, x: float, y: float, kind: str = "global") -> None:
        self._flag_idx += 1
        r = f"#FLG{self.filename[:2]}{self._flag_idx:02d}"
        self.add("power:PWR_FLAG", r, "PWR_FLAG", x, y, footprint="", is_power=True, in_bom=False,
                 ref_offset=(0.0, -2.54), val_offset=(0.0, -3.56))
        self.wire(x, y, x, y + 2.54)
        if net == "GND":
            self.gnd_at(x, y + 2.54)
        elif net == "+3V3":
            self.p3v3_at(x, y + 2.54)
        elif kind == "global":
            self.glbl(net, x, y + 2.54, angle=0)
        else:
            self.lbl(net, x, y + 2.54, angle=0)

    def add_passive(self, lib_id: str, ref: str, value: str, x: float, y: float, *,
                    vertical: bool = True, footprint: str, lcsc: str = "", desc: str = "",
                    dnp: bool = False, inst_refs: dict[str, str] | None = None,
                    side: str = "right") -> PlacedSym:
        """Place a 2-pin passive without adding labels (for continuous bus wiring)."""
        angle = 0 if vertical else 90
        if vertical:
            if side == "left":
                roff, voff, rj, vj = (-2.794, -1.27), (-2.794, 1.27), "right", "right"
            else:
                roff, voff, rj, vj = (2.794, -1.27), (2.794, 1.27), "left", "left"
        else:
            roff, voff, rj, vj = (0.0, -3.048), (0.0, 3.048), "center", "center"
        return self.add(lib_id, ref, value, x, y, footprint=footprint, angle=angle,
                        lcsc=lcsc, desc=desc, dnp=dnp, inst_refs=inst_refs,
                        ref_offset=roff, val_offset=voff, ref_just=rj, val_just=vj)

    def add_passive_labeled(self, lib_id: str, ref: str, value: str, x: float, y: float,
                            net1: str, net2: str, *, vertical: bool = True, footprint: str,
                            lcsc: str = "", desc: str = "", dnp: bool = False,
                            k1: str = "global", k2: str = "global", stub: float = 2.54,
                            inst_refs: dict[str, str] | None = None, side: str = "right") -> PlacedSym:
        sym = self.add_passive(lib_id, ref, value, x, y, vertical=vertical, footprint=footprint,
                               lcsc=lcsc, desc=desc, dnp=dnp, inst_refs=inst_refs, side=side)
        if vertical:
            self.net_pin(sym, "1", net1, dy=-stub, kind=k1, angle=0)
            self.net_pin(sym, "2", net2, dy=stub, kind=k2, angle=0)
        else:
            self.net_pin(sym, "1", net1, dx=-stub, kind=k1, angle=180)
            self.net_pin(sym, "2", net2, dx=stub, kind=k2, angle=0)
        return sym

    def _prop_block(self, name: str, value: str, x: float, y: float, *,
                    hide: bool = False, size: float = 1.27, bold: bool = False,
                    just: str = "center", indent: str = "\t\t", ang: int = 0) -> list[str]:
        b = "\n" + indent + "\t\t\t(bold yes)" if bold else ""
        h = f"\n{indent}\t(hide yes)" if hide else ""
        j = f"\n{indent}\t\t(justify {just})" if just != "center" else ""
        return [
            f'{indent}(property {q(name)} {q(value)}',
            f"{indent}\t(at {fmt(x)} {fmt(y)} {ang}){h}",
            f"{indent}\t(show_name no)",
            f"{indent}\t(do_not_autoplace no)",
            f"{indent}\t(effects",
            f"{indent}\t\t(font",
            f"{indent}\t\t\t(size {fmt(size)} {fmt(size)}){b}",
            f"{indent}\t\t){j}",
            f"{indent}\t)",
            f"{indent})",
        ]

    def render(self) -> str:
        file_uuid = U_ROOT if self.is_root else uid(f"file_{self.filename}")
        lines: list[str] = [
            "(kicad_sch",
            "\t(version 20260306)",
            '\t(generator "eeschema")',
            '\t(generator_version "10.0")',
            f"\t(uuid {q(file_uuid)})",
            f"\t(paper {q(self.paper)})",
            "\t(title_block",
            f"\t\t(title {q(self.title)})",
            '\t\t(date "2026-12-21")',
            '\t\t(rev "v13-r2")',
            '\t\t(comment 1 "JFE2140 Ultra-Low-Noise Preamp - v13 Signoff (sim-v13-signoff)")',
            "\t)",
        ]
        if self.used_libs:
            lines.append("\t(lib_symbols")
            for lib_id in sorted(self.used_libs):
                node, _, _ = LIBS.get(lib_id)
                lines.append("\t\t" + sexp_to_str(node, indent=2))
            lines.append("\t)")
        else:
            lines.append("\t(lib_symbols)")

        # Rectangles
        for x1, y1, x2, y2 in self.rects:
            lines.append(
                f"\t(rectangle\n"
                f"\t\t(start {fmt(x1)} {fmt(y1)})\n"
                f"\t\t(end {fmt(x2)} {fmt(y2)})\n"
                f"\t\t(stroke\n\t\t\t(width 0.254)\n\t\t\t(type dash)\n\t\t\t(color 40 90 160 1)\n\t\t)\n"
                f"\t\t(fill\n\t\t\t(type none)\n\t\t)\n"
                f"\t\t(uuid {q(self._next_uid('rect'))})\n"
                f"\t)"
            )
        # Texts (KiCad 10 canonical (bold yes)!)
        for txt, x, y, sz, bold in self.texts:
            b = "\n\t\t\t\t(bold yes)" if bold else ""
            lines.append(
                f"\t(text {q(txt)}\n"
                f"\t\t(exclude_from_sim no)\n"
                f"\t\t(at {fmt(x)} {fmt(y)} 0)\n"
                f"\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {fmt(sz)} {fmt(sz)}){b}\n\t\t\t)\n\t\t\t(justify left)\n\t\t)\n"
                f"\t\t(uuid {q(self._next_uid('txt'))})\n"
                f"\t)"
            )
        # Sub-sheets
        for sh in self.subsheets:
            sx, sy, sw, sh_h = sh["x"], sh["y"], sh["w"], sh["h"]
            lines.extend([
                "\t(sheet",
                f"\t\t(at {fmt(sx)} {fmt(sy)})",
                f"\t\t(size {fmt(sw)} {fmt(sh_h)})",
                "\t\t(exclude_from_sim no)",
                "\t\t(in_bom yes)",
                "\t\t(on_board yes)",
                "\t\t(dnp no)",
                "\t\t(stroke\n\t\t\t(width 0.254)\n\t\t\t(type solid)\n\t\t)",
                "\t\t(fill\n\t\t\t(color 245 248 255 1)\n\t\t)",
                f"\t\t(uuid {q(sh['uuid'])})",
            ])
            lines.extend(self._prop_block("Sheetname", sh["name"], sx, sy - 1.5, size=1.8, bold=True, just="left bottom"))
            lines.extend(self._prop_block("Sheetfile", sh["file"], sx, sy + sh_h + 1.5, size=1.27, just="left top"))
            for pname, pside, py_off, pshape in sh.get("pins", []):
                px = sx if pside == "left" else sx + sw
                pang = 180 if pside == "left" else 0
                just = "left" if pside == "left" else "right"
                lines.append(
                    f"\t\t(pin {q(pname)} {pshape}\n"
                    f"\t\t\t(at {fmt(px)} {fmt(sy + py_off)} {pang})\n"
                    f"\t\t\t(uuid {q(self._next_uid('shpin_' + pname))})\n"
                    f"\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t\t(justify {just})\n\t\t\t)\n"
                    f"\t\t)"
                )
            lines.extend([
                "\t\t(instances",
                f'\t\t\t(project {q(PROJ_NAME)}\n\t\t\t\t(path {q(self.sheet_path)}\n\t\t\t\t\t(page {q(sh["page"])})\n\t\t\t\t)\n\t\t\t)',
                "\t\t)",
                "\t)",
            ])

        # Symbols (canonical KiCad 10 format!)
        for s in self.syms:
            in_bom = "yes" if s.in_bom else "no"
            on_bd = "yes" if (not s.is_power and s.footprint) else "no"
            dnp = "yes" if s.dnp else "no"
            mir = f"\n\t\t(mirror {s.mirror})" if s.mirror else ""
            lines.extend([
                "\t(symbol",
                f"\t\t(lib_id {q(s.lib_id)})",
                f"\t\t(at {fmt(s.x)} {fmt(s.y)} {s.angle}){mir}",
                f"\t\t(unit {s.unit})",
                "\t\t(body_style 1)",
                "\t\t(exclude_from_sim no)",
                f"\t\t(in_bom {in_bom})",
                f"\t\t(on_board {on_bd})",
                "\t\t(in_pos_files yes)",
                f"\t\t(dnp {dnp})",
                f"\t\t(uuid {q(s.uuid_str)})",
            ])
            pang = 90 if (s.angle % 180 == 90) else 0
            lines.extend(self._prop_block("Reference", s.ref, s.x + s.ref_offset[0], s.y + s.ref_offset[1],
                                          hide=s.is_power, just=s.ref_just, ang=pang))
            lines.extend(self._prop_block("Value", s.value, s.x + s.val_offset[0], s.y + s.val_offset[1],
                                          just=s.val_just, ang=pang))
            lines.extend(self._prop_block("Footprint", s.footprint, s.x, s.y, hide=True))
            lines.extend(self._prop_block("Datasheet", s.datasheet, s.x, s.y, hide=True))
            lines.extend(self._prop_block("Description", s.desc, s.x, s.y, hide=True))
            if s.lcsc:
                lines.extend(self._prop_block("LCSC", s.lcsc, s.x, s.y, hide=True))
            _, pins, _ = LIBS.get(s.lib_id)
            for p in pins:
                if p.unit == s.unit or p.unit == 0:
                    lines.append(f'\t\t(pin {q(p.number)}\n\t\t\t(uuid {q(self._next_uid(f"p_{s.ref}_{p.number}"))})\n\t\t)')
            lines.append("\t\t(instances")
            lines.append(f'\t\t\t(project {q(PROJ_NAME)}')
            for pth, rname in s.instances:
                lines.append(
                    f"\t\t\t\t(path {q(pth)}\n\t\t\t\t\t(reference {q(rname)})\n\t\t\t\t\t(unit {s.unit})\n\t\t\t\t)"
                )
            lines.extend(["\t\t\t)", "\t\t)", "\t)"])

        # Wires, junctions, no_connects
        for x1, y1, x2, y2 in self.wires:
            lines.append(
                f"\t(wire\n\t\t(pts\n\t\t\t(xy {fmt(x1)} {fmt(y1)}) (xy {fmt(x2)} {fmt(y2)})\n\t\t)\n"
                f"\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n"
                f"\t\t(uuid {q(self._next_uid('w'))})\n\t)"
            )
        for x, y in self.junctions:
            lines.append(
                f"\t(junction\n\t\t(at {fmt(x)} {fmt(y)})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n"
                f"\t\t(uuid {q(self._next_uid('j'))})\n\t)"
            )
        for x, y in self.no_connects:
            lines.append(f"\t(no_connect\n\t\t(at {fmt(x)} {fmt(y)})\n\t\t(uuid {q(self._next_uid('nc'))})\n\t)")
        # Local labels
        for name, x, y, ang in self.labels:
            just = "right" if ang == 180 else "left"
            lines.append(
                f"\t(label {q(name)}\n\t\t(at {fmt(x)} {fmt(y)} {ang})\n"
                f"\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just} bottom)\n\t\t)\n"
                f"\t\t(uuid {q(self._next_uid('lb'))})\n\t)"
            )
        # Global labels (canonical KiCad 10)
        for name, x, y, ang, shape in self.glabels:
            just = "right" if ang == 180 else "left"
            iref_x = x - 8.0 if ang == 180 else x + 8.0
            lines.extend([
                f"\t(global_label {q(name)}",
                f"\t\t(shape {shape})",
                f"\t\t(at {fmt(x)} {fmt(y)} {ang})",
                "\t\t(fields_autoplaced yes)",
                f"\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)",
                f"\t\t(uuid {q(self._next_uid('glb'))})",
            ])
            lines.extend(self._prop_block("Intersheetrefs", "${INTERSHEET_REFS}", iref_x, y, hide=True, just=just))
            lines.append("\t)")
        # Hierarchical labels
        for name, x, y, ang, shape in self.hlabels:
            just = "right" if ang == 180 else "left"
            lines.append(
                f"\t(hierarchical_label {q(name)}\n\t\t(shape {shape})\n\t\t(at {fmt(x)} {fmt(y)} {ang})\n"
                f"\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just})\n\t\t)\n"
                f"\t\t(uuid {q(self._next_uid('hlb'))})\n\t)"
            )
        if self.is_root:
            lines.extend(["\t(sheet_instances", '\t\t(path "/"\n\t\t\t(page "1")\n\t\t)', "\t)"])
        lines.extend(["\t(embedded_fonts no)", ")"])
        return "\n".join(lines) + "\n"


# ---------- Footprints & Confirmed LCSC Numbers ----------
FP_R0603 = "Resistor_SMD:R_0603_1608Metric"
FP_R1206 = "Resistor_SMD:R_1206_3216Metric"
FP_MELF = "Resistor_SMD:R_MiniMELF_MMA-0204"
FP_C0402 = "Capacitor_SMD:C_0402_1005Metric"
FP_C1206 = "Capacitor_SMD:C_1206_3216Metric"
FP_TANT_A = "Capacitor_Tantalum_SMD:CP_EIA-3216-18_Kemet-A"
FP_BP_220 = "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm"
FP_BP_100 = "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm"
FP_FILM = "Capacitor_THT:C_Rect_L10.0mm_W4.0mm_P7.50mm_FKS3_FKP3"
FP_FB0603 = "Inductor_SMD:L_0603_1608Metric"
FP_SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
FP_HVSSOP8 = "Package_SO:HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm_ThermalVias"
FP_SOT23 = "Package_TO_SOT_SMD:SOT-23"
FP_SOT363 = "Package_TO_SOT_SMD:SOT-363_SC-70-6"
FP_SMA_D = "Diode_SMD:D_SMA"
FP_G6KU = "Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y"
FP_SMA_RF = "Connector_Coaxial:SMA_Samtec_SMA-J-P-H-ST-EM1_EdgeMount"
FP_XH3 = "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical"
FP_HDR4 = "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"
FP_SW_DPDT = "Button_Switch_THT:SW_CK_JS202011CQN_DPDT_Straight"
FP_SW_PUSH = "Button_Switch_THT:SW_PUSH_6mm"
FP_SJ3 = "Jumper:SolderJumper-3_P1.3mm_Open_RoundedPad1.0x1.5mm"
FP_LED0603 = "LED_SMD:LED_0603_1608Metric"

LC_TPS7A49 = "C16430"
LC_TPS7A30 = "C33835"
LC_FB = "C19330"
LC_TANT10 = "C119051"
LC_C0G100N = "C51704730"
LC_BP220 = "C1581022"
LC_J309 = "C58012"
LC_BAV199 = "C12740"
LC_116B = "C53330308"
LC_HR73L33 = "C54560861"
LC_MCU = "C3014317"

# Hierarchy UUIDs (root matches LNA_v13.kicad_pro!)
U_ROOT = uid("sheet_root")
U_IN = uid("sheet_01_input")
U_CH1 = uid("sheet_02_fe_ch1")
U_CH2 = uid("sheet_02_fe_ch2")
U_POST = uid("sheet_03_post")
U_PWR = uid("sheet_04_power")
U_MCU = uid("sheet_05_mcu")

P_ROOT = f"/{U_ROOT}"
P_IN = f"/{U_ROOT}/{U_IN}"
P_CH1 = f"/{U_ROOT}/{U_CH1}"
P_CH2 = f"/{U_ROOT}/{U_CH2}"
P_POST = f"/{U_ROOT}/{U_POST}"
P_PWR = f"/{U_ROOT}/{U_PWR}"
P_MCU = f"/{U_ROOT}/{U_MCU}"


# Shared horizontal bus helper for parallel capacitor banks (ZERO colliding labels!)
def place_cap_bank_bus(sh: SheetBuilder, items: list[tuple[str, str, str, str, str, str]],
                       x_start: float, dx: float, y_top: float, y_bot: float,
                       *, gnd_x: float | None = None, neg_rail: bool = False,
                       top_tie_x: float | None = None) -> tuple[float, float]:
    """Places parallel vertical caps between y_top (signal/rail bus) and y_bot (GND/neg bus).
    items: list of (lib_id, ref, val, fp, lcsc, desc)
    Returns (first_x, last_x).
    """
    yc = round((y_top + y_bot) / 2.0, 4)
    xs: list[float] = []
    for i, (lid, rf, val, fp, lc, ds) in enumerate(items):
        cx = round(x_start + i * dx, 4)
        xs.append(cx)
        c = sh.add_passive(lid, rf, val, cx, yc, vertical=True, footprint=fp, lcsc=lc, desc=ds, side="right")
        p1x, p1y = sh.pin_xy(c, "1")
        p2x, p2y = sh.pin_xy(c, "2")
        if neg_rail and lid == "Device:C_Polarized":
            # Polarized tant on negative rail: pin1(+) MUST go to GND (y_bot), pin2(-) to rail (y_top)!
            sh.wire(p1x, p1y, p1x, y_bot)
            # Wait: pin 1 is TOP of symbol unless rotated 180! Rotate symbol 180 when neg_rail!
        sh.wire(p1x, p1y, p1x, y_top)
        sh.wire(p2x, p2y, p2x, y_bot)
    return (xs[0], xs[-1])


def place_cap_bank_clean(sh: SheetBuilder, items: list[tuple[str, str, str, str, str, str]],
                         x_start: float, dx: float, y_top: float, y_bot: float,
                         *, neg_rail: bool = False, gnd_drop: bool = True,
                         bus_top_left: float | None = None, bus_top_right: float | None = None,
                         bus_bot_left: float | None = None, bus_bot_right: float | None = None,
                         inst_fn=None) -> list[float]:
    """Draws clean parallel vertical capacitors between horizontal top & bottom bus wires.
    When neg_rail=True, C_Polarized symbols are rotated 180 deg so '+' (pin 1) connects to GND bottom bus!
    """
    yc = round((y_top + y_bot) / 2.0, 4)
    xs: list[float] = []
    for i, (lid, rf, val, fp, lc, ds) in enumerate(items):
        cx = round(x_start + i * dx, 4)
        xs.append(cx)
        ang = 180 if (neg_rail and lid == "Device:C_Polarized") else 0
        iref = inst_fn(rf) if inst_fn else None
        c = sh.add(lid, rf, val, cx, yc, footprint=fp, angle=ang, lcsc=lc, desc=ds,
                   inst_refs=iref, ref_offset=(2.54, -1.524), val_offset=(2.54, 1.524),
                   ref_just="left", val_just="left")
        p_top, p_bot = ("2", "1") if ang == 180 else ("1", "2")
        tx, ty = sh.pin_xy(c, p_top)
        bx, by = sh.pin_xy(c, p_bot)
        sh.wire(tx, ty, tx, y_top)
        sh.wire(bx, by, bx, y_bot)
    tl = xs[0] if bus_top_left is None else bus_top_left
    tr = xs[-1] if bus_top_right is None else bus_top_right
    bl = xs[0] if bus_bot_left is None else bus_bot_left
    br = xs[-1] if bus_bot_right is None else bus_bot_right
    sh.wire(tl, y_top, tr, y_top)
    sh.wire(bl, y_bot, br, y_bot)
    # Junction dots at interior taps
    for cx in xs:
        if tl < cx < tr:
            sh.junc(cx, y_top)
        if bl < cx < br:
            sh.junc(cx, y_bot)
    if gnd_drop:
        sh.gnd_at(xs[0], y_bot)
    return xs


# ==============================================================================
# 0. ROOT SHEET: LNA_v13.kicad_sch
# ==============================================================================
def build_root() -> SheetBuilder:
    sh = SheetBuilder("LNA_v13.kicad_sch", "JFE2140 LNA v13 - Top Level", P_ROOT, is_root=True, paper="A3")
    sh.note("JFE2140 Ultra-Low-Noise Preamp (v13, sim-v13-signoff)", 20.32, 17.78, 3.2, True)
    sh.note(
        "Architecture: Dual-parallel JFE2140+MMBFJ309+OPA1612 FE + Passive Sum + 3-Branch Post (100k/1M/10M)\n"
        "Power: 4S (2S+2S center-tap GND) -> TPS7A4901/TPS7A3001 (+-6V_FE, +-5V_POST) + BLM18AG601SN1D (C19330) + 3x10uF Tantalum (C119051)\n"
        "MCU: STM32G071C8Ux (C3014317) powered by HR73L33V (C54560861, 24V/1.5uA), Latching G6KU-2F-Y DC3 relays via 116B (C53330308)\n"
        "Grounding: MCU GND + Analog Center-Tap GND + Metal Enclosure tied at Input BNC/SMA shell (Single-Point). External dual-2S charging ONLY!",
        20.32, 27.94, 1.45, False
    )
    sh.subsheets = [
        {"name": "01_Input_Protect", "file": "01_Input_Protect.kicad_sch", "uuid": U_IN, "page": "2",
         "x": 25.4, "y": 60.96, "w": 68.58, "h": 45.72, "pins": []},
        {"name": "FE_CH1", "file": "02_FE_Channel.kicad_sch", "uuid": U_CH1, "page": "3",
         "x": 127.0, "y": 60.96, "w": 71.12, "h": 50.8,
         "pins": [
             ("VIN_INT", "left", 10.16, "input"),
             ("6V_JFET", "left", 20.32, "input"),
             ("6V_FE_FILT", "left", 30.48, "input"),
             ("-6V_FE_FILT", "left", 40.64, "input"),
             ("OUT_CH", "right", 25.4, "output"),
         ]},
        {"name": "FE_CH2", "file": "02_FE_Channel.kicad_sch", "uuid": U_CH2, "page": "4",
         "x": 127.0, "y": 132.08, "w": 71.12, "h": 50.8,
         "pins": [
             ("VIN_INT", "left", 10.16, "input"),
             ("6V_JFET", "left", 20.32, "input"),
             ("6V_FE_FILT", "left", 30.48, "input"),
             ("-6V_FE_FILT", "left", 40.64, "input"),
             ("OUT_CH", "right", 25.4, "output"),
         ]},
        {"name": "03_Post_3Branch", "file": "03_Post_3Branch.kicad_sch", "uuid": U_POST, "page": "5",
         "x": 236.22, "y": 60.96, "w": 73.66, "h": 50.8, "pins": []},
        {"name": "04_Power_4Rail", "file": "04_Power_4Rail.kicad_sch", "uuid": U_PWR, "page": "6",
         "x": 25.4, "y": 195.58, "w": 116.84, "h": 45.72, "pins": []},
        {"name": "05_MCU_Control", "file": "05_MCU_Control.kicad_sch", "uuid": U_MCU, "page": "7",
         "x": 172.72, "y": 195.58, "w": 137.16, "h": 45.72, "pins": []},
    ]
    for ch_idx, sy in ((1, 60.96), (2, 132.08)):
        sx, sw = 127.0, 71.12
        for pname, py_off in (("VIN_INT", 10.16), ("6V_JFET", 20.32), ("6V_FE_FILT", 30.48), ("-6V_FE_FILT", 40.64)):
            px, py = sx, sy + py_off
            sh.wire(px, py, px - 5.08, py)
            sh.glbl(pname, px - 5.08, py, angle=180, shape="input")
        px, py = sx + sw, sy + 25.4
        sh.wire(px, py, px + 5.08, py)
        sh.glbl(f"OUT_CH{ch_idx}", px + 5.08, py, angle=0, shape="output")

    sh.box(25.4, 248.92, 393.7, 281.94, "KEY HARDWARE & BOM NOTES (CHECK BEFORE PCB)")
    sh.note(
        "1. TPS7A3001DGNR (C33835) PowerPAD (pin 9) MUST connect to GND, NOT -VIN. All negative-rail tantalum caps (C119051) have '+' (pin 1) to GND.\n"
        "2. C1581022 (220uF BP electrolytic): verify exact diameter/lead pitch in LCSC before PCB layout. 470uF slots built as 2x220uF + 1x100uF BP (=540uF).\n"
        "3. U_B1 and U_BUF are strictly SEPARATE OPA1612AxD packages (unused half = grounded unity follower, NOT driving any input guard ring).\n"
        "4. Keep BUF_OUT -> OPA843 trace < 5mm (< 3pF). Keep VO1+/VO2+ far from OUT1/OUT2. Place 0603 DNP RC snubber at VIN_LIM -> GND.\n"
        "5. OUT_10M has DC offset (~20-80mV typ, up to +-1.9V overload): add silkscreen warning 'Use 50R DC Block with SA without DC block'.\n"
        "6. G6KU-2F-Y DC3 (K102 selector, Scheme B): NC (reset/power-up) = DIRECT (J102); NO (set >=100ms) = AC HPF (J101). Hand-match MMBFJ309 (-1.8V..-2.3V).",
        27.94, 265.43, 1.3, False
    )
    return sh


# ==============================================================================
# 1. 01_Input_Protect.kicad_sch (Continuous horizontal signal backbone!)
# ==============================================================================
def build_input() -> SheetBuilder:
    sh = SheetBuilder("01_Input_Protect.kicad_sch", "01 - Input Protection, DC-Block & Clamping", P_IN, paper="A3")
    sh.box(15.24, 15.24, 294.64, 165.10, "AC HIGH-PASS INPUT PATH: J101 -> 2.2R -> PRECHARGE/RUN -> CL23B 2x2.2uF -> 220k + S1M -> 4.7R")
    sh.box(15.24, 170.18, 294.64, 241.30, "DIRECT DC-COUPLED INPUT PATH (BYPASSES C_IN & S1M): J102 -> 0R -> LBAV199 + 10M")
    sh.box(299.72, 15.24, 398.78, 241.30, "INPUT SELECTOR (K102: NC=DIRECT / NO=AC) & STAGE-2 CLAMP")

    Y_SIG = 88.90

    # J101 SMA input (AC high-pass)
    j1 = sh.add("Connector:Conn_Coaxial", "J101", "VIN_AC_SMA", 30.48, Y_SIG, footprint=FP_SMA_RF, angle=180,
                ref_offset=(-2.54, 7.62), val_offset=(-2.54, 10.67))
    j1p1 = sh.pin_xy(j1, "1")  # (35.56, 88.90)
    j1p2 = sh.pin_xy(j1, "2")  # (30.48, 83.82)
    sh.poly([j1p2, (30.48, 78.74), (40.64, 78.74), (40.64, 96.52)])
    sh.gnd_at(40.64, 96.52)

    # R101 2.2R 1206 anti-surge
    r101 = sh.add_passive("Device:R", "R101", "2.2R 1206", 55.88, Y_SIG, vertical=False, footprint=FP_R1206,
                          desc="Anti-surge 1206 thick-film/MELF (Vishay CRCW-HP / ERJ-P)")
    sh.wire(j1p1[0], Y_SIG, sh.pin_xy(r101, "1")[0], Y_SIG)
    sh.lbl("VIN_RAW", 44.45, Y_SIG)

    # VIN_LIM node at x=73.66
    x_lim = 73.66
    sh.wire(sh.pin_xy(r101, "2")[0], Y_SIG, x_lim, Y_SIG)
    sh.junc(x_lim, Y_SIG)
    sh.lbl("VIN_LIM", x_lim - 2.54, Y_SIG, angle=180)

    # Optional DNP RC Snubber hanging straight down from VIN_LIM
    sh.note("Optional Snubber\n(Default DNP:\n50R+220/470pF)", 48.26, 132.08, 1.15)
    r102 = sh.add_passive("Device:R", "R102", "50R DNP", x_lim, 119.38, vertical=True, footprint=FP_R0603, dnp=True)
    c101 = sh.add_passive("Device:C", "C101", "220pF C0G DNP", x_lim, 139.7, vertical=True, footprint=FP_C0402, dnp=True)
    sh.wire(x_lim, Y_SIG, x_lim, sh.pin_xy(r102, "1")[1])
    sh.wire(sh.pin_xy(r102, "2")[0], sh.pin_xy(r102, "2")[1], sh.pin_xy(c101, "1")[0], sh.pin_xy(c101, "1")[1])
    sh.wire(sh.pin_xy(c101, "2")[0], sh.pin_xy(c101, "2")[1], x_lim, 149.86)
    sh.gnd_at(x_lim, 149.86)

    # R103 (100R precharge) above K101 (RUN_SW G6KU-2F-Y DC3, contacts in parallel)
    k1 = sh.add("Relay:Omron_G6KU-2", "K101", "G6KU-2F-Y DC3", 104.14, 96.52, footprint=FP_G6KU,
                desc="RUN bypass relay, DPDT contacts in parallel across R_pre 100R",
                ref_offset=(0.0, 11.43), val_offset=(0.0, 14.48))
    sh.net_pin(k1, "A1", "K1_COIL_P", dy=-2.54, kind="global")
    sh.net_pin(k1, "A2", "K1_COIL_N", dy=2.54, kind="global")
    sh.nc(*sh.pin_xy(k1, "12"))
    sh.nc(*sh.pin_xy(k1, "22"))
    # Contacts: 11 & 21 tied to VIN_LIM (bottom); 14 & 24 tied to VIN_PRE (top)
    x_pre = 132.08
    r103 = sh.add_passive("Device:R", "R103", "100R", 104.14, 68.58, vertical=False, footprint=FP_R0603,
                          desc="Precharge resistor")
    sh.poly([(x_lim, Y_SIG), (x_lim, 68.58), sh.pin_xy(r103, "1")])
    sh.poly([sh.pin_xy(r103, "2"), (x_pre, 68.58), (x_pre, Y_SIG)])
    # Wire K101 11+21 -> VIN_LIM
    p11, p21 = sh.pin_xy(k1, "11"), sh.pin_xy(k1, "21")
    sh.poly([p11, (p11[0], 111.76), (p21[0], 111.76), p21])
    sh.junc(p11[0], 111.76)
    sh.poly([(x_lim, Y_SIG), (x_lim, 111.76), (p11[0], 111.76)])
    # Wire K101 14+24 -> VIN_PRE
    p14, p24 = sh.pin_xy(k1, "14"), sh.pin_xy(k1, "24")
    sh.poly([p14, (p14[0], 81.28), (p24[0], 81.28), p24])
    sh.junc(p24[0], 81.28)
    sh.poly([(p24[0], 81.28), (x_pre, 81.28), (x_pre, Y_SIG)])
    sh.junc(x_pre, 68.58)
    sh.junc(x_pre, Y_SIG)

    # DC-blocking bank: 2x 2.2uF CL23B 63V + 100nF C0G + 10nF C0G horizontally in parallel between x_pre and x_ac
    sh.note("2x 2.2uF/63V CL23B (PET, verify pitch)\n(Optional: CBB/MKP polypropylene)", 149.86, 48.26, 1.2)
    x_c1, x_c2 = 144.78, 187.96
    sh.wire(x_pre, Y_SIG, x_c1, Y_SIG)
    sh.wire(x_c1, 58.42, x_c1, 104.14)
    sh.wire(x_c2, 58.42, x_c2, 104.14)
    sh.junc(x_c1, Y_SIG)
    sh.junc(x_c2, Y_SIG)
    sh.lbl("VIN_PRE", 134.62, Y_SIG)
    for (rf, val, fp, lc, ds, cy) in [
        ("C102", "2.2uF 63V CL23B", FP_FILM, "", "CL23B 63V PET (verify pitch)", 58.42),
        ("C103", "2.2uF 63V CL23B", FP_FILM, "", "CL23B 63V PET (verify pitch)", 73.66),
        ("C104", "100nF C0G", FP_C1206, LC_C0G100N, "50V C0G 1206", 88.90),
        ("C105", "10nF C0G", FP_C0402, "", "50V C0G 0402", 104.14),
    ]:
        c = sh.add_passive("Device:C", rf, val, 166.37, cy, vertical=False, footprint=fp, lcsc=lc, desc=ds)
        sh.wire(x_c1, cy, sh.pin_xy(c, "1")[0], cy)
        sh.wire(sh.pin_xy(c, "2")[0], cy, x_c2, cy)
        if cy not in (58.42, 104.14):
            sh.junc(x_c1, cy)
            sh.junc(x_c2, cy)

    # Shunt components along VIN_AC horizontal bus (y=88.90) from x_c2=187.96 to x_d2=259.08
    x_rst, x_rb, x_d1, x_d2 = 205.74, 223.52, 241.30, 259.08
    sh.wire(x_c2, Y_SIG, x_d2, Y_SIG)
    sh.lbl("VIN_AC", 195.58, Y_SIG)

    # Fast-charge reset button: R104 (1K) + SW101 to GND
    sh.note("Fast-Charge Reset\n(1kR quick settle)", x_rst - 7.62, 157.48, 1.1)
    r104 = sh.add_passive("Device:R", "R104", "1K", x_rst, 114.30, vertical=True, footprint=FP_R0603)
    sw_r = sh.add("Switch:SW_Push", "SW101", "RESET_1K", x_rst, 134.62, footprint=FP_SW_PUSH, angle=90,
                  ref_offset=(3.048, -1.27), val_offset=(3.048, 1.27), ref_just="left", val_just="left")
    sh.junc(x_rst, Y_SIG)
    sh.wire(x_rst, Y_SIG, x_rst, sh.pin_xy(r104, "1")[1])
    sh.wire(sh.pin_xy(r104, "2")[0], sh.pin_xy(r104, "2")[1], sh.pin_xy(sw_r, "2")[0], sh.pin_xy(sw_r, "2")[1])
    sh.wire(sh.pin_xy(sw_r, "1")[0], sh.pin_xy(sw_r, "1")[1], x_rst, 144.78)
    sh.gnd_at(x_rst, 144.78)

    # Rbias_ac 220K MELF
    r105 = sh.add_passive("Device:R", "R105", "220K MELF", x_rb, 114.30, vertical=True, footprint=FP_MELF,
                          desc="Thin-film/MELF; optional 1M for <10Hz noise")
    sh.junc(x_rb, Y_SIG)
    sh.wire(x_rb, Y_SIG, x_rb, sh.pin_xy(r105, "1")[1])
    sh.wire(sh.pin_xy(r105, "2")[0], sh.pin_xy(r105, "2")[1], x_rb, 129.54)
    sh.gnd_at(x_rb, 129.54)

    # S1M anti-parallel diodes
    d1 = sh.add("Diode:US1M", "D101", "S1M", x_d1, 114.30, footprint=FP_SMA_D, angle=90,
                desc="Low-leakage S1M (SMA) - DO NOT use ES1D/MURS120",
                ref_offset=(2.794, -1.27), val_offset=(2.794, 1.27), ref_just="left", val_just="left")
    sh.junc(x_d1, Y_SIG)
    sh.wire(x_d1, Y_SIG, sh.pin_xy(d1, "2")[0], sh.pin_xy(d1, "2")[1])
    sh.wire(sh.pin_xy(d1, "1")[0], sh.pin_xy(d1, "1")[1], x_d1, 129.54)
    sh.gnd_at(x_d1, 129.54)

    d2 = sh.add("Diode:US1M", "D102", "S1M", x_d2, 114.30, footprint=FP_SMA_D, angle=270,
                desc="Low-leakage S1M (SMA) - anti-parallel with D101",
                ref_offset=(2.794, -1.27), val_offset=(2.794, 1.27), ref_just="left", val_just="left")
    sh.junc(x_d2, Y_SIG)
    sh.wire(x_d2, Y_SIG, sh.pin_xy(d2, "1")[0], sh.pin_xy(d2, "1")[1])
    sh.wire(sh.pin_xy(d2, "2")[0], sh.pin_xy(d2, "2")[1], x_d2, 129.54)
    sh.gnd_at(x_d2, 129.54)

    # R106 4.7R MELF on AC path (upstream of K102 NO) -> VIN_AC_ISO
    r106 = sh.add_passive("Device:R", "R106", "4.7R MELF", 274.32, Y_SIG, vertical=False, footprint=FP_MELF,
                          desc="AC path Stage-2 ESD isolation resistor (do NOT reduce below 4.7R)")
    sh.wire(x_d2, Y_SIG, sh.pin_xy(r106, "1")[0], Y_SIG)
    sh.wire(sh.pin_xy(r106, "2")[0], Y_SIG, 337.82, Y_SIG)
    sh.lbl("VIN_AC_ISO", 281.94, Y_SIG)

    # ==========================================================================
    # Direct DC-Coupled Input Path (J102 -> R108 0R -> LBAV199 + 10M -> K102 NC)
    # ==========================================================================
    Y_DIR = 193.04
    j2 = sh.add("Connector:Conn_Coaxial", "J102", "VIN_DIR_SMA", 30.48, Y_DIR, footprint=FP_SMA_RF, angle=180,
                ref_offset=(-2.54, 7.62), val_offset=(-2.54, 10.67))
    j2p1 = sh.pin_xy(j2, "1")
    j2p2 = sh.pin_xy(j2, "2")
    sh.poly([j2p2, (30.48, 182.88), (40.64, 182.88), (40.64, 200.66)])
    sh.gnd_at(40.64, 200.66)

    r108 = sh.add_passive("Device:R", "R108", "0R", 60.96, Y_DIR, vertical=False, footprint=FP_R0603,
                          desc="Direct input series pad (default 0R; optional 2.2R-4.7R ESD limit)")
    sh.wire(j2p1[0], Y_DIR, sh.pin_xy(r108, "1")[0], Y_DIR)
    sh.lbl("VIN_DIR_RAW", 41.91, Y_DIR)

    sh.wire(sh.pin_xy(r108, "2")[0], Y_DIR, 287.02, Y_DIR)
    sh.lbl("VIN_DIRECT", 78.74, Y_DIR)

    # D104 LBAV199LT1G bidirectional ESD clamp on Direct path
    x_d4 = 106.68
    d4 = sh.add("lcsc_imported:LBAV199LT1G", "D104", "LBAV199LT1G", x_d4, 218.44,
                footprint="lcsc_footprints:C12740_SOT-23-3_L2_9-W1_3-P1_90-LS2_4-BR",
                lcsc=LC_BAV199, ref_offset=(8.89, -1.27), val_offset=(8.89, 1.27),
                ref_just="left", val_just="left",
                desc="Ultra-low-leakage anti-parallel ESD clamp for Direct input (pins 1&2=GND, pin 3=VIN_DIRECT)")
    sh.junc(x_d4, Y_DIR)
    sh.wire(x_d4, Y_DIR, sh.pin_xy(d4, "3")[0], sh.pin_xy(d4, "3")[1])
    d4p1, d4p2 = sh.pin_xy(d4, "1"), sh.pin_xy(d4, "2")
    sh.poly([d4p1, (d4p1[0], 233.68), (d4p2[0], 233.68), d4p2])
    sh.junc(x_d4, 233.68)
    sh.gnd_at(x_d4, 233.68)

    # R109 10M pull-down / bleed resistor on Direct path
    x_r109 = 144.78
    r109 = sh.add_passive("Device:R", "R109", "10M", x_r109, 213.36, vertical=True, footprint=FP_R0603,
                          desc="Direct input bleed/pull-down (prevents floating JFET gate when J102 unplugged)")
    sh.junc(x_r109, Y_DIR)
    sh.wire(x_r109, Y_DIR, x_r109, sh.pin_xy(r109, "1")[1])
    sh.wire(sh.pin_xy(r109, "2")[0], sh.pin_xy(r109, "2")[1], x_r109, 228.60)
    sh.gnd_at(x_r109, 228.60)

    sh.note(
        "Direct DC-Coupled Path (J102):\n"
        "- Bypasses C_in & S1M (~60pF) for ultra-low C_in @ 10MHz.\n"
        "- R108 default 0R (can swap to 2.2R-4.7R if desired).\n"
        "- R109 (10M) keeps JFET gate referenced when unplugged.\n"
        "- NO DC blocking: ONLY apply low-voltage AC/DC (< +-0.5V)!",
        162.56, 215.90, 1.15
    )

    # ==========================================================================
    # K102 Selector (Scheme B: NC = DIRECT default / NO = AC HPF) & Stage-2 Clamp
    # ==========================================================================
    sh.note(
        "K102 Selector (Scheme B):\n"
        "NC (Reset/Power-Up) = DIRECT (J102)\n"
        "NO (Set >=100ms) = AC HPF (J101)\n"
        "(Keeps AC HV disconnected on power-up!)",
        304.80, 50.80, 1.15
    )
    k2 = sh.add("Relay:Omron_G6KU-2", "K102", "G6KU-2F-Y DC3", 325.12, 121.92, footprint=FP_G6KU,
                desc="AC/Direct selector relay (NC=Direct default, NO=AC HPF), DPDT contacts in parallel",
                ref_offset=(5.08, 21.59), val_offset=(5.08, 24.64))
    sh.net_pin(k2, "A1", "K2_COIL_P", dx=-2.54, kind="global", angle=180)
    sh.net_pin(k2, "A2", "K2_COIL_N", dx=-2.54, kind="global", angle=180)

    p11, p21 = sh.pin_xy(k2, "11"), sh.pin_xy(k2, "21")  # COM -> VIN_INT
    p12, p22 = sh.pin_xy(k2, "12"), sh.pin_xy(k2, "22")  # NC  -> VIN_DIRECT
    p14, p24 = sh.pin_xy(k2, "14"), sh.pin_xy(k2, "24")  # NO  -> VIN_AC_ISO

    # VIN_AC_ISO (y=88.90) -> K102 NO (14 & 24)
    sh.junc(p14[0], Y_SIG)
    sh.wire(p14[0], Y_SIG, p14[0], p14[1])
    sh.wire(p24[0], Y_SIG, p24[0], p24[1])

    # VIN_DIRECT from (287.02, 193.04) up to y=99.06 -> right to K102 NC (12 & 22)
    Y_DIR_BUS = 99.06
    sh.poly([(287.02, Y_DIR), (287.02, Y_DIR_BUS), (p22[0], Y_DIR_BUS), p22])
    sh.junc(p12[0], Y_DIR_BUS)
    sh.wire(p12[0], Y_DIR_BUS, p12[0], p12[1])

    # K102 COM (11 & 21) -> VIN_INT horizontal bus (y=139.70)
    Y_INT = 139.70
    sh.wire(p11[0], p11[1], p11[0], Y_INT)
    sh.wire(p21[0], p21[1], p21[0], Y_INT)
    sh.wire(p11[0], Y_INT, 388.62, Y_INT)
    sh.junc(p21[0], Y_INT)
    sh.glbl("VIN_INT", 388.62, Y_INT, angle=0, shape="output")

    x_rbld, x_d3 = 353.06, 370.84
    r107 = sh.add_passive("Device:R", "R107", "10M", x_rbld, 160.02, vertical=True, footprint=FP_R0603,
                          desc="Bleed resistor for VIN_INT", side="left")
    sh.junc(x_rbld, Y_INT)
    sh.wire(x_rbld, Y_INT, x_rbld, sh.pin_xy(r107, "1")[1])
    sh.wire(sh.pin_xy(r107, "2")[0], sh.pin_xy(r107, "2")[1], x_rbld, 175.26)
    sh.gnd_at(x_rbld, 175.26)

    d3 = sh.add("lcsc_imported:LBAV199LT1G", "D103", "LBAV199LT1G", x_d3, 162.56,
                footprint="lcsc_footprints:C12740_SOT-23-3_L2_9-W1_3-P1_90-LS2_4-BR",
                lcsc=LC_BAV199, ref_offset=(0.0, 21.59), val_offset=(0.0, 24.64),
                ref_just="center", val_just="center",
                desc="Ultra-low-leakage anti-parallel clamp (pins 1&2=GND, pin 3=VIN_INT)")
    sh.junc(x_d3, Y_INT)
    sh.wire(x_d3, Y_INT, sh.pin_xy(d3, "3")[0], sh.pin_xy(d3, "3")[1])
    dp1, dp2 = sh.pin_xy(d3, "1"), sh.pin_xy(d3, "2")
    sh.poly([dp1, (dp1[0], 177.80), (dp2[0], 177.80), dp2])
    sh.junc(x_d3, 177.80)
    sh.gnd_at(x_d3, 177.80)

    sh.note(
        "PCB GUARD RING NOTE:\n"
        "- Surround high-Z nodes VIN_AC, VIN_DIRECT and VIN_INT with GND Guard Ring (do NOT drive from post-stage OPA1612!).\n"
        "- Keep S1M / LBAV199LT1G / R_bleed area free of flux residue (ultrasonic clean).\n"
        "- DO NOT connect MCU ADC or voltage dividers directly to VIN_AC, VIN_DIRECT or VIN_INT.",
        20.32, 256.54, 1.27
    )
    return sh


# ==============================================================================
# 2. 02_FE_Channel.kicad_sch (Textbook symmetric style matching Composite_AMP!)
# ==============================================================================
def build_fe_channel() -> SheetBuilder:
    sh = SheetBuilder("02_FE_Channel.kicad_sch", "02 - Composite JFET Front-End Channel (x2)", P_CH1,
                      paper="A3", extra_instance_paths=[P_CH2])

    def iref(r1: str, r2: str) -> dict[str, str]:
        return {P_CH1: r1, P_CH2: r2}

    # Box 1: Symmetric Composite Differential Front-End (just like Composite_AMP.kicad_sch!)
    sh.box(15.24, 15.24, 304.80, 256.54, "COMPOSITE DIFFERENTIAL FRONT-END (JFE2140 + MMBFJ309 CASCODE + OPA1612A, G = 40x)")

    # Exact symmetric column X coordinates
    XL, XR, XM = 139.70, 175.26, 157.48
    Y_RAIL = 53.34
    Y_CAS_G = 106.68
    Y_SRC = 147.32

    # --- Top +6V_JFET rail bus feeding R204 & R205 ---
    r204 = sh.add_passive("Device:R", "R204", "1.3K 0.1% MELF", XL, 71.12, vertical=True, footprint=FP_MELF,
                          inst_refs=iref("R204", "R304"), side="left", desc="0.1% <=25ppm/C thin-film/MELF")
    r205 = sh.add_passive("Device:R", "R205", "1.3K 0.1% MELF", XR, 71.12, vertical=True, footprint=FP_MELF,
                          inst_refs=iref("R205", "R305"), side="right", desc="0.1% <=25ppm/C thin-film/MELF")
    sh.wire(XL, Y_RAIL, XR, Y_RAIL)
    sh.junc(XM, Y_RAIL)
    sh.wire(XM, Y_RAIL, XM, 45.72)
    sh.hlbl("6V_JFET", XM, 45.72, angle=90 if False else 0, shape="input")
    sh.wire(XL, Y_RAIL, sh.pin_xy(r204, "1")[0], sh.pin_xy(r204, "1")[1])
    sh.wire(XR, Y_RAIL, sh.pin_xy(r205, "1")[0], sh.pin_xy(r205, "1")[1])

    # --- Cascode JFETs face-to-face (Q202 rot=180, Q203 mirror=x) ---
    q202 = sh.add("lcsc_imported:MMBFJ309LT1G", "Q202", "MMBFJ309", 143.51, Y_CAS_G, angle=180,
                  footprint="lcsc_footprints:C58012_SOT-23-3_L2_9-W1_3-P1_90-LS2_4-BR",
                  lcsc=LC_J309, inst_refs=iref("Q202", "Q302"),
                  ref_offset=(-10.16, -1.27), val_offset=(-10.16, 1.524), ref_just="right", val_just="right")
    q203 = sh.add("lcsc_imported:MMBFJ309LT1G", "Q203", "MMBFJ309", 171.45, Y_CAS_G, mirror="x",
                  footprint="lcsc_footprints:C58012_SOT-23-3_L2_9-W1_3-P1_90-LS2_4-BR",
                  lcsc=LC_J309, inst_refs=iref("Q203", "Q303"),
                  ref_offset=(10.16, -1.27), val_offset=(10.16, 1.524), ref_just="left", val_just="left")
    # Straight vertical wires R204->Q202.D (VO_M) and R205->Q203.D (VO_P)
    sh.wire(XL, sh.pin_xy(r204, "2")[1], XL, sh.pin_xy(q202, "1")[1])
    sh.wire(XR, sh.pin_xy(r205, "2")[1], XR, sh.pin_xy(q203, "1")[1])
    # Face-to-face gate wire -> straight left to VG bias section!
    sh.wire(sh.pin_xy(q202, "3")[0], Y_CAS_G, sh.pin_xy(q203, "3")[0], Y_CAS_G)
    # Tap VG down cleanly from midpoint -> horizontal left below Q202 -> VG bias divider!
    sh.junc(XM, Y_CAS_G)
    sh.poly([(XM, Y_CAS_G), (XM, 118.11), (104.14, 118.11), (104.14, 106.68)])

    # --- VG Bias section on upper-left (JP_VG 3-pad jumper + R211 10K + R212 1K + C207/208 2x10uF to GND) ---
    sh.note("Cascode VG Bias (~+0.53V)\nJP201 default 1-2 (+6V_JFET)\nBridge 2-3 (-6V) for high-Vp J309", 22.86, 53.34, 1.15)
    jp = sh.add("Jumper:SolderJumper_3_Open", "JP201", "VG_SEL", 45.72, 76.20, footprint=FP_SJ3,
                inst_refs=iref("JP201", "JP301"), ref_offset=(0.0, -5.08), val_offset=(0.0, -2.54),
                desc="Default bridge 1-2 (+6V_JFET); bridge 2-3 (-6V_FE_FILT) for high-Vp J309")
    sh.net_pin(jp, "1", "6V_JFET", dx=-2.54, kind="hier", angle=180)
    sh.net_pin(jp, "3", "-6V_FE_FILT", dx=2.54, kind="hier", angle=0)
    r211 = sh.add_passive("Device:R", "R211", "10K", 45.72, 91.44, vertical=True, footprint=FP_R0603,
                          inst_refs=iref("R211", "R311"), side="right")
    sh.wire(sh.pin_xy(jp, "2")[0], sh.pin_xy(jp, "2")[1], sh.pin_xy(r211, "1")[0], sh.pin_xy(r211, "1")[1])
    sh.poly([sh.pin_xy(r211, "2"), (45.72, 106.68), (104.14, 106.68)])
    sh.lbl("VG", 91.44, 106.68)
    r212 = sh.add_passive("Device:R", "R212", "1K", 60.96, 119.38, vertical=True, footprint=FP_R0603,
                          inst_refs=iref("R212", "R312"), side="right")
    sh.junc(60.96, 106.68)
    sh.wire(60.96, 106.68, sh.pin_xy(r212, "1")[0], sh.pin_xy(r212, "1")[1])
    sh.wire(sh.pin_xy(r212, "2")[0], sh.pin_xy(r212, "2")[1], 60.96, 129.54)
    sh.gnd_at(60.96, 129.54)
    # C207 & C208 (2x10uF tantalum C119051 -> GND) on clean parallel bus
    place_cap_bank_clean(
        sh,
        [("Device:C_Polarized", "C207", "10uF 16V", FP_TANT_A, LC_TANT10, "VG bypass to GND"),
         ("Device:C_Polarized", "C208", "10uF 16V", FP_TANT_A, LC_TANT10, "VG bypass to GND")],
        76.20, 15.24, 106.68, 129.54, gnd_drop=True, bus_top_left=60.96, bus_top_right=91.44,
        inst_fn=lambda rf: iref(rf, rf.replace("C2", "C3", 1)),
    )

    # --- JFE2140D Differential Pair face-to-face (Q201A rot=0, Q201B mirror=y) ---
    q201a = sh.add("Transistor_FET:JFE2140D", "Q201", "JFE2140D", 137.16, 134.62, unit=1,
                   footprint=FP_SOIC8, inst_refs=iref("Q201", "Q301"),
                   ref_offset=(-5.08, 7.62), val_offset=(-5.08, 10.16), ref_just="right", val_just="right")
    q201b = sh.add("Transistor_FET:JFE2140D", "Q201", "JFE2140D", 177.80, 134.62, unit=2, mirror="y",
                   footprint=FP_SOIC8, inst_refs=iref("Q201", "Q301"),
                   ref_offset=(5.08, 7.62), val_offset=(5.08, 10.16), ref_just="left", val_just="left")
    # Straight vertical wires Q202.S -> Q201A.D and Q203.S -> Q201B.D
    sh.wire(XL, sh.pin_xy(q202, "2")[1], XL, sh.pin_xy(q201a, "2")[1])
    sh.wire(XR, sh.pin_xy(q203, "2")[1], XR, sh.pin_xy(q201b, "6")[1])
    # Shared horizontal source bus SRC_TAIL
    sh.poly([sh.pin_xy(q201a, "1"), (XL, Y_SRC), (XR, Y_SRC), sh.pin_xy(q201b, "5")])
    sh.junc(XM, Y_SRC)

    # Continuous input wire: VIN_INT -> R201 (10R MELF) -> Q201A Gate
    r201 = sh.add_passive("Device:R", "R201", "10R MELF", 111.76, 134.62, vertical=False, footprint=FP_MELF,
                          inst_refs=iref("R201", "R301"))
    sh.wire(sh.pin_xy(r201, "2")[0], 134.62, sh.pin_xy(q201a, "4")[0], 134.62)
    sh.wire(93.98, 134.62, sh.pin_xy(r201, "1")[0], 134.62)
    sh.hlbl("VIN_INT", 93.98, 134.62, angle=180, shape="input")

    # --- Composite Op-Amp OPA1612A directly to the right (exact Composite_AMP flow!) ---
    u201a = sh.add("Amplifier_Operational:OPA1612AxD", "U201", "OPA1612AxD", 231.14, 91.44, unit=1,
                   footprint=FP_SOIC8, inst_refs=iref("U201", "U301"),
                   ref_offset=(0.0, -8.89), val_offset=(0.0, 8.89))
    # pin 3 (+) at (223.52, 88.90) -> straight left to VO_P (XR=175.26, 88.90)
    sh.junc(XR, 88.90)
    sh.wire(XR, 88.90, sh.pin_xy(u201a, "3")[0], 88.90)
    sh.lbl("VO_P", 198.12, 88.90)
    # pin 2 (-) at (223.52, 93.98) -> straight left to VO_M (XL=139.70, 93.98)
    sh.junc(XL, 93.98)
    sh.wire(XL, 93.98, sh.pin_xy(u201a, "2")[0], 93.98)
    sh.lbl("VO_M", 198.12, 93.98)

    # Output wire -> OUT_CH hierarchical label (far right)
    x_out = 259.08
    sh.wire(sh.pin_xy(u201a, "1")[0], 91.44, 281.94, 91.44)
    sh.junc(x_out, 91.44)
    sh.hlbl("OUT_CH", 281.94, 91.44, angle=0, shape="output")

    # Miller compensation C202 (3.9pF C0G) arched cleanly ABOVE U201A (VO_M -> OUT_CH)
    c202 = sh.add_passive("Device:C", "C202", "3.9pF C0G", 231.14, 71.12, vertical=False, footprint=FP_C0402,
                          inst_refs=iref("C202", "C302"), desc="NP0/C0G +-0.1pF; NO C10/C16!")
    sh.junc(208.28, 93.98)
    sh.poly([(208.28, 93.98), (208.28, 71.12), sh.pin_xy(c202, "1")])
    sh.poly([sh.pin_xy(c202, "2"), (x_out, 71.12), (x_out, 91.44)])

    # Feedback network BELOW U201A: R203 (390R MELF) // C201 (10pF C0G) looping continuously back to Q201B Gate!
    r203 = sh.add_passive("Device:R", "R203", "390R MELF", 231.14, 114.30, vertical=False, footprint=FP_MELF,
                          inst_refs=iref("R203", "R303"))
    c201 = sh.add_passive("Device:C", "C201", "10pF C0G", 231.14, 129.54, vertical=False, footprint=FP_C0402,
                          inst_refs=iref("C201", "C301"))
    x_fb_l = 208.28
    sh.poly([(x_out, 91.44), (x_out, 129.54), sh.pin_xy(c201, "2")])
    sh.junc(x_out, 114.30)
    sh.wire(sh.pin_xy(r203, "2")[0], 114.30, x_out, 114.30)
    sh.poly([sh.pin_xy(r203, "1"), (x_fb_l, 114.30), (x_fb_l, 134.62), sh.pin_xy(q201b, "8")])
    sh.junc(x_fb_l, 129.54)
    sh.wire(sh.pin_xy(c201, "1")[0], 129.54, x_fb_l, 129.54)

    # R202 (10R MELF) straight down from GATE_M junction to GND
    r202 = sh.add_passive("Device:R", "R202", "10R MELF", x_fb_l, 152.40, vertical=True, footprint=FP_MELF,
                          inst_refs=iref("R202", "R302"), side="right")
    sh.junc(x_fb_l, 134.62)
    sh.wire(x_fb_l, 134.62, sh.pin_xy(r202, "1")[0], sh.pin_xy(r202, "1")[1])
    sh.wire(sh.pin_xy(r202, "2")[0], sh.pin_xy(r202, "2")[1], x_fb_l, 165.10)
    sh.gnd_at(x_fb_l, 165.10)

    # --- Tail Current Servo continuously below SRC_TAIL (exact Composite_AMP layout!) ---
    # Q204A & Q204B (BC847BS in parallel) centered directly below XM=157.48
    qt1 = sh.add("Transistor_BJT:BC847BS", "Q204", "BCM847BS", 154.94, 175.26, unit=1,
                 footprint=FP_SOT363, inst_refs=iref("Q204", "Q304"),
                 ref_offset=(-5.08, -7.62), val_offset=(-5.08, 7.62), ref_just="right", val_just="right")
    qt2 = sh.add("Transistor_BJT:BC847BS", "Q204", "BCM847BS", 180.34, 175.26, unit=2,
                 footprint=FP_SOT363, inst_refs=iref("Q204", "Q304"),
                 ref_offset=(5.08, -7.62), val_offset=(5.08, 7.62), ref_just="left", val_just="left")
    # Collectors tied directly up to SRC_TAIL (XM, Y_SRC)
    c1x, c1y = sh.pin_xy(qt1, "6")
    c2x, c2y = sh.pin_xy(qt2, "3")
    sh.poly([(XM, Y_SRC), (XM, 160.02), (c1x, 160.02), (c1x, c1y)])
    sh.junc(c1x, 160.02)
    sh.poly([(c1x, 160.02), (c2x, 160.02), (c2x, c2y)])
    # Emitters tied together -> straight down through R210 (1.15K) to -6V_FE_FILT!
    e1x, e1y = sh.pin_xy(qt1, "1")
    e2x, e2y = sh.pin_xy(qt2, "4")
    sh.poly([(e1x, e1y), (e1x, 190.50), (e2x, 190.50), (e2x, e2y)])
    sh.junc(e1x, 190.50)
    r210 = sh.add_passive("Device:R", "R210", "1.15K", e1x, 205.74, vertical=True, footprint=FP_R0603,
                          inst_refs=iref("R210", "R310"), side="right")
    sh.wire(e1x, 190.50, e1x, sh.pin_xy(r210, "1")[1])
    sh.wire(e1x, sh.pin_xy(r210, "2")[1], e1x, 220.98)
    sh.hlbl("-6V_FE_FILT", e1x, 220.98, angle=0, shape="input")

    # Bases tied together -> R209 (10R) -> U201B OUT (left of Q204, just like Composite_AMP!)
    b1x, b1y = sh.pin_xy(qt1, "2")
    b2x, b2y = sh.pin_xy(qt2, "5")
    sh.poly([(b1x, b1y), (b1x, 185.42), (b2x, 185.42), (b2x, b2y)])
    sh.junc(b1x, 175.26)
    r209 = sh.add_passive("Device:R", "R209", "10R", 132.08, 175.26, vertical=False, footprint=FP_R0603,
                          inst_refs=iref("R209", "R309"))
    sh.wire(sh.pin_xy(r209, "2")[0], 175.26, b1x, 175.26)

    u201b = sh.add("Amplifier_Operational:OPA1612AxD", "U201", "OPA1612AxD", 106.68, 175.26, unit=2,
                   footprint=FP_SOIC8, inst_refs=iref("U201", "U301"),
                   ref_offset=(0.0, -8.89), val_offset=(0.0, 8.89))
    sh.wire(sh.pin_xy(u201b, "7")[0], 175.26, sh.pin_xy(r209, "1")[0], 175.26)
    # Feedback E_TAIL -> U201B IN- (pin 6 at 99.06, 177.80)
    sh.poly([(e1x, 190.50), (91.44, 190.50), (91.44, 177.80), sh.pin_xy(u201b, "6")])
    sh.junc(91.44, 190.50)

    # P0-1 shutdown surge protection: R208 (1K) + C206 (10nF C0G -> -6V_FE_FILT!) -> U201B IN+ (pin 5 at 99.06, 172.72)
    r208 = sh.add_passive("Device:R", "R208", "1K", 81.28, 172.72, vertical=False, footprint=FP_R0603,
                          inst_refs=iref("R208", "R308"), desc="P0-1 shutdown surge limiter (<=4.00mA)")
    sh.wire(sh.pin_xy(r208, "2")[0], 172.72, sh.pin_xy(u201b, "5")[0], 172.72)
    c206 = sh.add_passive("Device:C", "C206", "10nF C0G", 86.36, 205.74, vertical=True, footprint=FP_C0402,
                          inst_refs=iref("C206", "C306"), side="left",
                          desc="Restores Tian U1 PM to 87.53 deg (MUST tie to -6V_FE_FILT!)")
    sh.junc(86.36, 172.72)
    sh.wire(86.36, 172.72, 86.36, sh.pin_xy(c206, "1")[1])
    sh.wire(86.36, sh.pin_xy(c206, "2")[1], 86.36, 220.98)

    # Tail bias divider R206 (7.5K) + R207 (4.53K) + C203..C205 (3x 10uF C119051) on clean comb bus!
    r206 = sh.add_passive("Device:R", "R206", "7.5K", 71.12, 162.56, vertical=True, footprint=FP_R0603,
                          inst_refs=iref("R206", "R306"), side="left")
    sh.wire(71.12, sh.pin_xy(r206, "1")[1], 71.12, 152.40)
    sh.hlbl("6V_FE_FILT", 71.12, 152.40, angle=180, shape="input")
    sh.poly([sh.pin_xy(r206, "2"), (71.12, 172.72), sh.pin_xy(r208, "1")])
    sh.junc(71.12, 172.72)
    sh.lbl("N_TB", 72.39, 172.72)

    r207 = sh.add_passive("Device:R", "R207", "4.53K", 71.12, 205.74, vertical=True, footprint=FP_R0603,
                          inst_refs=iref("R207", "R307"), side="left")
    sh.wire(71.12, 172.72, 71.12, sh.pin_xy(r207, "1")[1])
    sh.wire(71.12, sh.pin_xy(r207, "2")[1], 71.12, 220.98)

    # C203..C205 (3x10uF tantalum, '+' at TOP to N_TB=-1.48V, '-' at BOTTOM to -6V_FE_FILT=-6V!)
    place_cap_bank_clean(
        sh,
        [("Device:C_Polarized", "C203", "10uF 16V", FP_TANT_A, LC_TANT10, "C3 bank: +=N_TB, -=-6V_FE_FILT"),
         ("Device:C_Polarized", "C204", "10uF 16V", FP_TANT_A, LC_TANT10, "C3 bank: +=N_TB, -=-6V_FE_FILT"),
         ("Device:C_Polarized", "C205", "10uF 16V", FP_TANT_A, LC_TANT10, "C3 bank: +=N_TB, -=-6V_FE_FILT")],
        25.40, 15.24, 172.72, 220.98, neg_rail=False, gnd_drop=False,
        bus_top_left=25.40, bus_top_right=71.12, bus_bot_left=25.40, bus_bot_right=86.36,
        inst_fn=lambda rf: iref(rf, rf.replace("C2", "C3", 1)),
    )
    sh.junc(71.12, 220.98)
    sh.hlbl("-6V_FE_FILT", 25.40, 220.98, angle=180, shape="input")
    sh.note("C3 = 3x10uF (C119051): '+' to N_TB (-1.48V), '-' to -6V_FE_FILT (-6V)!", 22.86, 236.22, 1.15)
    sh.note("NO C10/C16! Keep VO_P/VO_M far from OUT_CH (<0.2pF stray).", 175.26, 241.30, 1.2)

    # Box 2 (Right): Power Symbols & Local Decoupling (matching Composite_AMP bottom cluster)
    sh.box(314.96, 15.24, 398.78, 256.54, "POWER & DECOUPLING")
    q201c = sh.add("Transistor_FET:JFE2140D", "Q201", "JFE2140D", 335.28, 63.50, unit=3,
                   footprint=FP_SOIC8, inst_refs=iref("Q201", "Q301"),
                   ref_offset=(5.08, -2.54), val_offset=(5.08, 1.27), ref_just="left", val_just="left")
    sh.net_pin(q201c, "3", "6V_JFET", dy=-2.54, kind="hier")
    sh.net_pin(q201c, "7", "-6V_FE_FILT", dy=2.54, kind="hier")

    u201c = sh.add("Amplifier_Operational:OPA1612AxD", "U201", "OPA1612AxD", 373.38, 63.50, unit=3,
                   footprint=FP_SOIC8, inst_refs=iref("U201", "U301"),
                   ref_offset=(5.08, -2.54), val_offset=(5.08, 1.27), ref_just="left", val_just="left")
    sh.net_pin(u201c, "8", "6V_FE_FILT", dy=-2.54, kind="hier")
    sh.net_pin(u201c, "4", "-6V_FE_FILT", dy=2.54, kind="hier")

    sh.note("+6V_FE_FILT Local Decoupling", 322.58, 106.68, 1.2, True)
    place_cap_bank_clean(
        sh,
        [("Device:C", "C209", "100nF C0G", FP_C1206, LC_C0G100N, "50V C0G 1206"),
         ("Device:C", "C210", "10nF C0G", FP_C0402, "", "50V C0G 0402")],
        337.82, 22.86, 119.38, 144.78, gnd_drop=True,
        inst_fn=lambda rf: iref(rf, rf.replace("C2", "C3", 1)),
    )
    sh.hlbl("6V_FE_FILT", 337.82, 119.38, angle=180, shape="input")

    sh.note("-6V_FE_FILT Local Decoupling", 322.58, 172.72, 1.2, True)
    place_cap_bank_clean(
        sh,
        [("Device:C", "C211", "100nF C0G", FP_C1206, LC_C0G100N, "50V C0G 1206"),
         ("Device:C", "C212", "10nF C0G", FP_C0402, "", "50V C0G 0402")],
        337.82, 22.86, 185.42, 210.82, gnd_drop=True,
        inst_fn=lambda rf: iref(rf, rf.replace("C2", "C3", 1)),
    )
    sh.hlbl("-6V_FE_FILT", 337.82, 185.42, angle=180, shape="input")
    return sh


# Helper for BP 540uF bank on clean horizontal buses (2x 220uF + 1x 100uF + 100nF C0G)
def place_bp_540u_bus(sh: SheetBuilder, refs: list[str], x_start: float, dx: float,
                      y_top: float, y_bot: float, bus_top_left: float | None = None) -> list[float]:
    items = [
        ("Device:C", refs[0], "220uF BP", FP_BP_220, LC_BP220, "C1581022 BP non-polar (verify pitch)"),
        ("Device:C", refs[1], "220uF BP", FP_BP_220, LC_BP220, "C1581022 BP non-polar (verify pitch)"),
        ("Device:C", refs[2], "100uF BP", FP_BP_100, "", "100uF BP non-polar (verify pitch)"),
        ("Device:C", refs[3], "100nF C0G", FP_C1206, LC_C0G100N, "50V C0G 1206"),
    ]
    return place_cap_bank_clean(sh, items, x_start, dx, y_top, y_bot, gnd_drop=True, bus_top_left=bus_top_left)


def place_unused_follower(sh: SheetBuilder, ref: str, unit: int, x: float, y: float) -> None:
    u = sh.add("Amplifier_Operational:OPA1612AxD", ref, "OPA1612AxD", x, y, unit=unit,
               footprint=FP_SOIC8, ref_offset=(0.0, -8.89), val_offset=(0.0, 8.89))
    in_p, in_m, out_p = ("5", "6", "7") if unit == 2 else ("3", "2", "1")
    px, py = sh.pin_xy(u, in_p)
    mx, my = sh.pin_xy(u, in_m)
    ox, oy = sh.pin_xy(u, out_p)
    sh.poly([(px, py), (px - 5.08, py), (px - 5.08, py + 7.62)])
    sh.gnd_at(px - 5.08, py + 7.62)
    sh.poly([(mx, my), (mx - 2.54, my), (mx - 2.54, my - 7.62), (ox + 2.54, my - 7.62), (ox + 2.54, oy), (ox, oy)])


# ==============================================================================
# 3. 03_Post_3Branch.kicad_sch (Clean continuous paths & parallel bus bars!)
# ==============================================================================
def build_post() -> SheetBuilder:
    sh = SheetBuilder("03_Post_3Branch.kicad_sch", "03 - Summing Bus & 3-Branch Post-Stage (100k / 1M / 10M)", P_POST, paper="A3")

    # Box 1: Passive Summing Bus
    sh.box(15.24, 15.24, 134.62, 111.76, "PASSIVE SUMMING BUS (VSUM = 0.5*(OUT_CH1+OUT_CH2))")
    for ch_y, net_in, ac_lbl, cr1, cr2, rr in (
        (43.18, "OUT_CH1", "OUT1_AC", "C401", "C402", "R401"),
        (76.20, "OUT_CH2", "OUT2_AC", "C403", "C404", "R402"),
    ):
        c1 = sh.add_passive("Device:C", cr1, "220uF BP", 48.26, ch_y, vertical=False, footprint=FP_BP_220, lcsc=LC_BP220,
                            desc="C1581022 BP non-polar (verify pitch)")
        c2 = sh.add_passive("Device:C", cr2, "100nF C0G", 48.26, ch_y + 12.70, vertical=False, footprint=FP_C1206, lcsc=LC_C0G100N)
        r = sh.add_passive("Device:R", rr, "220R MELF", 81.28, ch_y, vertical=False, footprint=FP_MELF)
        sh.wire(30.48, ch_y, 35.56, ch_y)
        sh.glbl(net_in, 30.48, ch_y, angle=180, shape="input")
        sh.junc(35.56, ch_y)
        sh.wire(35.56, ch_y, sh.pin_xy(c1, "1")[0], ch_y)
        sh.poly([(35.56, ch_y), (35.56, ch_y + 12.70), sh.pin_xy(c2, "1")])
        sh.wire(sh.pin_xy(c1, "2")[0], ch_y, sh.pin_xy(r, "1")[0], ch_y)
        sh.poly([sh.pin_xy(c2, "2"), (63.50, ch_y + 12.70), (63.50, ch_y)])
        sh.junc(63.50, ch_y)
        sh.lbl(ac_lbl, 64.77, ch_y)
        sh.wire(sh.pin_xy(r, "2")[0], ch_y, 101.60, ch_y)
    sh.wire(101.60, 43.18, 101.60, 76.20)
    sh.junc(101.60, 60.96)
    sh.wire(101.60, 60.96, 127.0, 60.96)
    sh.lbl("VSUM", 127.0, 60.96, angle=0)
    r403 = sh.add_passive("Device:R", "R403", "10K", 111.76, 78.74, vertical=True, footprint=FP_R0603)
    sh.junc(111.76, 60.96)
    sh.wire(111.76, 60.96, 111.76, sh.pin_xy(r403, "1")[1])
    sh.wire(111.76, sh.pin_xy(r403, "2")[1], 111.76, 93.98)
    sh.gnd_at(111.76, 93.98)

    # Box 2: Branch 1 (100kHz, dedicated U401 OPA1612AxD)
    sh.box(144.78, 15.24, 398.78, 111.76, "BRANCH 1: OUT_100K (80x, 70.0 dB, 103.0 kHz) - DEDICATED U401 OPA1612AxD (NEVER SHARE WITH U_BUF!)")
    r404 = sh.add_passive("Device:R", "R404", "680R", 170.18, 53.34, vertical=False, footprint=FP_R0603, desc="P1-1: reuse 680R (<10mA flip)")
    sh.wire(154.94, 53.34, sh.pin_xy(r404, "1")[0], 53.34)
    sh.lbl("VSUM", 154.94, 53.34, angle=180)
    u401a = sh.add("Amplifier_Operational:OPA1612AxD", "U401", "OPA1612AxD", 200.66, 55.88, unit=1,
                   footprint=FP_SOIC8, ref_offset=(0.0, -8.89), val_offset=(0.0, 8.89))
    sh.wire(sh.pin_xy(r404, "2")[0], 53.34, sh.pin_xy(u401a, "3")[0], 53.34)
    # Feedback R405 // C405 arched above U401A
    x_b1fb, x_b1o = 185.42, 218.44
    sh.wire(x_b1fb, 58.42, sh.pin_xy(u401a, "2")[0], 58.42)
    sh.wire(sh.pin_xy(u401a, "1")[0], 55.88, x_b1o, 55.88)
    r405 = sh.add_passive("Device:R", "R405", "7.9K", 200.66, 38.10, vertical=False, footprint=FP_R0603)
    c405 = sh.add_passive("Device:C", "C405", "120pF C0G", 200.66, 27.94, vertical=False, footprint=FP_C0402, desc="Active in-loop LPF")
    sh.poly([(x_b1fb, 58.42), (x_b1fb, 27.94), sh.pin_xy(c405, "1")])
    sh.junc(x_b1fb, 38.10)
    sh.wire(x_b1fb, 38.10, sh.pin_xy(r405, "1")[0], 38.10)
    sh.poly([sh.pin_xy(c405, "2"), (x_b1o, 27.94), (x_b1o, 55.88)])
    sh.junc(x_b1o, 38.10)
    sh.wire(sh.pin_xy(r405, "2")[0], 38.10, x_b1o, 38.10)
    sh.junc(x_b1o, 55.88)
    # Rg 100R + 540uF BP bank on clean horizontal bus bar
    r406 = sh.add_passive("Device:R", "R406", "100R", x_b1o - 33.02, 71.12, vertical=True, footprint=FP_R0603, side="left")
    sh.junc(x_b1fb, 58.42)
    sh.wire(x_b1fb, 58.42, x_b1fb, sh.pin_xy(r406, "1")[1])
    sh.wire(x_b1fb, sh.pin_xy(r406, "2")[1], x_b1fb, 81.28)
    place_bp_540u_bus(sh, ["C406", "C407", "C408", "C409"], 203.20, 17.78, 81.28, 101.60, bus_top_left=x_b1fb)
    # Rlp 160R + Clp 5.6nF -> J401 SMA
    r407 = sh.add_passive("Device:R", "R407", "160R", 241.30, 55.88, vertical=False, footprint=FP_R0603)
    sh.wire(x_b1o, 55.88, sh.pin_xy(r407, "1")[0], 55.88)
    j401 = sh.add("Connector:Conn_Coaxial", "J401", "OUT_100K", 287.02, 55.88, footprint=FP_SMA_RF,
                  ref_offset=(0.0, -7.62), val_offset=(2.54, 7.62))
    sh.wire(sh.pin_xy(r407, "2")[0], 55.88, sh.pin_xy(j401, "1")[0], 55.88)
    sh.net_pin(j401, "2", "GND", dy=2.54)
    c410 = sh.add_passive("Device:C", "C410", "5.6nF C0G", 266.70, 71.12, vertical=True, footprint=FP_C0402)
    sh.junc(266.70, 55.88)
    sh.wire(266.70, 55.88, 266.70, sh.pin_xy(c410, "1")[1])
    sh.wire(266.70, sh.pin_xy(c410, "2")[1], 266.70, 81.28)
    sh.gnd_at(266.70, 81.28)
    # Unused follower U401B + power U401C
    place_unused_follower(sh, "U401", 2, 330.20, 55.88)
    u401p = sh.add("Amplifier_Operational:OPA1612AxD", "U401", "OPA1612AxD", 373.38, 55.88, unit=3,
                   footprint=FP_SOIC8, ref_offset=(5.08, -2.54), val_offset=(5.08, 1.27), ref_just="left", val_just="left")
    sh.net_pin(u401p, "8", "5V_POST_FILT", dy=-2.54, kind="global")
    sh.net_pin(u401p, "4", "-5V_POST_FILT", dy=2.54, kind="global")

    # Box 3: Branch 2 (1MHz, U402 OPA1612AxD: B2a 10x + B2b 8x)
    sh.box(15.24, 119.38, 398.78, 205.74, "BRANCH 2: OUT_1M (10x * 8x = 80x, 70.0 dB, 0.986 MHz w/ 115pF) - U402 OPA1612AxD")
    # Stage B2a
    r408 = sh.add_passive("Device:R", "R408", "680R", 40.64, 152.40, vertical=False, footprint=FP_R0603, desc="P1-1: reuse 680R")
    sh.wire(25.40, 152.40, sh.pin_xy(r408, "1")[0], 152.40)
    sh.lbl("VSUM", 25.40, 152.40, angle=180)
    u402a = sh.add("Amplifier_Operational:OPA1612AxD", "U402", "OPA1612AxD", 71.12, 154.94, unit=1,
                   footprint=FP_SOIC8, ref_offset=(0.0, -8.89), val_offset=(0.0, 8.89))
    sh.wire(sh.pin_xy(r408, "2")[0], 152.40, sh.pin_xy(u402a, "3")[0], 152.40)
    x_2afb, x_2ao = 55.88, 91.44
    sh.wire(x_2afb, 157.48, sh.pin_xy(u402a, "2")[0], 157.48)
    sh.wire(sh.pin_xy(u402a, "1")[0], 154.94, x_2ao, 154.94)
    r409 = sh.add_passive("Device:R", "R409", "900R", 71.12, 139.70, vertical=False, footprint=FP_R0603)
    c411 = sh.add_passive("Device:C", "C411", "82pF C0G", 71.12, 129.54, vertical=False, footprint=FP_C0402)
    sh.poly([(x_2afb, 157.48), (x_2afb, 129.54), sh.pin_xy(c411, "1")])
    sh.junc(x_2afb, 139.70)
    sh.wire(x_2afb, 139.70, sh.pin_xy(r409, "1")[0], 139.70)
    sh.poly([sh.pin_xy(c411, "2"), (x_2ao, 129.54), (x_2ao, 154.94)])
    sh.junc(x_2ao, 139.70)
    sh.wire(sh.pin_xy(r409, "2")[0], 139.70, x_2ao, 139.70)
    sh.junc(x_2ao, 154.94)
    r410 = sh.add_passive("Device:R", "R410", "100R", x_2afb, 167.64, vertical=True, footprint=FP_R0603, side="left")
    sh.junc(x_2afb, 157.48)
    sh.wire(x_2afb, 157.48, x_2afb, sh.pin_xy(r410, "1")[1])
    sh.wire(x_2afb, sh.pin_xy(r410, "2")[1], x_2afb, 177.80)
    place_bp_540u_bus(sh, ["C412", "C413", "C414", "C415"], 71.12, 17.78, 177.80, 195.58, bus_top_left=x_2afb)

    # Stage B2b
    r411 = sh.add_passive("Device:R", "R411", "680R", 142.24, 152.40, vertical=False, footprint=FP_R0603, desc="P0-2: limits U_B2b <6.0mA")
    sh.poly([(x_2ao, 154.94), (124.46, 154.94), (124.46, 152.40), sh.pin_xy(r411, "1")])
    u402b = sh.add("Amplifier_Operational:OPA1612AxD", "U402", "OPA1612AxD", 175.26, 154.94, unit=2,
                   footprint=FP_SOIC8, ref_offset=(0.0, -8.89), val_offset=(0.0, 8.89))
    sh.wire(sh.pin_xy(r411, "2")[0], 152.40, sh.pin_xy(u402b, "5")[0], 152.40)
    x_2bfb, x_2bo = 160.02, 198.12
    sh.wire(x_2bfb, 157.48, sh.pin_xy(u402b, "6")[0], 157.48)
    sh.wire(sh.pin_xy(u402b, "7")[0], 154.94, x_2bo, 154.94)
    r412 = sh.add_passive("Device:R", "R412", "700R", 175.26, 139.70, vertical=False, footprint=FP_R0603)
    c420 = sh.add_passive("Device:C", "C420", "100pF C0G", 175.26, 129.54, vertical=False, footprint=FP_C0402)
    sh.poly([(x_2bfb, 157.48), (x_2bfb, 129.54), sh.pin_xy(c420, "1")])
    sh.junc(x_2bfb, 139.70)
    sh.wire(x_2bfb, 139.70, sh.pin_xy(r412, "1")[0], 139.70)
    sh.poly([sh.pin_xy(c420, "2"), (x_2bo, 129.54), (x_2bo, 154.94)])
    sh.junc(x_2bo, 139.70)
    sh.wire(sh.pin_xy(r412, "2")[0], 139.70, x_2bo, 139.70)
    sh.junc(x_2bo, 154.94)
    r413 = sh.add_passive("Device:R", "R413", "100R", x_2bfb, 167.64, vertical=True, footprint=FP_R0603, side="left")
    sh.junc(x_2bfb, 157.48)
    sh.wire(x_2bfb, 157.48, x_2bfb, sh.pin_xy(r413, "1")[1])
    sh.wire(x_2bfb, sh.pin_xy(r413, "2")[1], x_2bfb, 177.80)
    place_bp_540u_bus(sh, ["C416", "C417", "C418", "C419"], 175.26, 17.78, 177.80, 195.58, bus_top_left=x_2bfb)

    r414 = sh.add_passive("Device:R", "R414", "160R", 248.92, 154.94, vertical=False, footprint=FP_R0603)
    sh.wire(x_2bo, 154.94, sh.pin_xy(r414, "1")[0], 154.94)
    j402 = sh.add("Connector:Conn_Coaxial", "J402", "OUT_1M", 294.64, 154.94, footprint=FP_SMA_RF,
                  ref_offset=(0.0, -7.62), val_offset=(2.54, 7.62))
    sh.wire(sh.pin_xy(r414, "2")[0], 154.94, sh.pin_xy(j402, "1")[0], 154.94)
    sh.net_pin(j402, "2", "GND", dy=2.54)
    c421 = sh.add_passive("Device:C", "C421", "390pF C0G", 274.32, 170.18, vertical=True, footprint=FP_C0402)
    sh.junc(274.32, 154.94)
    sh.wire(274.32, 154.94, 274.32, sh.pin_xy(c421, "1")[1])
    sh.wire(274.32, sh.pin_xy(c421, "2")[1], 274.32, 180.34)
    sh.gnd_at(274.32, 180.34)
    u402p = sh.add("Amplifier_Operational:OPA1612AxD", "U402", "OPA1612AxD", 373.38, 154.94, unit=3,
                   footprint=FP_SOIC8, ref_offset=(5.08, -2.54), val_offset=(5.08, 1.27), ref_just="left", val_just="left")
    sh.net_pin(u402p, "8", "5V_POST_FILT", dy=-2.54, kind="global")
    sh.net_pin(u402p, "4", "-5V_POST_FILT", dy=2.54, kind="global")

    # Box 4: Branch 3 (10MHz, dedicated U403 OPA1612AxD + R416 220R + D401 BAV99 + U404 OPA843xD + R419 50R)
    sh.box(15.24, 213.36, 398.78, 287.02, "BRANCH 3: OUT_10M (DEDICATED U403 OPA1612AxD + 220R + BAV99 + U404 OPA843xD 21x + 50R) - KEEP BUF_OUT->OPA843 < 5mm!")
    r415 = sh.add_passive("Device:R", "R415", "470R", 40.64, 241.30, vertical=False, footprint=FP_R0603)
    sh.wire(25.40, 241.30, sh.pin_xy(r415, "1")[0], 241.30)
    sh.lbl("VSUM", 25.40, 241.30, angle=180)
    u403a = sh.add("Amplifier_Operational:OPA1612AxD", "U403", "OPA1612AxD", 68.58, 243.84, unit=1,
                   footprint=FP_SOIC8, ref_offset=(0.0, -8.89), val_offset=(0.0, 8.89))
    sh.wire(sh.pin_xy(r415, "2")[0], 241.30, sh.pin_xy(u403a, "3")[0], 241.30)
    # Unity follower feedback on U403A
    sh.poly([sh.pin_xy(u403a, "2"), (58.42, 246.38), (58.42, 254.0), (81.28, 254.0), (81.28, 243.84), sh.pin_xy(u403a, "1")])
    sh.junc(81.28, 243.84)
    # R416 220R MELF + D401 BAV99 anti-parallel clamp
    r416 = sh.add_passive("Device:R", "R416", "220R MELF", 99.06, 243.84, vertical=False, footprint=FP_MELF,
                          desc="P0-3: reused Rsum 220R value for low OPA843 1/f current noise")
    sh.wire(81.28, 243.84, sh.pin_xy(r416, "1")[0], 243.84)
    u404 = sh.add("Amplifier_Operational:OPA843xD", "U404", "OPA843xD", 147.32, 246.38,
                  footprint=FP_SOIC8, ref_offset=(6.35, -10.16), val_offset=(6.35, 10.16), ref_just="left", val_just="left")
    sh.wire(sh.pin_xy(r416, "2")[0], 243.84, sh.pin_xy(u404, "3")[0], 243.84)
    sh.lbl("B3_INP", 121.92, 243.84)
    db3 = sh.add("Diode:BAV99", "D401", "BAV99", 119.38, 266.70, footprint=FP_SOT23, angle=180,
                 ref_offset=(0.0, 5.08), val_offset=(0.0, 7.62),
                 desc="Anti-parallel clamp to GND (protects OPA843 +-1.2V Vid abs max)")
    sh.junc(119.38, 243.84)
    sh.wire(119.38, 243.84, sh.pin_xy(db3, "3")[0], sh.pin_xy(db3, "3")[1])
    bp1, bp2 = sh.pin_xy(db3, "1"), sh.pin_xy(db3, "2")
    sh.poly([bp1, (bp1[0], 274.32), (bp2[0], 274.32), bp2])
    sh.junc(119.38, 274.32)
    sh.gnd_at(119.38, 274.32)
    sh.net_pin(u404, "7", "5V_POST_FILT", dy=-5.08, kind="global")
    sh.net_pin(u404, "4", "-5V_POST_FILT", dy=5.08, kind="global")
    for ncp in ("1", "5", "8"):
        sh.nc(*sh.pin_xy(u404, ncp))

    # Feedback R417 2K arched above U404
    x_3fb, x_3o = 132.08, 165.10
    sh.wire(x_3fb, 248.92, sh.pin_xy(u404, "2")[0], 248.92)
    sh.wire(sh.pin_xy(u404, "6")[0], 246.38, x_3o, 246.38)
    r417 = sh.add_passive("Device:R", "R417", "2K", 147.32, 223.52, vertical=False, footprint=FP_R0603)
    sh.poly([(x_3fb, 248.92), (x_3fb, 223.52), sh.pin_xy(r417, "1")])
    sh.poly([sh.pin_xy(r417, "2"), (x_3o, 223.52), (x_3o, 246.38)])
    sh.junc(x_3o, 246.38)
    # Rg 100R + 540uF BP bank on horizontal bus bar
    r418 = sh.add_passive("Device:R", "R418", "100R", 177.80, 261.62, vertical=True, footprint=FP_R0603, side="right")
    sh.poly([(x_3fb, 248.92), (x_3fb, 254.0), (177.80, 254.0), sh.pin_xy(r418, "1")])
    sh.wire(177.80, sh.pin_xy(r418, "2")[1], 177.80, 269.24)
    place_bp_540u_bus(sh, ["C422", "C423", "C424", "C425"], 195.58, 17.78, 269.24, 281.94, bus_top_left=177.80)

    # R419 50R -> J403 SMA
    r419 = sh.add_passive("Device:R", "R419", "50R 1%", 187.96, 246.38, vertical=False, footprint=FP_R0603,
                          desc="50R source termination for coax/SA")
    sh.wire(x_3o, 246.38, sh.pin_xy(r419, "1")[0], 246.38)
    j403 = sh.add("Connector:Conn_Coaxial", "J403", "OUT_10M", 228.60, 246.38, footprint=FP_SMA_RF,
                  ref_offset=(0.0, -7.62), val_offset=(2.54, 7.62),
                  desc="DC-coupled (~20-80mV offset); use 50R DC Block with SA!")
    sh.wire(sh.pin_xy(r419, "2")[0], 246.38, sh.pin_xy(j403, "1")[0], 246.38)
    sh.net_pin(j403, "2", "GND", dy=2.54)

    # U403B quiet follower + U403C power + ±5V_POST_FILT decoupling buses
    place_unused_follower(sh, "U403", 2, 266.70, 246.38)
    u403p = sh.add("Amplifier_Operational:OPA1612AxD", "U403", "OPA1612AxD", 294.64, 236.22, unit=3,
                   footprint=FP_SOIC8, ref_offset=(5.08, -2.54), val_offset=(5.08, 1.27), ref_just="left", val_just="left")
    sh.net_pin(u403p, "8", "5V_POST_FILT", dy=-2.54, kind="global")
    sh.net_pin(u403p, "4", "-5V_POST_FILT", dy=2.54, kind="global")

    place_cap_bank_clean(
        sh,
        [("Device:C", "C426", "100nF C0G", FP_C1206, LC_C0G100N, "50V C0G 1206"),
         ("Device:C", "C427", "10nF C0G", FP_C0402, "", "50V C0G 0402")],
        322.58, 17.78, 228.60, 248.92, gnd_drop=True,
    )
    sh.glbl("5V_POST_FILT", 322.58, 228.60, angle=180)
    place_cap_bank_clean(
        sh,
        [("Device:C", "C428", "100nF C0G", FP_C1206, LC_C0G100N, "50V C0G 1206"),
         ("Device:C", "C429", "10nF C0G", FP_C0402, "", "50V C0G 0402")],
        370.84, 17.78, 228.60, 248.92, gnd_drop=True,
    )
    sh.glbl("-5V_POST_FILT", 370.84, 228.60, angle=180)
    return sh


# ==============================================================================
# 4. 04_Power_4Rail.kicad_sch (Clean continuous LDO + bead + bus-bar banks!)
# ==============================================================================
def build_power() -> SheetBuilder:
    sh = SheetBuilder("04_Power_4Rail.kicad_sch", "04 - 2S+2S Power, 4x LDO & 4-Rail Damped Ferrite Beads", P_PWR, paper="A3")

    # Box 1: Battery input, DPDT switch, PWR_FLAGs, MCU 3.3V HR73L33V, 7.0V High-Z Divider
    sh.box(15.24, 15.24, 210.82, 106.68, "BATTERY INPUT (4S = 2S+2S CENTER-TAP GND), MCU 3.3V (HR73L33V) & 7.0V DETECT")
    jbat = sh.add("Connector_Generic:Conn_01x03", "J501", "BAT_2S+2S", 33.02, 43.18, footprint=FP_XH3, angle=180,
                  ref_offset=(0.0, -7.62), val_offset=(0.0, 8.89), desc="External dual-2S charging ONLY!")
    sh.net_pin(jbat, "1", "+2S_BAT", dx=2.54, kind="global")
    sh.net_pin(jbat, "2", "GND", dx=2.54)
    sh.net_pin(jbat, "3", "-2S_BAT", dx=2.54, kind="global")

    swp1 = sh.add("Switch:SW_DPDT_x2", "SW501", "PWR_DPDT", 73.66, 38.10, unit=1, footprint=FP_SW_DPDT,
                  ref_offset=(0.0, -6.35), val_offset=(0.0, 6.35))
    sh.net_pin(swp1, "2", "+2S_BAT", dx=-2.54, kind="global", angle=180)
    sh.net_pin(swp1, "1", "+2S_SW", dx=2.54, kind="global")
    sh.nc(*sh.pin_xy(swp1, "3"))
    swp2 = sh.add("Switch:SW_DPDT_x2", "SW501", "PWR_DPDT", 73.66, 58.42, unit=2, footprint=FP_SW_DPDT,
                  ref_offset=(0.0, -6.35), val_offset=(0.0, 6.35))
    sh.net_pin(swp2, "5", "-2S_BAT", dx=-2.54, kind="global", angle=180)
    sh.net_pin(swp2, "4", "-2S_SW", dx=2.54, kind="global")
    sh.nc(*sh.pin_xy(swp2, "6"))

    for i, nm in enumerate(("+2S_BAT", "-2S_BAT", "GND", "+2S_SW", "-2S_SW")):
        sh.pwr_flag_on(nm, 30.48 + i * 20.32, 81.28)

    # HR73L33V (24V / 1.5uA)
    u33 = sh.add("lcsc_imported:HR73L33V", "U505", "HR73L33V", 132.08, 40.64,
                 footprint="lcsc_footprints:C54560861_SOT-89-3_L4_5-W2_4-P1_50-LS4_0-BR",
                 lcsc=LC_HR73L33, ref_offset=(0.0, -6.35), val_offset=(0.0, 6.35),
                 desc="24V max, 1.5uA Iq, 3.3V LDO for MCU & DC3 relays")
    sh.net_pin(u33, "2", "+2S_SW", dx=-2.54, kind="global", angle=180)
    sh.net_pin(u33, "1", "GND", dx=-2.54, angle=180)
    sh.net_pin(u33, "3", "+3V3", dx=2.54)
    sh.add_passive_labeled("Device:C_Polarized", "C501", "10uF 16V", 116.84, 68.58, "+2S_SW", "GND",
                           vertical=True, footprint=FP_TANT_A, lcsc=LC_TANT10, k1="global")
    place_cap_bank_clean(
        sh,
        [("Device:C_Polarized", "C502", "10uF 16V", FP_TANT_A, LC_TANT10, "3.3V output cap"),
         ("Device:C", "C503", "100nF C0G", FP_C1206, LC_C0G100N, "50V C0G 1206")],
        139.70, 17.78, 58.42, 78.74, gnd_drop=True,
    )
    sh.p3v3_at(139.70, 58.42)

    # 7.0V high-Z divider
    sh.note("High-Z 7.0V Detect\n(5.7uA, safe for ADC)", 172.72, 24.13, 1.1)
    r509 = sh.add_passive("Device:R", "R509", "1M 1%", 182.88, 43.18, vertical=True, footprint=FP_R0603, side="left")
    r510 = sh.add_passive("Device:R", "R510", "470K 1%", 182.88, 68.58, vertical=True, footprint=FP_R0603, side="left")
    c504 = sh.add_passive("Device:C", "C504", "100nF C0G", 198.12, 68.58, vertical=True, footprint=FP_C1206, lcsc=LC_C0G100N, side="left")
    sh.wire(182.88, sh.pin_xy(r509, "1")[1], 182.88, 33.02)
    sh.glbl("+2S_SW", 182.88, 33.02, angle=180)
    sh.wire(182.88, sh.pin_xy(r509, "2")[1], 182.88, sh.pin_xy(r510, "1")[1])
    sh.junc(182.88, 55.88)
    sh.poly([(182.88, 55.88), (198.12, 55.88), (198.12, sh.pin_xy(c504, "1")[1])])
    sh.glbl("BAT_ADC", 198.12, 55.88, angle=0)
    sh.wire(182.88, sh.pin_xy(r510, "2")[1], 182.88, 81.28)
    sh.wire(198.12, sh.pin_xy(c504, "2")[1], 198.12, 81.28)
    sh.wire(182.88, 81.28, 198.12, 81.28)
    sh.gnd_at(182.88, 81.28)

    # Continuous LDO + Bead + Bus-Bar Bank helper (zero colliding labels!)
    def add_ldo_block(bx: float, by: float, title: str, lib_id: str, uref: str, lcsc: str,
                      vin: str, vout: str, vfilt: str, r1_val: str, r2_val: str,
                      neg: bool, refs: dict[str, Any]) -> None:
        sh.box(bx, by, bx + 180.34, by + 76.20, title)
        y_top = by + 27.94    # IN / OUT / FILT top bus
        y_gnd = by + 63.50    # Shared horizontal GND (or neg rail) bus
        ul = sh.add(lib_id, uref, lib_id.split(":")[1], bx + 48.26, by + 35.56,
                    footprint=FP_HVSSOP8, lcsc=lcsc, ref_offset=(0.0, -13.97), val_offset=(0.0, -11.43))
        in_x, in_y = sh.pin_xy(ul, "8")
        en_x, en_y = sh.pin_xy(ul, "5")
        nr_x, nr_y = sh.pin_xy(ul, "6")
        out_x, out_y = sh.pin_xy(ul, "1")
        fb_x, fb_y = sh.pin_xy(ul, "2")
        g_x, g_y = sh.pin_xy(ul, "4")
        p_x, p_y = sh.pin_xy(ul, "9")

        # Continuous IN rail -> EN tied directly to IN -> C_IN shunt
        sh.wire(bx + 12.70, in_y, in_x, in_y)
        sh.glbl(vin, bx + 12.70, in_y, angle=180)
        sh.poly([(en_x, en_y), (in_x - 5.08, en_y), (in_x - 5.08, in_y)])
        sh.junc(in_x - 5.08, in_y)
        cin_ang = 180 if neg else 0
        cin = sh.add("Device:C_Polarized", refs["cin"], "10uF", bx + 20.32, by + 45.72,
                     footprint=FP_TANT_A, angle=cin_ang, lcsc=LC_TANT10, desc="10uF 16V tantalum",
                     ref_offset=(2.794, -1.27), val_offset=(2.794, 1.27), ref_just="left", val_just="left")
        ct, cb = ("2", "1") if neg else ("1", "2")
        sh.junc(bx + 20.32, in_y)
        sh.wire(bx + 20.32, in_y, bx + 20.32, sh.pin_xy(cin, ct)[1])
        sh.wire(bx + 20.32, sh.pin_xy(cin, cb)[1], bx + 20.32, y_gnd)
        sh.gnd_at(bx + 20.32, y_gnd)

        # NR/SS cap (10nF C0G) straight down to GND
        cnr = sh.add_passive("Device:C", refs["cnr"], "10nF C0G", bx + 33.02, by + 48.26,
                             vertical=True, footprint=FP_C0402, side="right")
        sh.poly([(nr_x, nr_y), (bx + 33.02, nr_y), (bx + 33.02, sh.pin_xy(cnr, "1")[1])])
        sh.wire(bx + 33.02, sh.pin_xy(cnr, "2")[1], bx + 33.02, y_gnd)
        sh.gnd_at(bx + 33.02, y_gnd)

        # GND + PowerPAD tied together to GND! (EVEN on TPS7A3001 per TI datasheet)
        sh.poly([(g_x, g_y), (g_x, y_gnd - 5.08), (p_x, y_gnd - 5.08), (p_x, p_y)])
        sh.junc(g_x, y_gnd - 5.08)
        sh.gnd_at(g_x, y_gnd - 5.08)
        sh.nc(*sh.pin_xy(ul, "3"))
        sh.nc(*sh.pin_xy(ul, "7"))

        # Continuous OUT bus -> C_OUT -> R1//C_FF -> FB -> R2 -> FB50x -> FILT bus bar!
        x_cout, x_r1, x_cff = bx + 71.12, bx + 83.82, bx + 96.52
        fb_sym = sh.add_passive("Device:FerriteBead", refs["fb"], "BLM18AG601", bx + 116.84, out_y,
                                vertical=False, footprint=FP_FB0603, lcsc=LC_FB, desc="BLM18AG601SN1D 600R@100MHz 500mA DCR<=0.38R")
        sh.wire(out_x, out_y, sh.pin_xy(fb_sym, "1")[0], out_y)
        sh.lbl(vout, bx + 63.50, out_y)

        # C_OUT (10uF tant, rotated 180 on negative rails!)
        cout = sh.add("Device:C_Polarized", refs["cout"], "10uF", x_cout, by + 45.72,
                      footprint=FP_TANT_A, angle=cin_ang, lcsc=LC_TANT10, desc="10uF 16V tantalum",
                      ref_offset=(2.794, -1.27), val_offset=(2.794, 1.27), ref_just="left", val_just="left")
        sh.junc(x_cout, out_y)
        sh.wire(x_cout, out_y, x_cout, sh.pin_xy(cout, ct)[1])
        sh.wire(x_cout, sh.pin_xy(cout, cb)[1], x_cout, y_gnd)
        sh.gnd_at(x_cout, y_gnd)

        # R1 // C_FF from OUT down to FB tap line (y_fb = by + 43.18) -> straight left into FB pin!
        y_fb = fb_y + 10.16
        r1 = sh.add_passive("Device:R", refs["r1"], r1_val, x_r1, (out_y + y_fb) / 2.0, vertical=True, footprint=FP_R0603, side="left")
        cff = sh.add_passive("Device:C", refs["cff"], "10nF C0G", x_cff, (out_y + y_fb) / 2.0, vertical=True, footprint=FP_C0402, side="right")
        sh.junc(x_r1, out_y)
        sh.junc(x_cff, out_y)
        sh.wire(x_r1, out_y, x_r1, sh.pin_xy(r1, "1")[1])
        sh.wire(x_cff, out_y, x_cff, sh.pin_xy(cff, "1")[1])
        sh.wire(x_r1, sh.pin_xy(r1, "2")[1], x_r1, y_fb)
        sh.wire(x_cff, sh.pin_xy(cff, "2")[1], x_cff, y_fb)
        sh.wire(x_r1, y_fb, x_cff, y_fb)
        sh.junc(x_r1, y_fb)
        # Wire y_fb over to FB pin? Wait: C_OUT is at x_cout=bx+71.12, so route FB horizontally above C_OUT!
        # Let's wire FB pin -> x_r1 at exact fb_y (cleanly between C_OUT? Move C_OUT to bx+68.58, route R1/CFF at y=fb_y!)
        # Actually C_OUT starts below out_y, so let's connect FB at y_fb using label to avoid crossing C_OUT cleanly!
        sh.wire(fb_x, fb_y, fb_x + 5.08, fb_y)
        sh.lbl(f"{uref}_FB", fb_x + 5.08, fb_y)
        sh.lbl(f"{uref}_FB", x_cff, y_fb)
        r2 = sh.add_passive("Device:R", refs["r2"], r2_val, x_r1, y_fb + 10.16, vertical=True, footprint=FP_R0603, side="right")
        sh.wire(x_r1, y_fb, x_r1, sh.pin_xy(r2, "1")[1])
        sh.wire(x_r1, sh.pin_xy(r2, "2")[1], x_r1, y_gnd)
        sh.gnd_at(x_r1, y_gnd)

        # Filtered rail horizontal top bus bar with 3x10uF tant + 100nF C0G + 10nF C0G + ONE global label + PWR_FLAG!
        bn = refs["bk"]
        items = [
            ("Device:C_Polarized", f"C{bn+1}", "10uF", FP_TANT_A, LC_TANT10, "10uF 16V 3x // damping tant"),
            ("Device:C_Polarized", f"C{bn+2}", "10uF", FP_TANT_A, LC_TANT10, "10uF 16V 3x // damping tant"),
            ("Device:C_Polarized", f"C{bn+3}", "10uF", FP_TANT_A, LC_TANT10, "10uF 16V 3x // damping tant"),
            ("Device:C", f"C{bn+4}", "100n", FP_C1206, LC_C0G100N, "100nF 50V C0G 1206"),
            ("Device:C", f"C{bn+5}", "10n", FP_C0402, "", "10nF 50V C0G 0402"),
        ]
        xs = place_cap_bank_clean(
            sh, items, bx + 127.0, 11.43, out_y, y_gnd, neg_rail=neg, gnd_drop=True,
            bus_top_left=sh.pin_xy(fb_sym, "2")[0], bus_top_right=bx + 175.26,
        )
        sh.glbl(vfilt, bx + 175.26, out_y, angle=0)
        sh.pwr_flag_on(vfilt, xs[-1], out_y - 12.70)

    add_ldo_block(218.44, 15.24, "+6.0V_FE (TPS7A4901 C16430) -> +6V_FE_FILT",
                  "lna_v13_parts:TPS7A4901DGNR", "U501", LC_TPS7A49, "+2S_SW", "6V_FE", "6V_FE_FILT",
                  "40.2K 1%", "10K 1%", False,
                  {"cnr": "C505", "cin": "C506", "cout": "C507", "r1": "R501", "r2": "R502", "cff": "C508", "fb": "FB501", "bk": 520})
    add_ldo_block(218.44, 99.06, "-6.0V_FE (TPS7A3001 C33835, PAD=GND!) -> -6V_FE_FILT",
                  "lna_v13_parts:TPS7A3001DGNR", "U502", LC_TPS7A30, "-2S_SW", "-6V_FE", "-6V_FE_FILT",
                  "40.2K 1%", "10K 1%", True,
                  {"cnr": "C509", "cin": "C510", "cout": "C511", "r1": "R503", "r2": "R504", "cff": "C512", "fb": "FB502", "bk": 530})
    add_ldo_block(218.44, 182.88, "+5.0V_POST (TPS7A4901 C16430) -> +5V_POST_FILT",
                  "lna_v13_parts:TPS7A4901DGNR", "U503", LC_TPS7A49, "+2S_SW", "5V_POST", "5V_POST_FILT",
                  "32.4K 1%", "10K 1%", False,
                  {"cnr": "C513", "cin": "C514", "cout": "C515", "r1": "R505", "r2": "R506", "cff": "C516", "fb": "FB503", "bk": 540})
    add_ldo_block(15.24, 182.88, "-5.0V_POST (TPS7A3001 C33835, PAD=GND!) -> -5V_POST_FILT",
                  "lna_v13_parts:TPS7A3001DGNR", "U504", LC_TPS7A30, "-2S_SW", "-5V_POST", "-5V_POST_FILT",
                  "32.4K 1%", "10K 1%", True,
                  {"cnr": "C517", "cin": "C518", "cout": "C519", "r1": "R507", "r2": "R508", "cff": "C520", "fb": "FB504", "bk": 550})

    # Box 6: +6V_JFET RC decoupling on clean horizontal rail bus + GND bus
    sh.box(15.24, 114.30, 210.82, 175.26, "6V_JFET RC DECOUPLING (15R + 3x10uF C119051 + 100nF C51704730 + 10nF C0G)")
    r511 = sh.add_passive("Device:R", "R511", "15R", 50.80, 137.16, vertical=False, footprint=FP_R0603)
    sh.wire(33.02, 137.16, sh.pin_xy(r511, "1")[0], 137.16)
    sh.glbl("6V_FE_FILT", 33.02, 137.16, angle=180)
    jf_items = [
        ("Device:C_Polarized", "C561", "10uF 16V", FP_TANT_A, LC_TANT10, "3x // damping tant"),
        ("Device:C_Polarized", "C562", "10uF 16V", FP_TANT_A, LC_TANT10, "3x // damping tant"),
        ("Device:C_Polarized", "C563", "10uF 16V", FP_TANT_A, LC_TANT10, "3x // damping tant"),
        ("Device:C", "C564", "100nF C0G", FP_C1206, LC_C0G100N, "50V C0G 1206"),
        ("Device:C", "C565", "10nF C0G", FP_C0402, "", "50V C0G 0402"),
    ]
    xs = place_cap_bank_clean(
        sh, jf_items, 81.28, 22.86, 137.16, 165.10, neg_rail=False, gnd_drop=True,
        bus_top_left=sh.pin_xy(r511, "2")[0], bus_top_right=187.96,
    )
    sh.glbl("6V_JFET", 187.96, 137.16, angle=0)
    sh.pwr_flag_on("6V_JFET", xs[-1], 124.46)
    return sh


# ==============================================================================
# 5. 05_MCU_Control.kicad_sch
# ==============================================================================
def build_mcu() -> SheetBuilder:
    sh = SheetBuilder("05_MCU_Control.kicad_sch", "05 - STM32G071 Control, SWD & Latching Relay Drivers", P_MCU, paper="A3")

    sh.box(15.24, 15.24, 210.82, 241.30, "STM32G071C8Ux (C3014317, UFQFPN-48) - STOP MODE (<10uA) DURING MEASUREMENTS")
    mcu = sh.add("stm32:STM32G071C8Ux_Software", "U601", "STM32G071C8Ux", 114.30, 127.0,
                 footprint="lcsc_footprints:C3014317_UFQFPN-48_L7_0-W7_0-P0_50-BL-EP5_6",
                 lcsc=LC_MCU, ref_offset=(12.7, -45.72), val_offset=(12.7, -43.18), ref_just="left", val_just="left")

    sh.net_pin(mcu, "4", "+3V3", dy=-5.08)
    sh.net_pin(mcu, "5", "+3V3", dy=-5.08)
    sh.net_pin(mcu, "6", "+3V3", dy=-5.08)
    sh.net_pin(mcu, "7", "GND", dy=5.08)

    assigned = {
        "11": ("K1_SET", "global", -5.08, 180),
        "12": ("K1_RST", "global", -5.08, 180),
        "13": ("K2_SET", "global", -5.08, 180),
        "14": ("K2_RST", "global", -5.08, 180),
        "15": ("BAT_ADC", "global", -5.08, 180),
        "17": ("BTN_MODE", "local", -5.08, 180),
        "1":  ("LED_STAT", "local", -5.08, 180),
        "35": ("SWDIO", "local", -5.08, 180),
        "36": ("SWCLK", "local", -5.08, 180),
        "10": ("NRST", "local", 5.08, 0),
    }
    _, mpins, _ = LIBS.get("stm32:STM32G071C8Ux_Software")
    for p in mpins:
        if p.number in ("4", "5", "6", "7"):
            continue
        if p.number in assigned:
            nm, kind, dx, ang = assigned[p.number]
            sh.net_pin(mcu, p.number, nm, dx=dx, kind=kind, angle=ang)
        else:
            sh.nc(*sh.pin_xy(mcu, p.number))

    sh.note("BAT_EN (PA5) reserved for optional high-side P-MOS divider gate", 20.32, 198.12, 1.2)
    place_cap_bank_clean(
        sh,
        [("Device:C", "C601", "100nF C0G", FP_C1206, LC_C0G100N, "50V C0G 1206"),
         ("Device:C", "C602", "10nF C0G", FP_C0402, "", "50V C0G 0402")],
        40.64, 20.32, 208.28, 228.60, gnd_drop=True,
    )
    sh.p3v3_at(40.64, 208.28)
    sh.add_passive_labeled("Device:R", "R601", "10K", 157.48, 218.44, "+3V3", "NRST",
                           vertical=True, footprint=FP_R0603, k1="global", k2="local", side="left")
    sh.add_passive_labeled("Device:C", "C603", "100nF C0G", 177.80, 218.44, "NRST", "GND",
                           vertical=True, footprint=FP_C1206, lcsc=LC_C0G100N, k1="local", side="right")

    # Box 2: SWD Header + Mode Button + Status LED
    sh.box(223.52, 15.24, 398.78, 99.06, "SWD DEBUG HEADER (COMMON-GND SAFE WITH BNC), MODE BUTTON & LED")
    jswd = sh.add("Connector_Generic:Conn_01x04", "J601", "SWD", 254.0, 50.80, footprint=FP_HDR4, angle=180,
                  ref_offset=(0.0, -8.89), val_offset=(0.0, 8.89))
    sh.net_pin(jswd, "1", "+3V3", dx=10.16)
    sh.net_pin(jswd, "2", "SWDIO", dx=10.16, kind="local")
    sh.net_pin(jswd, "3", "SWCLK", dx=10.16, kind="local")
    sh.net_pin(jswd, "4", "GND", dx=10.16)

    r602 = sh.add_passive("Device:R", "R602", "100K", 309.88, 38.10, vertical=True, footprint=FP_R0603, side="right")
    swm = sh.add("Switch:SW_Push", "SW601", "MODE_BTN", 309.88, 63.50, footprint=FP_SW_PUSH, angle=90,
                 ref_offset=(3.048, -1.27), val_offset=(3.048, 1.27), ref_just="left", val_just="left")
    sh.wire(309.88, sh.pin_xy(r602, "1")[1], 309.88, 27.94)
    sh.p3v3_at(309.88, 27.94)
    sh.wire(309.88, sh.pin_xy(r602, "2")[1], 309.88, sh.pin_xy(swm, "2")[1])
    sh.lbl("BTN_MODE", 309.88, 50.80)
    sh.wire(309.88, sh.pin_xy(swm, "1")[1], 309.88, 76.20)
    sh.gnd_at(309.88, 76.20)

    r603 = sh.add_passive("Device:R", "R603", "1K", 358.14, 38.10, vertical=True, footprint=FP_R0603, side="right")
    led = sh.add("Device:LED", "D601", "GREEN", 358.14, 63.50, footprint=FP_LED0603, angle=90,
                 ref_offset=(3.048, -1.27), val_offset=(3.048, 1.27), ref_just="left", val_just="left")
    sh.wire(358.14, sh.pin_xy(r603, "1")[1], 358.14, 27.94)
    sh.lbl("LED_STAT", 358.14, 27.94, angle=180)
    sh.wire(358.14, sh.pin_xy(r603, "2")[1], 358.14, sh.pin_xy(led, "2")[1])
    sh.wire(358.14, sh.pin_xy(led, "1")[1], 358.14, 76.20)
    sh.gnd_at(358.14, 76.20)

    # Box 3: 2x 116B H-Bridge Relay Drivers
    sh.box(223.52, 111.76, 398.78, 241.30, "2x 116B H-BRIDGE DRIVERS (C53330308) FOR LATCHING G6KU-2F-Y DC3 RELAYS")
    for idx, (ry, uref, in1, in2, op, on, cref) in enumerate((
        (147.32, "U602", "K1_SET", "K1_RST", "K1_COIL_P", "K1_COIL_N", "C604"),
        (203.20, "U603", "K2_SET", "K2_RST", "K2_COIL_P", "K2_COIL_N", "C605"),
    )):
        uh = sh.add("lcsc_imported:116B", uref, "116B", 292.10, ry,
                    footprint="lcsc_footprints:C53330308_SOT-23-6_L2_9-W1_7-P0_95-LS2_8-BL",
                    lcsc=LC_116B, ref_offset=(0.0, -7.62), val_offset=(0.0, 7.62))
        sh.net_pin(uh, "1", on, dx=-5.08, kind="global", angle=180)
        sh.net_pin(uh, "2", "GND", dx=-5.08, angle=180)
        sh.net_pin(uh, "3", in2, dx=-5.08, kind="global", angle=180)
        sh.net_pin(uh, "4", in1, dx=5.08, kind="global", angle=0)
        sh.net_pin(uh, "5", "+3V3", dx=5.08, angle=0)
        sh.net_pin(uh, "6", op, dx=5.08, kind="global", angle=0)
        place_cap_bank_clean(
            sh,
            [("Device:C_Polarized", cref, "10uF 16V", FP_TANT_A, LC_TANT10, "Local pulse reservoir"),
             ("Device:C", f"C60{idx+6}", "100nF C0G", FP_C1206, LC_C0G100N, "50V C0G 1206")],
            360.68, 17.78, ry - 10.16, ry + 10.16, gnd_drop=True,
        )
        sh.p3v3_at(360.68, ry - 10.16)

    sh.note(
        "FIRMWARE INTERLOCK RULES:\n"
        "1. Power-up (Scheme B): K102 defaults to NC=DIRECT (J102) so J101 AC stays isolated. Wait >=100ms for +-6V/+-5V & C3/C11 to settle, then pulse K2_SET (10ms) to select AC HPF (NO).\n"
        "2. Power-off / low-battery: Immediately pulse K2_RST (10ms) to return K102 to NC=DIRECT (disconnects AC port before rails collapse).\n"
        "3. Precharge -> Run: Only close K101 (RUN_SW) after Cin settles (~0V across R_pre).\n"
        "4. After switching pulse, enter STM32G071 STOP mode (<10uA). Update Software.ioc pins to match PA0..PA6/PC13.",
        15.24, 254.0, 1.3
    )
    return sh


def main() -> None:
    builders = [
        build_root(),
        build_input(),
        build_fe_channel(),
        build_post(),
        build_power(),
        build_mcu(),
    ]
    for b in builders:
        out_p = PROJ_DIR / b.filename
        out_p.write_text(b.render(), encoding="utf-8")
        print(f"Wrote {out_p} ({len(b.syms)} symbols, {len(b.wires)} wires)")

    pro_p = PROJ_DIR / f"{PROJ_NAME}.kicad_pro"
    pro = json.loads(pro_p.read_text(encoding="utf-8"))
    pro.setdefault("schematic", {})["top_level_sheets"] = [
        {"filename": "LNA_v13.kicad_sch", "name": "LNA_v13", "uuid": U_ROOT}
    ]
    pro["schematic"]["used_designators"] = ""
    pro["sheets"] = [
        [U_ROOT, "LNA_v13"],
        [U_IN, "01_Input_Protect"],
        [U_CH1, "FE_CH1"],
        [U_CH2, "FE_CH2"],
        [U_POST, "03_Post_3Branch"],
        [U_PWR, "04_Power_4Rail"],
        [U_MCU, "05_MCU_Control"],
    ]
    pro_p.write_text(json.dumps(pro, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Updated {pro_p} (root UUID={U_ROOT})")

    seen: dict[tuple[str, str, int], str] = {}
    dups = []
    for b in builders:
        for s in b.syms:
            if s.is_power:
                continue
            for pth, rname in s.instances:
                key = (pth, rname, s.unit)
                if key in seen:
                    dups.append((key, seen[key], s.lib_id))
                seen[key] = s.lib_id
    print("Duplicate (path, ref, unit):", dups)


if __name__ == "__main__":
    main()

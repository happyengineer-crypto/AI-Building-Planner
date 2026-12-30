"""AutoCAD-compatible DXF generator with full architectural layers.

Exports standard ASCII DXF (AC1009 / R12) natively with zero external dependencies,
which opens cleanly in AutoCAD, AutoCAD LT, DraftSight, LibreCAD, QCAD, FreeCAD,
Autodesk Viewer, and Python ezdxf. Includes proper layers, colors, DASHED setback
lines, double-line walls, door swing arcs, window glazing, stair treads, lift shafts,
structural columns, furniture symbols, dimension lines, north arrow, and title block.
"""

from typing import Dict, List, Optional, Tuple
import math

from units import area_breakdown, format_ft_in


LAYERS: List[Tuple[str, int, str]] = [
    ("0", 7, "CONTINUOUS"),
    ("PLOT_BOUNDARY", 3, "CONTINUOUS"),
    ("SETBACKS", 2, "DASHED"),
    ("WALLS", 7, "CONTINUOUS"),
    ("COLUMNS", 4, "CONTINUOUS"),
    ("DOORS", 30, "CONTINUOUS"),
    ("WINDOWS", 4, "CONTINUOUS"),
    ("STAIRS", 5, "CONTINUOUS"),
    ("FURNITURE", 8, "CONTINUOUS"),
    ("DIMENSIONS", 1, "CONTINUOUS"),
    ("TEXT", 7, "CONTINUOUS"),
    ("TITLE_BLOCK", 7, "CONTINUOUS"),
]


class _DXFWriter:
    """Minimal, strict AutoCAD R12 (AC1009) ASCII DXF builder."""

    def __init__(self):
        self._entities: List[str] = []

    @staticmethod
    def _pair(code: int, value) -> str:
        return f"{code}\n{value}\n"

    def line(self, x1: float, y1: float, x2: float, y2: float, layer: str = "WALLS"):
        p = self._pair
        self._entities.append(
            p(0, "LINE")
            + p(8, layer)
            + p(10, f"{x1:.3f}")
            + p(20, f"{y1:.3f}")
            + p(30, "0.0")
            + p(11, f"{x2:.3f}")
            + p(21, f"{y2:.3f}")
            + p(31, "0.0")
        )

    def rect(self, x: float, y: float, w: float, h: float, layer: str = "WALLS"):
        self.line(x, y, x + w, y, layer)
        self.line(x + w, y, x + w, y + h, layer)
        self.line(x + w, y + h, x, y + h, layer)
        self.line(x, y + h, x, y, layer)

    def circle(self, cx: float, cy: float, radius: float, layer: str = "FURNITURE"):
        p = self._pair
        self._entities.append(
            p(0, "CIRCLE")
            + p(8, layer)
            + p(10, f"{cx:.3f}")
            + p(20, f"{cy:.3f}")
            + p(30, "0.0")
            + p(40, f"{radius:.3f}")
        )

    def arc(self, cx: float, cy: float, radius: float, start_deg: float, end_deg: float, layer: str = "DOORS"):
        p = self._pair
        self._entities.append(
            p(0, "ARC")
            + p(8, layer)
            + p(10, f"{cx:.3f}")
            + p(20, f"{cy:.3f}")
            + p(30, "0.0")
            + p(40, f"{radius:.3f}")
            + p(50, f"{start_deg:.2f}")
            + p(51, f"{end_deg:.2f}")
        )

    def text(self, x: float, y: float, content: str, height: float = 1.0, layer: str = "TEXT", rotation: float = 0.0, center: bool = False):
        safe = str(content).replace("\n", " ").replace("×", "x").replace("≤", "<=")
        p = self._pair
        chunk = (
            p(0, "TEXT")
            + p(8, layer)
            + p(10, f"{x:.3f}")
            + p(20, f"{y:.3f}")
            + p(30, "0.0")
            + p(40, f"{height:.3f}")
            + p(1, safe)
            + p(50, f"{rotation:.2f}")
        )
        if center:
            chunk += p(72, 1) + p(73, 2) + p(11, f"{x:.3f}") + p(21, f"{y:.3f}") + p(31, "0.0")
        self._entities.append(chunk)

    def dim_horizontal(self, x1: float, x2: float, y_base: float, y_dim: float, label: str, tick: float = 0.6):
        self.line(x1, y_base, x1, y_dim + (0.6 if y_dim >= y_base else -0.6), "DIMENSIONS")
        self.line(x2, y_base, x2, y_dim + (0.6 if y_dim >= y_base else -0.6), "DIMENSIONS")
        self.line(x1, y_dim, x2, y_dim, "DIMENSIONS")
        self.line(x1 - tick * 0.5, y_dim - tick * 0.5, x1 + tick * 0.5, y_dim + tick * 0.5, "DIMENSIONS")
        self.line(x2 - tick * 0.5, y_dim - tick * 0.5, x2 + tick * 0.5, y_dim + tick * 0.5, "DIMENSIONS")
        text_y = y_dim + 0.7 if y_dim >= y_base else y_dim - 1.3
        self.text((x1 + x2) / 2.0, text_y, label, height=1.0, layer="DIMENSIONS", center=True)

    def dim_vertical(self, y1: float, y2: float, x_base: float, x_dim: float, label: str, tick: float = 0.6):
        self.line(x_base, y1, x_dim + (0.6 if x_dim >= x_base else -0.6), y1, "DIMENSIONS")
        self.line(x_base, y2, x_dim + (0.6 if x_dim >= x_base else -0.6), y2, "DIMENSIONS")
        self.line(x_dim, y1, x_dim, y2, "DIMENSIONS")
        self.line(x_dim - tick * 0.5, y1 - tick * 0.5, x_dim + tick * 0.5, y1 + tick * 0.5, "DIMENSIONS")
        self.line(x_dim - tick * 0.5, y2 - tick * 0.5, x_dim + tick * 0.5, y2 + tick * 0.5, "DIMENSIONS")
        text_x = x_dim - 1.2 if x_dim < x_base else x_dim + 1.2
        self.text(text_x, (y1 + y2) / 2.0, label, height=1.0, layer="DIMENSIONS", rotation=90.0, center=True)

    def to_dxf_string(self, min_x: float, min_y: float, max_x: float, max_y: float) -> str:
        p = self._pair
        header = (
            p(0, "SECTION")
            + p(2, "HEADER")
            + p(9, "$ACADVER") + p(1, "AC1009")
            + p(9, "$EXTMIN") + p(10, f"{min_x:.3f}") + p(20, f"{min_y:.3f}") + p(30, "0.0")
            + p(9, "$EXTMAX") + p(10, f"{max_x:.3f}") + p(20, f"{max_y:.3f}") + p(30, "0.0")
            + p(0, "ENDSEC")
        )

        # Linetypes table
        ltype_table = (
            p(0, "TABLE") + p(2, "LTYPE") + p(70, 2)
            + p(0, "LTYPE") + p(2, "CONTINUOUS") + p(70, 0) + p(3, "Solid line") + p(72, 65) + p(73, 0) + p(40, "0.0")
            + p(0, "LTYPE") + p(2, "DASHED") + p(70, 0) + p(3, "Dashed __ __ __") + p(72, 65) + p(73, 2) + p(40, "2.0") + p(49, "1.2") + p(49, "-0.8")
            + p(0, "ENDTAB")
        )

        # Layers table
        layer_entries = ""
        for name, color, ltype in LAYERS:
            layer_entries += (
                p(0, "LAYER") + p(2, name) + p(70, 0) + p(62, color) + p(6, ltype)
            )
        layer_table = p(0, "TABLE") + p(2, "LAYER") + p(70, len(LAYERS)) + layer_entries + p(0, "ENDTAB")

        tables = p(0, "SECTION") + p(2, "TABLES") + ltype_table + layer_table + p(0, "ENDSEC")
        entities = p(0, "SECTION") + p(2, "ENTITIES") + "".join(self._entities) + p(0, "ENDSEC")
        return header + tables + entities + p(0, "EOF")


def _draw_door(dxf: _DXFWriter, ox: float, oy: float, door: Dict):
    x = ox + door["x"]
    y = oy + door["y"]
    w = door["width"]
    orient = door["orientation"]

    if door.get("door_type") == "shutter":
        if orient == "vertical":
            dxf.line(x - 0.15, y, x - 0.15, y + w, "DOORS")
            dxf.line(x + 0.15, y, x + 0.15, y + w, "DOORS")
        else:
            dxf.line(x, y - 0.15, x + w, y - 0.15, "DOORS")
            dxf.line(x, y + 0.15, x + w, y + 0.15, "DOORS")
        return

    if orient == "horizontal":
        dxf.line(x, y, x, y + w, "DOORS")
        dxf.arc(x, y, w, 0.0, 90.0, "DOORS")
    else:
        dxf.line(x, y, x + w, y, "DOORS")
        dxf.arc(x, y, w, 0.0, 90.0, "DOORS")


def _draw_window(dxf: _DXFWriter, ox: float, oy: float, win: Dict):
    x = ox + win["x"]
    y = oy + win["y"]
    w = win["width"]
    off = 0.22
    if win["orientation"] == "horizontal":
        dxf.line(x, y - off, x + w, y - off, "WINDOWS")
        dxf.line(x, y, x + w, y, "WINDOWS")
        dxf.line(x, y + off, x + w, y + off, "WINDOWS")
    else:
        dxf.line(x - off, y, x - off, y + w, "WINDOWS")
        dxf.line(x, y, x, y + w, "WINDOWS")
        dxf.line(x + off, y, x + off, y + w, "WINDOWS")


def _draw_stair(dxf: _DXFWriter, ox: float, oy: float, st: Dict):
    x = ox + st["x"]
    y = oy + st["y"]
    w = st["width"]
    h = st["height"]
    dxf.rect(x, y, w, h, "STAIRS")

    if st.get("is_lift"):
        dxf.line(x, y, x + w, y + h, "STAIRS")
        dxf.line(x + w, y, x, y + h, "STAIRS")
        dxf.text(x + w / 2, y + h / 2, "LIFT", height=min(0.85, w * 0.2), layer="TEXT", center=True)
        return

    if h >= w:
        steps = max(5, min(14, int(round(h / 1.0))))
        dy = h / steps
        for i in range(1, steps):
            dxf.line(x, y + i * dy, x + w, y + i * dy, "STAIRS")
        # Direction arrow
        ax = x + w / 2
        dxf.line(ax, y + 0.8, ax, y + h - 0.8, "STAIRS")
        dxf.line(ax, y + h - 0.8, ax - 0.5, y + h - 1.5, "STAIRS")
        dxf.line(ax, y + h - 0.8, ax + 0.5, y + h - 1.5, "STAIRS")
    else:
        steps = max(5, min(14, int(round(w / 1.0))))
        dx = w / steps
        for i in range(1, steps):
            dxf.line(x + i * dx, y, x + i * dx, y + h, "STAIRS")
        ay = y + h / 2
        dxf.line(x + 0.8, ay, x + w - 0.8, ay, "STAIRS")
    dxf.text(x + w / 2, y + h / 2, "UP", height=0.65, layer="TEXT", center=True)


def _draw_furniture(dxf: _DXFWriter, ox: float, oy: float, items: List[Dict]):
    for it in items:
        fx = ox + it["x"]
        fy = oy + it["y"]
        fw = it["w"]
        fh = it["h"]
        ftype = it["type"]
        if ftype == "tree":
            dxf.circle(fx + fw / 2, fy + fh / 2, min(fw, fh) / 2, "FURNITURE")
            dxf.circle(fx + fw / 2, fy + fh / 2, min(fw, fh) / 4, "FURNITURE")
        elif ftype == "bed":
            dxf.rect(fx, fy, fw, fh, "FURNITURE")
            # Pillows
            pw = fw * 0.38
            dxf.rect(fx + 0.3, fy + fh - 1.2, pw, 0.9, "FURNITURE")
            dxf.rect(fx + fw - pw - 0.3, fy + fh - 1.2, pw, 0.9, "FURNITURE")
        elif ftype == "car":
            dxf.rect(fx, fy, fw, fh, "FURNITURE")
            dxf.rect(fx + 0.5, fy + fh * 0.22, fw - 1.0, fh * 0.52, "FURNITURE")
        elif ftype == "wc":
            dxf.rect(fx, fy, fw, fh * 0.4, "FURNITURE")
            dxf.circle(fx + fw / 2, fy + fh * 0.68, min(fw, fh * 0.5) * 0.42, "FURNITURE")
        else:
            dxf.rect(fx, fy, fw, fh, "FURNITURE")


def _draw_north_arrow(dxf: _DXFWriter, cx: float, cy: float, r: float = 3.2):
    dxf.circle(cx, cy, r, "TITLE_BLOCK")
    dxf.line(cx, cy - r, cx, cy + r, "TITLE_BLOCK")
    dxf.line(cx, cy + r, cx - r * 0.45, cy + r * 0.15, "TITLE_BLOCK")
    dxf.line(cx, cy + r, cx + r * 0.45, cy + r * 0.15, "TITLE_BLOCK")
    dxf.text(cx, cy + r + 1.2, "N", height=1.6, layer="TITLE_BLOCK", center=True)


def generate_dxf_bytes(
    plan_payload: Dict,
    floor_number: Optional[int] = None,
    include_furniture: bool = True,
    include_dimensions: bool = True,
    include_setbacks: bool = True,
    include_grid: bool = True,
) -> bytes:
    """Generate an AutoCAD R12 ASCII DXF file as UTF-8 bytes."""
    dxf = _DXFWriter()

    plot = plan_payload["plot"]
    pw = float(plot["width_ft"])
    pl = float(plot["length_ft"])
    regs = plan_payload["regulations"]
    sb = regs["setbacks_ft"]
    marla_std = float(plot.get("marla_standard_sqft", 225.0))
    plot_area = area_breakdown(pw * pl, marla_std)

    all_floors = plan_payload["plan"]["floors_data"]
    selected_floors = (
        [f for f in all_floors if f["floor_number"] == floor_number]
        if floor_number is not None
        else all_floors
    )
    if not selected_floors:
        selected_floors = all_floors[:1]

    gap_x = max(18.0, pw * 0.45)
    wall_half = 0.22  # ~5.3" double wall visual offset in CAD

    for idx, floor in enumerate(selected_floors):
        ox = idx * (pw + gap_x)
        oy = 0.0

        # Plot boundary
        dxf.rect(ox, oy, pw, pl, "PLOT_BOUNDARY")

        # Setbacks dashed box
        if include_setbacks:
            dxf.rect(
                ox + sb["left"],
                oy + sb["front"],
                pw - sb["left"] - sb["right"],
                pl - sb["front"] - sb["rear"],
                "SETBACKS",
            )

        # Floor title & road label
        dxf.text(ox + pw / 2, oy + pl + 6.5, floor["label"].upper(), height=2.2, layer="TITLE_BLOCK", center=True)
        dxf.text(
            ox + pw / 2,
            oy + pl + 4.0,
            f"Covered: {floor['covered_area_sqft']:,.0f} sq ft ({floor['covered_area_marla']:.2f} Marla)",
            height=1.1,
            layer="TEXT",
            center=True,
        )
        dxf.text(ox + pw / 2, oy - 7.5, "FRONT ROAD", height=1.3, layer="TITLE_BLOCK", center=True)

        # Rooms + double walls + labels
        for rm in floor["rooms"]:
            rx = ox + rm["x"]
            ry = oy + rm["y"]
            rw = rm["width"]
            rh = rm["height"]
            if rm["zone"] == "interior":
                dxf.rect(rx, ry, rw, rh, "WALLS")
                if rw > 1.2 and rh > 1.2:
                    dxf.rect(rx + wall_half, ry + wall_half, rw - 2 * wall_half, rh - 2 * wall_half, "WALLS")
            elif rm["zone"] == "semi_open":
                dxf.rect(rx, ry, rw, rh, "SETBACKS")

            if include_furniture and rm.get("furniture"):
                _draw_furniture(dxf, ox, oy, rm["furniture"])

            # Room label
            txt_h = max(0.55, min(1.05, min(rw, rh) * 0.11))
            cx = rx + rw / 2
            cy = ry + rh / 2
            dxf.text(cx, cy + txt_h * 0.85, rm["name"], height=txt_h, layer="TEXT", center=True)
            dxf.text(cx, cy - txt_h * 0.25, f"{format_ft_in(rw)} x {format_ft_in(rh)}", height=txt_h * 0.72, layer="TEXT", center=True)
            dxf.text(cx, cy - txt_h * 1.25, f"{rm['area_sqft']:.0f} sq ft | {rm['area_marla']:.2f} M", height=txt_h * 0.65, layer="TEXT", center=True)

        # Structural columns (plazas)
        if include_grid:
            for col in floor.get("columns", []):
                cs = col.get("size", 1.0)
                dxf.rect(ox + col["x"] - cs / 2, oy + col["y"] - cs / 2, cs, cs, "COLUMNS")

        # Stairs & lifts
        for st in floor.get("stairs", []):
            _draw_stair(dxf, ox, oy, st)

        # Doors & windows
        for dr in floor.get("doors", []):
            _draw_door(dxf, ox, oy, dr)
        for wn in floor.get("windows", []):
            _draw_window(dxf, ox, oy, wn)

        # Dimensions
        if include_dimensions:
            dxf.dim_horizontal(ox, ox + pw, oy, oy - 4.0, f"{format_ft_in(pw)} ({pw:.1f} ft)")
            dxf.dim_vertical(oy, oy + pl, ox, ox - 4.2, f"{format_ft_in(pl)} ({pl:.1f} ft)")

    total_w = len(selected_floors) * pw + max(0, len(selected_floors) - 1) * gap_x
    sheet_min_x = -12.0
    sheet_min_y = -24.0
    sheet_max_x = total_w + 14.0
    sheet_max_y = pl + 16.0

    # Outer architectural sheet border & title block
    dxf.rect(sheet_min_x, sheet_min_y, sheet_max_x - sheet_min_x, sheet_max_y - sheet_min_y, "TITLE_BLOCK")
    tb_y = sheet_min_y + 1.5
    tb_h = 9.5
    dxf.rect(sheet_min_x + 1.5, tb_y, sheet_max_x - sheet_min_x - 3.0, tb_h, "TITLE_BLOCK")

    project_name = plan_payload.get("project_name", "AI Building Planner Draft")
    city = regs["city"]
    btype = plan_payload.get("building_type", "house").upper()
    summary = plan_payload["summary"]
    dxf.text(sheet_min_x + 3.5, tb_y + 6.5, f"PROJECT: {project_name}  ({btype} - {city})", height=1.7, layer="TITLE_BLOCK")
    dxf.text(
        sheet_min_x + 3.5,
        tb_y + 3.8,
        f"PLOT: {pw:.1f}' x {pl:.1f}'  |  {plot_area['sqft']:,.0f} sq ft  |  {plot_area['marla']:.2f} Marla ({int(marla_std)} sqft/M)  |  {plot_area['sqyd']:.0f} sq yd",
        height=1.05,
        layer="TITLE_BLOCK",
    )
    dxf.text(
        sheet_min_x + 3.5,
        tb_y + 1.5,
        f"TOTAL COVERED: {summary['total_covered_sqft']:,.0f} sq ft ({summary['total_covered_marla']:.2f} Marla)  |  "
        f"UNITS: FEET  |  GENERATED BY AI BUILDING PLANNER (CONCEPT DRAFT)",
        height=0.9,
        layer="TEXT",
    )

    _draw_north_arrow(dxf, sheet_max_x - 7.5, sheet_max_y - 7.5, r=3.0)

    return dxf.to_dxf_string(sheet_min_x - 2, sheet_min_y - 2, sheet_max_x + 2, sheet_max_y + 2).encode("utf-8")

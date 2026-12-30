"""Parametric 2D architectural geometry engine for Houses, Bungalows, and Plazas.

Coordinate system (matches AutoCAD model space):
- Origin (0, 0) is bottom-left corner of the plot.
- Front road is at y = 0; rear boundary is at y = plot_length_ft.
- Left boundary is x = 0; right boundary is x = plot_width_ft.

Uses Shapely for polygon overlap/containment validation when available, with an
exact axis-aligned rectangle intersection fallback so it works with zero extra deps.
"""

from typing import Dict, List, Optional, Tuple

from regulations import normalize_building_type
from units import normalize_marla_sqft

try:
    from shapely.geometry import box as _shapely_box

    _HAS_SHAPELY = True
except ImportError:
    _HAS_SHAPELY = False


def _r(val: float) -> float:
    return round(float(val), 2)


def _rect_overlap_area(a: Dict, b: Dict) -> float:
    if _HAS_SHAPELY:
        pa = _shapely_box(a["x"], a["y"], a["x"] + a["width"], a["y"] + a["height"])
        pb = _shapely_box(b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"])
        return float(pa.intersection(pb).area)
    ox = max(0.0, min(a["x"] + a["width"], b["x"] + b["width"]) - max(a["x"], b["x"]))
    oy = max(0.0, min(a["y"] + a["height"], b["y"] + b["height"]) - max(a["y"], b["y"]))
    return ox * oy


def _furniture_for(category: str, x: float, y: float, w: float, h: float) -> List[Dict]:
    items: List[Dict] = []
    if w < 3 or h < 3:
        return items

    if category == "bedroom":
        bw = min(6.0, w * 0.52)
        bl = min(6.5, h * 0.52)
        bx = x + (w - bw) / 2
        by = y + h - bl - 0.6
        items.append({"type": "bed", "x": _r(bx), "y": _r(by), "w": _r(bw), "h": _r(bl)})
        if w >= 10 and h >= 9:
            items.append({"type": "wardrobe", "x": _r(x + 0.35), "y": _r(y + 0.35), "w": _r(min(5.0, w * 0.38)), "h": 1.8})
    elif category == "living":
        sw = min(7.5, w * 0.55)
        items.append({"type": "sofa", "x": _r(x + (w - sw) / 2), "y": _r(y + h - 3.2), "w": _r(sw), "h": 2.4})
        items.append({"type": "table", "x": _r(x + (w - min(3.6, w * 0.3)) / 2), "y": _r(y + h * 0.42), "w": _r(min(3.6, w * 0.3)), "h": _r(min(2.0, h * 0.2))})
    elif category == "drawing":
        sw = min(7.0, w * 0.55)
        items.append({"type": "sofa", "x": _r(x + 0.8), "y": _r(y + (h - min(6.0, h * 0.5)) / 2), "w": 2.4, "h": _r(min(6.0, h * 0.5))})
        items.append({"type": "table", "x": _r(x + w / 2 - 1.5), "y": _r(y + h / 2 - 1.0), "w": 3.0, "h": 2.0})
    elif category == "dining":
        tw = min(6.0, w * 0.55)
        th = min(3.2, h * 0.42)
        items.append({"type": "dining_table", "x": _r(x + (w - tw) / 2), "y": _r(y + (h - th) / 2), "w": _r(tw), "h": _r(th)})
    elif category == "kitchen":
        items.append({"type": "counter", "x": _r(x + 0.2), "y": _r(y + h - 2.2), "w": _r(w - 0.4), "h": 2.0})
        if h >= 8:
            items.append({"type": "stove", "x": _r(x + w * 0.35), "y": _r(y + h - 1.85), "w": 2.2, "h": 1.4})
    elif category == "bathroom":
        items.append({"type": "wc", "x": _r(x + 0.5), "y": _r(y + 0.5), "w": 1.5, "h": 2.2})
        items.append({"type": "sink", "x": _r(x + w - 2.0), "y": _r(y + 0.5), "w": 1.5, "h": 1.4})
        if h >= 6.0 and w >= 5.0:
            items.append({"type": "shower", "x": _r(x + 0.3), "y": _r(y + h - 2.8), "w": _r(min(3.2, w - 0.6)), "h": 2.5})
    elif category == "parking":
        car_w = 6.2
        car_l = min(14.0, h - 1.5)
        if car_l >= 8.0:
            n_cars = max(1, int(w // 8.5))
            slot = w / n_cars
            for i in range(n_cars):
                cx = x + i * slot + (slot - car_w) / 2
                cy = y + (h - car_l) / 2
                if cx >= x + 0.3:
                    items.append({"type": "car", "x": _r(cx), "y": _r(cy), "w": _r(car_w), "h": _r(car_l)})
    elif category == "office":
        dw = min(4.8, w * 0.48)
        items.append({"type": "desk", "x": _r(x + (w - dw) / 2), "y": _r(y + h * 0.55), "w": _r(dw), "h": 2.2})
    elif category == "shop":
        items.append({"type": "counter", "x": _r(x + 0.6), "y": _r(y + h * 0.25), "w": _r(max(2.0, w - 1.2)), "h": 1.6})
    elif category == "lawn":
        if w >= 8 and h >= 6:
            items.append({"type": "tree", "x": _r(x + min(3.5, w * 0.2)), "y": _r(y + h * 0.5), "w": 2.8, "h": 2.8})
            if w >= 20:
                items.append({"type": "tree", "x": _r(x + w - min(6.0, w * 0.28)), "y": _r(y + h * 0.5), "w": 2.8, "h": 2.8})
    return items


class _FloorBuilder:
    def __init__(self, floor_num: int, label: str, elevation_ft: float, marla_std: float):
        self.floor_num = floor_num
        self.label = label
        self.elevation_ft = elevation_ft
        self.marla_std = marla_std
        self.rooms: List[Dict] = []
        self.doors: List[Dict] = []
        self.windows: List[Dict] = []
        self.stairs: List[Dict] = []
        self.columns: List[Dict] = []
        self._id_seq = 0

    def _next_id(self, prefix: str) -> str:
        self._id_seq += 1
        return f"f{self.floor_num}_{prefix}_{self._id_seq}"

    def add_room(
        self,
        name: str,
        category: str,
        x: float,
        y: float,
        w: float,
        h: float,
        zone: str = "interior",
        notes: Optional[str] = None,
        add_furniture: bool = True,
    ) -> Dict:
        w = max(0.5, w)
        h = max(0.5, h)
        area = w * h
        room = {
            "id": self._next_id("rm"),
            "name": name,
            "category": category,
            "x": _r(x),
            "y": _r(y),
            "width": _r(w),
            "height": _r(h),
            "area_sqft": _r(area),
            "area_marla": _r(area / self.marla_std),
            "floor": self.floor_num,
            "zone": zone,
            "notes": notes,
            "furniture": _furniture_for(category, x, y, w, h) if add_furniture else [],
        }
        self.rooms.append(room)
        return room

    def add_door(
        self,
        x: float,
        y: float,
        width: float,
        orientation: str = "horizontal",
        hinge: str = "left",
        swing: str = "in",
        door_type: str = "room",
    ):
        self.doors.append({
            "id": self._next_id("dr"),
            "x": _r(x),
            "y": _r(y),
            "width": _r(width),
            "orientation": orientation,
            "hinge": hinge,
            "swing": swing,
            "door_type": door_type,
        })

    def add_window(self, x: float, y: float, width: float, orientation: str = "horizontal", window_type: str = "window"):
        self.windows.append({
            "id": self._next_id("wn"),
            "x": _r(x),
            "y": _r(y),
            "width": _r(width),
            "orientation": orientation,
            "window_type": window_type,
        })

    def add_stair(self, x: float, y: float, w: float, h: float, label: str = "STAIRS UP", is_lift: bool = False):
        self.stairs.append({
            "id": self._next_id("st" if not is_lift else "lf"),
            "x": _r(x),
            "y": _r(y),
            "width": _r(w),
            "height": _r(h),
            "direction": "up" if self.floor_num >= 1 else "up",
            "orientation": "vertical" if h >= w else "horizontal",
            "is_lift": is_lift,
            "label": label,
        })

    def add_column_grid(self, bx: float, by: float, bw: float, bl: float, step_x: float = 14.0, step_y: float = 16.0):
        nx = max(2, int(round(bw / step_x)) + 1)
        ny = max(2, int(round(bl / step_y)) + 1)
        dx = bw / (nx - 1)
        dy = bl / (ny - 1)
        for ix in range(nx):
            for iy in range(ny):
                cx = bx + ix * dx
                cy = by + iy * dy
                self.columns.append({"x": _r(cx), "y": _r(cy), "size": 1.0})

    def finalize(self, plot_w: float, plot_l: float) -> Dict:
        covered = sum(r["area_sqft"] for r in self.rooms if r["zone"] == "interior")
        open_a = max(0.0, plot_w * plot_l - covered)
        return {
            "floor_number": self.floor_num,
            "label": self.label,
            "elevation_ft": _r(self.elevation_ft),
            "rooms": self.rooms,
            "doors": self.doors,
            "windows": self.windows,
            "stairs": self.stairs,
            "columns": self.columns,
            "covered_area_sqft": _r(covered),
            "covered_area_marla": _r(covered / self.marla_std),
            "open_area_sqft": _r(open_a),
            "dimensions": {
                "plot_width_ft": _r(plot_w),
                "plot_length_ft": _r(plot_l),
            },
        }


def _build_house_floor(
    floor_num: int,
    label: str,
    elevation_ft: float,
    bx: float,
    by: float,
    bw: float,
    bl: float,
    plot_w: float,
    plot_l: float,
    setbacks: Dict,
    marla_std: float,
    beds_on_floor: int,
    baths_on_floor: int,
    has_parking: bool,
    has_kitchen: bool,
    has_drawing: bool,
    has_servant: bool,
    is_ground: bool,
) -> Dict:
    fb = _FloorBuilder(floor_num, label, elevation_ft, marla_std)

    # Setback open zones on ground floor
    if is_ground and setbacks["front"] >= 1.5:
        fb.add_room("Front Setback / Gate", "open", 0, 0, plot_w, setbacks["front"], zone="open", add_furniture=False)
    if is_ground and setbacks["rear"] >= 1.5:
        fb.add_room("Rear OTS / Duct", "open", 0, plot_l - setbacks["rear"], plot_w, setbacks["rear"], zone="open", add_furniture=False)

    # Vertical bands (front -> middle -> rear) inside buildable envelope
    front_h = bl * (0.31 if is_ground else 0.27)
    front_h = max(10.0, min(16.0, front_h))

    if beds_on_floor >= 2:
        rear_h = max(11.0, min(16.0, bl * 0.34))
    elif beds_on_floor == 1 or has_kitchen:
        rear_h = max(10.5, min(15.0, bl * 0.32))
    else:
        rear_h = bl * 0.30

    mid_h = max(8.0, bl - front_h - rear_h)
    # Normalize if tight plot
    total_b = front_h + mid_h + rear_h
    scale = bl / total_b
    front_h *= scale
    mid_h *= scale
    rear_h *= scale

    y_front = by
    y_mid = by + front_h
    y_rear = by + front_h + mid_h

    # --- FRONT BAND ---
    if is_ground:
        if has_parking and has_drawing:
            porch_w = max(9.5, min(14.5, bw * 0.45))
            draw_w = bw - porch_w
            fb.add_room("Car Porch", "parking", bx, y_front, porch_w, front_h, zone="semi_open")
            fb.add_door(bx + porch_w * 0.15, y_front, min(8.0, porch_w * 0.7), "horizontal", "left", "in", "gate")
            fb.add_room("Drawing Room", "drawing", bx + porch_w, y_front, draw_w, front_h)
            fb.add_door(bx + porch_w, y_front + front_h * 0.35, 3.2, "vertical", "left", "in", "main")
            fb.add_window(bx + porch_w + draw_w * 0.25, y_front, min(5.0, draw_w * 0.45), "horizontal")
        elif has_parking:
            fb.add_room("Car Porch", "parking", bx, y_front, bw, front_h, zone="semi_open")
            fb.add_door(bx + bw * 0.2, y_front, min(9.0, bw * 0.6), "horizontal", "left", "in", "gate")
        else:
            fb.add_room("Drawing Room", "drawing", bx, y_front, bw, front_h)
            fb.add_door(bx + 1.5, y_front, 3.5, "horizontal", "left", "in", "main")
            fb.add_window(bx + bw * 0.55, y_front, min(5.5, bw * 0.3), "horizontal")
    else:
        terrace_w = bw * 0.38
        front_room_w = bw - terrace_w
        fb.add_room("Front Terrace", "open", bx, y_front, terrace_w, front_h, zone="semi_open", add_furniture=False)
        if beds_on_floor >= 2:
            fb.add_room("Front Bedroom", "bedroom", bx + terrace_w, y_front, front_room_w, front_h)
            fb.add_door(bx + terrace_w, y_front + front_h * 0.45, 3.0, "vertical", "left", "in", "room")
            fb.add_window(bx + terrace_w + front_room_w * 0.3, y_front, min(5.0, front_room_w * 0.4), "horizontal")
            beds_on_floor -= 1
        else:
            fb.add_room("Study / Sitting", "living", bx + terrace_w, y_front, front_room_w, front_h)
            fb.add_door(bx + terrace_w, y_front + front_h * 0.45, 3.0, "vertical", "left", "in", "room")

    # --- MIDDLE BAND (Stairs + TV Lounge + optional Kitchen / Bath) ---
    stair_w = max(7.0, min(9.5, bw * 0.30))
    fb.add_room("Stair Lobby", "stair", bx, y_mid, stair_w, mid_h, add_furniture=False)
    fb.add_stair(bx + 0.4, y_mid + 0.6, stair_w - 0.8, mid_h - 1.2, "STAIRS UP" if is_ground else "STAIRS")
    fb.add_door(bx + stair_w, y_mid + 1.0, 3.2, "vertical", "left", "in", "room")

    rem_w = bw - stair_w
    if has_kitchen and rem_w >= 16.0:
        kit_w = max(7.0, min(10.5, rem_w * 0.36))
        lounge_w = rem_w - kit_w
        fb.add_room("TV Lounge", "living", bx + stair_w, y_mid, lounge_w, mid_h)
        fb.add_room("Kitchen", "kitchen", bx + stair_w + lounge_w, y_mid, kit_w, mid_h)
        fb.add_door(bx + stair_w + lounge_w, y_mid + mid_h * 0.3, 2.8, "vertical", "left", "in", "room")
        fb.add_window(bx + bw, y_mid + mid_h * 0.3, min(4.0, mid_h * 0.35), "vertical")
        has_kitchen = False
    elif has_servant and is_ground and rem_w >= 16.0:
        srv_w = max(7.0, min(9.5, rem_w * 0.34))
        lounge_w = rem_w - srv_w
        fb.add_room("TV Lounge", "living", bx + stair_w, y_mid, lounge_w, mid_h)
        fb.add_room("Servant Room", "bedroom", bx + stair_w + lounge_w, y_mid, srv_w, mid_h)
        fb.add_door(bx + stair_w + lounge_w, y_mid + 1.0, 2.8, "vertical", "left", "in", "room")
        has_servant = False
    else:
        fb.add_room("TV Lounge" if is_ground else "Family Lounge", "living", bx + stair_w, y_mid, rem_w, mid_h)
        fb.add_window(bx + bw, y_mid + mid_h * 0.3, min(4.5, mid_h * 0.38), "vertical")

    if is_ground:
        fb.add_door(bx + stair_w * 0.5, y_mid - 0.0, 3.5, "horizontal", "left", "in", "main")

    # --- REAR BAND (Bedrooms + Baths + Kitchen if remaining) ---
    rear_items: List[Tuple[str, str, float]] = []  # (name, category, weight)
    if beds_on_floor >= 2:
        rear_items.append(("Master Bedroom", "bedroom", 1.35))
        if baths_on_floor >= 1:
            rear_items.append(("Bath 1", "bathroom", 0.55))
            baths_on_floor -= 1
        rear_items.append(("Bedroom 2", "bedroom", 1.25))
        if baths_on_floor >= 1:
            rear_items.append(("Bath 2", "bathroom", 0.55))
            baths_on_floor -= 1
    elif beds_on_floor == 1:
        rear_items.append(("Master Bedroom" if is_ground else "Bedroom", "bedroom", 1.45))
        if baths_on_floor >= 1:
            rear_items.append(("Attached Bath", "bathroom", 0.65))
            baths_on_floor -= 1
        if has_kitchen:
            rear_items.append(("Kitchen", "kitchen", 0.90))
            has_kitchen = False
        elif has_servant and is_ground:
            rear_items.append(("Servant Room", "bedroom", 0.85))
            has_servant = False
    else:
        if has_kitchen:
            rear_items.append(("Kitchenette", "kitchen", 1.0))
        if baths_on_floor >= 1:
            rear_items.append(("Bathroom", "bathroom", 0.65))
        rear_items.append(("Store / Utility", "storage", 0.85))

    total_wt = sum(item[2] for item in rear_items)
    cur_x = bx
    for idx, (rname, rcat, wt) in enumerate(rear_items):
        rw = bw - (cur_x - bx) if idx == len(rear_items) - 1 else bw * (wt / total_wt)
        fb.add_room(rname, rcat, cur_x, y_rear, rw, rear_h)
        door_w = 2.4 if rcat == "bathroom" else 3.0
        fb.add_door(cur_x + min(0.8, rw * 0.15), y_rear, min(door_w, rw * 0.5), "horizontal", "left", "in", "bath" if rcat == "bathroom" else "room")
        if rcat == "bathroom":
            fb.add_window(cur_x + rw * 0.3, y_rear + rear_h, min(2.0, rw * 0.4), "horizontal", "ventilator")
        elif rcat in {"bedroom", "kitchen"}:
            fb.add_window(cur_x + rw * 0.28, y_rear + rear_h, min(4.5, rw * 0.45), "horizontal")
        cur_x += rw

    return fb.finalize(plot_w, plot_l)


def _build_bungalow_floor(
    floor_num: int,
    label: str,
    elevation_ft: float,
    bx: float,
    by: float,
    bw: float,
    bl: float,
    plot_w: float,
    plot_l: float,
    setbacks: Dict,
    marla_std: float,
    beds_on_floor: int,
    baths_on_floor: int,
    has_lawn: bool,
    has_kitchen: bool,
    has_servant: bool,
    is_ground: bool,
) -> Dict:
    fb = _FloorBuilder(floor_num, label, elevation_ft, marla_std)

    if is_ground:
        lawn_h = max(setbacks["front"], plot_l * 0.14) if has_lawn else setbacks["front"]
        rear_lawn_h = max(setbacks["rear"], plot_l * 0.08) if has_lawn else setbacks["rear"]
        # Adjust buildable zone inside grand lawns
        lawn_h = min(lawn_h, plot_l * 0.24)
        rear_lawn_h = min(rear_lawn_h, plot_l * 0.14)
        fb.add_room("Front Lawn & Garden", "lawn", 0, 0, plot_w * 0.65, lawn_h, zone="open")
        fb.add_room("Driveway", "parking", plot_w * 0.65, 0, plot_w * 0.35, lawn_h, zone="open", add_furniture=False)
        if rear_lawn_h >= 2.0:
            fb.add_room("Rear Garden Lawn", "lawn", 0, plot_l - rear_lawn_h, plot_w, rear_lawn_h, zone="open")
        by = lawn_h
        bl = max(20.0, plot_l - lawn_h - rear_lawn_h)

    # 3 architectural bands: Formal Front, Grand Central Living/Core, Private Rear Suites
    front_h = bl * 0.30
    mid_h = bl * 0.34
    rear_h = bl - front_h - mid_h

    y_front = by
    y_mid = by + front_h
    y_rear = by + front_h + mid_h

    # --- FRONT BAND ---
    if is_ground:
        draw_w = bw * 0.38
        foyer_w = bw * 0.22
        porch_w = bw - draw_w - foyer_w
        fb.add_room("Formal Drawing Room", "drawing", bx, y_front, draw_w, front_h)
        fb.add_room("Grand Foyer", "lobby", bx + draw_w, y_front, foyer_w, front_h, add_furniture=False)
        fb.add_room("Covered Car Porch", "parking", bx + draw_w + foyer_w, y_front, porch_w, front_h, zone="semi_open")
        fb.add_door(bx + draw_w + foyer_w * 0.25, y_front, min(5.5, foyer_w * 0.5), "horizontal", "left", "in", "double")
        fb.add_window(bx + draw_w * 0.22, y_front, min(6.0, draw_w * 0.5), "horizontal")
        fb.add_door(bx + draw_w + foyer_w + porch_w * 0.12, y_front, min(11.0, porch_w * 0.72), "horizontal", "left", "in", "gate")
    else:
        balc_w = bw * 0.32
        suite_w = bw * 0.42
        study_w = bw - balc_w - suite_w
        fb.add_room("Master Balcony", "open", bx, y_front, balc_w, front_h, zone="semi_open", add_furniture=False)
        fb.add_room("Front Master Suite" if beds_on_floor > 0 else "Gym / Studio", "bedroom" if beds_on_floor > 0 else "living", bx + balc_w, y_front, suite_w, front_h)
        if beds_on_floor > 0:
            beds_on_floor -= 1
        fb.add_room("Study / Library", "office", bx + balc_w + suite_w, y_front, study_w, front_h)
        fb.add_window(bx + balc_w + suite_w * 0.3, y_front, min(5.5, suite_w * 0.45), "horizontal")

    # --- MIDDLE BAND ---
    dining_w = bw * 0.26
    lounge_w = bw * 0.40
    stair_w = bw * 0.14
    side_w = bw - dining_w - lounge_w - stair_w

    fb.add_room("Dining Room" if is_ground else "Sitting Terrace", "dining" if is_ground else "open", bx, y_mid, dining_w, mid_h, zone="interior" if is_ground else "semi_open")
    fb.add_room("Family TV Lounge", "living", bx + dining_w, y_mid, lounge_w, mid_h)
    fb.add_room("Stair Hall", "stair", bx + dining_w + lounge_w, y_mid, stair_w, mid_h, add_furniture=False)
    fb.add_stair(bx + dining_w + lounge_w + 0.5, y_mid + 0.8, stair_w - 1.0, mid_h - 1.6, "STAIRS")

    if has_kitchen:
        if has_servant and is_ground:
            fb.add_room("Main Kitchen", "kitchen", bx + dining_w + lounge_w + stair_w, y_mid, side_w, mid_h * 0.60)
            fb.add_room("Servant Room", "bedroom", bx + dining_w + lounge_w + stair_w, y_mid + mid_h * 0.60, side_w, mid_h * 0.40)
        else:
            fb.add_room("Main Kitchen" if is_ground else "Kitchenette", "kitchen", bx + dining_w + lounge_w + stair_w, y_mid, side_w, mid_h)
        fb.add_window(bx + bw, y_mid + mid_h * 0.25, min(4.5, mid_h * 0.35), "vertical")
    else:
        fb.add_room("Utility / Store", "storage", bx + dining_w + lounge_w + stair_w, y_mid, side_w, mid_h)

    fb.add_door(bx + dining_w, y_mid + mid_h * 0.4, 3.5, "vertical", "left", "in", "room")
    fb.add_door(bx + dining_w + lounge_w, y_mid + mid_h * 0.3, 3.2, "vertical", "left", "in", "room")

    # --- REAR BAND (Private suites) ---
    n_suites = max(2, min(3, beds_on_floor if beds_on_floor > 0 else 2))
    suite_slot = bw / n_suites
    for i in range(n_suites):
        sx = bx + i * suite_slot
        bath_w = max(5.2, suite_slot * 0.28)
        bed_w = suite_slot - bath_w
        bname = "Master Suite" if i == 0 else f"Bedroom {i + 1}"
        fb.add_room(bname, "bedroom", sx, y_rear, bed_w, rear_h)
        fb.add_room(f"Bath {i + 1}", "bathroom", sx + bed_w, y_rear, bath_w, rear_h)
        fb.add_door(sx + bed_w * 0.2, y_rear, 3.2, "horizontal", "left", "in", "room")
        fb.add_door(sx + bed_w, y_rear + rear_h * 0.35, 2.5, "vertical", "left", "in", "bath")
        fb.add_window(sx + bed_w * 0.28, y_rear + rear_h, min(5.0, bed_w * 0.45), "horizontal")
        fb.add_window(sx + bed_w + bath_w * 0.3, y_rear + rear_h, 2.0, "horizontal", "ventilator")

    return fb.finalize(plot_w, plot_l)


def _build_plaza_floor(
    floor_num: int,
    label: str,
    elevation_ft: float,
    bx: float,
    by: float,
    bw: float,
    bl: float,
    plot_w: float,
    plot_l: float,
    setbacks: Dict,
    marla_std: float,
    floor_kind: str,  # "basement", "ground_shops", "offices", "apartments", "shops"
    count: int,
    include_lift: bool,
) -> Dict:
    fb = _FloorBuilder(floor_num, label, elevation_ft, marla_std)
    fb.add_column_grid(bx, by, bw, bl, step_x=15.0, step_y=16.0)

    if floor_kind == "ground_shops" and setbacks["front"] >= 1.5:
        fb.add_room("Customer Parking Apron", "parking", 0, 0, plot_w, setbacks["front"], zone="open")

    # Core dimensions (Stair + Lift + Common Toilets) positioned cleanly on rear-right or center-rear
    core_w = max(10.0, min(16.0, bw * 0.24))
    core_h = max(14.0, min(20.0, bl * 0.30))

    if floor_kind == "basement":
        fb.add_room("Basement Parking Hall", "parking", bx, by, bw - core_w, bl)
        fb.add_room("Ramp Access", "stair", bx + bw - core_w, by, core_w, bl - core_h, zone="interior", add_furniture=False)
        fb.add_room("Core Lobby", "lobby", bx + bw - core_w, by + bl - core_h, core_w, core_h, add_furniture=False)
        if include_lift:
            fb.add_stair(bx + bw - core_w + 0.8, by + bl - core_h + 0.8, core_w * 0.42, core_h * 0.45, "LIFT", is_lift=True)
            fb.add_stair(bx + bw - core_w * 0.48, by + bl - core_h + 0.8, core_w * 0.42, core_h - 1.6, "STAIRS UP")
        else:
            fb.add_stair(bx + bw - core_w + 0.8, by + bl - core_h + 0.8, core_w - 1.6, core_h - 1.6, "STAIRS UP")
        return fb.finalize(plot_w, plot_l)

    # Central arcade/corridor layout for Shops / Offices / Apartments
    corridor_w = max(6.0, min(8.5, bw * 0.14))
    left_w = (bw - corridor_w) / 2.0
    right_w = bw - corridor_w - left_w

    # Split vertical zone: front units -> rear core band
    usable_h = bl
    core_x = bx + left_w + corridor_w
    if floor_kind in {"ground_shops", "shops"}:
        n_units = max(2, min(12, count))
        left_n = (n_units + 1) // 2
        right_n = max(1, n_units - left_n)

        # Arcade / Corridor down the middle
        fb.add_room("Central Arcade / Corridor", "lobby", bx + left_w, by, corridor_w, bl, add_furniture=False)
        fb.add_door(bx + left_w + corridor_w * 0.15, by, min(6.0, corridor_w * 0.7), "horizontal", "left", "in", "double")

        # Left wing shops
        sh_l = bl / left_n
        for i in range(left_n):
            sy = by + i * sh_l
            fb.add_room(f"Shop {i + 1}", "shop", bx, sy, left_w, sh_l)
            fb.add_door(bx + left_w, sy + sh_l * 0.2, min(4.5, sh_l * 0.5), "vertical", "left", "in", "shutter")
            if i == 0:
                fb.add_window(bx + left_w * 0.15, by, min(6.0, left_w * 0.7), "horizontal", "glazing")

        # Right wing: reserve rear portion for vertical circulation core + toilets
        shops_h = max(bl * 0.52, bl - core_h)
        actual_core_h = bl - shops_h
        sh_r = shops_h / right_n
        for i in range(right_n):
            sy = by + i * sh_r
            fb.add_room(f"Shop {left_n + i + 1}", "shop", core_x, sy, right_w, sh_r)
            fb.add_door(core_x, sy + sh_r * 0.2, min(4.5, sh_r * 0.5), "vertical", "left", "in", "shutter")
            if i == 0:
                fb.add_window(core_x + right_w * 0.15, by, min(6.0, right_w * 0.7), "horizontal", "glazing")

        cy = by + shops_h
        toilet_w = right_w * 0.30
        core_only_w = right_w - toilet_w
        fb.add_room("Stair & Lift Core", "stair", core_x, cy, core_only_w, actual_core_h, add_furniture=False)
        if include_lift:
            fb.add_stair(core_x + 0.5, cy + 0.6, core_only_w * 0.44, min(7.0, actual_core_h - 1.2), "LIFT", is_lift=True)
            fb.add_stair(core_x + core_only_w * 0.50, cy + 0.6, core_only_w * 0.45, actual_core_h - 1.2, "STAIRS")
        else:
            fb.add_stair(core_x + 0.5, cy + 0.6, core_only_w - 1.0, actual_core_h - 1.2, "STAIRS")
        fb.add_room("Common WC", "bathroom", core_x + core_only_w, cy, toilet_w, actual_core_h)
        fb.add_door(core_x + core_only_w, cy + 0.8, 2.5, "vertical", "left", "in", "bath")

    elif floor_kind == "offices":
        n_units = max(2, min(10, count))
        left_n = (n_units + 1) // 2
        right_n = max(1, n_units - left_n)
        fb.add_room("Corridor & Reception", "lobby", bx + left_w, by, corridor_w, bl, add_furniture=False)

        oh_l = bl / left_n
        for i in range(left_n):
            sy = by + i * oh_l
            fb.add_room(f"Office {floor_num}0{i + 1}", "office", bx, sy, left_w, oh_l)
            fb.add_door(bx + left_w, sy + oh_l * 0.35, 3.2, "vertical", "left", "in", "room")
            fb.add_window(bx, sy + oh_l * 0.25, min(5.0, oh_l * 0.48), "vertical", "glazing")

        offices_h = max(bl * 0.55, bl - core_h)
        actual_core_h = bl - offices_h
        oh_r = offices_h / right_n
        for i in range(right_n):
            sy = by + i * oh_r
            fb.add_room(f"Office {floor_num}0{left_n + i + 1}", "office", core_x, sy, right_w, oh_r)
            fb.add_door(core_x, sy + oh_r * 0.35, 3.2, "vertical", "left", "in", "room")
            fb.add_window(bx + bw, sy + oh_r * 0.25, min(5.0, oh_r * 0.48), "vertical", "glazing")

        cy = by + offices_h
        pantry_w = right_w * 0.32
        core_only_w = right_w - pantry_w
        fb.add_room("Stair & Lift Core", "stair", core_x, cy, core_only_w, actual_core_h, add_furniture=False)
        if include_lift:
            fb.add_stair(core_x + 0.5, cy + 0.6, core_only_w * 0.44, min(7.0, actual_core_h - 1.2), "LIFT", is_lift=True)
            fb.add_stair(core_x + core_only_w * 0.50, cy + 0.6, core_only_w * 0.45, actual_core_h - 1.2, "STAIRS")
        else:
            fb.add_stair(core_x + 0.5, cy + 0.6, core_only_w - 1.0, actual_core_h - 1.2, "STAIRS")
        fb.add_room("Pantry / WC", "bathroom", core_x + core_only_w, cy, pantry_w, actual_core_h)
    else:
        # Apartments
        fb.add_room("Elevator Lobby", "lobby", bx + left_w, by, corridor_w, bl, add_furniture=False)
        # Apt A on left
        fb.add_room(f"Apt {floor_num}A Lounge", "living", bx, by, left_w, bl * 0.34)
        fb.add_room(f"Apt {floor_num}A Kitchen", "kitchen", bx, by + bl * 0.34, left_w, bl * 0.22)
        fb.add_room(f"Apt {floor_num}A Bedroom", "bedroom", bx, by + bl * 0.56, left_w * 0.72, bl * 0.44)
        fb.add_room(f"Apt {floor_num}A Bath", "bathroom", bx + left_w * 0.72, by + bl * 0.56, left_w * 0.28, bl * 0.44)
        fb.add_door(bx + left_w, by + bl * 0.14, 3.2, "vertical", "left", "in", "main")
        fb.add_window(bx, by + bl * 0.68, min(5.0, bl * 0.2), "vertical")

        # Apt B on right + vertical core at rear
        apt_h = max(bl * 0.60, bl - core_h)
        actual_core_h = bl - apt_h
        fb.add_room(f"Apt {floor_num}B Lounge", "living", core_x, by, right_w, apt_h * 0.46)
        fb.add_room(f"Apt {floor_num}B Bedroom", "bedroom", core_x, by + apt_h * 0.46, right_w * 0.70, apt_h * 0.54)
        fb.add_room(f"Apt {floor_num}B Bath", "bathroom", core_x + right_w * 0.70, by + apt_h * 0.46, right_w * 0.30, apt_h * 0.54)
        fb.add_door(core_x, by + apt_h * 0.18, 3.2, "vertical", "left", "in", "main")
        fb.add_window(bx + bw, by + apt_h * 0.6, min(5.0, apt_h * 0.25), "vertical")

        cy = by + apt_h
        fb.add_room("Stair & Lift Core", "stair", core_x, cy, right_w, actual_core_h, add_furniture=False)
        if include_lift:
            fb.add_stair(core_x + 0.5, cy + 0.6, right_w * 0.44, min(7.0, actual_core_h - 1.2), "LIFT", is_lift=True)
            fb.add_stair(core_x + right_w * 0.50, cy + 0.6, right_w * 0.45, actual_core_h - 1.2, "STAIRS")
        else:
            fb.add_stair(core_x + 0.5, cy + 0.6, right_w - 1.0, actual_core_h - 1.2, "STAIRS")

    return fb.finalize(plot_w, plot_l)


def validate_floor_geometry(floor: Dict, plot_w: float, plot_l: float) -> List[str]:
    errors: List[str] = []
    rooms = floor["rooms"]
    tol = 0.15

    for r in rooms:
        if r["x"] < -tol or r["y"] < -tol or r["x"] + r["width"] > plot_w + tol or r["y"] + r["height"] > plot_l + tol:
            errors.append(f"{floor['label']}: '{r['name']}' extends outside plot boundary.")

    interior = [r for r in rooms if r["zone"] == "interior"]
    for i in range(len(interior)):
        for j in range(i + 1, len(interior)):
            ov = _rect_overlap_area(interior[i], interior[j])
            if ov > 0.25:
                errors.append(
                    f"{floor['label']}: '{interior[i]['name']}' overlaps '{interior[j]['name']}' ({ov:.1f} sq ft)."
                )
    return errors


def _floor_label(num: int) -> str:
    if num == 0:
        return "Basement"
    if num == 1:
        return "Ground Floor"
    if num == 2:
        return "First Floor"
    if num == 3:
        return "Second Floor"
    return f"Floor {num - 1}"


def generate_floors_geometry(project, plot_w_ft: float, plot_l_ft: float, regulations: Dict) -> Tuple[List[Dict], List[str]]:
    btype = normalize_building_type(project.building_type)
    marla_std = normalize_marla_sqft(project.plot.marla_standard_sqft)
    setbacks = regulations["setbacks_ft"]
    bx = setbacks["left"]
    by = setbacks["front"]
    bw = regulations["buildable_width_ft"]
    bl = regulations["buildable_length_ft"]

    floors_data: List[Dict] = []
    validation_errors: List[str] = []

    if btype == "plaza":
        shops_cnt = project.shops_per_floor if project.shops_per_floor is not None else max(4, min(10, int(round(plot_w_ft / 10.0)) * 2))
        offices_cnt = project.offices_per_floor if project.offices_per_floor is not None else max(4, min(8, shops_cnt))

        if project.include_basement:
            b_floor = _build_plaza_floor(
                0, "Basement (Parking)", -10.0, bx, by, bw, bl, plot_w_ft, plot_l_ft,
                setbacks, marla_std, "basement", 0, project.include_lift,
            )
            floors_data.append(b_floor)
            validation_errors.extend(validate_floor_geometry(b_floor, plot_w_ft, plot_l_ft))

        for f in range(1, project.floors + 1):
            if f == 1:
                kind = "ground_shops"
                cnt = shops_cnt
            else:
                kind = project.plaza_upper_use
                cnt = shops_cnt if kind == "shops" else offices_cnt
            fd = _build_plaza_floor(
                f, _floor_label(f), (f - 1) * 12.0, bx, by, bw, bl, plot_w_ft, plot_l_ft,
                setbacks, marla_std, kind, cnt, project.include_lift,
            )
            floors_data.append(fd)
            validation_errors.extend(validate_floor_geometry(fd, plot_w_ft, plot_l_ft))
    else:
        total_beds = project.bedrooms if project.bedrooms is not None else (3 if btype == "house" else 5)
        total_baths = project.bathrooms if project.bathrooms is not None else max(total_beds, 2)
        total_kitchens = project.kitchen if project.kitchen is not None else (1 if project.floors == 1 else 2)
        has_parking = (project.car_parking if project.car_parking is not None else 1) > 0
        servant_req = str(project.servant_room or "").strip().lower() in {"yes", "true", "required", "1"}
        has_lawn = project.has_lawn if project.has_lawn is not None else (btype == "bungalow")

        rem_beds = total_beds
        rem_baths = total_baths
        rem_kits = total_kitchens

        for f in range(1, project.floors + 1):
            is_ground = f == 1
            if project.floors == 1:
                f_beds = rem_beds
                f_baths = rem_baths
                f_kit = rem_kits > 0
            elif is_ground:
                f_beds = min(rem_beds, 1 if btype == "house" else 2)
                f_baths = min(rem_baths, max(1, f_beds))
                f_kit = rem_kits > 0
            else:
                floors_left = project.floors - f + 1
                f_beds = max(0, (rem_beds + floors_left - 1) // floors_left)
                f_baths = max(0, (rem_baths + floors_left - 1) // floors_left)
                f_kit = rem_kits > 0 and f == 2

            rem_beds = max(0, rem_beds - f_beds)
            rem_baths = max(0, rem_baths - f_baths)
            if f_kit:
                rem_kits = max(0, rem_kits - 1)

            if btype == "bungalow":
                fd = _build_bungalow_floor(
                    f, _floor_label(f), (f - 1) * 11.5, bx, by, bw, bl, plot_w_ft, plot_l_ft,
                    setbacks, marla_std, f_beds, f_baths, has_lawn, f_kit, servant_req and is_ground, is_ground,
                )
            else:
                fd = _build_house_floor(
                    f, _floor_label(f), (f - 1) * 11.0, bx, by, bw, bl, plot_w_ft, plot_l_ft,
                    setbacks, marla_std, f_beds, f_baths, has_parking and is_ground, f_kit,
                    project.has_drawing_room, servant_req and is_ground, is_ground,
                )
            floors_data.append(fd)
            validation_errors.extend(validate_floor_geometry(fd, plot_w_ft, plot_l_ft))

    return floors_data, validation_errors

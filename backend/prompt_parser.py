"""Natural language prompt parser (Roman Urdu + English) with optional LLM hook.

Works completely offline with zero API keys using deterministic architectural NLP rules.
If GEMINI_API_KEY or OPENAI_API_KEY is configured in environment variables, it can be
extended cleanly for richer conversational edits.
"""

import os
import re
from typing import Dict, List, Optional, Tuple


MARLA_ASPECT_DEFAULTS = {
    3: (20.0, 33.75),
    5: (25.0, 45.0),
    7: (30.0, 52.5),
    8: (30.0, 60.0),
    10: (35.0, 65.0),
    12: (40.0, 67.5),
    14: (40.0, 78.75),
    16: (45.0, 80.0),
}

KANAL_ASPECT_DEFAULTS = {
    1: (50.0, 90.0),
    2: (75.0, 120.0),
    4: (100.0, 180.0),
}


def _extract_number_before(text: str, keywords: List[str]) -> Optional[int]:
    kw_pattern = "|".join(re.escape(k) for k in keywords)
    match = re.search(rf"\b(\d{{1,2}})\s*(?:{kw_pattern})\b", text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return None


def _extract_plot_dimensions(text: str, marla_std: float = 225.0) -> Tuple[Optional[float], Optional[float], str, str]:
    """Return (width_ft, length_ft, linear_unit, matched_description)."""
    # Explicit W x L (e.g., 25x45, 30 x 60 ft, 10x20m)
    m_dim = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(?:x|X|×|by)\s*(\d+(?:\.\d+)?)\s*(m|meter|meters|ft|feet|yd|gaz)?\b",
        text,
    )
    if m_dim:
        w = float(m_dim.group(1))
        l = float(m_dim.group(2))
        raw_u = (m_dim.group(3) or "ft").lower()
        if raw_u in {"m", "meter", "meters"}:
            return w, l, "m", f"{w:g}×{l:g} m"
        if raw_u in {"yd", "gaz"}:
            return w, l, "yd", f"{w:g}×{l:g} yd"
        return w, l, "ft", f"{w:g}×{l:g} ft"

    # Kanal (e.g., 1 kanal, 2 kanal)
    m_kanal = re.search(r"\b(\d+(?:\.\d+)?)\s*kanal\b", text, re.IGNORECASE)
    if m_kanal:
        k = float(m_kanal.group(1))
        if int(k) in KANAL_ASPECT_DEFAULTS and k == int(k):
            w, l = KANAL_ASPECT_DEFAULTS[int(k)]
        else:
            area = k * marla_std * 20.0
            w = round((area / 1.8) ** 0.5, 1)
            l = round(area / w, 1)
        return w, l, "ft", f"{k:g} Kanal ({round(w*l):,} sq ft)"

    # Marla (e.g., 5 marla, 10 marla)
    m_marla = re.search(r"\b(\d+(?:\.\d+)?)\s*marla\b", text, re.IGNORECASE)
    if m_marla:
        m_val = float(m_marla.group(1))
        if int(m_val) in MARLA_ASPECT_DEFAULTS and m_val == int(m_val):
            w, l = MARLA_ASPECT_DEFAULTS[int(m_val)]
        else:
            area = m_val * marla_std
            w = round((area / 1.8) ** 0.5, 1)
            l = round(area / w, 1)
        return w, l, "ft", f"{m_val:g} Marla ({round(w*l):,} sq ft)"

    # Square yards / gaz (e.g., 120 sq yd, 240 gaz)
    m_sqyd = re.search(r"\b(\d{2,5}(?:\.\d+)?)\s*(?:sq\.?\s*yd|sqyd|yards?|gaz)\b", text, re.IGNORECASE)
    if m_sqyd:
        sqyd = float(m_sqyd.group(1))
        area = sqyd * 9.0
        w = round((area / 1.8) ** 0.5, 1)
        l = round(area / w, 1)
        return w, l, "ft", f"{sqyd:g} sq yd ({round(area):,} sq ft)"

    # Square feet (e.g., 1500 sq ft, 2000 sqft, 4500 square feet)
    m_sqft = re.search(r"\b(\d{3,6}(?:\.\d+)?)\s*(?:sq\.?\s*ft|sqft|sft|square\s*f(?:ee|oo)t)\b", text, re.IGNORECASE)
    if m_sqft:
        sqft = float(m_sqft.group(1))
        w = round((sqft / 1.8) ** 0.5, 1)
        l = round(sqft / w, 1)
        return w, l, "ft", f"{sqft:,.0f} sq ft"

    return None, None, "ft", ""


def interpret_prompt(prompt: str, current_project: Optional[Dict] = None) -> Dict:
    """Interpret a Roman Urdu or English prompt into structured project parameters."""
    text = prompt.strip()
    low = text.lower()
    updates: Dict = {}
    summary_parts: List[str] = []

    marla_std = 225.0
    if current_project and isinstance(current_project.get("plot"), dict):
        marla_std = float(current_project["plot"].get("marla_standard_sqft") or 225.0)
    if "272" in low:
        marla_std = 272.25

    # Building type
    if any(k in low for k in ["plaza", "commercial", "market", "dukan", "dukaan", "shop", "arcade", "office building"]):
        updates["building_type"] = "plaza"
        summary_parts.append("Type: Commercial Plaza")
    elif any(k in low for k in ["bungalow", "bangla", "villa", "mansion", "farmhouse"]):
        updates["building_type"] = "bungalow"
        summary_parts.append("Type: Bungalow")
    elif any(k in low for k in ["house", "ghar", "makan", "home", "residential"]):
        updates["building_type"] = "house"
        summary_parts.append("Type: House")

    # City
    for city in ["Karachi", "Lahore", "Islamabad", "Rawalpindi"]:
        if city.lower() in low:
            updates["city"] = city
            summary_parts.append(f"City: {city}")
            break

    # Plot dimensions / area
    w, l, unit, desc = _extract_plot_dimensions(text, marla_std)
    if w is not None and l is not None:
        updates["plot"] = {
            "plot_width": w,
            "plot_length": l,
            "unit": unit,
            "marla_standard_sqft": marla_std,
        }
        summary_parts.append(f"Plot: {desc}")

    # Corner plot
    if "corner" in low:
        updates.setdefault("plot", {})["corner_plot"] = True
        summary_parts.append("Corner plot")

    # Display unit preference
    if any(k in low for k in ["sq ft", "sqft", "square foot", "square feet", "sft"]):
        updates["display_unit"] = "sqft"
    elif "marla" in low:
        updates["display_unit"] = "marla"
    elif any(k in low for k in ["sq yd", "sqyd", "gaz"]):
        updates["display_unit"] = "sqyd"

    # Floors
    floors = _extract_number_before(low, ["floor", "floors", "storey", "storeys", "story", "manzil", "manzila", "level", "levels"])
    if floors is not None and 1 <= floors <= 10:
        updates["floors"] = floors
        summary_parts.append(f"Floors: {floors}")
    elif "ground +" in low or "g+" in low:
        m_g = re.search(r"(?:ground\s*\+|g\+)\s*(\d)", low)
        if m_g:
            f_cnt = int(m_g.group(1)) + 1
            updates["floors"] = f_cnt
            summary_parts.append(f"Floors: G+{m_g.group(1)} ({f_cnt})")
    elif "single story" in low or "single storey" in low:
        updates["floors"] = 1
        summary_parts.append("Floors: 1")
    elif "double story" in low or "double storey" in low:
        updates["floors"] = 2
        summary_parts.append("Floors: 2")
    elif "triple story" in low or "triple storey" in low:
        updates["floors"] = 3
        summary_parts.append("Floors: 3")

    # Basement
    if "basement" in low:
        updates["include_basement"] = True
        summary_parts.append("Basement: Yes")

    # Bedrooms / baths / kitchens / parking
    beds = _extract_number_before(low, ["bed", "beds", "bedroom", "bedrooms", "kamra", "kamre", "kamray"])
    if beds is not None:
        updates["bedrooms"] = beds
        summary_parts.append(f"Bedrooms: {beds}")

    baths = _extract_number_before(low, ["bath", "baths", "bathroom", "bathrooms", "washroom", "washrooms"])
    if baths is not None:
        updates["bathrooms"] = baths
        summary_parts.append(f"Bathrooms: {baths}")

    kitchens = _extract_number_before(low, ["kitchen", "kitchens"])
    if kitchens is not None:
        updates["kitchen"] = kitchens
        summary_parts.append(f"Kitchens: {kitchens}")

    cars = _extract_number_before(low, ["car", "cars", "car parking", "garage", "porch", "gadi", "gari"])
    if cars is not None:
        updates["car_parking"] = cars
        summary_parts.append(f"Parking: {cars} cars")
    elif any(k in low for k in ["parking", "garage", "car porch", "porch"]):
        updates["car_parking"] = 1
        summary_parts.append("Parking: 1+ car")

    # Servant room & lawn
    if any(k in low for k in ["no servant", "bina servant", "without servant"]):
        updates["servant_room"] = "no"
    elif any(k in low for k in ["servant", "mulazim", "maid"]):
        updates["servant_room"] = "yes"
        summary_parts.append("Servant Room: Yes")

    if any(k in low for k in ["lawn", "garden", "bagh"]):
        updates["has_lawn"] = True
        summary_parts.append("Lawn: Yes")

    # Plaza features
    shops = _extract_number_before(low, ["shop", "shops", "dukan", "dukaan", "dukanen", "dukanain"])
    if shops is not None:
        updates["shops_per_floor"] = shops
        summary_parts.append(f"Shops/floor: {shops}")

    offices = _extract_number_before(low, ["office", "offices", "suite", "suites", "unit", "units"])
    if offices is not None:
        updates["offices_per_floor"] = offices
        summary_parts.append(f"Offices/floor: {offices}")

    if any(k in low for k in ["apartment", "apartments", "flat", "flats"]):
        updates["plaza_upper_use"] = "apartments"
        summary_parts.append("Upper floors: Apartments")
    elif any(k in low for k in ["office", "offices"]):
        updates["plaza_upper_use"] = "offices"
        summary_parts.append("Upper floors: Offices")

    if any(k in low for k in ["no lift", "without lift", "bina lift"]):
        updates["include_lift"] = False
    elif any(k in low for k in ["lift", "elevator"]):
        updates["include_lift"] = True
        summary_parts.append("Lift: Yes")

    updates["special_requirements"] = prompt

    llm_configured = bool(os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY"))

    return {
        "engine": "smart_local_parser",
        "llm_key_configured": llm_configured,
        "updates": updates,
        "summary": " • ".join(summary_parts) if summary_parts else "Prompt received — parameters preserved.",
        "message": (
            f"Prompt samajh liya: {', '.join(summary_parts)}"
            if summary_parts
            else "Specific size ya rooms mention karein, jaise: '5 marla ghar 3 bedroom parking' ya '2500 sq ft plaza 4 floors 6 shops'."
        ),
    }

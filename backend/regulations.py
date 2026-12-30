"""Structured building regulations & feasibility checks for Pakistani cities.

Note: These are indicative concept-planning defaults based on common residential
and commercial bylaws (SBCA Karachi, LDA Lahore, CDA Islamabad, RDA Rawalpindi).
Final construction drawings must be verified against the latest official authority
bylaws and signed by a licensed architect/structural engineer.
"""

from typing import Dict, List


CITY_REGULATIONS: Dict[str, Dict] = {
    "karachi": {
        "city": "Karachi",
        "authority": "SBCA (Sindh Building Control Authority)",
        "house": {
            "small_max_sqft": 1350,
            "setbacks_small": {"front": 3.0, "rear": 3.0, "left": 0.0, "right": 0.0},
            "setbacks_medium": {"front": 5.0, "rear": 4.0, "left": 0.0, "right": 3.0},
            "setbacks_large": {"front": 8.0, "rear": 5.0, "left": 3.0, "right": 4.0},
            "max_ground_coverage": 0.75,
            "max_far": 2.2,
            "max_floors": 3,
        },
        "bungalow": {
            "setbacks": {"front": 10.0, "rear": 6.0, "left": 4.0, "right": 5.0},
            "max_ground_coverage": 0.60,
            "max_far": 1.6,
            "max_floors": 3,
        },
        "plaza": {
            "setbacks": {"front": 8.0, "rear": 5.0, "left": 0.0, "right": 0.0},
            "max_ground_coverage": 0.80,
            "max_far": 4.5,
            "max_floors": 8,
        },
    },
    "lahore": {
        "city": "Lahore",
        "authority": "LDA (Lahore Development Authority)",
        "house": {
            "small_max_sqft": 1350,
            "setbacks_small": {"front": 5.0, "rear": 5.0, "left": 0.0, "right": 0.0},
            "setbacks_medium": {"front": 5.0, "rear": 5.0, "left": 0.0, "right": 5.0},
            "setbacks_large": {"front": 10.0, "rear": 7.0, "left": 5.0, "right": 5.0},
            "max_ground_coverage": 0.70,
            "max_far": 2.0,
            "max_floors": 3,
        },
        "bungalow": {
            "setbacks": {"front": 10.0, "rear": 7.0, "left": 5.0, "right": 5.0},
            "max_ground_coverage": 0.60,
            "max_far": 1.6,
            "max_floors": 3,
        },
        "plaza": {
            "setbacks": {"front": 8.0, "rear": 5.0, "left": 0.0, "right": 0.0},
            "max_ground_coverage": 0.75,
            "max_far": 4.0,
            "max_floors": 7,
        },
    },
    "islamabad": {
        "city": "Islamabad",
        "authority": "CDA (Capital Development Authority)",
        "house": {
            "small_max_sqft": 1400,
            "setbacks_small": {"front": 5.0, "rear": 5.0, "left": 0.0, "right": 0.0},
            "setbacks_medium": {"front": 6.0, "rear": 5.0, "left": 3.0, "right": 3.0},
            "setbacks_large": {"front": 10.0, "rear": 8.0, "left": 5.0, "right": 5.0},
            "max_ground_coverage": 0.65,
            "max_far": 1.8,
            "max_floors": 3,
        },
        "bungalow": {
            "setbacks": {"front": 12.0, "rear": 8.0, "left": 5.0, "right": 5.0},
            "max_ground_coverage": 0.55,
            "max_far": 1.4,
            "max_floors": 3,
        },
        "plaza": {
            "setbacks": {"front": 10.0, "rear": 6.0, "left": 4.0, "right": 4.0},
            "max_ground_coverage": 0.70,
            "max_far": 4.0,
            "max_floors": 8,
        },
    },
    "rawalpindi": {
        "city": "Rawalpindi",
        "authority": "RDA (Rawalpindi Development Authority)",
        "house": {
            "small_max_sqft": 1350,
            "setbacks_small": {"front": 5.0, "rear": 4.0, "left": 0.0, "right": 0.0},
            "setbacks_medium": {"front": 5.0, "rear": 5.0, "left": 0.0, "right": 4.0},
            "setbacks_large": {"front": 8.0, "rear": 6.0, "left": 4.0, "right": 4.0},
            "max_ground_coverage": 0.72,
            "max_far": 2.1,
            "max_floors": 3,
        },
        "bungalow": {
            "setbacks": {"front": 10.0, "rear": 6.0, "left": 4.0, "right": 5.0},
            "max_ground_coverage": 0.60,
            "max_far": 1.6,
            "max_floors": 3,
        },
        "plaza": {
            "setbacks": {"front": 8.0, "rear": 5.0, "left": 0.0, "right": 0.0},
            "max_ground_coverage": 0.75,
            "max_far": 4.0,
            "max_floors": 7,
        },
    },
    "general": {
        "city": "General / Custom",
        "authority": "Standard Indicative Bylaws",
        "house": {
            "small_max_sqft": 1350,
            "setbacks_small": {"front": 4.0, "rear": 3.0, "left": 0.0, "right": 0.0},
            "setbacks_medium": {"front": 5.0, "rear": 4.0, "left": 0.0, "right": 3.0},
            "setbacks_large": {"front": 8.0, "rear": 5.0, "left": 3.0, "right": 4.0},
            "max_ground_coverage": 0.75,
            "max_far": 2.2,
            "max_floors": 3,
        },
        "bungalow": {
            "setbacks": {"front": 10.0, "rear": 6.0, "left": 4.0, "right": 5.0},
            "max_ground_coverage": 0.60,
            "max_far": 1.6,
            "max_floors": 3,
        },
        "plaza": {
            "setbacks": {"front": 8.0, "rear": 5.0, "left": 0.0, "right": 0.0},
            "max_ground_coverage": 0.78,
            "max_far": 4.2,
            "max_floors": 8,
        },
    },
}


def normalize_building_type(building_type: str) -> str:
    b = (building_type or "house").strip().lower()
    if b in {"plaza", "commercial", "commercial plaza", "shop", "market", "office"}:
        return "plaza"
    if b in {"bungalow", "villa", "mansion", "farmhouse"}:
        return "bungalow"
    return "house"


def get_regulations(
    city: str,
    building_type: str,
    plot_width_ft: float,
    plot_length_ft: float,
    corner_plot: bool = False,
) -> Dict:
    city_key = (city or "karachi").strip().lower()
    reg_city = CITY_REGULATIONS.get(city_key, CITY_REGULATIONS["general"])
    btype = normalize_building_type(building_type)
    area_sqft = plot_width_ft * plot_length_ft

    spec = reg_city[btype]
    if btype == "house":
        if area_sqft <= spec["small_max_sqft"] or plot_width_ft <= 27:
            setbacks = dict(spec["setbacks_small"])
            size_class = "compact"
        elif area_sqft <= 2750:
            setbacks = dict(spec["setbacks_medium"])
            size_class = "medium"
        else:
            setbacks = dict(spec["setbacks_large"])
            size_class = "large"
    else:
        setbacks = dict(spec["setbacks"])
        size_class = btype

    # Ensure setbacks leave a sensible buildable envelope even on tiny custom plots
    if plot_width_ft < 20:
        setbacks["left"] = 0.0
        setbacks["right"] = 0.0
    if plot_length_ft < 30:
        setbacks["front"] = min(setbacks["front"], 2.0)
        setbacks["rear"] = min(setbacks["rear"], 2.0)

    if corner_plot and setbacks["left"] == 0.0 and plot_width_ft >= 28:
        setbacks["left"] = 2.0

    build_w = max(8.0, plot_width_ft - setbacks["left"] - setbacks["right"])
    build_l = max(12.0, plot_length_ft - setbacks["front"] - setbacks["rear"])

    return {
        "city": reg_city["city"],
        "authority": reg_city["authority"],
        "building_type": btype,
        "size_class": size_class,
        "setbacks_ft": setbacks,
        "buildable_origin_ft": {"x": setbacks["left"], "y": setbacks["front"]},
        "buildable_width_ft": round(build_w, 2),
        "buildable_length_ft": round(build_l, 2),
        "buildable_area_sqft": round(build_w * build_l, 2),
        "max_ground_coverage_pct": round(spec["max_ground_coverage"] * 100, 1),
        "max_allowed_ground_sqft": round(area_sqft * spec["max_ground_coverage"], 2),
        "max_far": spec["max_far"],
        "max_allowed_total_sqft": round(area_sqft * spec["max_far"], 2),
        "max_recommended_floors": spec["max_floors"],
        "disclaimer": (
            "Indicative concept-planning defaults. Verify against current "
            f"{reg_city['authority']} bylaws before submission."
        ),
    }


def evaluate_feasibility(
    plot_area_sqft: float,
    ground_covered_sqft: float,
    total_covered_sqft: float,
    floors: int,
    regulations: Dict,
    validation_errors: List[str],
) -> Dict:
    coverage_pct = (ground_covered_sqft / plot_area_sqft * 100.0) if plot_area_sqft > 0 else 0.0
    far_used = (total_covered_sqft / plot_area_sqft) if plot_area_sqft > 0 else 0.0

    checks = []
    warnings = []

    cov_ok = coverage_pct <= regulations["max_ground_coverage_pct"] + 1.5
    checks.append({
        "rule": "Ground Coverage",
        "status": "pass" if cov_ok else "warn",
        "actual": f"{coverage_pct:.1f}%",
        "limit": f"≤ {regulations['max_ground_coverage_pct']:.0f}%",
    })
    if not cov_ok:
        warnings.append(
            f"Ground coverage ({coverage_pct:.1f}%) exceeds indicative limit "
            f"({regulations['max_ground_coverage_pct']:.0f}%). Increase setbacks or reduce footprint."
        )

    far_ok = far_used <= regulations["max_far"] + 0.05
    checks.append({
        "rule": "Floor Area Ratio (FAR)",
        "status": "pass" if far_ok else "warn",
        "actual": f"{far_used:.2f}",
        "limit": f"≤ {regulations['max_far']:.2f}",
    })
    if not far_ok:
        warnings.append(
            f"FAR ({far_used:.2f}) exceeds indicative {regulations['city']} limit ({regulations['max_far']:.2f})."
        )

    floors_ok = floors <= regulations["max_recommended_floors"]
    checks.append({
        "rule": "Storey Count",
        "status": "pass" if floors_ok else "warn",
        "actual": f"{floors} floors",
        "limit": f"≤ {regulations['max_recommended_floors']} floors",
    })
    if not floors_ok:
        warnings.append(
            f"{floors} floors may require special approval / structuralNOC under {regulations['authority']}."
        )

    geom_ok = len(validation_errors) == 0
    checks.append({
        "rule": "Geometry Check",
        "status": "pass" if geom_ok else "fail",
        "actual": "Valid" if geom_ok else f"{len(validation_errors)} err",
        "limit": "0 overlaps",
    })

    overall = "compliant"
    if not geom_ok:
        overall = "needs_fix"
    elif warnings:
        overall = "review_required"

    return {
        "overall_status": overall,
        "ground_coverage_pct": round(coverage_pct, 1),
        "far_used": round(far_used, 2),
        "checks": checks,
        "warnings": warnings,
        "geometry_errors": validation_errors,
    }

"""Unified planning engine combining units, regulations, geometry, and feasibility."""

from typing import Dict

from geometry_engine import generate_floors_geometry
from regulations import evaluate_feasibility, get_regulations, normalize_building_type
from units import area_breakdown, normalize_marla_sqft, to_feet


def build_complete_plan(project) -> Dict:
    marla_std = normalize_marla_sqft(project.plot.marla_standard_sqft)
    plot_w_ft = to_feet(project.plot.plot_width, project.plot.unit)
    plot_l_ft = to_feet(project.plot.plot_length, project.plot.unit)
    plot_area_sqft = plot_w_ft * plot_l_ft
    plot_perimeter_ft = 2.0 * (plot_w_ft + plot_l_ft)
    plot_aspect_ratio = max(plot_w_ft, plot_l_ft) / min(plot_w_ft, plot_l_ft)
    btype = normalize_building_type(project.building_type)

    regulations = get_regulations(
        city=project.city,
        building_type=btype,
        plot_width_ft=plot_w_ft,
        plot_length_ft=plot_l_ft,
        corner_plot=bool(project.plot.corner_plot),
    )

    floors_data, validation_errors = generate_floors_geometry(project, plot_w_ft, plot_l_ft, regulations)

    # Compute ground & total covered areas
    ground_floor_data = next((f for f in floors_data if f["floor_number"] == 1), floors_data[0])
    ground_covered_sqft = ground_floor_data["covered_area_sqft"]
    total_covered_sqft = sum(f["covered_area_sqft"] for f in floors_data)

    feasibility = evaluate_feasibility(
        plot_area_sqft=plot_area_sqft,
        ground_covered_sqft=ground_covered_sqft,
        total_covered_sqft=total_covered_sqft,
        floors=project.floors,
        regulations=regulations,
        validation_errors=validation_errors,
    )

    # Room counts summary
    room_counts: Dict[str, int] = {}
    for fl in floors_data:
        for rm in fl["rooms"]:
            if rm["zone"] != "open":
                cat = rm["category"]
                room_counts[cat] = room_counts.get(cat, 0) + 1

    # Backward-compatible floor space lists
    ground_spaces = [
        {"space": rm["name"], "quantity": 1, "area_sqft": rm["area_sqft"], "area_marla": rm["area_marla"]}
        for rm in ground_floor_data["rooms"]
        if rm["zone"] != "open"
    ]
    upper_floors_compat = [
        {
            "floor": fl["floor_number"],
            "label": fl["label"],
            "spaces": [
                {"space": rm["name"], "quantity": 1, "area_sqft": rm["area_sqft"], "area_marla": rm["area_marla"]}
                for rm in fl["rooms"]
                if rm["zone"] != "open"
            ],
        }
        for fl in floors_data
        if fl["floor_number"] >= 2
    ]

    plot_areas = area_breakdown(plot_area_sqft, marla_std)

    return {
        "project_name": project.project_name or "Untitled Building Plan",
        "city": regulations["city"],
        "building_type": btype,
        "display_unit": project.display_unit,
        "plot": {
            "input_width": project.plot.plot_width,
            "input_length": project.plot.plot_length,
            "input_unit": project.plot.unit,
            "width_ft": round(plot_w_ft, 2),
            "length_ft": round(plot_l_ft, 2),
            "perimeter_ft": round(plot_perimeter_ft, 2),
            "aspect_ratio": round(plot_aspect_ratio, 2),
            "road_side": project.plot.road_side,
            "corner_plot": bool(project.plot.corner_plot),
            "marla_standard_sqft": marla_std,
            "areas": plot_areas,
        },
        "regulations": regulations,
        "feasibility": feasibility,
        "summary": {
            "floors": project.floors,
            "total_levels_including_basement": len(floors_data),
            "ground_covered_sqft": round(ground_covered_sqft, 2),
            "ground_covered_marla": round(ground_covered_sqft / marla_std, 2),
            "total_covered_sqft": round(total_covered_sqft, 2),
            "total_covered_marla": round(total_covered_sqft / marla_std, 2),
            "total_covered_sqyd": round(total_covered_sqft / 9.0, 2),
            "open_area_ground_sqft": round(max(0.0, plot_area_sqft - ground_covered_sqft), 2),
            "room_counts": room_counts,
        },
        "plan": {
            "planning_type": "parametric_2d_cad",
            "plot_width": round(plot_w_ft, 2),
            "plot_length": round(plot_l_ft, 2),
            "plot_area": round(plot_area_sqft, 2),
            "plot_area_marla": plot_areas["marla"],
            "plot_aspect_ratio": round(plot_aspect_ratio, 2),
            "plot_perimeter": round(plot_perimeter_ft, 2),
            "ground_floor": {
                "floor": 1,
                "spaces": ground_spaces,
            },
            "upper_floors": upper_floors_compat,
            "floors_data": floors_data,
            "special_requirements": project.special_requirements,
        },
        "message": f"Optimized {btype} blueprint generated ({plot_areas['sqft']:,.0f} sq ft / {plot_areas['marla']:.2f} Marla).",
    }


def generate_basic_plan(project) -> Dict:
    """Backward-compatible wrapper returning the inner `plan` dict."""
    return build_complete_plan(project)["plan"]

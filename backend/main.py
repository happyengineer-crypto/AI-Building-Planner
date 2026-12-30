"""AI Building Planner FastAPI backend + static SaaS frontend server."""

import io
import re
from pathlib import Path
from typing import Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from dxf_generator import generate_dxf_bytes
from models import DXFExportRequest, PlotRequest, ProjectRequest, PromptRequest, QuestionRequest
from planning_engine import build_complete_plan
from prompt_parser import interpret_prompt
from question_engine import get_all_questions, get_next_question
from regulations import CITY_REGULATIONS, get_regulations
from units import area_breakdown, normalize_marla_sqft, to_feet


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="AI Building Planner",
    description="AI-powered architectural planning SaaS backend with AutoCAD DXF export for houses, bungalows, and plazas.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


PLOT_PRESETS = [
    {"id": "h_3m", "label": "3 Marla House", "group": "house", "width_ft": 20, "length_ft": 33.75, "floors": 2, "bedrooms": 2, "bathrooms": 2, "car_parking": 0, "kitchen": 1},
    {"id": "h_5m", "label": "5 Marla House", "group": "house", "width_ft": 25, "length_ft": 45, "floors": 2, "bedrooms": 3, "bathrooms": 3, "car_parking": 1, "kitchen": 2},
    {"id": "h_7m", "label": "7 Marla House", "group": "house", "width_ft": 30, "length_ft": 52.5, "floors": 2, "bedrooms": 4, "bathrooms": 4, "car_parking": 1, "kitchen": 2},
    {"id": "h_10m", "label": "10 Marla House", "group": "house", "width_ft": 35, "length_ft": 65, "floors": 2, "bedrooms": 4, "bathrooms": 5, "car_parking": 2, "kitchen": 2},
    {"id": "h_120yd", "label": "120 sq yd (1,080 sq ft)", "group": "house", "width_ft": 24, "length_ft": 45, "floors": 2, "bedrooms": 3, "bathrooms": 3, "car_parking": 1, "kitchen": 1},
    {"id": "b_1k", "label": "1 Kanal Bungalow", "group": "bungalow", "width_ft": 50, "length_ft": 90, "floors": 2, "bedrooms": 5, "bathrooms": 6, "car_parking": 3, "kitchen": 2, "has_lawn": True, "servant_room": "yes"},
    {"id": "b_2k", "label": "2 Kanal Grand Villa", "group": "bungalow", "width_ft": 75, "length_ft": 120, "floors": 2, "bedrooms": 6, "bathrooms": 7, "car_parking": 4, "kitchen": 2, "has_lawn": True, "servant_room": "yes"},
    {"id": "b_240yd", "label": "240 sq yd Bungalow", "group": "bungalow", "width_ft": 36, "length_ft": 60, "floors": 2, "bedrooms": 4, "bathrooms": 4, "car_parking": 2, "kitchen": 2, "has_lawn": True},
    {"id": "p_4m", "label": "4 Marla Mini Plaza (900 sq ft)", "group": "plaza", "width_ft": 25, "length_ft": 36, "floors": 3, "shops_per_floor": 4, "offices_per_floor": 4, "plaza_upper_use": "offices", "include_lift": False},
    {"id": "p_10m", "label": "10 Marla Commercial Plaza", "group": "plaza", "width_ft": 40, "length_ft": 56.25, "floors": 4, "shops_per_floor": 6, "offices_per_floor": 6, "plaza_upper_use": "offices", "include_lift": True, "include_basement": True},
    {"id": "p_5000", "label": "5,000 sq ft Corner Plaza", "group": "plaza", "width_ft": 50, "length_ft": 100, "floors": 5, "shops_per_floor": 8, "offices_per_floor": 6, "plaza_upper_use": "apartments", "include_lift": True, "include_basement": True},
]


@app.get("/api/info")
def api_info():
    return {
        "project": "AI Building Planner",
        "status": "running",
        "version": "1.0.0",
        "capabilities": [
            "house_bungalow_plaza_layouts",
            "sqft_marla_sqyd_kanal_units",
            "city_bylaw_feasibility",
            "layered_autocad_dxf_export",
            "roman_urdu_english_prompt_parser",
        ],
    }


@app.get("/health")
def health():
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/api/presets")
def get_presets():
    return {
        "presets": PLOT_PRESETS,
        "cities": [
            {"id": k, "name": v["city"], "authority": v["authority"]}
            for k, v in CITY_REGULATIONS.items()
        ],
        "area_units": [
            {"id": "sqft", "label": "Square Feet (sq ft)"},
            {"id": "marla", "label": "Marla"},
            {"id": "sqyd", "label": "Square Yards (sq yd / Gaz)"},
            {"id": "sqm", "label": "Square Meters (sq m)"},
            {"id": "kanal", "label": "Kanal"},
        ],
        "marla_standards": [
            {"value": 225, "label": "225 sq ft / Marla (LDA / Standard)"},
            {"value": 272.25, "label": "272.25 sq ft / Marla (Traditional)"},
        ],
    }


@app.post("/plot/analyze")
def analyze_plot(plot: PlotRequest, city: str = "Karachi", building_type: str = "house"):
    w_ft = to_feet(plot.plot_width, plot.unit)
    l_ft = to_feet(plot.plot_length, plot.unit)
    area_sqft = w_ft * l_ft
    marla_std = normalize_marla_sqft(plot.marla_standard_sqft)
    areas = area_breakdown(area_sqft, marla_std)
    regs = get_regulations(city, building_type, w_ft, l_ft, plot.corner_plot)

    return {
        "width": plot.plot_width,
        "length": plot.plot_length,
        "unit": plot.unit,
        "width_ft": round(w_ft, 2),
        "length_ft": round(l_ft, 2),
        "area": round(plot.plot_width * plot.plot_length, 2),
        "area_sqft": areas["sqft"],
        "area_marla": areas["marla"],
        "area_sqyd": areas["sqyd"],
        "areas": areas,
        "perimeter_ft": round(2 * (w_ft + l_ft), 2),
        "aspect_ratio": round(max(w_ft, l_ft) / min(w_ft, l_ft), 2),
        "regulations": regs,
        "message": "Plot analyzed successfully.",
    }


@app.post("/requirements/next-question")
def next_question(request: QuestionRequest):
    question = get_next_question(request.answers, request.building_type)
    return {"next_question": question}


@app.get("/requirements/questions")
def all_questions(building_type: str = "house"):
    return {"questions": get_all_questions(building_type)}


@app.post("/ai/interpret-prompt")
def ai_interpret_prompt(request: PromptRequest):
    return interpret_prompt(request.prompt, request.current_project)


@app.post("/project/analyze")
def analyze_project(project: ProjectRequest):
    result = build_complete_plan(project)
    # Include backward-compatible top-level keys alongside structured payload
    return {
        **result,
        "plot_width": project.plot.plot_width,
        "plot_length": project.plot.plot_length,
        "plot_unit": project.plot.unit,
        "plot_area": result["plot"]["areas"]["sqft"],
        "plot_area_marla": result["plot"]["areas"]["marla"],
        "floors": project.floors,
        "bedrooms": project.bedrooms,
        "bathrooms": project.bathrooms,
        "car_parking": project.car_parking,
        "kitchen": project.kitchen,
        "servant_room": project.servant_room,
        "special_requirements": project.special_requirements,
    }


@app.post("/project/generate")
def generate_project(project: ProjectRequest):
    return build_complete_plan(project)


@app.post("/project/export/dxf")
def export_dxf(req: DXFExportRequest):
    payload = build_complete_plan(req.project)
    dxf_bytes = generate_dxf_bytes(
        payload,
        floor_number=req.floor_number,
        include_furniture=req.include_furniture,
        include_dimensions=req.include_dimensions,
        include_setbacks=req.include_setbacks,
        include_grid=req.include_grid,
    )
    raw_name = req.project.project_name or f"{payload['building_type']}_plan"
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw_name).strip("_") or "building_plan"
    suffix = f"_floor_{req.floor_number}" if req.floor_number is not None else "_all_floors"
    filename = f"{safe_name}{suffix}.dxf"

    return StreamingResponse(
        io.BytesIO(dxf_bytes),
        media_type="application/dxf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    def serve_index():
        return FileResponse(str(FRONTEND_DIR / "index.html"))
else:
    @app.get("/")
    def root_fallback():
        return {"project": "AI Building Planner", "status": "running", "version": "1.0.0"}

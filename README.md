# AI Building Planner

AI-powered architectural planning SaaS workbench that turns requirements and natural-language prompts (English / Roman Urdu) into optimized **2D floor plans** and **AutoCAD-ready `.dxf` drawings** for **Houses**, **Bungalows**, and **Commercial Plazas** — supporting **sq ft**, **Marla** (`225` and `272.25` sq ft/Marla), **sq yd (Gaz)**, **m²**, and **Kanal** units.

## Features

- **3 Building Modes**
  - **House** (3, 5, 7, 10 Marla, 120 sq yd & custom sizes): Car porch, drawing room, stair lobby, TV lounge, kitchen, bedrooms, attached baths, servant room, front/rear setbacks.
  - **Bungalow / Villa** (1 Kanal, 2 Kanal, 240 sq yd & custom sizes): Front & rear garden lawns, driveway, covered car porch, grand foyer, formal drawing & dining, family lounge, master suites with attached baths, study, servant quarter.
  - **Commercial Plaza** (4 Marla mini plaza, 10 Marla, 5,000 sq ft corner plaza & custom sizes): Optional basement parking with structural column grid, ground-floor shops & arcade corridor, elevator + staircase core, upper-floor offices / apartments / retail.
- **Units Supported Everywhere**
  - Linear plot input: **`ft`**, **`m`**, **`yd / gaz`**
  - Area display & DXF title block: **`sq ft`**, **`Marla`** (`225` or `272.25` sq ft/Marla), **`sq yd (Gaz)`**, **`m²`**, **`Kanal`**
- **City Building Regulations & Feasibility**
  - Indicative rules for **Karachi (SBCA)**, **Lahore (LDA)**, **Islamabad (CDA)**, **Rawalpindi (RDA)**, and **General/Custom** — setbacks, ground coverage, FAR, storey check, and geometry overlap validation.
- **Real AutoCAD `.DXF` Export**
  - Layered ASCII DXF (`AC1009` / R12) compatible with AutoCAD 2000–2026, AutoCAD LT, DraftSight, LibreCAD, QCAD, FreeCAD, Autodesk Viewer, and `ezdxf`.
  - Layers: `PLOT_BOUNDARY`, `SETBACKS` (dashed), `WALLS` (double-line), `COLUMNS`, `DOORS` (swing arcs / shutters), `WINDOWS`, `STAIRS` / `LIFT`, `FURNITURE`, `DIMENSIONS`, `TEXT`, and `TITLE_BLOCK`.
  - Export **all floors side-by-side** or the **active floor only**.
- **Interactive CAD Web App**
  - Natural-language **AI Prompt Bar** (English & Roman Urdu, works out of the box with zero API keys).
  - Guided **AI Q&A Interview** modal (`/requirements/next-question`).
  - Live **pan & zoom SVG viewer**, **Drafting Paper / Blueprint Blue** theme toggle, layer toggles, room hover inspection, click-to-highlight room schedule, **SVG / Print export**, and browser **Saved Plans**.

## Quick Start

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Open `http://localhost:8000` in your browser.

## Free Hosting (No Credit Card Required)

### Option 1: Vercel Hobby (Recommended — Fastest, No Card)

This repo includes root [`app.py`](app.py) and lightweight [`requirements.txt`](requirements.txt) for Vercel's native FastAPI runtime:

1. Go to [vercel.com](https://vercel.com) and sign in with **GitHub**.
2. Click **Add New → Project** and import **`happyengineer-crypto/AI-Building-Planner`**.
3. Keep all defaults (Vercel auto-detects **FastAPI**) and click **Deploy**.
4. You get a live HTTPS link (`https://ai-building-planner.vercel.app`) that auto-updates on every push to `main`.

### Option 2: Render.com Blueprint / Docker

This repo also includes [`render.yaml`](render.yaml) and [`Dockerfile`](Dockerfile):

1. Go to [render.com](https://render.com) and sign in with **GitHub**.
2. Click **New + → Blueprint** and select **`happyengineer-crypto/AI-Building-Planner`**.
3. Click **Apply** — Render installs `backend/requirements.txt` and gives you a live HTTPS URL.

*(For a permanent free database later, pair with **Supabase** or **Neon** free Postgres.)*

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/presets` | Plot presets, cities, area units, Marla standards |
| `POST` | `/plot/analyze` | Plot area (`sq ft`, `Marla`, `sq yd`, `Kanal`), perimeter, setbacks |
| `POST` | `/requirements/next-question` | Adaptive Roman Urdu/English requirement interview |
| `POST` | `/ai/interpret-prompt` | Parse prompt into structured project settings |
| `POST` | `/project/generate` | Generate full 2D geometry, feasibility checks & schedule |
| `POST` | `/project/analyze` | Backward-compatible analysis + full blueprint payload |
| `POST` | `/project/export/dxf` | Stream downloadable AutoCAD `.dxf` file |

## Architecture

```text
AI-Building-Planner/
├── backend/
│   ├── main.py              # FastAPI app + static frontend serving
│   ├── models.py            # Pydantic request/geometry models
│   ├── units.py             # ft / m / sq ft / Marla / sq yd / Kanal conversions
│   ├── regulations.py       # City bylaws (SBCA, LDA, CDA, RDA) & feasibility checks
│   ├── question_engine.py   # Adaptive requirement interview
│   ├── prompt_parser.py     # Roman Urdu + English NLP parser (+ optional LLM hook)
│   ├── geometry_engine.py   # Parametric 2D layout & overlap validator
│   ├── dxf_generator.py     # Layered AutoCAD DXF generator
│   └── planning_engine.py   # Unified planning pipeline
├── frontend/
│   ├── index.html           # SaaS CAD workbench UI
│   ├── styles.css           # Daylight studio + Blueprint design system
│   └── app.js               # Interactive SVG CAD renderer & exports
└── tests/
    └── test_planner.py      # Unit tests for units, parser, geometry, and DXF
```

## Important Disclaimer

All generated floor plans and city bylaw values are **indicative concept-planning drafts**. Final drawings for construction or authority approval (SBCA / LDA / CDA / RDA) must be verified and stamped by a licensed architect and structural engineer.

"""Comprehensive unit tests for AI Building Planner backend & DXF generator."""

import sys
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from dxf_generator import LAYERS, generate_dxf_bytes
from models import PlotRequest, ProjectRequest
from planning_engine import build_complete_plan
from prompt_parser import interpret_prompt
from question_engine import get_next_question
from units import area_breakdown, to_feet


def verify_dxf_structure(dxf_bytes: bytes):
    text = dxf_bytes.decode("utf-8")
    lines = text.splitlines()
    assert len(lines) % 2 == 0, f"DXF must have even number of lines (got {len(lines)})"
    pairs = [(int(lines[i].strip()), lines[i + 1].strip()) for i in range(0, len(lines), 2)]
    assert pairs[0] == (0, "SECTION"), "DXF must start with SECTION"
    assert pairs[-1] == (0, "EOF"), "DXF must end with EOF"

    # Check required sections
    section_names = [pairs[i + 1][1] for i in range(len(pairs) - 1) if pairs[i] == (0, "SECTION")]
    for req in ("HEADER", "TABLES", "ENTITIES"):
        assert req in section_names, f"Missing DXF section: {req}"

    # Check layers defined
    layer_names = {pairs[i + 1][1] for i in range(len(pairs) - 1) if pairs[i] == (0, "LAYER") and pairs[i + 1][0] == 2}
    for name, _, _ in LAYERS:
        assert name in layer_names, f"Missing DXF layer: {name}"

    # Verify numeric coordinate codes parse cleanly
    float_codes = {10, 20, 30, 11, 21, 31, 40, 50, 51}
    entity_types = set()
    for code, val in pairs:
        if code in float_codes:
            float(val)
        if code == 0 and val in {"LINE", "ARC", "CIRCLE", "TEXT"}:
            entity_types.add(val)

    for et in ("LINE", "ARC", "TEXT"):
        assert et in entity_types, f"Expected entity {et} in DXF"


class TestPlanner(unittest.TestCase):
    def test_unit_conversions(self):
        self.assertAlmostEqual(to_feet(10, "m"), 32.8084, places=3)
        self.assertAlmostEqual(to_feet(20, "yd"), 60.0, places=3)
        a225 = area_breakdown(1125.0, 225.0)
        self.assertEqual(a225["sqft"], 1125.0)
        self.assertEqual(a225["marla"], 5.0)
        self.assertEqual(a225["sqyd"], 125.0)
        a272 = area_breakdown(2722.5, 272.25)
        self.assertEqual(a272["marla"], 10.0)

    def test_question_engine_zero_answer_not_skipped(self):
        answers = {
            "city": "Karachi",
            "building_type": "house",
            "floors": 2,
            "bedrooms": 0,  # Must be accepted as answered!
            "bathrooms": 2,
            "car_parking": 0,  # Must be accepted as answered!
        }
        nxt = get_next_question(answers)
        self.assertEqual(nxt["key"], "kitchen")

    def test_question_engine_plaza_flow(self):
        answers = {"city": "Lahore", "building_type": "plaza", "floors": 4}
        nxt = get_next_question(answers)
        self.assertEqual(nxt["key"], "shops_per_floor")

    def test_prompt_parser_roman_urdu_and_sqft(self):
        res1 = interpret_prompt("5 marla ghar 2 floor 3 bedroom parking chahiye Lahore")
        self.assertEqual(res1["updates"]["building_type"], "house")
        self.assertEqual(res1["updates"]["city"], "Lahore")
        self.assertEqual(res1["updates"]["floors"], 2)
        self.assertEqual(res1["updates"]["bedrooms"], 3)
        self.assertEqual(res1["updates"]["car_parking"], 1)

        res2 = interpret_prompt("2500 sq ft commercial plaza 4 floors 6 shops basement lift")
        self.assertEqual(res2["updates"]["building_type"], "plaza")
        self.assertEqual(res2["updates"]["floors"], 4)
        self.assertEqual(res2["updates"]["shops_per_floor"], 6)
        self.assertTrue(res2["updates"]["include_basement"])
        self.assertTrue(res2["updates"]["include_lift"])
        self.assertEqual(res2["updates"]["display_unit"], "sqft")

    def test_house_geometry_and_dxf(self):
        proj = ProjectRequest(
            project_name="5 Marla Modern House",
            city="Lahore",
            building_type="house",
            plot=PlotRequest(plot_width=25, plot_length=45, unit="ft"),
            floors=2,
            bedrooms=3,
            bathrooms=3,
            car_parking=1,
            kitchen=2,
        )
        result = build_complete_plan(proj)
        self.assertEqual(result["feasibility"]["geometry_errors"], [])
        self.assertEqual(result["plot"]["areas"]["marla"], 5.0)
        self.assertEqual(result["plot"]["areas"]["sqft"], 1125.0)
        self.assertEqual(len(result["plan"]["floors_data"]), 2)

        dxf = generate_dxf_bytes(result)
        verify_dxf_structure(dxf)

    def test_bungalow_geometry_and_dxf(self):
        proj = ProjectRequest(
            project_name="1 Kanal Bungalow",
            city="Islamabad",
            building_type="bungalow",
            plot=PlotRequest(plot_width=50, plot_length=90, unit="ft"),
            floors=2,
            bedrooms=5,
            bathrooms=6,
            car_parking=3,
            kitchen=2,
            servant_room="yes",
            has_lawn=True,
        )
        result = build_complete_plan(proj)
        self.assertEqual(result["feasibility"]["geometry_errors"], [])
        self.assertEqual(result["plot"]["areas"]["sqft"], 4500.0)
        self.assertEqual(result["plot"]["areas"]["kanal"], 1.0)
        dxf = generate_dxf_bytes(result)
        verify_dxf_structure(dxf)

    def test_plaza_geometry_and_dxf(self):
        proj = ProjectRequest(
            project_name="Karachi Commercial Plaza",
            city="Karachi",
            building_type="plaza",
            plot=PlotRequest(plot_width=40, plot_length=60, unit="ft"),
            floors=4,
            include_basement=True,
            shops_per_floor=6,
            offices_per_floor=6,
            plaza_upper_use="offices",
            include_lift=True,
        )
        result = build_complete_plan(proj)
        self.assertEqual(result["feasibility"]["geometry_errors"], [])
        self.assertEqual(len(result["plan"]["floors_data"]), 5)  # basement + 4 floors
        self.assertEqual(result["plot"]["areas"]["sqft"], 2400.0)
        dxf_all = generate_dxf_bytes(result)
        verify_dxf_structure(dxf_all)
        dxf_g = generate_dxf_bytes(result, floor_number=1)
        verify_dxf_structure(dxf_g)

    def test_small_compact_plot_no_overlaps(self):
        proj = ProjectRequest(
            city="Karachi",
            building_type="house",
            plot=PlotRequest(plot_width=18, plot_length=30, unit="ft"),
            floors=1,
            bedrooms=1,
            bathrooms=1,
            car_parking=0,
            kitchen=1,
        )
        result = build_complete_plan(proj)
        self.assertEqual(result["feasibility"]["geometry_errors"], [])
        dxf = generate_dxf_bytes(result)
        verify_dxf_structure(dxf)


if __name__ == "__main__":
    unittest.main(verbosity=2)

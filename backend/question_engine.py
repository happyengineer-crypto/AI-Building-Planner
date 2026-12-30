"""Adaptive requirement interview engine for Houses, Bungalows, and Commercial Plazas.

Fixes the earlier bug where numeric value `0` was treated as unanswered.
"""

from typing import Dict, List, Optional


COMMON_QUESTIONS = [
    {
        "key": "city",
        "question": "Aap kis city mein building banana chahte hain? (Karachi, Lahore, Islamabad, Rawalpindi)",
        "type": "select",
        "options": ["Karachi", "Lahore", "Islamabad", "Rawalpindi", "General"],
        "required": True,
    },
    {
        "key": "building_type",
        "question": "Building type kya hy? House, Bungalow, ya Commercial Plaza?",
        "type": "select",
        "options": ["house", "bungalow", "plaza"],
        "required": True,
    },
    {
        "key": "floors",
        "question": "Aap kitne floors banana chahte hain?",
        "type": "number",
        "required": True,
    },
]

RESIDENTIAL_QUESTIONS = [
    {
        "key": "bedrooms",
        "question": "Total kitne bedrooms chahiye? (ground + upper floors)",
        "type": "number",
        "required": False,
    },
    {
        "key": "bathrooms",
        "question": "Total kitne bathrooms chahiye?",
        "type": "number",
        "required": False,
    },
    {
        "key": "car_parking",
        "question": "Kitni cars ki parking / porch chahiye?",
        "type": "number",
        "required": False,
    },
    {
        "key": "kitchen",
        "question": "Kitni kitchens chahiye?",
        "type": "number",
        "required": False,
    },
    {
        "key": "servant_room",
        "question": "Kya servant room chahiye? (yes / no)",
        "type": "text",
        "required": False,
    },
    {
        "key": "special_requirements",
        "question": "Koi special requirement? (e.g., front lawn, double-height lobby, store, terrace)",
        "type": "text",
        "required": False,
    },
]

PLAZA_QUESTIONS = [
    {
        "key": "shops_per_floor",
        "question": "Ground floor par kitni commercial shops chahiye?",
        "type": "number",
        "required": False,
    },
    {
        "key": "plaza_upper_use",
        "question": "Upper floors ka use kya hoga? (offices, apartments, ya shops)",
        "type": "select",
        "options": ["offices", "apartments", "shops"],
        "required": False,
    },
    {
        "key": "offices_per_floor",
        "question": "Har upper floor par kitne offices/units chahiye?",
        "type": "number",
        "required": False,
    },
    {
        "key": "car_parking",
        "question": "Kitni cars ki parking space rakhni hy?",
        "type": "number",
        "required": False,
    },
    {
        "key": "include_lift",
        "question": "Kya elevator / lift core add karni hy? (yes / no)",
        "type": "select",
        "options": ["yes", "no"],
        "required": False,
    },
    {
        "key": "special_requirements",
        "question": "Koi special requirement? (e.g., basement parking, corner arcade, prayer room)",
        "type": "text",
        "required": False,
    },
]


def _is_answered(answers: Dict, key: str) -> bool:
    if key not in answers:
        return False
    val = answers[key]
    if val is None:
        return False
    if isinstance(val, str) and val.strip() == "":
        return False
    return True


def _questions_for(building_type: Optional[str]) -> List[Dict]:
    btype = (building_type or "house").strip().lower()
    if btype in {"plaza", "commercial", "commercial plaza"}:
        return COMMON_QUESTIONS + PLAZA_QUESTIONS
    return COMMON_QUESTIONS + RESIDENTIAL_QUESTIONS


def get_next_question(answers: Dict, building_type: Optional[str] = None) -> Dict:
    """Return the first unanswered required question, then optional questions."""
    effective_type = building_type or answers.get("building_type")
    questions = _questions_for(effective_type)

    for q in questions:
        if q["required"] and not _is_answered(answers, q["key"]):
            return q

    for q in questions:
        if not _is_answered(answers, q["key"]):
            return q

    return {
        "key": None,
        "question": "Requirements complete! Ab aap AI map aur AutoCAD DXF generate kar sakte hain.",
        "type": "complete",
        "required": False,
    }


def get_all_questions(building_type: Optional[str] = None) -> List[Dict]:
    return _questions_for(building_type)

"""Unit conversion helpers supporting ft, m, sq ft, sq yd (gaz), Marla, and Kanal."""

from typing import Dict

FT_PER_METER = 3.280839895
SQFT_PER_SQM = FT_PER_METER * FT_PER_METER
SQFT_PER_SQYD = 9.0

# In Pakistan, 1 Marla is commonly 225 sq ft (Lahore/LDA/modern housing societies)
# or 272.25 sq ft (traditional revenue / 30.25 sq yd). Users can pick either.
MARLA_STANDARDS = {
    225: 225.0,
    272.25: 272.25,
}


def to_feet(value: float, unit: str) -> float:
    """Convert a linear measurement to feet."""
    u = (unit or "ft").strip().lower()
    if u in {"ft", "feet", "foot", "'"}:
        return float(value)
    if u in {"m", "meter", "meters", "metre", "metres"}:
        return float(value) * FT_PER_METER
    if u in {"yd", "yard", "yards", "gaz"}:
        return float(value) * 3.0
    if u in {"in", "inch", "inches", '"'}:
        return float(value) / 12.0
    return float(value)


def normalize_marla_sqft(marla_sqft: float = 225.0) -> float:
    """Snap Marla standard to either 225 or 272.25 sq ft (defaults to 225)."""
    try:
        val = float(marla_sqft)
    except (TypeError, ValueError):
        return 225.0
    return 272.25 if abs(val - 272.25) < 10 else 225.0


def area_breakdown(area_sqft: float, marla_sqft: float = 225.0) -> Dict[str, float]:
    """Return plot or floor area in sq ft, sq yd, sq m, Marla (both standards), and Kanal."""
    m_std = normalize_marla_sqft(marla_sqft)
    kanal_sqft = m_std * 20.0
    return {
        "sqft": round(area_sqft, 2),
        "sqyd": round(area_sqft / SQFT_PER_SQYD, 2),
        "sqm": round(area_sqft / SQFT_PER_SQM, 2),
        "marla": round(area_sqft / m_std, 2),
        "marla_225": round(area_sqft / 225.0, 2),
        "marla_272": round(area_sqft / 272.25, 2),
        "kanal": round(area_sqft / kanal_sqft, 3),
        "marla_standard_sqft": m_std,
    }


def format_ft_in(feet_value: float) -> str:
    """Format decimal feet into architectural feet-inches string (e.g., 14'-6\")."""
    total_inches = round(feet_value * 12)
    ft, inches = divmod(total_inches, 12)
    if inches == 0:
        return f"{ft}'-0\""
    return f"{ft}'-{inches}\""

"""
NLP Parser — Entity Extraction for Spatial Queries
Uses rule-based parsing (spaCy optional, falls back to regex).
"""

import re
from config import FUZZY_TERMS, LANDMARKS

# POI type vocabulary
POI_TYPES = {
    "hospital":   ["hospital", "hospitals", "clinic", "clinics", "medical center", "healthcare"],
    "school":     ["school", "schools", "college", "university", "institute", "academy"],
    "restaurant": ["restaurant", "restaurants", "cafe", "cafes", "food", "eatery", "diner", "hotel"],
    "pharmacy":   ["pharmacy", "pharmacies", "chemist", "drugstore", "medicine shop"],
    "station":    ["station", "stations", "railway", "bus stop", "metro", "train station"],
    "park":       ["park", "parks", "garden", "gardens", "playground"],
    "hotel":      ["hotel", "hotels", "lodge", "motel", "inn", "resort"],
    "bank":       ["bank", "banks", "atm"],
    "temple":     ["temple", "temples", "mosque", "church", "masjid", "mandir"],
    "mall":       ["mall", "malls", "shopping", "supermarket", "market"],
}

# Compiled regex for distance extraction
DISTANCE_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(km|kilometer|kilometres|kilometers|m|meter|metres|meters|mile|miles)",
    re.IGNORECASE
)


def extract_entities(query: str) -> dict:
    """
    Extract structured entities from a natural language spatial query.

    Returns:
        {
            'poi_type': str | None,
            'location': str | None,
            'location_coords': [lat, lon] | None,
            'fuzzy_term': str | None,
            'explicit_distance_m': int | None,
            'raw_query': str
        }
    """
    q = query.strip()
    q_lower = q.lower()

    entities = {
        "poi_type": None,
        "location": None,
        "location_coords": None,
        "fuzzy_term": None,
        "explicit_distance_m": None,
        "raw_query": q,
    }

    # ── 1. Extract POI type ─────────────────────────────────────────────────
    for poi_type, keywords in POI_TYPES.items():
        for kw in keywords:
            if kw in q_lower:
                entities["poi_type"] = poi_type
                break
        if entities["poi_type"]:
            break

    # ── 2. Extract landmark / location ─────────────────────────────────────
    for landmark, coords in LANDMARKS.items():
        if landmark in q_lower:
            entities["location"] = landmark
            entities["location_coords"] = list(coords)
            break

    # If location not found in landmarks, try heuristic extraction
    if not entities["location"]:
        # Look for "of <place>" or "near <place>" or "around <place>"
        patterns = [
            r"(?:near|around|close to|of|from|at|by)\s+([A-Za-z\s]+?)(?:\s*$|\s+within|\s+in\s+\d)",
            r"(?:in|at)\s+([A-Za-z\s]+?)(?:\s*$)",
        ]
        for pat in patterns:
            m = re.search(pat, q, re.IGNORECASE)
            if m:
                candidate = m.group(1).strip().rstrip(".,")
                if len(candidate) > 2:
                    entities["location"] = candidate.lower()
                    break

    # ── 3. Extract explicit distance ────────────────────────────────────────
    dm = DISTANCE_RE.search(q_lower)
    if dm:
        value = float(dm.group(1))
        unit = dm.group(2).lower()
        if unit in ("km", "kilometer", "kilometres", "kilometers"):
            entities["explicit_distance_m"] = int(value * 1000)
        elif unit in ("m", "meter", "metres", "meters"):
            entities["explicit_distance_m"] = int(value)
        elif unit in ("mile", "miles"):
            entities["explicit_distance_m"] = int(value * 1609.34)

    # ── 4. Extract fuzzy spatial term ───────────────────────────────────────
    sorted_terms = sorted(FUZZY_TERMS.keys(), key=len, reverse=True)
    for term in sorted_terms:
        if term in q_lower:
            entities["fuzzy_term"] = term
            break

    return entities


def build_query_summary(entities: dict) -> str:
    """Build a human-readable summary of extracted entities."""
    parts = []
    if entities.get("poi_type"):
        parts.append(f"POI: {entities['poi_type']}")
    if entities.get("location"):
        parts.append(f"Location: {entities['location']}")
    if entities.get("fuzzy_term"):
        parts.append(f"Spatial term: '{entities['fuzzy_term']}'")
    if entities.get("explicit_distance_m"):
        parts.append(f"Distance: {entities['explicit_distance_m']}m")
    return " | ".join(parts) if parts else "No entities extracted"


def is_ambiguous(entities: dict) -> tuple:
    """
    Check if the query is ambiguous.
    Returns (is_ambiguous: bool, reason: str)
    """
    if not entities.get("poi_type"):
        return True, "No place type specified (hospital, school, restaurant, etc.)"
    if not entities.get("location") and not entities.get("explicit_distance_m"):
        return True, "No location or reference point found"
    return False, ""

"""
Fuzzy Logic Engine — Possibility Theory for Spatial Language
"""

import math
from config import FUZZY_TERMS, DEFAULT_RADIUS_M


def triangular_membership(x, a, b, c):
    """Triangular membership function μ(x; a, b, c)"""
    if x <= a or x >= c:
        return 0.0
    elif a < x <= b:
        return (x - a) / (b - a)
    else:
        return (c - x) / (c - b)


def trapezoidal_membership(x, a, b, c, d):
    """Trapezoidal membership function"""
    if x <= a or x >= d:
        return 0.0
    elif a < x <= b:
        return (x - a) / (b - a)
    elif b < x <= c:
        return 1.0
    else:
        return (d - x) / (d - c)


def gaussian_membership(x, mean, sigma):
    """Gaussian membership function"""
    return math.exp(-0.5 * ((x - mean) / sigma) ** 2)


def interpret_spatial_term(term: str, distance_km: float = None):
    """
    Interpret a fuzzy spatial term.
    Returns dict with radius, membership, possibility, interpretation.
    """
    term_lower = term.lower().strip()

    match = None
    for key in FUZZY_TERMS:
        if key in term_lower or term_lower in key:
            match = key
            break
    if not match:
        match = "near"

    cfg = FUZZY_TERMS[match]
    radius_km = cfg["km"]
    radius_m  = int(radius_km * 1000)

    # Evaluate membership at peak (for display meter)
    eval_dist = distance_km if distance_km is not None else cfg["peak"]
    possibility = compute_possibility_score(eval_dist * 1000, match)

    if possibility >= 0.8:
        interp = "Very high spatial possibility"
    elif possibility >= 0.6:
        interp = "High spatial possibility"
    elif possibility >= 0.4:
        interp = "Moderate spatial possibility"
    elif possibility >= 0.2:
        interp = "Low spatial possibility"
    else:
        interp = "Very low spatial possibility"

    return {
        "term":         match,
        "radius_m":     radius_m,
        "radius_km":    radius_km,
        "membership":   possibility,
        "possibility":  possibility,
        "interpretation": interp,
        "fuzzy_params": cfg,
    }


def compute_possibility_score(actual_distance_m: float, fuzzy_term: str) -> float:
    """
    Compute possibility score from distance + fuzzy term.

    Semantics:
      - distance = 0m → score = 1.0  (you are AT the place)
      - distance <= peak → score = 1.0  (fully satisfies "near")
      - distance between peak and max → linearly decays 1.0 → 0.0
      - distance > max → score = 0.0

    Example for "very near" (peak=0.5km, max=1.0km):
      141m  → 1.0  (within peak)
      354m  → 1.0  (within peak)
      600m  → 0.80
      800m  → 0.40
      1100m → 0.0  (beyond max)
    """
    actual_km = actual_distance_m / 1000.0
    cfg = FUZZY_TERMS.get(fuzzy_term, FUZZY_TERMS["near"])
    peak = cfg["peak"]
    max_ = cfg["max"]

    if actual_km <= peak:
        score = 1.0
    elif actual_km <= max_:
        score = (max_ - actual_km) / (max_ - peak)
    else:
        score = 0.0

    return round(max(0.0, min(1.0, score)), 4)


def get_fuzzy_membership_values(term: str) -> dict:
    """Generate membership values across a range for visualization."""
    cfg = FUZZY_TERMS.get(term, FUZZY_TERMS["near"])
    max_range = cfg["max"] * 1.5
    step = max_range / 50

    values = []
    x = 0.0
    while x <= max_range:
        mu = compute_possibility_score(x * 1000, term)
        values.append({"distance_km": round(x, 2), "membership": round(mu, 4)})
        x += step

    return {
        "term":             term,
        "params":           cfg,
        "membership_curve": values,
        "peak_km":          cfg["peak"],
        "radius_km":        cfg["km"],
    }


def extract_fuzzy_term_from_query(query: str) -> tuple:
    """Scan the query for known fuzzy spatial terms. Returns (term, radius_m)."""
    query_lower = query.lower()
    sorted_terms = sorted(FUZZY_TERMS.keys(), key=len, reverse=True)
    for term in sorted_terms:
        if term in query_lower:
            cfg = FUZZY_TERMS[term]
            return term, int(cfg["km"] * 1000)
    return "near", DEFAULT_RADIUS_M


def all_fuzzy_terms_summary() -> list:
    """Return summary of all fuzzy terms for analytics display."""
    return [
        {
            "term":             term,
            "min_km":           cfg["min"],
            "peak_km":          cfg["peak"],
            "max_km":           cfg["max"],
            "search_radius_km": cfg["km"],
            "membership_at_peak": 1.0,
        }
        for term, cfg in FUZZY_TERMS.items()
    ]

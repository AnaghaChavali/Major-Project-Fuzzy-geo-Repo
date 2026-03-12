"""
AI Agent Orchestrator — LangGraph-style multi-agent workflow.
Uses Ollama local LLM for intelligence.
"""

import json
import time
import requests
from config import OLLAMA_BASE_URL, MODEL_NAME, OLLAMA_TIMEOUT, LANDMARKS
from nlp.parser import extract_entities, is_ambiguous, build_query_summary
from fuzzy.fuzzy_logic import interpret_spatial_term, extract_fuzzy_term_from_query, compute_possibility_score
from database.models import query_pois_spatial, save_query_history


# ── Ollama LLM Call ────────────────────────────────────────────────────────────
def call_ollama(prompt: str, system: str = "", max_tokens: int = 300) -> str:
    """Call local Ollama model."""
    try:
        payload = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": system} if system else None,
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "options": {"num_predict": max_tokens, "temperature": 0.7}
        }
        payload["messages"] = [m for m in payload["messages"] if m]

        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json=payload,
            timeout=OLLAMA_TIMEOUT
        )
        if resp.status_code == 200:
            return resp.json()["message"]["content"].strip()
    except Exception:
        pass
    return None  # Ollama not available — agents use rule-based fallback


# ── Agent State ────────────────────────────────────────────────────────────────
class AgentState:
    def __init__(self, query: str, history: list = None):
        self.query = query
        self.history = history or []
        self.entities = {}
        self.fuzzy_info = {}
        self.results = []
        self.clarification = None
        self.explanation = ""
        self.suggestions = []
        self.agent_log = []
        self.context = {}  # conversation memory

    def log(self, agent: str, status: str, message: str):
        self.agent_log.append({
            "agent": agent,
            "status": status,
            "message": message,
            "timestamp": time.time()
        })

    def to_dict(self):
        return {
            "query": self.query,
            "entities": self.entities,
            "fuzzy_info": self.fuzzy_info,
            "results": self.results,
            "clarification": self.clarification,
            "explanation": self.explanation,
            "suggestions": self.suggestions,
            "agent_log": self.agent_log,
        }


# ── AGENT 1: Query Clarification Agent ────────────────────────────────────────
def clarification_agent(state: AgentState) -> AgentState:
    state.log("Query Clarification Agent", "thinking", "Analyzing query for ambiguity...")
    time.sleep(0.1)

    ambiguous, reason = is_ambiguous(state.entities)

    if ambiguous:
        state.log("Query Clarification Agent", "processing", f"Ambiguity detected: {reason}")

        # Try Ollama first
        llm_resp = call_ollama(
            f"""The user asked: "{state.query}"
The query is ambiguous because: {reason}
Generate a single, polite clarification question (max 20 words).""",
            system="You are a helpful spatial assistant. Ask one clarifying question."
        )

        if llm_resp:
            state.clarification = llm_resp
        else:
            # Rule-based fallback
            if not state.entities.get("poi_type"):
                state.clarification = "What type of place are you looking for? (hospital, restaurant, school, etc.)"
            elif not state.entities.get("location"):
                state.clarification = "Could you specify a reference location? (e.g., near Charminar, near Secunderabad station)"
            else:
                state.clarification = f"Could you clarify: {reason}?"

        state.log("Query Clarification Agent", "explaining", f"Clarification: {state.clarification}")
    else:
        state.log("Query Clarification Agent", "idle", "Query is clear and unambiguous ✓")

    return state


# ── AGENT 2: Conversational Context Agent ─────────────────────────────────────
def context_agent(state: AgentState) -> AgentState:
    state.log("Conversational Context Agent", "thinking", "Retrieving conversation context...")
    time.sleep(0.1)

    # Merge previous context into current entities
    if state.history:
        last = state.history[-1] if state.history else {}
        ctx_entities = last.get("entities", {})

        # Fill in missing entities from context
        for key in ["poi_type", "location", "location_coords", "fuzzy_term", "explicit_distance_m"]:
            if not state.entities.get(key) and ctx_entities.get(key):
                state.entities[key] = ctx_entities[key]
                state.log("Conversational Context Agent", "processing",
                          f"Retrieved from context: {key} = {ctx_entities[key]}")

    state.log("Conversational Context Agent", "idle",
              f"Context merged — location: {state.entities.get('location', 'N/A')}, "
              f"type: {state.entities.get('poi_type', 'N/A')}")
    return state


# ── AGENT 3: Fuzzy Interpretation Agent ──────────────────────────────────────
def fuzzy_agent(state: AgentState) -> AgentState:
    state.log("Fuzzy Interpretation Agent", "thinking", "Interpreting spatial language using possibility theory...")
    time.sleep(0.1)

    # Determine the effective fuzzy term
    fuzzy_term = state.entities.get("fuzzy_term") or "near"
    explicit_dist = state.entities.get("explicit_distance_m")

    if explicit_dist:
        state.fuzzy_info = {
            "term": "explicit",
            "radius_m": explicit_dist,
            "radius_km": round(explicit_dist / 1000, 2),
            "membership": 1.0,
            "possibility": 1.0,
            "interpretation": "Explicit distance specified",
        }
        state.log("Fuzzy Interpretation Agent", "processing",
                  f"Explicit distance: {explicit_dist}m (possibility = 1.0)")
    else:
        state.fuzzy_info = interpret_spatial_term(fuzzy_term)
        state.log("Fuzzy Interpretation Agent", "processing",
                  f"Term '{fuzzy_term}' → radius {state.fuzzy_info['radius_km']}km, "
                  f"possibility {state.fuzzy_info['possibility']}")

    state.log("Fuzzy Interpretation Agent", "explaining",
              f"Fuzzy interpretation complete — {state.fuzzy_info.get('interpretation', '')}")
    return state


# ── SPATIAL TOOL ──────────────────────────────────────────────────────────────
def spatial_query_tool(state: AgentState) -> AgentState:
    """Execute the PostGIS spatial query."""
    poi_type = state.entities.get("poi_type")
    location = state.entities.get("location")
    location_coords = state.entities.get("location_coords")
    radius_m = state.fuzzy_info.get("radius_m", 2000)

    if not poi_type:
        poi_type = "restaurant"

    # Resolve coordinates
    if not location_coords and location:
        coords = LANDMARKS.get(location.lower())
        if coords:
            location_coords = list(coords)

    # Default to Hyderabad center
    if not location_coords:
        location_coords = [17.3850, 78.4867]

    lat, lon = location_coords[0], location_coords[1]

    # Execute spatial query
    raw_results = query_pois_spatial(poi_type, lat, lon, radius_m)

    # Attach possibility scores
    fuzzy_term = state.entities.get("fuzzy_term", "near")
    for row in raw_results:
        dist_m = row.get("distance_m", 0)
        row["possibility"] = compute_possibility_score(dist_m, fuzzy_term)
        row["possibility_pct"] = f"{int(row['possibility'] * 100)}%"

    state.results = raw_results
    state.entities["location_coords"] = location_coords

    # Save to history
    avg_poss = sum(r["possibility"] for r in raw_results) / len(raw_results) if raw_results else 0
    save_query_history(
        state.query, poi_type, location, fuzzy_term,
        radius_m, len(raw_results), round(avg_poss, 4)
    )
    return state


# ── AGENT 4: Spatial Analyst Agent ────────────────────────────────────────────
def spatial_analyst_agent(state: AgentState) -> AgentState:
    state.log("Spatial Analyst Agent", "thinking", f"Analyzing {len(state.results)} spatial results...")
    time.sleep(0.1)

    count = len(state.results)
    poi_type = state.entities.get("poi_type", "places")
    location = state.entities.get("location", "the area")
    radius_km = state.fuzzy_info.get("radius_km", 2.0)

    if count == 0:
        state.explanation = (
            f"No {poi_type}s were found within {radius_km} km of {location}. "
            "Try expanding the search radius or check a different location."
        )
    else:
        closest = state.results[0]
        avg_poss = sum(r["possibility"] for r in state.results) / count

        llm_prompt = f"""Spatial query results:
- Query: "{state.query}"
- Found: {count} {poi_type}(s) within {radius_km} km of {location}
- Closest: {closest['name']} at {closest['distance_m']}m
- Average possibility score: {avg_poss:.2f}
- Results: {json.dumps([r['name'] for r in state.results[:5]])}

Write a concise 2-sentence spatial analysis explanation."""

        llm_resp = call_ollama(llm_prompt, system="You are a spatial data analyst. Be concise and informative.")

        if llm_resp:
            state.explanation = llm_resp
        else:
            state.explanation = (
                f"Found {count} {poi_type}(s) within {radius_km} km of {location}. "
                f"The closest is {closest['name']} at {closest['distance_m']}m "
                f"with a possibility score of {closest['possibility']:.2f}. "
                f"Average possibility score: {avg_poss:.2f}."
            )

    state.log("Spatial Analyst Agent", "explaining", state.explanation[:100] + "...")
    return state


# ── AGENT 5: Suggestion Agent ─────────────────────────────────────────────────
def suggestion_agent(state: AgentState) -> AgentState:
    state.log("Suggestion Agent", "thinking", "Generating related query suggestions...")
    time.sleep(0.1)

    poi_type = state.entities.get("poi_type", "restaurant")
    location = state.entities.get("location", "Charminar")

    # Rule-based suggestions
    related = {
        "hospital": ["pharmacy", "clinic", "ambulance service"],
        "school": ["library", "park", "stationery shop"],
        "restaurant": ["cafe", "bakery", "park"],
        "pharmacy": ["hospital", "clinic", "medical store"],
        "station": ["restaurant", "hotel", "taxi stand"],
        "park": ["restaurant", "cafe", "hospital"],
    }

    related_types = related.get(poi_type, ["restaurant", "pharmacy", "park"])

    suggestions = [
        f"Find {rtype}s near {location}" for rtype in related_types[:3]
    ]
    suggestions.append(f"Show all {poi_type}s within 5 km of {location}")
    suggestions.append(f"Find the closest {poi_type} to {location}")

    state.suggestions = suggestions[:5]
    state.log("Suggestion Agent", "idle",
              f"Generated {len(state.suggestions)} suggestions ✓")
    return state


# ── ORCHESTRATOR ──────────────────────────────────────────────────────────────
def run_agent_pipeline(query: str, conversation_history: list = None) -> dict:
    """
    LangGraph-style sequential agent pipeline.
    Returns the complete result dict.
    """
    history = conversation_history or []

    # Initialize state
    state = AgentState(query=query, history=history)

    # Step 1: Parse entities (NLP tool)
    state.entities = extract_entities(query)

    # Step 2: Run agents in sequence
    state = clarification_agent(state)
    state = context_agent(state)
    state = fuzzy_agent(state)

    # Step 3: Spatial query (only if enough info)
    if state.entities.get("poi_type") or state.entities.get("location"):
        state = spatial_query_tool(state)

    state = spatial_analyst_agent(state)
    state = suggestion_agent(state)

    return state.to_dict()

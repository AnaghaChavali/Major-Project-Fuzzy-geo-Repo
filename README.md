# 🌐 FuzzyGeo — Fuzzy Grammar & Possibility Theory NLUI for Spatial Queries

> **Research Project**: A full-stack AI-powered spatial query system combining Natural Language Processing, Fuzzy Logic, PostGIS, and Multi-Agent Reasoning.

---

## 📸 System Overview

The system allows users to type **natural language spatial queries** like:
- `"Find hospitals near Charminar"`
- `"Show schools within 2 km of Secunderabad station"`
- `"Find restaurants close to Hussain Sagar"`

The system interprets vague spatial language using **Fuzzy Logic / Possibility Theory**, executes **PostGIS spatial queries**, and displays results on an **interactive Leaflet map** — all driven by a **5-agent LangGraph workflow**.

---

## 🏗️ Architecture

```
User Natural Language Query
         ↓
    Flask REST API
         ↓
   NLP Entity Parser (spaCy-style)
   ├── POI Type Extraction
   ├── Location Recognition
   └── Distance Detection
         ↓
   ┌─────────────────────────────────────┐
   │     LangGraph Multi-Agent Pipeline  │
   │  1. Query Clarification Agent       │
   │  2. Conversational Context Agent    │
   │  3. Fuzzy Interpretation Agent      │
   │  4. Spatial Query Tool (PostGIS)    │
   │  5. Spatial Analyst Agent           │
   │  6. Suggestion Agent                │
   └─────────────────────────────────────┘
         ↓
   PostGIS: ST_DWithin(geom, center, radius)
         ↓
   Ranked by Possibility Score μ(x)
         ↓
   Leaflet.js Interactive Map + Results Table
```

---

## 📁 Project Structure

```
spatial-nlui/
├── requirements.txt
├── backend/
│   ├── app.py                  # Flask application + all routes
│   ├── config.py               # Configuration (Ollama model, DB, fuzzy params)
│   ├── agents/
│   │   └── orchestrator.py     # All 5 AI agents + LangGraph workflow
│   ├── nlp/
│   │   └── parser.py           # Entity extraction (POI type, location, distance)
│   ├── fuzzy/
│   │   └── fuzzy_logic.py      # Triangular membership functions, possibility scores
│   └── database/
│       ├── models.py           # PostGIS queries + mock data fallback
│       └── seed_data.sql       # 40+ Hyderabad POIs across 6 categories
└── frontend/
    └── templates/
        ├── dashboard.html      # Main NLUI interface with live agent panel
        ├── map_explorer.html   # Full-screen spatial explorer
        └── analytics.html      # Fuzzy metrics + query analytics
```

---

## 🚀 Quick Start

### 1. Install Python dependencies

```bash
pip install flask requests psycopg2-binary
# Optional NLP enhancements:
pip install spacy scikit-fuzzy
python -m spacy download en_core_web_sm
```

### 2. Set up Ollama (for AI agents)

```bash
# Install Ollama from https://ollama.ai
ollama pull llama3
# Or alternatives:
# ollama pull mistral
# ollama pull phi3

# Run Ollama (keep this running):
ollama run llama3
```

### 3. Set up PostgreSQL + PostGIS (optional)

```bash
# Install PostGIS, then:
createdb spatial_nlui
psql spatial_nlui < backend/database/seed_data.sql
```

> ⚠️ **Without PostGIS**: The system works with intelligent mock data — perfect for demos!

### 4. Configure the system

Edit `backend/config.py`:
```python
MODEL_NAME = "llama3"      # or "mistral", "phi3"
DB_NAME = "spatial_nlui"   # your database name
DB_USER = "postgres"
DB_PASSWORD = "postgres"
```

### 5. Run the application

```bash
cd backend
python app.py
```

Open your browser: **http://localhost:5000**

---

## 🎯 Features

### Page 1: Dashboard (NLUI Interface)
- **Natural language query input** with fuzzy term detection
- **Live AI Agent Activity panel** — watch 5 agents process your query
- **Fuzzy possibility meter** — circular gauge showing μ(x) value
- **Interactive Leaflet map** with marker clustering and radius visualization
- **Agent chat interface** — agents ask clarifications, explain results
- **Query history** with one-click replay
- **Spatial results table** with possibility bars

### Page 2: Map Explorer
- Full-screen interactive map
- Layer toggles per POI type
- Click-to-explore any location
- Radius slider (0.5km – 10km)
- Buffer drawing tools
- Distance measurement
- Marker clustering

### Page 3: Query Analytics
- **Fuzzy membership curves** — interactive Chart.js visualization
- **Possibility Theory reference** — all spatial terms with ranges
- **Query history table** with full metrics
- **NLP → Fuzzy → PostGIS pipeline diagram**
- **POI type distribution chart**

---

## 🤖 AI Agents

| Agent | Role |
|-------|------|
| **Query Clarification Agent** | Detects ambiguity, asks follow-up questions |
| **Conversational Context Agent** | Maintains conversation memory across turns |
| **Fuzzy Interpretation Agent** | Converts spatial language to possibility distributions |
| **Spatial Analyst Agent** | Explains query results in natural language |
| **Suggestion Agent** | Recommends related spatial queries |

All agents use **Ollama local LLM** (llama3/mistral/phi3) with intelligent rule-based fallbacks.

---

## 🧮 Fuzzy Logic Parameters

| Term | Min | Peak | Max | Search Radius |
|------|-----|------|-----|---------------|
| `very near` | 0 km | 0.5 km | 1.0 km | 1.0 km |
| `adjacent` | 0 km | 0.2 km | 0.5 km | 0.3 km |
| `walking distance` | 0 km | 0.5 km | 1.5 km | 0.8 km |
| `close` | 0 km | 1.0 km | 2.5 km | 1.5 km |
| `near` / `nearby` | 0 km | 1.5 km | 3.0 km | 2.0 km |
| `within` / `around` | 0.5 km | 2.0 km | 4.0 km | 2.5 km |
| `far` | 4.0 km | 7.0 km | 15.0 km | 7.0 km |
| `very far` | 8.0 km | 12.0 km | 20.0 km | 12.0 km |

**Membership Function**: Triangular `μ(x; a, b, c)`

---

## 🗄️ Database Schema

```sql
CREATE TABLE poi (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(255),
    type        VARCHAR(100),  -- hospital, school, restaurant, pharmacy, station, park
    description TEXT,
    rating      NUMERIC(3,1),
    address     TEXT,
    geom        GEOMETRY(Point, 4326)  -- PostGIS geometry
);

-- Spatial query used:
SELECT *, ST_Distance(geom::geography, center::geography) AS distance_m
FROM poi
WHERE type = %s AND ST_DWithin(geom::geography, center::geography, radius_m)
ORDER BY distance_m;
```

---

## 🌐 API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Dashboard page |
| `/map` | GET | Map explorer page |
| `/analytics` | GET | Analytics page |
| `/api/query` | POST | Execute NL spatial query |
| `/api/suggestions` | GET | Get query suggestions |
| `/api/history` | GET | Get query history |
| `/api/fuzzy/terms` | GET | All fuzzy terms |
| `/api/fuzzy/curve?term=near` | GET | Membership curve data |
| `/api/pois` | GET | All POIs for map |
| `/api/health` | GET | Health check |

### Query API Example

```bash
curl -X POST http://localhost:5000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Find hospitals near Charminar", "session_id": "demo"}'
```

Response:
```json
{
  "query": "Find hospitals near Charminar",
  "entities": {
    "poi_type": "hospital",
    "location": "charminar",
    "location_coords": [17.3616, 78.4747],
    "fuzzy_term": "near"
  },
  "fuzzy_info": {
    "term": "near",
    "radius_m": 2000,
    "possibility": 0.85,
    "interpretation": "Very high spatial possibility"
  },
  "results": [...],
  "explanation": "Found 5 hospitals within 2.0 km of Charminar...",
  "suggestions": ["Find pharmacies near these hospitals", ...],
  "agent_log": [...]
}
```

---

## 🧪 Example Queries

```
Find hospitals near Charminar
Show schools within 2 km of Secunderabad station
Find restaurants close to Hussain Sagar
Find pharmacies very near Ameerpet
Show parks around Banjara Hills
Find hotels walking distance from Hitech City
Show temples adjacent to Golconda Fort
Find cafes far from the city center
```

---

## 📚 Research Context

This system demonstrates:
1. **Fuzzy Grammar** — parsing spatial qualifiers like "near", "close", "around"
2. **Possibility Theory** — quantifying spatial uncertainty with μ(x) ∈ [0,1]
3. **NLUI (Natural Language User Interface)** — conversational spatial search
4. **Multi-Agent Reasoning** — LangGraph-orchestrated AI agents
5. **Spatial Computing** — PostGIS ST_DWithin queries with fuzzy ranking

---

## 🔧 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11+, Flask 3.0 |
| NLP | Rule-based parser (spaCy-compatible) |
| Fuzzy Logic | Custom triangular membership functions |
| AI Agents | LangGraph-style workflow + Ollama LLM |
| LLM | llama3 / mistral / phi3 (local, offline) |
| Database | PostgreSQL + PostGIS |
| Maps | Leaflet.js + OpenStreetMap |
| Frontend | HTML5, TailwindCSS, Vanilla JS |
| Charts | Chart.js 4.4 |

"""
Configuration for Fuzzy Grammar NLUI for Spatial Queries
"""

# ─── Ollama LLM Configuration ─────────────────────────────────────────────────
OLLAMA_BASE_URL = "http://localhost:11434"
MODEL_NAME = "llama3"          # Options: llama3, mistral, phi3
OLLAMA_TIMEOUT = 60            # seconds

# ─── Database Configuration ───────────────────────────────────────────────────
#DB_HOST = "localhost"
#DB_PORT = 5432
#DB_NAME = "spatial_nlui"
#DB_USER = "postgres"
#DB_PASSWORD = "postgres"
DB_URL = "postgresql://postgres:Anagha2005Fuzzy@db.efzazwconttrpuumqdpw.supabase.co:5432/postgres"

# ─── Flask Configuration ──────────────────────────────────────────────────────
SECRET_KEY = "fuzzy-spatial-nlui-research-2024"
DEBUG = True
PORT = 5000

# ─── Fuzzy Logic Configuration ────────────────────────────────────────────────
FUZZY_TERMS = {
    "very near":  {"min": 0,    "peak": 0.5,  "max": 1.0,  "km": 1.0},
    "near":       {"min": 0,    "peak": 1.5,  "max": 3.0,  "km": 2.0},
    "close":      {"min": 0,    "peak": 1.0,  "max": 2.5,  "km": 1.5},
    "around":     {"min": 0.5,  "peak": 2.0,  "max": 4.0,  "km": 2.5},
    "within":     {"min": 0,    "peak": 2.0,  "max": 4.0,  "km": 2.0},
    "nearby":     {"min": 0,    "peak": 1.5,  "max": 3.0,  "km": 2.0},
    "far":        {"min": 4.0,  "peak": 7.0,  "max": 15.0, "km": 7.0},
    "very far":   {"min": 8.0,  "peak": 12.0, "max": 20.0, "km": 12.0},
    "adjacent":   {"min": 0,    "peak": 0.2,  "max": 0.5,  "km": 0.3},
    "walking distance": {"min": 0, "peak": 0.5, "max": 1.5, "km": 0.8},
}

# Default search radius in meters if no fuzzy term found
DEFAULT_RADIUS_M = 2000

# ─── Hyderabad Landmark Coordinates ───────────────────────────────────────────
LANDMARKS = {
    "charminar":             (17.3616, 78.4747),
    "hussain sagar":         (17.4239, 78.4738),
    "secunderabad station":  (17.4344, 78.5013),
    "hyderabad station":     (17.3850, 78.4867),
    "hitech city":           (17.4435, 78.3772),
    "banjara hills":         (17.4126, 78.4483),
    "jubilee hills":         (17.4252, 78.4071),
    "golconda fort":         (17.3833, 78.4011),
    "tank bund":             (17.4239, 78.4738),
    "ameerpet":              (17.4375, 78.4483),
    "dilsukhnagar":          (17.3688, 78.5268),
    "lb nagar":              (17.3478, 78.5479),
    "kukatpally":            (17.4849, 78.4138),
    "gachibowli":            (17.4401, 78.3489),
    "madhapur":              (17.4504, 78.3908),
    "begumpet":              (17.4418, 78.4638),
    "abids":                 (17.3923, 78.4772),
    "nampally":              (17.3851, 78.4734),
    "koti":                  (17.3858, 78.4852),
    "malakpet":              (17.3700, 78.5050),
}

# ─── Map Configuration ────────────────────────────────────────────────────────
MAP_CENTER = [17.3850, 78.4867]   # Hyderabad center
MAP_ZOOM = 13
TILE_URL = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
TILE_ATTRIBUTION = '© <a href="https://openstreetmap.org">OpenStreetMap</a>'

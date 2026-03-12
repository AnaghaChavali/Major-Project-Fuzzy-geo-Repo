"""
Flask Application — FuzzyGeo with Supabase Auth + Spatial Queries
Auth: Supabase PostgreSQL (primary) → users.json fallback
"""

import os, sys, json, time, hashlib, re

BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR   = os.path.dirname(BASE_DIR)
TEMPLATE_DIR  = os.path.join(PROJECT_DIR, "frontend", "templates")
STATIC_DIR    = os.path.join(PROJECT_DIR, "frontend", "static")
USERS_FILE    = os.path.join(BASE_DIR, "users.json")   # fallback if DB offline

sys.path.insert(0, BASE_DIR)

from flask import (Flask, render_template, request, jsonify,
                   session, redirect, url_for, flash)
from functools import wraps
from config import SECRET_KEY, DEBUG, PORT, MAP_CENTER, MAP_ZOOM, TILE_URL, TILE_ATTRIBUTION
from agents.orchestrator import run_agent_pipeline
from fuzzy.fuzzy_logic import all_fuzzy_terms_summary, get_fuzzy_membership_values
from database.models import (get_query_history, save_query_history,
                              db_create_user, db_get_user)

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)
app.secret_key = SECRET_KEY

_conversations = {}


# ── Password helpers ───────────────────────────────────────────────────────────

def _hash(password):
    return hashlib.sha256(("fuzzygeo_salt_2024" + password).encode()).hexdigest()


# ── File-based fallback (used only when Supabase is offline) ──────────────────

def _file_load():
    if not os.path.exists(USERS_FILE): return {}
    try:
        with open(USERS_FILE) as f: return json.load(f)
    except: return {}

def _file_save(users):
    with open(USERS_FILE, "w") as f: json.dump(users, f, indent=2)


# ── Unified auth helpers ───────────────────────────────────────────────────────

def _create_user(username, password_hash, fullname, email):
    """
    Try Supabase first. If DB offline, fall back to users.json.
    Returns: "ok" | "duplicate" | "db_error"
    """
    result = db_create_user(username, password_hash, fullname, email)
    if result is True:   return "ok"
    if result is False:  return "duplicate"
    # DB unavailable — use file
    users = _file_load()
    if username in users: return "duplicate"
    users[username] = {"password_hash": password_hash, "fullname": fullname,
                       "email": email, "created_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    _file_save(users)
    return "ok"


def _get_user(username):
    """Try Supabase then file fallback."""
    user = db_get_user(username)
    if user is not None: return user
    return _file_load().get(username)


# ── Auth decorator ─────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            flash("Please sign in to continue.", "error")
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return decorated


# ── Auth routes ────────────────────────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login_page():
    if "username" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Username and password are required.", "error")
            return render_template("login.html")

        user = _get_user(username)
        if not user or user.get("password_hash") != _hash(password):
            flash("Invalid username or password.", "error")
            return render_template("login.html")

        session["username"] = username
        session["fullname"] = user.get("fullname", username)
        session.permanent   = True
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register_page():
    if "username" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        fullname = request.form.get("fullname", "").strip()
        username = request.form.get("username", "").strip().lower()
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm_password", "")

        if not fullname or not username or not password:
            flash("Full name, username, and password are required.", "error")
            return render_template("register.html")
        if not re.match(r"^[A-Za-z0-9_]{3,30}$", username):
            flash("Username must be 3-30 characters (letters, numbers, underscores).", "error")
            return render_template("register.html")
        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("register.html")
        if password != confirm:
            flash("Passwords do not match.", "error")
            return render_template("register.html")

        status = _create_user(username, _hash(password), fullname, email)
        if status == "duplicate":
            flash(f"Username '{username}' is already taken.", "error")
            return render_template("register.html")

        flash(f"Account created! Welcome, {fullname}. Please sign in.", "success")
        return redirect(url_for("login_page"))

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Signed out successfully. See you next time!", "success")
    return redirect(url_for("login_page"))


# ── Protected page routes ──────────────────────────────────────────────────────

@app.route("/")
@login_required
def dashboard():
    return render_template("dashboard.html",
                           map_center=MAP_CENTER, map_zoom=MAP_ZOOM,
                           tile_url=TILE_URL, tile_attr=TILE_ATTRIBUTION,
                           username=session.get("username", ""),
                           fullname=session.get("fullname", ""))

@app.route("/map")
@login_required
def map_explorer():
    return render_template("map_explorer.html",
                           map_center=MAP_CENTER, map_zoom=MAP_ZOOM,
                           tile_url=TILE_URL, tile_attr=TILE_ATTRIBUTION)

@app.route("/analytics")
@login_required
def analytics():
    return render_template("analytics.html")


# ── API routes ─────────────────────────────────────────────────────────────────

@app.route("/api/query", methods=["POST"])
def api_query():
    data       = request.get_json()
    query      = data.get("query", "").strip()
    session_id = data.get("session_id", "default")
    if not query:
        return jsonify({"error": "Empty query"}), 400

    history    = _conversations.get(session_id, [])
    start_time = time.time()
    result     = run_agent_pipeline(query, history)
    elapsed    = round(time.time() - start_time, 2)
    result["elapsed_seconds"] = elapsed
    result["session_id"]      = session_id

    # Save to Supabase query_history
    ents   = result.get("entities", {})
    pois   = result.get("results", [])
    avg_ps = round(sum(p.get("possibility_score", 0) for p in pois) / len(pois), 4) if pois else 0
    save_query_history(
        raw_query=query,
        poi_type=ents.get("poi_type", ""),
        location=ents.get("location", ""),
        fuzzy_term=result.get("fuzzy_info", {}).get("term", "near"),
        radius_m=result.get("fuzzy_info", {}).get("radius_m", 2000),
        result_count=len(pois),
        possibility_avg=avg_ps,
        session_id=session_id,
        username=session.get("username", ""),
    )

    history.append({"query": query, "entities": ents, "timestamp": time.time()})
    _conversations[session_id] = history[-10:]
    return jsonify(result)


@app.route("/api/suggestions")
def api_suggestions():
    return jsonify({"suggestions": [
        "Find hospitals near Charminar",
        "Show schools within 2 km of Secunderabad station",
        "Find restaurants close to Hussain Sagar",
        "Find pharmacies very near Ameerpet",
        "Show parks around Banjara Hills",
        "Find hotels near Hitech City",
        "Show temples adjacent to Golconda Fort",
        "Find cafes walking distance from Tank Bund",
    ]})


@app.route("/api/history")
def api_history():
    limit    = request.args.get("limit", 20, type=int)
    username = session.get("username")
    history  = get_query_history(limit, username=username)
    return jsonify({"history": history})


@app.route("/api/fuzzy/terms")
def api_fuzzy_terms():
    return jsonify({"terms": all_fuzzy_terms_summary()})

@app.route("/api/fuzzy/curve")
def api_fuzzy_curve():
    return jsonify(get_fuzzy_membership_values(request.args.get("term", "near")))


@app.route("/api/pois")
def api_pois():
    from database.models import _generate_mock_pois
    from config import LANDMARKS
    import random
    all_pois = []
    for poi_type in ["hospital", "school", "restaurant", "pharmacy", "station", "park"]:
        lm   = random.choice(list(LANDMARKS.values()))
        pois = _generate_mock_pois(poi_type, lm[0], lm[1], 5000)
        for p in pois: p["type"] = poi_type
        all_pois.extend(pois[:4])
    return jsonify({"pois": all_pois})


@app.route("/api/health")
def api_health():
    from database.models import get_connection
    db_ok = get_connection() is not None
    return jsonify({
        "status":       "ok",
        "service":      "FuzzyGeo Spatial Query System",
        "version":      "2.0.0",
        "database":     "Supabase PostGIS connected" if db_ok else "offline - using OSM/mock",
        "auth":         "Supabase PostgreSQL" if db_ok else "file-based fallback",
        "realtime_osm": "OpenStreetMap Overpass API",
        "data_priority":["Supabase PostGIS", "OSM Overpass (real-time)", "Rich Mock Data"],
    })


@app.route("/api/realtime", methods=["POST"])
def api_realtime():
    data     = request.get_json()
    poi_type = data.get("poi_type", "hospital")
    lat      = float(data.get("lat",  17.3616))
    lon      = float(data.get("lon",  78.4747))
    radius_m = int(data.get("radius_m", 2000))
    try:
        from tools.realtime_fetcher import fetch_realtime_pois
        return jsonify(fetch_realtime_pois(poi_type, lat, lon, radius_m))
    except Exception as e:
        return jsonify({"error": str(e), "pois": [], "count": 0}), 500


@app.route("/api/geocode")
def api_geocode():
    place = request.args.get("q", "").strip()
    if not place:
        return jsonify({"error": "No place specified"}), 400
    try:
        from tools.realtime_fetcher import geocode_location
        result = geocode_location(place)
        if result:
            return jsonify({"lat": result[0], "lon": result[1], "display_name": result[2], "found": True})
        return jsonify({"found": False, "error": "Location not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=DEBUG, port=PORT, host="0.0.0.0")

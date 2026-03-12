"""
Database interface — Supabase (PostgreSQL + PostGIS) + OSM fallback + Mock fallback.
Priority: Supabase PostGIS → OSM Overpass API → Rich Mock Data
"""

import math
import random
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from config import LANDMARKS

try:
    import psycopg2
    import psycopg2.extras
    from config import DB_URL
    _DB_AVAILABLE = True
except ImportError:
    _DB_AVAILABLE = False


# ── Connection ─────────────────────────────────────────────────────────────────

def get_connection():
    if not _DB_AVAILABLE:
        return None
    try:
        conn = psycopg2.connect(DB_URL, connect_timeout=8)
        return conn
    except Exception as e:
        print(f"[DB] Connection failed: {e} — using OSM/mock fallback")
        return None


# ── OSM Fallback ───────────────────────────────────────────────────────────────

def _try_realtime(poi_type, lat, lon, radius_m):
    try:
        from tools.realtime_fetcher import fetch_pois_overpass
        print(f"[OSM] Fetching real-time {poi_type} within {radius_m}m of ({lat},{lon})")
        pois = fetch_pois_overpass(poi_type, lat, lon, radius_m)
        if pois:
            print(f"[OSM] Got {len(pois)} real results")
            return pois
    except Exception as e:
        print(f"[OSM] Failed: {e}")
    return None


# ── Mock Data ──────────────────────────────────────────────────────────────────

MOCK_DATA = {
    "hospital": [
        {"name":"Osmania General Hospital",      "area":"Afzalgunj",    "address":"Afzalgunj Road, Afzalgunj",                       "pincode":"500012","phone":"040-24600191","hours":"Open 24 Hours","category":"Government",      "rating":4.1},
        {"name":"Apollo Hospitals",              "area":"Jubilee Hills", "address":"Plot 251, Road No. 78, Jubilee Hills",            "pincode":"500033","phone":"040-23607777","hours":"Open 24 Hours","category":"Private",         "rating":4.6},
        {"name":"NIMS Hospital",                 "area":"Punjagutta",   "address":"Punjagutta Road, Punjagutta",                     "pincode":"500082","phone":"040-23489000","hours":"Open 24 Hours","category":"Government",      "rating":4.3},
        {"name":"Yashoda Hospital",              "area":"Somajiguda",   "address":"7-1-112, Greenlands Colony, Begumpet Road",       "pincode":"500082","phone":"040-45674567","hours":"Open 24 Hours","category":"Private",         "rating":4.4},
        {"name":"Rainbow Childrens Hospital",    "area":"Banjara Hills","address":"Road No. 10, Banjara Hills, Near GVK One Mall",   "pincode":"500034","phone":"040-44442222","hours":"Open 24 Hours","category":"Pediatric",       "rating":4.7},
        {"name":"Fernandez Hospital",            "area":"Nampally",     "address":"4-1-1230, Bogulkunta, Nampally Station Road",     "pincode":"500001","phone":"040-40271000","hours":"Open 24 Hours","category":"Maternity",       "rating":4.5},
        {"name":"Care Hospitals HITEC City",     "area":"Madhapur",     "address":"Road No. 1, HITEC City, Madhapur",                "pincode":"500081","phone":"040-30418000","hours":"Open 24 Hours","category":"Private",         "rating":4.2},
        {"name":"KIMS Hospital",                 "area":"Secunderabad", "address":"1-8-31/1, Minister Road, Secunderabad",           "pincode":"500003","phone":"040-44002288","hours":"Open 24 Hours","category":"Private",         "rating":4.4},
    ],
    "school": [
        {"name":"Hyderabad Public School",       "area":"Begumpet",     "address":"HPS Road, Begumpet",                              "pincode":"500016","phone":"040-27761020","hours":"Mon-Sat 8AM-3:30PM","category":"CBSE Residential","rating":4.8},
        {"name":"Oakridge International School", "area":"Bachupally",   "address":"Survey No. 160/1, Bachupally Village",            "pincode":"500090","phone":"040-48545454","hours":"Mon-Sat 8AM-3PM",  "category":"IGCSE",          "rating":4.6},
        {"name":"Meridian School",               "area":"Madhapur",     "address":"Plot 57, Silicon Valley, Madhapur",               "pincode":"500081","phone":"040-23114567","hours":"Mon-Sat 8AM-3:30PM","category":"CBSE",           "rating":4.3},
        {"name":"Chirec Public School",          "area":"Kondapur",     "address":"Plot 10, Kondapur Main Road, Kondapur",           "pincode":"500084","phone":"040-66177600","hours":"Mon-Sat 8AM-3:30PM","category":"CBSE",           "rating":4.4},
        {"name":"Johnson Grammar School",        "area":"KPHB Colony",  "address":"Phase 1, KPHB Colony, Kukatpally",               "pincode":"500072","phone":"040-23041234","hours":"Mon-Sat 8AM-3PM",  "category":"CBSE",           "rating":4.2},
        {"name":"Little Flower High School",     "area":"Abids",        "address":"5-9-1105, King Koti Road, Abids",                 "pincode":"500001","phone":"040-23232212","hours":"Mon-Sat 8AM-3PM",  "category":"CBSE",           "rating":4.4},
    ],
    "restaurant": [
        {"name":"Paradise Biryani",              "area":"Secunderabad", "address":"Patny Center, S.D. Road, Secunderabad",           "pincode":"500003","phone":"040-27842828","hours":"Daily 11AM-11PM",  "category":"Biryani",        "rating":4.7},
        {"name":"Hotel Shadab",                  "area":"Charminar",    "address":"21-1-140, High Court Road, Charminar",            "pincode":"500002","phone":"040-24523178","hours":"Daily 5AM-12AM",   "category":"Traditional Hyd","rating":4.8},
        {"name":"Pista House",                   "area":"Shah Ali Banda","address":"Shah Ali Banda Road, Near Madina Circle",        "pincode":"500002","phone":"040-24517894","hours":"Daily 8AM-11PM",   "category":"Haleem Biryani", "rating":4.9},
        {"name":"Bawarchi Restaurant",           "area":"RTC X Roads",  "address":"RTC Cross Roads, Musheerabad",                   "pincode":"500020","phone":"040-27632223","hours":"Daily 11AM-11PM",  "category":"Biryani",        "rating":4.4},
        {"name":"Chutneys",                      "area":"Banjara Hills","address":"Road No. 2, Banjara Hills",                       "pincode":"500034","phone":"040-23542456","hours":"Daily 7AM-11PM",   "category":"South Indian",   "rating":4.6},
        {"name":"AB's Absolute Barbecues",       "area":"Kondapur",     "address":"Plot 1, Survey 64, Kondapur Main Road",          "pincode":"500084","phone":"040-48576543","hours":"Daily 12PM-11PM",  "category":"BBQ Buffet",     "rating":4.5},
    ],
    "pharmacy": [
        {"name":"Apollo Pharmacy",               "area":"Banjara Hills","address":"Road No. 12, Banjara Hills, Near Apollo Hospital","pincode":"500034","phone":"040-44557788","hours":"Open 24 Hours",    "category":"Chain Pharmacy", "rating":4.3},
        {"name":"MedPlus Pharmacy",              "area":"Ameerpet",     "address":"Suryodaya Complex, Ameerpet Main Road",           "pincode":"500016","phone":"040-44668899","hours":"Daily 8AM-10PM",   "category":"Discount Chain", "rating":4.2},
        {"name":"Wellness Forever",              "area":"Madhapur",     "address":"Plot 5, HITEC City Road, Madhapur",               "pincode":"500081","phone":"040-67893456","hours":"Daily 8AM-11PM",   "category":"Health Wellness","rating":4.1},
        {"name":"Frank Ross Pharmacy",           "area":"Abids",        "address":"5-3-669, Nampally Station Road, Abids",           "pincode":"500001","phone":"040-23232100","hours":"Daily 8AM-10PM",   "category":"Local Chain",    "rating":3.9},
    ],
    "station": [
        {"name":"Secunderabad Junction",         "area":"Secunderabad", "address":"Station Road, Near Paradise Hotel, Secunderabad", "pincode":"500003","phone":"040-27702030","hours":"Open 24 Hours",    "category":"Railway Station","rating":4.2},
        {"name":"Hyderabad Deccan (Nampally)",   "area":"Nampally",     "address":"Nampally Station Road, Near Public Garden",       "pincode":"500001","phone":"040-23452345","hours":"Open 24 Hours",    "category":"Railway Station","rating":4.0},
        {"name":"Ameerpet Metro Station",        "area":"Ameerpet",     "address":"Ameerpet Main Road, Near Ameerpet X Roads",       "pincode":"500016","phone":"040-23456700","hours":"Daily 6AM-10PM",   "category":"Metro Rail",     "rating":4.4},
        {"name":"HITEC City Metro Station",      "area":"Madhapur",     "address":"Cyber Towers Road, HITEC City",                   "pincode":"500081","phone":"040-23456701","hours":"Daily 6AM-10PM",   "category":"Metro Rail",     "rating":4.5},
    ],
    "park": [
        {"name":"KBR National Park",             "area":"Jubilee Hills", "address":"Road No. 2, Jubilee Hills, KBR Park Road",       "pincode":"500033","phone":"040-23559876","hours":"Daily 5:30AM-8PM", "category":"National Park",  "rating":4.7},
        {"name":"Lumbini Park",                  "area":"Tank Bund",    "address":"Tank Bund Road, Opposite Secretariat",            "pincode":"500028","phone":"040-23239999","hours":"Daily 9AM-9PM",     "category":"Urban Park",     "rating":4.3},
        {"name":"Nehru Zoological Park",         "area":"Bahadurpura",  "address":"Bahadurpura Road, Mir Alam Tank Road",            "pincode":"500064","phone":"040-24330583","hours":"Tue-Sun 8:30AM-5PM","category":"Zoo",            "rating":4.5},
    ],
    "hotel": [
        {"name":"Taj Falaknuma Palace",          "area":"Falaknuma",    "address":"Engine Bowli, Falaknuma",                         "pincode":"500053","phone":"040-66298585","hours":"Open 24 Hours",    "category":"5-Star Heritage","rating":4.9},
        {"name":"ITC Kakatiya",                  "area":"Begumpet",     "address":"6-3-1187, Begumpet, Near Hyderabad Golf Club",    "pincode":"500016","phone":"040-23401234","hours":"Open 24 Hours",    "category":"5-Star",         "rating":4.7},
        {"name":"Marriott Hyderabad",            "area":"Madhapur",     "address":"Survey 83/1, Hitech City Road, Madhapur",         "pincode":"500081","phone":"040-67881234","hours":"Open 24 Hours",    "category":"5-Star",         "rating":4.5},
    ],
}


def _generate_mock_pois(poi_type, lat, lon, radius_m):
    templates = MOCK_DATA.get(poi_type, MOCK_DATA.get("restaurant", []))
    pois = []
    for i, tmpl in enumerate(templates):
        angle = (i / len(templates)) * 2 * math.pi + random.uniform(-0.3, 0.3)
        dist  = random.uniform(radius_m * 0.05, radius_m * 0.88)
        dlat  = (dist / 111320) * math.cos(angle)
        dlon  = (dist / (111320 * math.cos(math.radians(lat)))) * math.sin(angle)
        pois.append({
            "id": i + 1, "name": tmpl["name"], "type": poi_type,
            "category": tmpl.get("category", ""), "lat": round(lat + dlat, 6),
            "lon": round(lon + dlon, 6), "distance_m": round(dist),
            "rating": tmpl.get("rating", 4.0), "address": tmpl.get("address", ""),
            "area": tmpl.get("area", "Hyderabad"), "city": "Hyderabad",
            "state": "Telangana", "pincode": tmpl.get("pincode", "500001"),
            "phone": tmpl.get("phone", ""), "hours": tmpl.get("hours", ""),
            "website": "", "description": f"{tmpl['name']} — {tmpl.get('category', poi_type)} in {tmpl.get('area', 'Hyderabad')}, Hyderabad",
            "source": "Mock Data",
        })
    pois.sort(key=lambda x: x["distance_m"])
    return pois


# ── Main Spatial Query ─────────────────────────────────────────────────────────

def query_pois_spatial(poi_type, lat, lon, radius_m):
    """
    3-tier spatial fetch:
    1. Supabase PostGIS (ST_DWithin)
    2. OSM Overpass real-time
    3. Rich mock data
    """
    # TIER 1: Supabase PostGIS
    conn = get_connection()
    if conn:
        try:
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            sql = """
                SELECT
                    id, name, type, category, rating,
                    address, area, city, state, pincode,
                    phone, hours, website, description,
                    ST_Y(geom) AS lat,
                    ST_X(geom) AS lon,
                    ROUND(ST_Distance(
                        geom::geography,
                        ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography
                    )::numeric, 0) AS distance_m
                FROM poi
                WHERE type = %s
                  AND ST_DWithin(
                        geom::geography,
                        ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography,
                        %s
                  )
                ORDER BY distance_m ASC
                LIMIT 20;
            """
            cur.execute(sql, (lon, lat, poi_type, lon, lat, radius_m))
            rows = [dict(r) for r in cur.fetchall()]
            conn.close()
            if rows:
                print(f"[Supabase] Returning {len(rows)} results")
                for r in rows:
                    r["source"]  = "Supabase PostGIS"
                    r["website"] = r.get("website") or ""
                return rows
        except Exception as e:
            print(f"[Supabase] Query error: {e}")
            try: conn.close()
            except: pass

    # TIER 2: OSM real-time
    osm_results = _try_realtime(poi_type, lat, lon, radius_m)
    if osm_results:
        return osm_results

    # TIER 3: Mock
    print(f"[MOCK] Using mock data for {poi_type}")
    return _generate_mock_pois(poi_type, lat, lon, radius_m)


# ── User Auth (Supabase) ───────────────────────────────────────────────────────

def db_create_user(username, password_hash, fullname, email=""):
    """Insert a new user. Returns True on success, False if username taken."""
    conn = get_connection()
    if not conn:
        return None  # DB unavailable — caller falls back to file auth
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO users (username, password_hash, fullname, email) VALUES (%s, %s, %s, %s)",
            (username, password_hash, fullname, email)
        )
        conn.commit()
        conn.close()
        return True
    except psycopg2.errors.UniqueViolation:
        conn.rollback(); conn.close()
        return False   # Username already taken
    except Exception as e:
        print(f"[Supabase] create_user error: {e}")
        try: conn.rollback(); conn.close()
        except: pass
        return None


def db_get_user(username):
    """Fetch user record by username. Returns dict or None."""
    conn = get_connection()
    if not conn:
        return None
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        row = cur.fetchone()
        conn.close()
        return dict(row) if row else None
    except Exception as e:
        print(f"[Supabase] get_user error: {e}")
        try: conn.close()
        except: pass
        return None


# ── Query History ──────────────────────────────────────────────────────────────

def save_query_history(raw_query, poi_type, location, fuzzy_term,
                       radius_m, result_count, possibility_avg,
                       session_id="", username=""):
    conn = get_connection()
    if conn:
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO query_history
                    (raw_query, poi_type, location, fuzzy_term,
                     radius_m, result_count, possibility_avg, session_id, username)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (raw_query, poi_type, location, fuzzy_term,
                  radius_m, result_count, possibility_avg, session_id, username))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"[Supabase] save_history error: {e}")


def get_query_history(limit=20, username=None):
    conn = get_connection()
    if conn:
        try:
            cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            if username:
                cur.execute(
                    "SELECT * FROM query_history WHERE username=%s ORDER BY created_at DESC LIMIT %s",
                    (username, limit)
                )
            else:
                cur.execute(
                    "SELECT * FROM query_history ORDER BY created_at DESC LIMIT %s",
                    (limit,)
                )
            rows = [dict(r) for r in cur.fetchall()]
            conn.close()
            return rows
        except Exception:
            try: conn.close()
            except: pass

    # Fallback mock history
    return [
        {"raw_query": "Find hospitals near Charminar",          "poi_type": "hospital",   "location": "charminar",           "fuzzy_term": "near",  "radius_m": 2000, "result_count": 7, "possibility_avg": 0.82, "created_at": "2026-03-12 10:30"},
        {"raw_query": "Show schools near Secunderabad station",  "poi_type": "school",     "location": "secunderabad station","fuzzy_term": "near",  "radius_m": 2000, "result_count": 4, "possibility_avg": 0.75, "created_at": "2026-03-12 10:25"},
        {"raw_query": "Find restaurants close to Hussain Sagar", "poi_type": "restaurant", "location": "hussain sagar",       "fuzzy_term": "close", "radius_m": 1500, "result_count": 8, "possibility_avg": 0.90, "created_at": "2026-03-12 10:20"},
    ]

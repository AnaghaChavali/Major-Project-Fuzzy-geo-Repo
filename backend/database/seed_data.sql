-- ============================================================
-- Fuzzy NLUI Spatial Database — Schema & Seed Data
-- PostGIS required: CREATE EXTENSION postgis;
-- ============================================================

-- Enable PostGIS
CREATE EXTENSION IF NOT EXISTS postgis;

-- ── POI Table ─────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS poi (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(255) NOT NULL,
    type        VARCHAR(100) NOT NULL,
    description TEXT,
    rating      NUMERIC(3,1) DEFAULT 0,
    address     TEXT,
    phone       VARCHAR(50),
    hours       VARCHAR(100),
    geom        GEOMETRY(Point, 4326) NOT NULL,
    created_at  TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS poi_geom_idx ON poi USING GIST(geom);
CREATE INDEX IF NOT EXISTS poi_type_idx ON poi(type);

-- ── Query History Table ───────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS query_history (
    id              SERIAL PRIMARY KEY,
    raw_query       TEXT NOT NULL,
    poi_type        VARCHAR(100),
    location        VARCHAR(255),
    fuzzy_term      VARCHAR(100),
    radius_m        INTEGER,
    result_count    INTEGER DEFAULT 0,
    possibility_avg NUMERIC(5,4) DEFAULT 0,
    created_at      TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- SEED DATA — Hyderabad POIs
-- ============================================================

-- HOSPITALS
INSERT INTO poi (name, type, description, rating, address, geom) VALUES
('Osmania General Hospital',   'hospital', 'Premier government hospital serving Hyderabad', 4.1, 'Afzalgunj, Hyderabad', ST_SetSRID(ST_MakePoint(78.4752, 17.3822), 4326)),
('Nizam Institute of Medical', 'hospital', 'NIMS — multispecialty referral hospital', 4.3, 'Punjagutta, Hyderabad', ST_SetSRID(ST_MakePoint(78.4472, 17.4089), 4326)),
('Apollo Hospitals Jubilee',   'hospital', 'Private super-specialty hospital', 4.5, 'Jubilee Hills, Hyderabad', ST_SetSRID(ST_MakePoint(78.4059, 17.4263), 4326)),
('Care Hospitals Hi-Tech City','hospital', 'Multi-specialty hospital in tech corridor', 4.2, 'Hi-Tech City, Hyderabad', ST_SetSRID(ST_MakePoint(78.3760, 17.4420), 4326)),
('Gandhi Hospital',            'hospital', 'Government hospital, Secunderabad', 3.9, 'Secunderabad, Hyderabad', ST_SetSRID(ST_MakePoint(78.5052, 17.4349), 4326)),
('Yashoda Hospital Somajiguda','hospital', 'Multi-specialty private hospital', 4.4, 'Somajiguda, Hyderabad', ST_SetSRID(ST_MakePoint(78.4551, 17.4194), 4326)),
('Rainbow Hospital Banjara',   'hospital', 'Pediatric hospital', 4.6, 'Banjara Hills', ST_SetSRID(ST_MakePoint(78.4480, 17.4130), 4326)),
('Kamineni Hospital LB Nagar', 'hospital', 'Multi-specialty hospital', 4.0, 'LB Nagar', ST_SetSRID(ST_MakePoint(78.5470, 17.3490), 4326)),
('Fernandez Hospital Nampally', 'hospital','Maternity and fertility hospital', 4.3, 'Nampally', ST_SetSRID(ST_MakePoint(78.4740, 17.3852), 4326)),
('Maxcure Hospital Madhapur',  'hospital', 'Hi-tech specialty hospital', 4.2, 'Madhapur', ST_SetSRID(ST_MakePoint(78.3893, 17.4497), 4326));

-- SCHOOLS
INSERT INTO poi (name, type, description, rating, address, geom) VALUES
('Hyderabad Public School Begumpet','school','Premier public school since 1923', 4.7, 'Begumpet, Hyderabad', ST_SetSRID(ST_MakePoint(78.4627, 17.4417), 4326)),
('Oakridge International School',  'school','IGCSE and IB curriculum', 4.5, 'Bachupally, Hyderabad', ST_SetSRID(ST_MakePoint(78.3930, 17.5033), 4326)),
('Meridian School Madhapur',       'school','CBSE school with good academics', 4.3, 'Madhapur', ST_SetSRID(ST_MakePoint(78.3890, 17.4510), 4326)),
('Johnson Grammar School KPHB',    'school','Grammar school with CBSE', 4.2, 'KPHB Colony', ST_SetSRID(ST_MakePoint(78.4140, 17.4844), 4326)),
('St. Anns School Secunderabad',   'school','Girls high school, Secunderabad', 4.4, 'Secunderabad', ST_SetSRID(ST_MakePoint(78.4988, 17.4328), 4326)),
('Little Flower High School Abids', 'school','English medium CBSE school', 4.3, 'Abids, Hyderabad', ST_SetSRID(ST_MakePoint(78.4785, 17.3929), 4326)),
('Bharatiya Vidya Bhavan Jubilee',  'school','Reputed CBSE school', 4.1, 'Jubilee Hills', ST_SetSRID(ST_MakePoint(78.4072, 17.4253), 4326)),
('Nalanda Vidyaniketan Dilsukhnagar','school','CBSE school', 4.0, 'Dilsukhnagar', ST_SetSRID(ST_MakePoint(78.5260, 17.3680), 4326));

-- RESTAURANTS
INSERT INTO poi (name, type, description, rating, address, geom) VALUES
('Paradise Biryani Secunderabad', 'restaurant','Iconic Hyderabadi biryani restaurant', 4.6, 'Secunderabad', ST_SetSRID(ST_MakePoint(78.5008, 17.4368), 4326)),
('Bawarchi Restaurant RTC Cross', 'restaurant','Famous biryani spot', 4.4, 'RTC Cross Roads', ST_SetSRID(ST_MakePoint(78.4838, 17.4217), 4326)),
('Ohris Banjara',                 'restaurant','Multi-cuisine fine dining', 4.3, 'Banjara Hills', ST_SetSRID(ST_MakePoint(78.4495, 17.4138), 4326)),
('Chutneys Banjara Hills',        'restaurant','South Indian breakfast restaurant', 4.5, 'Banjara Hills', ST_SetSRID(ST_MakePoint(78.4488, 17.4121), 4326)),
('Fusion9 Restaurant Madhapur',   'restaurant','Modern Indian cuisine', 4.2, 'Madhapur', ST_SetSRID(ST_MakePoint(78.3905, 17.4508), 4326)),
('Hotel Shadab Charminar',        'restaurant','Traditional Hyderabadi cuisine near Charminar', 4.7, 'Near Charminar', ST_SetSRID(ST_MakePoint(78.4755, 17.3625), 4326)),
('Jewel of Nizam',                'restaurant','Royal dining experience', 4.5, 'Banjara Hills', ST_SetSRID(ST_MakePoint(78.4490, 17.4155), 4326)),
('AB''s — Absolute Barbecues',    'restaurant','Premium BBQ buffet', 4.4, 'Kondapur', ST_SetSRID(ST_MakePoint(78.3700, 17.4677), 4326)),
('Cream Stone Jubilee Hills',     'restaurant','Ice cream and desserts', 4.6, 'Jubilee Hills', ST_SetSRID(ST_MakePoint(78.4075, 17.4248), 4326)),
('Chai Point Hitech City',        'restaurant','Chai and snacks café', 4.1, 'Hi-Tech City', ST_SetSRID(ST_MakePoint(78.3768, 17.4440), 4326));

-- PHARMACIES
INSERT INTO poi (name, type, description, rating, address, geom) VALUES
('Apollo Pharmacy Banjara Hills', 'pharmacy','24/7 Apollo pharmacy outlet', 4.3, 'Banjara Hills', ST_SetSRID(ST_MakePoint(78.4479, 17.4131), 4326)),
('MedPlus Pharmacy Ameerpet',     'pharmacy','Discount pharmacy chain', 4.2, 'Ameerpet', ST_SetSRID(ST_MakePoint(78.4475, 17.4372), 4326)),
('Wellness Forever Madhapur',     'pharmacy','Health and wellness pharmacy', 4.1, 'Madhapur', ST_SetSRID(ST_MakePoint(78.3899, 17.4501), 4326)),
('Frank Ross Pharmacy Abids',     'pharmacy','Pharmacy near Abids', 3.9, 'Abids', ST_SetSRID(ST_MakePoint(78.4779, 17.3935), 4326)),
('Vcare Pharmacy Secunderabad',   'pharmacy','Local pharmacy store', 4.0, 'Secunderabad', ST_SetSRID(ST_MakePoint(78.4990, 17.4350), 4326));

-- STATIONS
INSERT INTO poi (name, type, description, rating, address, geom) VALUES
('Secunderabad Junction',       'station','Major railway terminus', 4.2, 'Secunderabad', ST_SetSRID(ST_MakePoint(78.5013, 17.4344), 4326)),
('Hyderabad Deccan Station',    'station','Historic railway station', 4.0, 'Nampally', ST_SetSRID(ST_MakePoint(78.4734, 17.3850), 4326)),
('Kacheguda Station',           'station','South Central Railway station', 3.8, 'Kacheguda', ST_SetSRID(ST_MakePoint(78.4950, 17.3792), 4326)),
('Ameerpet Metro Station',      'station','Hyderabad Metro rail hub', 4.4, 'Ameerpet', ST_SetSRID(ST_MakePoint(78.4483, 17.4375), 4326)),
('Hitech City Metro Station',   'station','Metro station in tech hub', 4.5, 'Hi-Tech City', ST_SetSRID(ST_MakePoint(78.3772, 17.4435), 4326)),
('Miyapur Metro Station',       'station','End of Metro Blue Line', 4.3, 'Miyapur', ST_SetSRID(ST_MakePoint(78.3596, 17.4958), 4326));

-- PARKS
INSERT INTO poi (name, type, description, rating, address, geom) VALUES
('Lumbini Park',           'park','Lakeside park near Tank Bund', 4.3, 'Tank Bund, Hyderabad', ST_SetSRID(ST_MakePoint(78.4720, 17.4190), 4326)),
('KBR National Park',      'park','Urban forest and national park', 4.6, 'Jubilee Hills', ST_SetSRID(ST_MakePoint(78.4210, 17.4170), 4326)),
('Botanical Garden Kondapur','park','Serene botanical gardens', 4.2, 'Kondapur', ST_SetSRID(ST_MakePoint(78.3670, 17.4650), 4326)),
('Sanjeevaiah Park',        'park','Peaceful riverside park', 4.1, 'Necklace Road', ST_SetSRID(ST_MakePoint(78.4718, 17.4280), 4326));

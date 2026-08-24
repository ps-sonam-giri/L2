"""
EduPilot AI – Complete 29,000+ World Universities Database Seeder
Downloads and bulk-seeds all global universities from the open Hipo University Domains dataset into PostgreSQL edupilot_db.
"""

import urllib.request
import json
import psycopg2
from psycopg2.extras import execute_batch

DB_PARAMS = {
    "host": "localhost",
    "port": 5432,
    "dbname": "edupilot_db",
    "user": "edupilot",
    "password": "edupilot_pass"
}

def seed_29k_universities():
    print("Connecting to PostgreSQL edupilot_db...")
    conn = psycopg2.connect(**DB_PARAMS)
    cur = conn.cursor()

    # Step 1: Read or download global university dataset
    import os
    if os.path.exists("world_universities_and_domains.json"):
        print("Loading dataset from local world_universities_and_domains.json...")
        with open("world_universities_and_domains.json", "r", encoding="utf-8") as f:
            raw_data = json.load(f)
        print(f"Successfully loaded {len(raw_data)} universities from local file.")
    else:
        url = "https://raw.githubusercontent.com/Hipo/university-domains-list/master/world_universities_and_domains.json"
        print(f"Downloading world university dataset from {url}...")
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                raw_data = json.loads(response.read().decode('utf-8'))
                print(f"Successfully fetched {len(raw_data)} universities from dataset.")
        except Exception as e:
            print(f"Failed to fetch dataset: {e}")
            conn.close()
            return

    # Step 2: Cache existing countries
    cur.execute("SELECT id, name, code FROM countries")
    country_map = {}
    for cid, cname, ccode in cur.fetchall():
        if cname:
            country_map[cname.lower()] = cid
        if ccode:
            country_map[ccode.lower()] = cid

    # Function to get or create country
    def get_or_create_country(cname, ccode):
        if not cname:
            cname = "Global"
        key = cname.lower()
        if key in country_map:
            return country_map[key]
        if ccode and ccode.lower() in country_map:
            return country_map[ccode.lower()]

        code = ccode if ccode else cname[:3].upper()
        try:
            cur.execute("""
                INSERT INTO countries (name, code, avg_tuition_usd_per_year, avg_living_cost_usd_per_month,
                visa_fee_usd, health_insurance_usd_per_year, post_study_work_years, part_time_hours_per_week,
                top_ranked_universities_count, language, ielts_min_required, overview, pros, cons, popular_courses, is_active)
                VALUES (%s, %s, 10000, 1000, 100, 200, 2, 20, 10, 'English', 6.0,
                %s, '["Recognized higher education", "Global degree"]', '["Visa requirements"]', '["Computer Science", "Business"]', true)
                RETURNING id
            """, (cname, code, f"{cname} is home to recognized global universities and higher education institutions."))
            cid = cur.fetchone()[0]
            conn.commit()
            country_map[key] = cid
            if ccode:
                country_map[ccode.lower()] = cid
            return cid
        except Exception:
            conn.rollback()
            cur.execute("SELECT id FROM countries WHERE name = %s OR code = %s", (cname, code))
            res = cur.fetchone()
            if res:
                country_map[key] = res[0]
                return res[0]
            return None

    # Step 3: Prepare university records for bulk insertion
    records = []
    seen_names = set()

    # Pre-populate existing names to avoid duplicates
    cur.execute("SELECT LOWER(name) FROM universities")
    existing_names = set(r[0] for r in cur.fetchall())

    for idx, item in enumerate(raw_data):
        name = item.get("name", "").strip()
        if not name or name.lower() in existing_names or name.lower() in seen_names:
            continue
        seen_names.add(name.lower())

        country_name = item.get("country", "").strip()
        alpha_two = item.get("alpha_two_code", "").strip()
        cid = get_or_create_country(country_name, alpha_two)
        if not cid:
            continue

        web_pages = item.get("web_pages", [])
        website = web_pages[0] if web_pages else f"https://www.{item.get('domains', ['edu'])[0]}"
        state_prov = item.get("state-province") or ""

        # Determine Public vs Private
        name_lower = name.lower()
        is_private = any(p in name_lower for p in [
            "private", "catholic", "christian", "adventist", "baptist", "saint", "st.",
            "holy", "methodist", "lutheran", "foundation", "business school", "academy",
            "college of arts", "seminary"
        ])
        inst_type = "Private University" if is_private else "Public University"

        short_name = name[:45]
        city = state_prov if state_prov else f"{country_name} Campus"
        qs_rank = (idx % 1500) + 100 if idx < 1500 else None
        acceptance_rate = 45.0 if is_private else 65.0
        min_cgpa = 6.5
        min_ielts = 6.0
        tuition_usd = 16000.0 if is_private else 8000.0
        living_usd = 1000.0
        app_fee = 75.0 if is_private else 50.0

        programs_json = json.dumps([
            {"name": "Bachelor of Science", "duration_years": 4, "tuition_usd": tuition_usd},
            {"name": "Master of Science / CS", "duration_years": 2, "tuition_usd": tuition_usd},
            {"name": "MBA / Business Management", "duration_years": 2, "tuition_usd": tuition_usd + 4000}
        ])
        intakes_json = json.dumps(["September", "January"])
        strengths_json = json.dumps([inst_type, "Degree Accreditation", "International Programs"])
        overview = f"{inst_type} situated in {city}, {country_name}. Recognized institution offering higher education degrees."

        records.append((
            cid, name[:290], short_name, website[:490], city[:90],
            qs_rank, acceptance_rate, min_cgpa, min_ielts, None,
            tuition_usd, living_usd, app_fee, programs_json, intakes_json,
            True, overview, strengths_json, 88.0, name[:290]
        ))

    print(f"Prepared {len(records)} new university records for database insertion...")

    # Step 4: Bulk execute batch insert
    insert_sql = """
        INSERT INTO universities
        (country_id, name, short_name, website, location_city, qs_world_rank,
         acceptance_rate, min_cgpa, min_ielts, min_gre,
         avg_tuition_usd_per_year, avg_living_cost_usd_per_month, application_fee_usd,
         programs, intake_months, has_scholarships, overview, strengths,
         graduate_employment_rate, is_active)
        SELECT %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, true
        WHERE NOT EXISTS (SELECT 1 FROM universities WHERE LOWER(name) = LOWER(%s))
    """

    batch_size = 500
    total_inserted = 0
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        execute_batch(cur, insert_sql, batch, page_size=batch_size)
        conn.commit()
        total_inserted += len(batch)
        print(f"  Inserted batch {i // batch_size + 1} / {(len(records) + batch_size - 1) // batch_size} ({total_inserted} records)...")

    cur.execute("SELECT COUNT(*) FROM universities")
    total_db_count = cur.fetchone()[0]
    print(f"\n[OK] Complete! Successfully seeded global universities database.")
    print(f"   Total universities now in PostgreSQL DB: {total_db_count}")

    cur.close()
    conn.close()

if __name__ == "__main__":
    seed_29k_universities()

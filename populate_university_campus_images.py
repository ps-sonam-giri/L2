"""
EduPilot AI – Populate High-Quality University & Campus Building Images
"""

import psycopg2

conn = psycopg2.connect(
    host="localhost", port=5432,
    dbname="edupilot_db", user="edupilot", password="edupilot_pass"
)
cur = conn.cursor()

# Step 1: Ensure image_url column exists
cur.execute("ALTER TABLE universities ADD COLUMN IF NOT EXISTS image_url VARCHAR(500);")
conn.commit()

# Specific High-Res Famous Campus Landmarks
FAMOUS_CAMPUS_IMAGES = {
    "Harvard University": "https://images.unsplash.com/photo-1607237138185-eedd9c632b0b?auto=format&fit=crop&w=800&q=80",
    "Massachusetts Institute of Technology": "https://images.unsplash.com/photo-1564981797816-1043664bf78d?auto=format&fit=crop&w=800&q=80",
    "Stanford University": "https://images.unsplash.com/photo-1580582932707-520aed937b7b?auto=format&fit=crop&w=800&q=80",
    "Carnegie Mellon University": "https://images.unsplash.com/photo-1498243691581-b145c3f54a5a?auto=format&fit=crop&w=800&q=80",
    "University of Oxford": "https://images.unsplash.com/photo-1534447677768-be436bb09401?auto=format&fit=crop&w=800&q=80",
    "University of Cambridge": "https://images.unsplash.com/photo-1520986606214-8b456906c813?auto=format&fit=crop&w=800&q=80",
    "Technical University of Munich": "https://images.unsplash.com/photo-1592285850226-4579458e8996?auto=format&fit=crop&w=800&q=80",
    "ETH Zurich": "https://images.unsplash.com/photo-1534447677768-be436bb09401?auto=format&fit=crop&w=800&q=80",
    "National University of Singapore": "https://images.unsplash.com/photo-1523050854058-8df90110c9f1?auto=format&fit=crop&w=800&q=80",
    "University of Tokyo": "https://images.unsplash.com/photo-1503899036084-c55cdd92da26?auto=format&fit=crop&w=800&q=80",
    "Indian Institute of Science": "https://images.unsplash.com/photo-1562774053-701939374585?auto=format&fit=crop&w=800&q=80",
    "Politecnico di Milano": "https://images.unsplash.com/photo-1513694203232-719a280e022f?auto=format&fit=crop&w=800&q=80",
    "University of Melbourne": "https://images.unsplash.com/photo-1541829070764-84a7d30dd3f3?auto=format&fit=crop&w=800&q=80",
    "University of Toronto": "https://images.unsplash.com/photo-1523050854058-8df90110c9f1?auto=format&fit=crop&w=800&q=80",
    "Trinity College Dublin": "https://images.unsplash.com/photo-1590012314607-cda9d9b699ae?auto=format&fit=crop&w=800&q=80",
}

REGION_CAMPUS_GALLERY = [
    "https://images.unsplash.com/photo-1541339907198-e08756dedf3f?auto=format&fit=crop&w=800&q=80", # Classic library building
    "https://images.unsplash.com/photo-1562774053-701939374585?auto=format&fit=crop&w=800&q=80", # Red brick campus hall
    "https://images.unsplash.com/photo-1592285850226-4579458e8996?auto=format&fit=crop&w=800&q=80", # Modern glass & steel tech building
    "https://images.unsplash.com/photo-1523050854058-8df90110c9f1?auto=format&fit=crop&w=800&q=80", # University quad lawn
    "https://images.unsplash.com/photo-1580582932707-520aed937b7b?auto=format&fit=crop&w=800&q=80", # Palm quad courtyard
    "https://images.unsplash.com/photo-1498243691581-b145c3f54a5a?auto=format&fit=crop&w=800&q=80", # Clocktower campus hall
    "https://images.unsplash.com/photo-1534447677768-be436bb09401?auto=format&fit=crop&w=800&q=80", # Classical stone dome architecture
    "https://images.unsplash.com/photo-1513694203232-719a280e022f?auto=format&fit=crop&w=800&q=80", # Modern European facade
]

cur.execute("""
    SELECT u.id, u.name, c.name as country_name
    FROM universities u
    LEFT JOIN countries c ON u.country_id = c.id
""")
rows = cur.fetchall()

updated = 0
for idx, (uid, uname, cname) in enumerate(rows):
    # If famous uni match
    matched_img = None
    for key, url in FAMOUS_CAMPUS_IMAGES.items():
        if key.lower() in uname.lower():
            matched_img = url
            break
    
    if not matched_img:
        # Assign deterministic campus image based on ID index
        img_idx = idx % len(REGION_CAMPUS_GALLERY)
        matched_img = REGION_CAMPUS_GALLERY[img_idx]

    cur.execute("UPDATE universities SET image_url=%s WHERE id=%s", (matched_img, uid))
    updated += 1

conn.commit()
print(f"[OK] Successfully updated campus building images for all {updated} universities in database.")

cur.close()
conn.close()

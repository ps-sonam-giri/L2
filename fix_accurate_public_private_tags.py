"""
Accurate Public vs Private University Tag Classifier & PostgreSQL Updater
"""

import psycopg2

conn = psycopg2.connect(
    host="localhost", port=5432,
    dbname="edupilot_db", user="edupilot", password="edupilot_pass"
)
cur = conn.cursor()

# Step 1: Ensure institution_type column exists
cur.execute("ALTER TABLE universities ADD COLUMN IF NOT EXISTS institution_type VARCHAR(50);")
conn.commit()

# Step 2: Lists of known institutions and rule sets
KNOWN_PRIVATE = [
    "harvard", "stanford", "massachusetts institute of technology", "california institute of technology",
    "columbia university", "university of pennsylvania", "princeton university", "yale university",
    "cornell university", "carnegie mellon", "new york university", "johns hopkins", "northwestern university",
    "duke university", "university of southern california", "bits pilani", "vellore institute of technology",
    "srm institute", "amity university", "ashoka university", "manipal academy", "thapar institute",
    "singapore institute of management", "eu business school", "waseda university", "keio university",
    "constructor university", "frankfurt school of finance", "gisma university", "munich business school",
    "bond university", "torrens university", "hec paris", "insead", "essec business school", "escp business school",
    "regent's university london", "the university of law", "bpp university", "quest university canada",
    "trinity western", "ie university", "iese business school", "esade business school", "universidad de navarra",
    "bocconi university", "luiss guido carli", "american university in cairo", "german university in cairo",
    "british university in egypt", "tecnológico de monterrey", "universidad iberoamericana", "american university of sharjah",
    "nyu abu dhabi", "wollongong university in dubai", "sp jain school", "king abdullah university of science and technology",
    "prince sultan university", "yonsei university", "korea university", "sungkyunkwan university",
    "hanyang university", "ewha womans university", "duke kunshan university", "nyu shanghai",
    "fgv fundação getulio vargas", "puc-rio", "jönköping university", "griffith college dublin", "dublin business school"
]

EXPLICIT_PRIVATE_KEYWORDS = [
    "private", "privat", "catholic", "adventist", "baptist", "methodist", "lutheran",
    "seminary", "proprietary", "corporation", "inc.", "pvt"
]

PUBLIC_KEYWORDS = [
    "state", "national", "public", "federal", "government", "imperial", "municipal", "county",
    "city university", "university of california", "university of texas", "university of michigan",
    "university of oxford", "university of cambridge", "university of toronto", "technical university of munich",
    "indian institute of technology", "national university of singapore", "eth zurich", "ludwig maximilian",
    "rwth aachen", "heidelberg university", "humboldt university", "free university of berlin",
    "karlsruhe institute", "university of melbourne", "university of sydney", "australian national university",
    "university of queensland", "monash university", "unsw", "university of western australia",
    "indian institute of science", "delhi university", "jawaharlal nehru", "university of tokyo",
    "kyoto university", "osaka university", "peking university", "tsinghua university", "zhejiang university",
    "fudan university", "ecole polytechnique", "sorbonne university", "psl university", "universitat de barcelona",
    "sapienza university", "politecnico di milano", "politecnico di torino", "khalifa university",
    "united arab emirates university", "university of cape town", "universidade de são paulo", "unam",
    "cairo university", "ain shams", "alexandria university"
]

cur.execute("SELECT id, name, strengths, overview FROM universities")
rows = cur.fetchall()

pub_count = 0
priv_count = 0

for uid, name, strengths, overview in rows:
    nl = name.lower()
    st_str = str(strengths or "").lower()
    ov_str = str(overview or "").lower()

    # Rule 1: Check known private list
    is_priv = any(p in nl for p in KNOWN_PRIVATE)

    # Rule 2: Check explicit private keywords
    if not is_priv:
        is_priv = any(k in nl or k in st_str for k in EXPLICIT_PRIVATE_KEYWORDS)

    # Rule 3: If matches public keywords and not explicit private -> Public
    if not is_priv:
        is_pub = any(k in nl or k in st_str or k in ov_str for k in PUBLIC_KEYWORDS)
        inst_type = "Private" if is_priv else "Public"
    else:
        inst_type = "Private"

    if inst_type == "Private":
        priv_count += 1
    else:
        pub_count += 1

    cur.execute("UPDATE universities SET institution_type=%s WHERE id=%s", (inst_type, uid))

conn.commit()
print(f"\n[OK] Classification & Database Update Complete!")
print(f"   Total Universities Processed: {len(rows)}")
print(f"   Public Universities: {pub_count}")
print(f"   Private Universities: {priv_count}")

cur.close()
conn.close()

"""
Update Public / Private tags for all global universities in PostgreSQL database edupilot_db.
"""

import psycopg2
import json

conn = psycopg2.connect(
    host="localhost", port=5432,
    dbname="edupilot_db", user="edupilot", password="edupilot_pass"
)
cur = conn.cursor()

KNOWN_PRIVATE_UNIS = [
    "Harvard University", "Stanford University", "Massachusetts Institute of Technology",
    "California Institute of Technology", "Columbia University", "University of Pennsylvania",
    "Princeton University", "Yale University", "Cornell University", "Carnegie Mellon University",
    "New York University", "Johns Hopkins University", "Northwestern University", "Duke University",
    "University of Southern California", "BITS Pilani", "Vellore Institute of Technology",
    "SRM Institute of Science and Technology", "Amity University", "Ashoka University",
    "Manipal Academy of Higher Education", "Thapar Institute of Engineering & Technology",
    "Singapore Institute of Management", "EU Business School Geneva", "International Institute for Management Development",
    "Waseda University", "Keio University", "Ritsumeikan Asia Pacific University",
    "Constructor University", "Frankfurt School of Finance & Management", "GISMA University of Applied Sciences",
    "EU Business School Munich", "Munich Business School", "Bond University", "Torrens University Australia",
    "HEC Paris", "INSEAD", "ESSEC Business School", "ESCP Business School", "Regent's University London",
    "The University of Law", "BPP University", "Quest University Canada", "Trinity Western University",
    "IE University", "IESE Business School", "ESADE Business School", "Universidad de Navarra",
    "Bocconi University", "LUISS Guido Carli", "Cattolica del Sacro Cuore", "American University in Cairo",
    "German University in Cairo", "British University in Egypt", "Tecnológico de Monterrey",
    "Universidad Iberoamericana", "Universidad de las Américas Puebla", "American University of Sharjah",
    "NYU Abu Dhabi", "Wollongong University in Dubai", "SP Jain School of Global Management",
    "King Abdullah University of Science and Technology", "Prince Sultan University",
    "POSTECH", "Yonsei University", "Korea University", "Sungkyunkwan University",
    "Hanyang University", "Ewha Womans University", "Duke Kunshan University", "NYU Shanghai",
    "FGV Fundação Getulio Vargas", "PUC-Rio", "Jönköping University", "Griffith College Dublin",
    "Dublin Business School", "Hong Kong Shue Yan University", "Fu Jen Catholic University"
]

cur.execute("SELECT id, name, strengths, overview FROM universities")
rows = cur.fetchall()

updated = 0
for uid, name, strengths, overview in rows:
    is_private_known = any(p.lower() in name.lower() for p in KNOWN_PRIVATE_UNIS)
    if is_private_known:
        curr_strengths = strengths if isinstance(strengths, list) else json.loads(strengths or "[]")
        if "Private University" not in curr_strengths:
            curr_strengths.insert(0, "Private University")
        
        curr_overview = overview or ""
        if "private" not in curr_overview.lower():
            curr_overview = f"Private University. {curr_overview}"
        
        cur.execute(
            "UPDATE universities SET strengths=%s, overview=%s WHERE id=%s",
            (json.dumps(curr_strengths), curr_overview, uid)
        )
        updated += 1

conn.commit()
print(f"Successfully tagged {updated} private universities in database.")

cur.close()
conn.close()

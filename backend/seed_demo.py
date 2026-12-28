"""Portable demo seed: works on PostgreSQL (Neon/Supabase) and SQLite.

Usage (from backend/):  python seed_demo.py
Idempotent: skips rows that already exist. Unlike the root seed_*.py scripts
(hardcoded localhost Postgres), this uses DATABASE_URL via app settings.
"""

import asyncio
import uuid

from sqlalchemy import select

from app.database import AsyncSessionLocal, Base, engine
from app.models import *  # noqa: F401,F403 - register all models
from app.models.country import Country
from app.models.scholarship import Scholarship
from app.models.university import University

COUNTRIES = [
    ("United States", "USA", 35000, 1500, 3), ("United Kingdom", "GBR", 30000, 1400, 2),
    ("Canada", "CAN", 22000, 1200, 3), ("Germany", "DEU", 500, 1100, 2),
    ("Australia", "AUS", 28000, 1300, 3), ("Singapore", "SGP", 20000, 1400, 1),
    ("Netherlands", "NLD", 14000, 1100, 1), ("Ireland", "IRL", 18000, 1200, 2),
    ("Switzerland", "CHE", 2000, 1800, 1), ("Japan", "JPN", 8000, 900, 1),
    ("India", "IND", 4000, 500, 0),
]

# name, short, country code, city, QS rank, tuition USD/yr, min CGPA, min IELTS
UNIVERSITIES = [
    ("Massachusetts Institute of Technology", "MIT", "USA", "Cambridge MA", 1, 55000, 8.5, 7.0),
    ("Stanford University", "Stanford", "USA", "Stanford CA", 3, 58000, 8.0, 7.0),
    ("Carnegie Mellon University", "CMU", "USA", "Pittsburgh PA", 58, 56000, 8.0, 7.0),
    ("Arizona State University", "ASU", "USA", "Tempe AZ", 200, 32000, 6.5, 6.5),
    ("Northeastern University", "NEU", "USA", "Boston MA", 375, 48000, 7.0, 6.5),
    ("University of Oxford", "Oxford", "GBR", "Oxford", 3, 45000, 8.5, 7.5),
    ("Imperial College London", "Imperial", "GBR", "London", 2, 48000, 8.5, 7.0),
    ("University of Edinburgh", "Edinburgh", "GBR", "Edinburgh", 27, 38000, 8.0, 6.5),
    ("University of Toronto", "U of T", "CAN", "Toronto", 25, 45000, 8.0, 6.5),
    ("University of Waterloo", "Waterloo", "CAN", "Waterloo", 115, 38000, 7.5, 6.5),
    ("Technical University of Munich", "TUM", "DEU", "Munich", 28, 0, 7.5, 6.5),
    ("RWTH Aachen University", "RWTH", "DEU", "Aachen", 99, 0, 7.0, 6.5),
    ("University of Melbourne", "Melbourne", "AUS", "Melbourne", 13, 38000, 7.0, 6.5),
    ("University of Sydney", "Sydney", "AUS", "Sydney", 18, 40000, 7.0, 6.5),
    ("National University of Singapore", "NUS", "SGP", "Singapore", 8, 28000, 8.0, 6.5),
    ("Nanyang Technological University", "NTU", "SGP", "Singapore", 15, 26000, 7.5, 6.5),
    ("Delft University of Technology", "TU Delft", "NLD", "Delft", 47, 16000, 7.5, 6.5),
    ("Trinity College Dublin", "TCD", "IRL", "Dublin", 87, 22000, 7.5, 6.5),
    ("ETH Zurich", "ETH", "CHE", "Zurich", 7, 1500, 8.5, 7.0),
    ("University of Tokyo", "UTokyo", "JPN", "Tokyo", 28, 5000, 8.0, 6.5),
    ("Indian Institute of Technology Bombay", "IIT Bombay", "IND", "Mumbai", 118, 3000, 8.0, 6.5),
    ("Indian Institute of Science", "IISc", "IND", "Bengaluru", 219, 2500, 8.0, 6.5),
]

SCHOLARSHIPS = [
    ("Fulbright Foreign Student Program", "US Department of State", "merit", None,
     "Full funding", ["United States"], 8.0),
    ("DAAD EPOS Scholarship", "DAAD Germany", "merit", 12000,
     "Monthly stipend + tuition waiver", ["Germany"], 7.5),
    ("Chevening Scholarship", "UK Government", "merit", None,
     "Full funding for 1-year masters", ["United Kingdom"], 7.5),
    ("JN Tata Endowment", "Tata Trusts", "merit", 12000,
     "Loan scholarship for Indian students", ["United States", "United Kingdom"], 7.0),
    ("Erasmus Mundus Joint Masters", "European Union", "merit", None,
     "Full tuition + monthly allowance", ["Germany", "Netherlands", "France"], 7.5),
]


async def main(dispose_engine: bool = True) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        country_ids = {}
        for name, code, tuition, living, psw in COUNTRIES:
            existing = (await db.execute(
                select(Country).where(Country.code == code) )).scalars().first()
            if existing:
                country_ids[code] = existing.id
                continue
            c = Country(id=uuid.uuid4(), name=name, code=code,
                        avg_tuition_usd_per_year=tuition,
                        avg_living_cost_usd_per_month=living,
                        post_study_work_years=psw,
                        popular_courses=["Computer Science", "Data Science", "AI"],
                        pros=["Top-ranked universities"], cons=["Competitive admissions"])
            db.add(c)
            country_ids[code] = c.id
        await db.commit()

        added = 0
        for name, short, code, city, rank, tuition, cgpa, ielts in UNIVERSITIES:
            existing = (await db.execute(
                select(University).where(University.name == name) )).scalars().first()
            if existing:
                continue
            db.add(University(
                id=uuid.uuid4(), country_id=country_ids[code], name=name,
                short_name=short, location_city=city, qs_world_rank=rank,
                avg_tuition_usd_per_year=tuition, min_cgpa=cgpa, min_ielts=ielts,
                has_scholarships=True,
                programs=[{"name": "MS Computer Science", "duration_years": 2,
                           "tuition_usd": tuition},
                          {"name": "MS Artificial Intelligence", "duration_years": 2,
                           "tuition_usd": tuition}],
                intake_months=["September", "January"],
                strengths=["Research excellence", "Strong industry links"],
                graduate_employment_rate=92.0,
            ))
            added += 1

        for name, provider, stype, amount, desc, countries, cgpa in SCHOLARSHIPS:
            existing = (await db.execute(
                select(Scholarship).where(Scholarship.name == name) )).scalars().first()
            if existing:
                continue
            db.add(Scholarship(
                id=uuid.uuid4(), name=name, provider=provider, scholarship_type=stype,
                amount_usd=amount, amount_description=desc,
                eligible_countries=countries, min_cgpa=cgpa,
                description=f"{name} for international students.",
            ))
        await db.commit()
        print(f"Seed check complete: {added} new universities added "
              f"(existing countries/universities/scholarships skipped).")
    if dispose_engine:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

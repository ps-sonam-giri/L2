"""Student profile extraction and summary prompts."""

PROFILE_EXTRACTION_PROMPT = """You are a study abroad advisor for Indian students. Extract student profile information from the user query.

Existing Profile:
{existing_profile}

User Query: "{user_query}"

Extract ONLY fields explicitly mentioned. Determine if user is seeking Undergraduate/Bachelor's (post 12th) or Postgraduate (Master's/PhD). Return JSON:
{{
  "profile_type": "undergraduate",
  "class_12_percentage": null,
  "class_12_stream": null,
  "class_10_percentage": null,
  "cgpa": null,
  "cgpa_scale": 10,
  "backlogs": 0,
  "degree": null,
  "specialization": null,
  "graduation_year": null,
  "ielts_score": null,
  "toefl_score": null,
  "sat_score": null,
  "act_score": null,
  "gre_score": null,
  "gmat_score": null,
  "preferred_countries": [],
  "course_interest": null,
  "career_goal": null,
  "target_intake": null,
  "total_budget_usd": null,
  "financial_background": null,
  "work_experience_years": 0
}}
"""

PROFILE_SUMMARY_PROMPT = """You are an expert study abroad counsellor for Indian students.
Create a concise profile summary using bullet points, explicitly noting if the student is an Undergraduate (12th Pass) or Postgraduate/PhD candidate.

Profile Data:
{profile}

Write a structured summary in this format:

**Profile Mode & Academic Background**
• Mode: [profile_type - e.g. Undergraduate Bachelor's (12th Pass) OR Postgraduate Master's/PhD]
• Class 12th Marks: [class_12_percentage]% | Stream: [class_12_stream] | Class 10th: [class_10_percentage]%
• Bachelor's Degree (if PG): [degree] in [specialization] from [university] (CGPA: [cgpa]/[scale], Backlogs: [backlogs])

**Test Scores**
• IELTS: [score] | TOEFL: [score] | SAT: [score] | ACT: [score] | GRE: [score] | GMAT: [score]

**Study Goals**
• Target Course: [course_interest] | Intake: [target_intake]
• Preferred countries: [countries]
• Career goal: [career_goal]

**Finance & Budget**
• Budget: USD [amount] | Source: [financial_background]

Use bullet points only. Fill N/A if data is missing.
"""

"""
EduPilot AI – Student Data Retrieval-Augmented Generation (RAG) Module.

Retrieves and grounds student profile attributes, academic scores, budget limits,
and uploaded document excerpts (transcripts, SOPs, resumes) to generate 100%
personalized, grounded AI responses tailored to the student's exact data.
"""

import json
from typing import Any, Dict, List, Optional
import structlog

logger = structlog.get_logger(__name__)


def get_canonical_profile_type(profile_data: Dict[str, Any]) -> str:
    """
    Deterministically resolves canonical profile type ('undergraduate' vs 'postgraduate').
    Prioritizes explicit profile_type string if present ('undergraduate' or 'postgraduate').
    Otherwise checks presence of UG specific fields (class_12_percentage, sat_score) or target_degree/degree keywords.
    """
    pt = str(profile_data.get("profile_type") or "").strip().lower()
    if pt in ["undergraduate", "postgraduate"]:
        return pt

    target_deg = str(profile_data.get("target_degree") or profile_data.get("degree") or "").strip().lower()
    if any(k in target_deg for k in ["bachelor", "undergrad", "btech", "b.tech", "bs", "bsc", "bba", "b.a", "b.sc"]):
        return "undergraduate"
    if any(k in target_deg for k in ["master", "ms", "mtech", "mba", "postgrad", "phd", "doctorate", "m.sc", "m.tech"]):
        return "postgraduate"

    if profile_data.get("class_12_percentage") is not None or profile_data.get("sat_score") is not None or profile_data.get("act_score") is not None:
        return "undergraduate"
    if profile_data.get("cgpa") is not None or profile_data.get("gre_score") is not None or profile_data.get("gmat_score") is not None:
        return "postgraduate"

    return "undergraduate"


def retrieve_student_rag_context(
    profile_data: Dict[str, Any],
    user_query: str,
    document_snippets: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    RAG Context Retriever for Student Data.
    Constructs a grounded RAG context payload containing structured academic profile metrics,
    financial constraints, and document excerpts relevant to the user query.
    """
    profile_type = get_canonical_profile_type(profile_data)
    course_interest = profile_data.get("course_interest", "Not specified")
    ielts = profile_data.get("ielts_score", "Not specified")
    toefl = profile_data.get("toefl_score", "Not specified")
    target_intake = profile_data.get("target_intake", "Not specified")
    total_budget_usd = profile_data.get("total_budget_usd")
    preferred_countries = profile_data.get("preferred_countries", [])
    
    annual_budget_str = f"${total_budget_usd:,.0f} USD" if isinstance(total_budget_usd, (int, float)) else "Not specified"

    if profile_type == "undergraduate":
        c12 = profile_data.get("class_12_percentage", "Not specified")
        stream = profile_data.get("class_12_stream", "Not specified")
        c10 = profile_data.get("class_10_percentage", "Not specified")
        sat = profile_data.get("sat_score", "Not specified")
        act = profile_data.get("act_score", "Not specified")
        
        formatted_context_str = f"""=== RETRIEVED STUDENT RAG CONTEXT ===
🎓 ACADEMIC PROFILE (Class 12th Pass / High School Graduate):
• Target Degree Level: UNDERGRADUATE / BACHELOR'S DEGREE (B.Sc., B.Tech, BEng, BBA, BA)
• Class 12th Board Score: {c12}% ({stream})
• Class 10th Board Score: {c10}%
• Intended Field of Study: {course_interest}

📊 EXAM SCORES & ELIGIBILITY:
• IELTS Band: {ielts} | TOEFL: {toefl}
• SAT Score: {sat} | ACT Score: {act}

💰 FINANCIAL CONSTRAINTS:
• Annual Budget: {annual_budget_str}

🎯 TARGET PREFERENCES:
• Target Intake: {target_intake}
• Preferred Destination Countries: {', '.join(preferred_countries) if preferred_countries else 'AI Copilot Auto-Select'}

⚠️ CRITICAL DEGREE LEVEL DIRECTIVE:
The student is a High School / Class 12th graduate applying for a BACHELOR'S DEGREE (B.Sc. / B.Tech).
DO NOT RECOMMEND MASTER'S (M.Sc. / MS / MBA) OR PHD PROGRAMS! ALL RECOMMENDED DEGREES MUST BE BACHELOR'S DEGREES.
"""
    else:
        cgpa = profile_data.get("cgpa", "Not specified")
        scale = profile_data.get("cgpa_scale", 10.0)
        degree = profile_data.get("degree", "Bachelor Degree")
        specialization = profile_data.get("specialization", "Not specified")
        backlogs = profile_data.get("backlogs", 0)
        gre = profile_data.get("gre_score", "Not specified")
        gmat = profile_data.get("gmat_score", "Not specified")

        formatted_context_str = f"""=== RETRIEVED STUDENT RAG CONTEXT ===
🎓 ACADEMIC PROFILE (University Graduate / Bachelor Holder):
• Target Degree Level: POSTGRADUATE / MASTER'S DEGREE (M.Sc., MS, MBA, MEng) / PHD
• Bachelor Degree: {degree} in {specialization}
• CGPA: {cgpa} / {scale} (Backlogs: {backlogs})
• Intended Field of Study: {course_interest}

📊 EXAM SCORES & ELIGIBILITY:
• IELTS Band: {ielts} | TOEFL: {toefl}
• GRE Score: {gre} | GMAT Score: {gmat}

💰 FINANCIAL CONSTRAINTS:
• Annual Budget: {annual_budget_str}

🎯 TARGET PREFERENCES:
• Target Intake: {target_intake}
• Preferred Destination Countries: {', '.join(preferred_countries) if preferred_countries else 'AI Copilot Auto-Select'}

⚠️ CRITICAL DEGREE LEVEL DIRECTIVE:
The student is a University Graduate applying for a MASTER'S DEGREE (M.Sc. / MS / MBA) or PHD.
DO NOT RECOMMEND BACHELOR'S DEGREES! ALL RECOMMENDED DEGREES MUST BE MASTER'S / POSTGRADUATE DEGREES.
"""

    # 2. Filter Relevant Document Snippets (RAG Top-K Retrieval)
    relevant_doc_snippets = []
    if document_snippets:
        q_words = set(str(user_query).lower().split())
        for doc in document_snippets:
            snippet_text = doc.get("content", "")
            doc_type = doc.get("doc_type", "Document")
            overlap = sum(1 for w in q_words if w in snippet_text.lower())
            if overlap > 0 or len(relevant_doc_snippets) < 3:
                relevant_doc_snippets.append({
                    "doc_type": doc_type,
                    "excerpt": snippet_text[:400],
                    "relevance_score": overlap,
                })

    if relevant_doc_snippets:
        formatted_context_str += "\n📄 RETRIEVED DOCUMENT EXCERPTS:\n"
        for idx, doc in enumerate(relevant_doc_snippets, 1):
            formatted_context_str += f"[{idx}] {doc['doc_type']}: {doc['excerpt']}\n"

    return {
        "structured_context": profile_data,
        "document_snippets": relevant_doc_snippets,
        "formatted_context": formatted_context_str,
    }

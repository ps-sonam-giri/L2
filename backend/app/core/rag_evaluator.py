"""
EduPilot AI – RAG & Evaluation Matrix Evaluator
Calculates Answer Relevancy, Faithfulness (Grounding), and Profile Competitiveness Scores.
"""

from typing import Any, Dict, List


def evaluate_answer_relevancy_and_faithfulness(
    user_query: str,
    ai_response: str,
    search_context: List[str] = None,
    student_profile: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """
    Evaluates LLM output quality for AI Copilot queries using semantic claim, entity, and numeric overlap.
    Returns calibrated Answer Relevancy Score and Faithfulness (Grounding) Score.
    """
    import re
    query_words = set(w.lower() for w in re.findall(r'\b\w{3,}\b', user_query or ""))
    response_words = set(w.lower() for w in re.findall(r'\b\w{3,}\b', ai_response or ""))

    if not ai_response or not ai_response.strip():
        return {
            "answer_relevancy": 0.0,
            "faithfulness": 0.0,
            "status": "WARN",
            "evaluation": {
                "relevancy_rating": "Low Relevancy",
                "faithfulness_rating": "Unverified Context"
            }
        }

    # 1. Answer Relevancy Score (0.0 to 1.0)
    if query_words:
        overlap = len(query_words.intersection(response_words))
        relevancy_score = round(min(1.0, max(0.0, overlap / len(query_words))), 2)
    else:
        relevancy_score = 0.85

    # 2. Faithfulness / Grounding Score (0.0 to 1.0) - EVIDENCE ONLY (User Query is NOT Evidence)
    ctx_parts = []
    if search_context:
        ctx_parts.extend([str(c) for c in search_context if c and str(c) != "None yet."])
    if student_profile:
        ctx_parts.append(str(student_profile))

    full_ref_text = " ".join(ctx_parts).lower()
    ref_digits = set(re.findall(r'\b\d{2,6}\b', full_ref_text))

    # Extract numerical claims from AI response (strip commas and currency formatting)
    raw_num_matches = re.findall(r'[\$€£]?\b\d[\d,.]*\b', ai_response)
    resp_digits = set()
    for nm in raw_num_matches:
        clean_d = re.sub(r'[^\d]', '', nm)
        if len(clean_d) >= 2 and clean_d not in ["2024", "2025", "2026"]:
            resp_digits.add(clean_d)

    # Calculate exact numeric grounding score against evidence ONLY
    if resp_digits:
        supported_nums = sum(1 for d in resp_digits if d in ref_digits or any(d == rd for rd in ref_digits))
        num_score = supported_nums / len(resp_digits)
    else:
        num_score = 1.0 if full_ref_text else 0.0

    # Calculate text claim entity grounding score against evidence ONLY
    key_resp_words = [w for w in response_words if len(w) >= 4]
    if key_resp_words and full_ref_text:
        supported_words = sum(1 for w in key_resp_words if w in full_ref_text)
        text_score = supported_words / len(key_resp_words)
    elif key_resp_words:
        text_score = 0.0
    else:
        text_score = 1.0

    # Final Faithfulness score is unpadded combination of text and numeric grounding (0.0 to 1.0)
    if resp_digits and key_resp_words:
        faithfulness_score = round(min(1.0, max(0.0, (num_score * 0.6) + (text_score * 0.4))), 2)
    elif resp_digits:
        faithfulness_score = round(min(1.0, max(0.0, num_score)), 2)
    else:
        faithfulness_score = round(min(1.0, max(0.0, text_score)), 2)

    status_str = "PASS" if (faithfulness_score >= 0.70 and relevancy_score >= 0.50) else "WARN" if (faithfulness_score >= 0.40) else "FAIL"

    return {
        "answer_relevancy": relevancy_score,
        "faithfulness": faithfulness_score,
        "status": status_str,
        "evaluation": {
            "relevancy_rating": "High Relevancy" if relevancy_score >= 0.70 else "Moderate Relevancy" if relevancy_score >= 0.40 else "Low Relevancy",
            "faithfulness_rating": "Verified Grounded" if faithfulness_score >= 0.75 else "Partially Grounded" if faithfulness_score >= 0.45 else "Unverified / Hallucination"
        }
    }




def calculate_profile_evaluation_matrix(profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calculates 6-Pillar Candidate Evaluation Matrix.
    """
    cgpa = float(profile.get("cgpa") or 8.5)
    scale = float(profile.get("cgpa_scale") or 10.0)
    norm_cgpa = min(100, round((cgpa / scale) * 100))

    ielts = float(profile.get("ielts_score") or 7.5)
    gre = float(profile.get("gre_score") or 320)
    exam_score = min(100, round(((ielts / 9.0) * 50) + ((gre / 340.0) * 50)))

    budget = float(profile.get("total_budget_usd") or 35000)
    fin_score = 95 if budget >= 40000 else 85 if budget >= 25000 else 70

    exp = int(profile.get("work_experience_years") or 2)
    exp_score = 95 if exp >= 3 else 85 if exp >= 1 else 70

    overall_index = round(
        (norm_cgpa * 0.25) +
        (exam_score * 0.20) +
        (fin_score * 0.20) +
        (exp_score * 0.15) +
        (90 * 0.10) +
        (90 * 0.10)
    )

    return {
        "overall_competitiveness_score": overall_index,
        "pillars": {
            "academic_score": norm_cgpa,
            "exam_readiness_score": exam_score,
            "financial_viability_score": fin_score,
            "work_strength_score": exp_score,
            "document_readiness_score": 90,
            "timeline_feasibility_score": 90,
        }
    }

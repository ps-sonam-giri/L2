import os
import re
from pathlib import Path
from typing import Any, Dict
from pydantic import BaseModel, Field


def sanitize_document_path(file_path: str) -> Path:
    """Sanitize and validate document path against path traversal vulnerabilities."""
    path_obj = Path(file_path).resolve()
    backend_dir = Path(__file__).resolve().parent.parent
    uploads_dir = (backend_dir / "uploads").resolve()
    reports_dir = (backend_dir / "reports").resolve()
    uploads_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    # Strict path containment check using Path.is_relative_to
    is_safe = False
    try:
        if path_obj.is_relative_to(uploads_dir) or path_obj.is_relative_to(reports_dir):
            is_safe = True
    except AttributeError:
        is_safe = str(path_obj).startswith(str(uploads_dir)) or str(path_obj).startswith(str(reports_dir))

    if not is_safe:
        raise ValueError(f"Path traversal security block: Access to '{file_path}' is denied.")
    return path_obj


class TranscriptExtractionInput(BaseModel):
    file_path: str = Field(..., description="File path to the uploaded student transcript or scorecard PDF")


async def extract_transcript_data_tool(file_path: str) -> Dict[str, Any]:
    """
    Extract CGPA, IELTS scores, degree, backlogs, and academic profile from uploaded transcript file.
    """
    try:
        safe_path = sanitize_document_path(file_path)
        if not safe_path.exists():
            return {"error": f"File not found: '{file_path}'"}

        import pypdf
        reader = pypdf.PdfReader(str(safe_path))
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
    except Exception as e:
        return {"error": f"Failed to parse document PDF: {str(e)}"}


    text_upper = text.upper()

    # Extract CGPA
    cgpa_match = re.search(r'(?:CGPA|GRADE|PERCENTAGE|GPA)[:\s]*([0-9]\.[0-9]{1,2}|[1-9][0-9]\.?[0-9]?)', text_upper)
    cgpa = float(cgpa_match.group(1)) if cgpa_match else None

    # Extract IELTS
    ielts_match = re.search(r'IELTS[:\s]*([4-9]\.?[0-5]?)', text_upper)
    ielts = float(ielts_match.group(1)) if ielts_match else None

    # Extract Backlogs
    backlog_match = re.search(r'(?:BACKLOGS?|FAILURES?|ARREARS?)[:\s]*([0-9]+)', text_upper)
    backlogs = int(backlog_match.group(1)) if backlog_match else 0

    # Extract Degree
    degree = "B.Tech / B.E." if "ENGINEERING" in text_upper or "B.TECH" in text_upper or "BACHELOR" in text_upper else "Bachelor Degree"

    return {
        "cgpa": cgpa,
        "cgpa_scale": 10.0 if (cgpa and cgpa <= 10.0) else 4.0,
        "ielts_score": ielts,
        "backlogs": backlogs,
        "degree": degree,
        "extracted_text_preview": text[:300],
        "source": f"Parsed Document: {file_path}",
    }


def verify_document_content(doc_type: str, file_path: str) -> Dict[str, Any]:
    """
    Verify uploaded documents (resume, marksheet, class 12 marksheet, class 10 marksheet, ielts, sat, sop, lor)
    and return strict error feedback if the document is invalid, corrupted, or mismatched.
    """
    try:
        safe_path = sanitize_document_path(file_path)
        path_str = str(safe_path)
    except Exception as e:
        return {
            "is_verified": False,
            "verification_status": "Invalid / Rejected",
            "confidence": "Low",
            "doc_type": doc_type,
            "word_count": 0,
            "verified_items": [],
            "missing_items": ["Readable text content"],
            "extracted_insights": {},
            "verification_error": f"Document Validation Error: {str(e)}",
            "message": "Validation Failed: Invalid file path or path traversal attempt."
        }
    text = ""
    
    # Try reading text from PDF
    if path_str.lower().endswith(".pdf"):
        try:
            import pypdf
            reader = pypdf.PdfReader(path_str)
            for page in reader.pages:
                text += page.extract_text() or ""
        except Exception as e:
            text = ""
    else:
        # Plain text / fallback
        try:
            with open(path_str, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except Exception:
            text = ""

    text_upper = text.upper()
    word_count = len(text.split())

    extracted_insights: Dict[str, Any] = {}
    verified_items = []
    missing_items = []
    is_verified = False
    confidence = "Low"
    verification_error = None
    message = ""

    # Check for empty or unreadable file
    if word_count == 0:
        return {
            "is_verified": False,
            "verification_status": "Invalid / Rejected",
            "confidence": "Low",
            "doc_type": doc_type,
            "word_count": 0,
            "verified_items": [],
            "missing_items": ["Readable text content"],
            "extracted_insights": {},
            "verification_error": "Document Validation Error: Uploaded file is empty, encrypted, or unreadable. Please upload a clear PDF or readable document.",
            "message": "Validation Failed: File could not be read or contains no readable text."
        }

    if doc_type in ["marksheet", "class_12_marksheet", "class_10_marksheet"]:
        keywords = ["TRANSCRIPT", "MARKSHEET", "SEMESTER", "GRADE", "CGPA", "GPA", "CREDITS", "PASSED", "SUBJECT", "UNIVERSITY", "COLLEGE", "BOARD", "EXAMINATION", "SECONDARY", "HIGHER SECONDARY", "CBSE", "ICSE", "CERTIFICATE"]
        found_kw = [kw for kw in keywords if kw in text_upper]

        # Extract CGPA / Percentage
        cgpa_match = re.search(r'(?:CGPA|GRADE|PERCENTAGE|GPA|MARKS)[:\s]*([0-9]\.[0-9]{1,2}|[1-9][0-9]\.?[0-9]?)', text_upper)
        if cgpa_match:
            try:
                val = float(cgpa_match.group(1))
                extracted_insights["score_extracted"] = val
                verified_items.append(f"Auto-extracted Grade/Score: {val}")
            except ValueError:
                pass

        if len(found_kw) >= 2 or any(k in text_upper for k in ["TRANSCRIPT", "MARKSHEET", "BOARD", "EXAMINATION", "CERTIFICATE"]):
            is_verified = True
            confidence = "High" if len(found_kw) >= 4 else "Medium"
            message = f"Academic Marksheet Verified ({len(found_kw)} markers detected)."
        else:
            is_verified = False
            verification_error = "Document Validation Error: Uploaded file does not appear to be an official Marksheet or Academic Transcript. Required board/university indicators are missing."
            message = "Validation Failed: Document structure does not match a valid Academic Marksheet."

    elif doc_type in ["ielts", "toefl", "pte", "sat_scorecard", "act_scorecard"]:
        keywords = ["IELTS", "TOEFL", "PTE", "SAT", "ACT", "LISTENING", "READING", "WRITING", "SPEAKING", "OVERALL", "SCORE", "TEST REPORT", "TRF", "PERCENTILE", "COLLEGE BOARD"]
        found_kw = [kw for kw in keywords if kw in text_upper]

        # Extract IELTS/SAT score
        score_match = re.search(r'(?:OVERALL|TOTAL|BAND|SCORE)[:\s]*([0-9]{1,4}\.?[0-5]?)', text_upper)
        if score_match:
            try:
                val = float(score_match.group(1))
                extracted_insights["score_extracted"] = val
                verified_items.append(f"Extracted Test Score: {val}")
            except ValueError:
                pass

        if len(found_kw) >= 2 or any(k in text_upper for k in ["IELTS", "TOEFL", "PTE", "SAT", "ACT", "TEST REPORT", "COLLEGE BOARD"]):
            is_verified = True
            confidence = "High" if len(found_kw) >= 3 else "Medium"
            message = f"Standardized Scorecard Verified (Found {len(found_kw)} test indicators)."
        else:
            is_verified = False
            verification_error = f"Document Validation Error: Uploaded file is not a recognized {doc_type.upper()} Scorecard. Missing official test report markers."
            message = f"Validation Failed: Could not confirm {doc_type.upper()} test credentials."

    elif doc_type == "resume":
        sections = {
            "Education": ["EDUCATION", "ACADEMIC", "DEGREE", "SCHOOL", "COLLEGE", "UNIVERSITY"],
            "Experience/Activities": ["EXPERIENCE", "WORK", "EMPLOYMENT", "INTERNSHIP", "ACTIVITIES", "PROJECTS"],
            "Skills": ["SKILLS", "TECHNOLOGIES", "COMPETENCIES", "ACHIEVEMENTS", "LANGUAGES"],
        }
        for sec_name, kws in sections.items():
            if any(kw in text_upper for kw in kws):
                verified_items.append(f"Found {sec_name}")
            else:
                missing_items.append(f"Missing {sec_name}")

        if len(verified_items) >= 2 or any(kw in text_upper for kw in ["RESUME", "CURRICULUM VITAE", "CV", "PROFILE"]):
            is_verified = True
            confidence = "High" if len(verified_items) >= 3 else "Medium"
            message = f"Resume / CV Verified ({len(verified_items)} key sections found)."
        else:
            is_verified = False
            verification_error = "Document Validation Error: Uploaded file lacks standard Resume structure (Education, Experience, Skills)."
            message = "Validation Failed: File does not match a standard Resume/CV format."

    elif doc_type in ["sop", "lor"]:
        keywords = ["STATEMENT OF PURPOSE", "MOTIVATION", "LETTER OF RECOMMENDATION", "RECOMMENDATION", "ADMISSIONS", "STUDENT", "APPLICANT", "PASSION", "TEACHER", "PRINCIPAL", "PROFESSOR"]
        found_kw = [kw for kw in keywords if kw in text_upper]

        if word_count < 100:
            is_verified = False
            verification_error = f"Document Validation Error: {doc_type.upper()} document is too brief ({word_count} words). Standard length is 300-1000 words."
            message = f"Validation Failed: {doc_type.upper()} word count is below required minimum threshold."
        elif len(found_kw) >= 2 or any(k in text_upper for k in ["STATEMENT OF PURPOSE", "RECOMMENDATION", "MOTIVATION"]):
            is_verified = True
            confidence = "High" if word_count >= 250 else "Medium"
            message = f"{doc_type.upper()} Document Verified ({word_count} words)."
        else:
            is_verified = False
            verification_error = f"Document Validation Error: Content does not match expected {doc_type.upper()} text."
            message = f"Validation Failed: Mismatched content for {doc_type.upper()}."

    else:
        is_verified = True
        confidence = "Medium"
        message = "Document uploaded and verified."

    return {
        "is_verified": is_verified,
        "verification_status": "Verified" if is_verified else "Invalid / Error",
        "confidence": confidence,
        "doc_type": doc_type,
        "word_count": word_count,
        "verified_items": verified_items,
        "missing_items": missing_items,
        "extracted_insights": extracted_insights,
        "verification_error": verification_error,
        "message": message,
    }


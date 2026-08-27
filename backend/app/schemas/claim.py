"""
EduPilot AI – Entity-Linked Claim & Verification Models.
Supports atomic claims associated with specific university/scholarship entities and structured verification status.
"""

import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class Claim(BaseModel):
    entity: str = Field(..., description="Target entity name (e.g. 'TU Munich', 'Harvard University')")
    field: str = Field(..., description="Field name (tuition, min_cgpa, scholarship_amount, deadlines, rankings, etc.)")
    value: Any = Field(..., description="Claimed value")
    currency: Optional[str] = Field(None, description="Currency code if monetary")
    period: Optional[str] = Field(None, description="Period if recurring")
    unit: Optional[str] = Field(None, description="Unit if applicable")
    source: Optional[str] = Field(None, description="Source context snippet")


class VerificationResult(BaseModel):
    entity: str
    field: str
    claim_value: Any
    observed_value: Any
    status: str = Field(..., description="verified, contradicted, unsupported, or not_supported")
    reason: str


SUPPORTED_VERIFICATION_FIELDS = {
    "tuition",
    "min_cgpa",
    "scholarship_amount",
    "scholarship_eligibility",
    "deadlines",
    "rankings",
    "acceptance_rates",
    "admission_requirements",
    "admission_guarantees",
    "application_fees",
}


def normalize_entity_name(name: str) -> str:
    """Normalize university or scholarship name for fuzzy matching."""
    if not name:
        return ""
    cleaned = re.sub(r'[^\w\s]', '', name.lower())
    # Remove common filler words
    cleaned = re.sub(r'\b(university|tech|of|the|college|institute|for|and|in)\b', '', cleaned)
    return " ".join(cleaned.split())


def are_entities_matching(e1: str, e2: str) -> bool:
    """Check if two entity names or abbreviations refer to the same institution."""
    if not e1 or not e2:
        return False
    e1_norm = normalize_entity_name(e1)
    e2_norm = normalize_entity_name(e2)
    if not e1_norm or not e2_norm:
        return False
    if e1_norm in e2_norm or e2_norm in e1_norm:
        return True

    # Token/Acronym overlap check (e.g. TU Munich vs Technical University of Munich)
    w1 = [w for w in re.sub(r'[^\w\s]', '', e1).split() if w.lower() not in ["of", "the", "for", "and", "in"]]
    w2 = [w for w in re.sub(r'[^\w\s]', '', e2).split() if w.lower() not in ["of", "the", "for", "and", "in"]]
    
    initials1 = "".join(w[0].upper() for w in w1 if w)
    initials2 = "".join(w[0].upper() for w in w2 if w)

    tokens1 = [w.upper() for w in w1]
    tokens2 = [w.upper() for w in w2]

    for t in tokens1:
        if len(t) >= 2 and (t == initials2 or initials2.startswith(t)):
            return True
    for t in tokens2:
        if len(t) >= 2 and (t == initials1 or initials1.startswith(t)):
            return True

    return False




def verify_entity_claim(
    claim: Claim,
    entity_evidence: Dict[str, Any],
) -> VerificationResult:
    """
    Verifies an atomic claim against evidence bound to the SAME entity.
    Returns status: 'verified', 'contradicted', 'unsupported', or 'not_supported'.
    """
    if claim.field not in SUPPORTED_VERIFICATION_FIELDS:
        return VerificationResult(
            entity=claim.entity,
            field=claim.field,
            claim_value=claim.value,
            observed_value=None,
            status="not_supported",
            reason=f"Field '{claim.field}' does not have an active verification validator."
        )

    if not entity_evidence:
        return VerificationResult(
            entity=claim.entity,
            field=claim.field,
            claim_value=claim.value,
            observed_value=None,
            status="unsupported",
            reason=f"No source evidence observed for entity '{claim.entity}' field '{claim.field}'."
        )

    observed_val = entity_evidence.get(claim.field)
    if observed_val is None:
        return VerificationResult(
            entity=claim.entity,
            field=claim.field,
            claim_value=claim.value,
            observed_value=None,
            status="unsupported",
            reason=f"Field '{claim.field}' was not found in tool observations for '{claim.entity}'."
        )

    # Field specific value comparison
    if claim.field in ["tuition", "scholarship_amount", "application_fees"]:
        try:
            claim_amt = float(claim.value)
            obs_amt = float(observed_val)
            # Currency / Period mismatch check
            obs_curr = entity_evidence.get(f"{claim.field}_currency", "USD")
            obs_period = entity_evidence.get(f"{claim.field}_period", "year")
            
            if claim.currency and obs_curr and claim.currency != obs_curr:
                return VerificationResult(
                    entity=claim.entity,
                    field=claim.field,
                    claim_value=f"{claim.currency} {claim_amt}",
                    observed_value=f"{obs_curr} {obs_amt}",
                    status="contradicted",
                    reason=f"Currency mismatch: claim specified {claim.currency}, but observation is in {obs_curr}."
                )

            if abs(claim_amt - obs_amt) <= 10.0:
                return VerificationResult(
                    entity=claim.entity,
                    field=claim.field,
                    claim_value=claim_amt,
                    observed_value=obs_amt,
                    status="verified",
                    reason=f"Observed value {obs_amt} matches claim {claim_amt}."
                )
            else:
                return VerificationResult(
                    entity=claim.entity,
                    field=claim.field,
                    claim_value=claim_amt,
                    observed_value=obs_amt,
                    status="contradicted",
                    reason=f"Claimed {claim_amt} contradicts observed {obs_amt} for '{claim.entity}'."
                )
        except (ValueError, TypeError):
            pass

    elif claim.field == "min_cgpa":
        try:
            claim_cgpa = float(claim.value)
            obs_cgpa = float(observed_val)
            if abs(claim_cgpa - obs_cgpa) <= 0.1:
                return VerificationResult(
                    entity=claim.entity,
                    field=claim.field,
                    claim_value=claim_cgpa,
                    observed_value=obs_cgpa,
                    status="verified",
                    reason=f"Observed CGPA requirement {obs_cgpa} matches claim {claim_cgpa}."
                )
            else:
                return VerificationResult(
                    entity=claim.entity,
                    field=claim.field,
                    claim_value=claim_cgpa,
                    observed_value=obs_cgpa,
                    status="contradicted",
                    reason=f"Claimed minimum CGPA {claim_cgpa} contradicts observed minimum CGPA {obs_cgpa}."
                )
        except (ValueError, TypeError):
            pass

    # Generic string equality
    if str(claim.value).strip().lower() == str(observed_val).strip().lower():
        return VerificationResult(
            entity=claim.entity,
            field=claim.field,
            claim_value=claim.value,
            observed_value=observed_val,
            status="verified",
            reason="Observed value matches claimed value."
        )
    else:
        return VerificationResult(
            entity=claim.entity,
            field=claim.field,
            claim_value=claim.value,
            observed_value=observed_val,
            status="contradicted",
            reason=f"Claimed '{claim.value}' contradicts observed '{observed_val}'."
        )

"""
EduPilot AI – Typed Financial Fact Provenance & Safe Currency/Period Models.
Preserves original currency, period, and source provenance without implicit conversions.
"""

import re
from typing import Optional
from pydantic import BaseModel, Field


class FinancialFact(BaseModel):
    amount: float = Field(..., description="Numeric financial amount")
    currency: str = Field("UNKNOWN", description="Currency code (USD, EUR, GBP, INR, CAD, AUD, UNKNOWN)")
    period: str = Field("unknown", description="Time period (year, academic year, semester, term, month, one-time, application fee, unknown)")
    program: Optional[str] = Field(None, description="Degree program name if associated")
    source_url: Optional[str] = Field(None, description="Source web URL or file provenance")
    source_excerpt: Optional[str] = Field(None, description="Raw text snippet containing fact")
    confidence: Optional[float] = Field(None, description="Extraction confidence score (0.0 to 1.0)")


class CurrencyConversionDetails(BaseModel):
    original_amount: float
    original_currency: str
    original_period: str
    converted_amount: Optional[float] = None
    converted_currency: Optional[str] = None
    conversion_rate: Optional[float] = None
    conversion_timestamp: Optional[str] = None
    conversion_source: Optional[str] = None
    annualization_assumption: Optional[str] = None


def extract_financial_fact_from_text(
    text: str,
    source_url: Optional[str] = None,
) -> Optional[FinancialFact]:
    """
    Extracts a typed FinancialFact from raw text without assuming USD or annual period.
    Detects currencies: USD, EUR, GBP, INR, CAD, AUD, UNKNOWN.
    Detects periods: year, academic year, semester, term, month, one-time, application fee, unknown.
    """
    if not text:
        return None

    # Currency regex patterns (checking explicit currency symbols/codes first)
    currency_patterns = [
        (r'(?:\$|USD)\s*([\d,]+(?:\.\d+)?)|\b([\d,]+(?:\.\d+)?)\s*(?:USD|\$)\b', "USD"),
        (r'(?:€|EUR|euros?)\s*([\d,]+(?:\.\d+)?)|\b([\d,]+(?:\.\d+)?)\s*(?:€|EUR|euros?)\b', "EUR"),
        (r'(?:£|GBP|pounds?)\s*([\d,]+(?:\.\d+)?)|\b([\d,]+(?:\.\d+)?)\s*(?:£|GBP|pounds?)\b', "GBP"),
        (r'(?:₹|INR|rupees?)\s*([\d,]+(?:\.\d+)?)|\b([\d,]+(?:\.\d+)?)\s*(?:₹|INR|rupees?)\b', "INR"),
        (r'(?:C\$|CAD)\s*([\d,]+(?:\.\d+)?)|\b([\d,]+(?:\.\d+)?)\s*(?:CAD|C\$)\b', "CAD"),
        (r'(?:A\$|AUD)\s*([\d,]+(?:\.\d+)?)|\b([\d,]+(?:\.\d+)?)\s*(?:AUD|A\$)\b', "AUD"),
        (r'(?:tuition|fees?)\s*(?:of|is|:)?\s*([\d,]+(?:\.\d+)?)', "UNKNOWN"),
    ]

    matched_amount = None
    matched_currency = "UNKNOWN"
    matched_excerpt = None

    for pattern, curr_code in currency_patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            try:
                g1, g2 = m.groups() if len(m.groups()) == 2 else (m.group(1), None)
                raw_amt = g1 or g2
                if raw_amt:
                    amt = float(raw_amt.replace(",", ""))
                    if amt >= 10:
                        matched_amount = amt
                        matched_currency = curr_code
                        matched_excerpt = m.group(0)
                        break
            except ValueError:
                pass


    if matched_amount is None:
        return None

    # Period detection in text
    lower_text = text.lower()
    if "academic year" in lower_text:
        period = "academic year"
    elif any(k in lower_text for k in ["per year", "/year", "p.a.", "annual", "per annum"]):
        period = "year"
    elif any(k in lower_text for k in ["per semester", "/semester", "semester"]):
        period = "semester"
    elif any(k in lower_text for k in ["per term", "/term", "term"]):
        period = "term"
    elif any(k in lower_text for k in ["per month", "/month", "monthly"]):
        period = "month"
    elif "application fee" in lower_text:
        period = "application fee"
    elif "one-time" in lower_text or "one time" in lower_text:
        period = "one-time"
    else:
        period = "unknown"

    return FinancialFact(
        amount=matched_amount,
        currency=matched_currency,
        period=period,
        source_url=source_url,
        source_excerpt=matched_excerpt[:200] if matched_excerpt else text[:200],
        confidence=0.9 if matched_currency != "UNKNOWN" else 0.6
    )

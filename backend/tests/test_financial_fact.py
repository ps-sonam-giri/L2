"""
Regression tests for Phase 2: Typed Financial Fact Provenance & Safe Currency/Period Handling.
"""

import pytest
from app.schemas.financial import extract_financial_fact_from_text, FinancialFact, CurrencyConversionDetails


def test_usd_year_extraction():
    fact = extract_financial_fact_from_text("Tuition is $15,000 per year for international students.")
    assert fact is not None
    assert fact.amount == 15000.0
    assert fact.currency == "USD"
    assert fact.period == "year"


def test_eur_semester_extraction_preserves_currency_and_period():
    fact = extract_financial_fact_from_text("Tuition fee €15,000 per semester")
    assert fact is not None
    assert fact.amount == 15000.0
    assert fact.currency == "EUR"
    assert fact.period == "semester"
    # Verify no accidental silent conversion to USD/year
    assert fact.currency != "USD"
    assert fact.period != "year"


def test_gbp_year_extraction():
    fact = extract_financial_fact_from_text("Annual tuition is £22,500 p.a.")
    assert fact is not None
    assert fact.amount == 22500.0
    assert fact.currency == "GBP"
    assert fact.period == "year"


def test_inr_year_extraction():
    fact = extract_financial_fact_from_text("Total tuition fee ₹12,00,000 per year")
    assert fact is not None
    assert fact.amount == 1200000.0
    assert fact.currency == "INR"
    assert fact.period == "year"


def test_unknown_currency_and_period_for_bare_number():
    fact = extract_financial_fact_from_text("Tuition: 15000")
    assert fact is not None
    assert fact.amount == 15000.0
    assert fact.currency == "UNKNOWN"
    assert fact.period == "unknown"


def test_currency_conversion_details_model():
    details = CurrencyConversionDetails(
        original_amount=15000.0,
        original_currency="USD",
        original_period="year",
        converted_amount=1305000.0,
        converted_currency="INR",
        conversion_rate=87.0,
        conversion_timestamp="2026-08-27T12:00:00Z",
        conversion_source="RBI Reference Rate",
        annualization_assumption="Annual multiplier = 1.0",
    )
    assert details.converted_amount == 1305000.0
    assert details.conversion_rate == 87.0

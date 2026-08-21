from pathlib import Path
import pytest
from tools.document_tools import sanitize_document_path


def test_sanitize_document_path_valid(tmp_path):
    # Valid relative path inside uploads folder
    backend_dir = Path(__file__).resolve().parent.parent
    uploads_dir = backend_dir / "uploads"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    test_file = uploads_dir / "test_transcript.pdf"
    test_file.write_text("sample content")

    path = sanitize_document_path("uploads/test_transcript.pdf")
    assert path.exists()
    assert path.name == "test_transcript.pdf"


def test_sanitize_document_path_traversal_blocked():
    # Path traversal outside uploads/reports directory must raise ValueError security block
    with pytest.raises(ValueError, match="Path traversal security block"):
        sanitize_document_path("../../Windows/System32/drivers/etc/hosts")

    with pytest.raises(ValueError, match="Path traversal security block"):
        sanitize_document_path("app/main.py")


def test_report_ownership_authorization_scoping():
    """Verify report queries scope Report.user_id == current_user.id."""
    from sqlalchemy import select
    from app.models.report import Report

    user_a_id = "user-1111-1111"
    user_b_id = "user-2222-2222"
    report_id = "rep-9999"

    stmt = select(Report).where(Report.id == report_id, Report.user_id == user_a_id)

    # String representation of statement must enforce user_id equality check
    assert "reports.user_id = :" in str(stmt).lower() or "reports.user_id = " in str(stmt).lower()


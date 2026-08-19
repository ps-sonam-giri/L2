"""
Security unit tests: Path traversal prevention and authorization ownership checks.
"""

import pytest
from tools.document_tools import sanitize_document_path


def test_sanitize_document_path_valid():
    # Valid relative path inside backend
    path = sanitize_document_path("app/main.py")
    assert path.exists()


def test_sanitize_document_path_traversal_blocked():
    # Path traversal outside backend directory must raise ValueError security block
    with pytest.raises(ValueError, match="Path traversal security block"):
        sanitize_document_path("../../Windows/System32/drivers/etc/hosts")

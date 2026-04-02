"""Tests for PDPA masking functionality."""
from app.main import mask_pii


def test_mask_ic_number():
    text = "Customer IC is 901215-14-5678."
    masked = mask_pii(text)
    assert "901215" not in masked
    assert "[IC REDACTED]" in masked


def test_mask_ic_without_dashes():
    text = "IC: 901215145678"
    masked = mask_pii(text)
    assert "901215145678" not in masked


def test_mask_email():
    text = "Contact: john@example.com for details."
    masked = mask_pii(text)
    assert "john@example.com" not in masked
    assert "[EMAIL REDACTED]" in masked


def test_mask_phone():
    text = "Call 012-3456789 for support."
    masked = mask_pii(text)
    assert "012-3456789" not in masked
    assert "[PHONE REDACTED]" in masked


def test_no_pii_unchanged():
    text = "The return policy is 14 days for small appliances."
    assert mask_pii(text) == text

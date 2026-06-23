"""Regex-based PII detector and scrubber. No LLM — deterministic and auditable."""
import re

_PATTERNS = {
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "credit_card": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
    "email": re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
    "passport": re.compile(r"\b[A-Z]{1,2}\d{6,9}\b"),
    "phone": re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"),
}

_REPLACEMENT = {k: f"[REDACTED_{k.upper()}]" for k in _PATTERNS}


def scrub_pii(text: str) -> tuple[str, bool]:
    """Scrub PII from text. Returns (scrubbed_text, pii_was_found)."""
    found = False
    for key, pattern in _PATTERNS.items():
        if pattern.search(text):
            found = True
            text = pattern.sub(_REPLACEMENT[key], text)
    return text, found


def detect_pii(text: str) -> list[str]:
    """Return list of PII type names found in text (no redaction)."""
    return [key for key, pattern in _PATTERNS.items() if pattern.search(text)]

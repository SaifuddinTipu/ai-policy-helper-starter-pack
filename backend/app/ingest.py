import hashlib
import logging
import os
import re
from typing import Dict, List, Tuple

logger = logging.getLogger("policy_helper.ingest")


def _read_text_file(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def _md_sections(text: str) -> List[Tuple[str, str]]:
    """Split markdown text into (section_title, section_body) tuples."""
    parts = re.split(r"\n(?=#+\s)", text)
    out = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        lines = p.splitlines()
        title = (
            lines[0].lstrip("# ").strip()
            if lines and lines[0].startswith("#")
            else "Body"
        )
        out.append((title, p))
    return out or [("Body", text)]


def chunk_text(text: str, chunk_size: int, overlap: int) -> List[str]:
    """Split text into overlapping token-based chunks."""
    tokens = text.split()
    if not tokens:
        return []
    chunks = []
    i = 0
    while i < len(tokens):
        chunk = tokens[i : i + chunk_size]
        chunks.append(" ".join(chunk))
        if i + chunk_size >= len(tokens):
            break
        i += chunk_size - overlap
    return chunks


def load_documents(data_dir: str) -> List[Dict]:
    """Load all .md and .txt files from a directory, splitting by markdown sections."""
    docs = []
    if not os.path.isdir(data_dir):
        logger.error("Data directory not found: %s", data_dir)
        return docs

    for fname in sorted(os.listdir(data_dir)):
        if not fname.lower().endswith((".md", ".txt")):
            continue
        path = os.path.join(data_dir, fname)
        text = _read_text_file(path)
        sections = _md_sections(text)
        logger.info("Loaded %s: %d sections", fname, len(sections))
        for section, body in sections:
            docs.append({"title": fname, "section": section, "text": body})
    return docs


def doc_hash(text: str) -> str:
    """SHA-256 hash for deduplication."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

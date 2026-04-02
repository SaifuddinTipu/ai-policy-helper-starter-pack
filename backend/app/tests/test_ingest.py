"""Unit tests for the document ingestion module."""
from app.ingest import _md_sections, chunk_text, doc_hash


def test_md_sections_splits_headings():
    text = "# Title\nBody1\n## Section2\nBody2"
    sections = _md_sections(text)
    assert len(sections) == 2
    assert sections[0][0] == "Title"
    assert sections[1][0] == "Section2"


def test_md_sections_no_headings():
    text = "Just some plain text."
    sections = _md_sections(text)
    assert len(sections) == 1
    assert sections[0][0] == "Body"


def test_chunk_text_small():
    text = "one two three four five"
    chunks = chunk_text(text, chunk_size=3, overlap=1)
    assert len(chunks) == 2
    assert chunks[0] == "one two three"
    assert chunks[1] == "three four five"


def test_chunk_text_exact_size():
    text = "a b c"
    chunks = chunk_text(text, chunk_size=3, overlap=1)
    assert len(chunks) == 1
    assert chunks[0] == "a b c"


def test_chunk_text_empty():
    chunks = chunk_text("", chunk_size=10, overlap=2)
    assert chunks == []


def test_doc_hash_deterministic():
    h1 = doc_hash("hello world")
    h2 = doc_hash("hello world")
    assert h1 == h2
    assert len(h1) == 64  # SHA-256


def test_doc_hash_different_inputs():
    h1 = doc_hash("hello")
    h2 = doc_hash("world")
    assert h1 != h2

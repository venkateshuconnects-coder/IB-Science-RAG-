from pathlib import Path

from docx import Document
import pytest
import requests

from src.api.routes import DownloadRequest, Source, create_answer_document
from src.chunking.chunker import clean_text, split_text
from src.ingestion.loader import load_pdf_pages
from src.llm.llm_client import LLMClient


def test_clean_text():
    assert "  " not in clean_text("A  B")


def test_chunk_overlap():
    text = "A sentence. " * 200
    chunks = split_text(text, chunk_size=500, overlap=100)
    assert 1 < len(chunks) < 10
    assert all(len(chunk) <= 500 for chunk in chunks)
    assert chunks[0][-100:] in chunks[1]


def test_repository_pdf_loading():
    base_dir = Path(__file__).resolve().parents[1]
    pdf_paths = list((base_dir / "Repository").rglob("*.pdf"))
    assert pdf_paths
    first_pages = list(load_pdf_pages(pdf_paths[0]))
    assert first_pages
    assert first_pages[0]["text"].strip()


def test_answer_document_contains_answer_and_sources():
    output = create_answer_document(DownloadRequest(
        question="What is photolysis?",
        answer="Water splits into protons, electrons and oxygen.",
        sources=[Source(
            filename="photosynthesis.pdf",
            theme="Interaction & Interdependence",
            topic="photosynthesis",
            page=29,
            text="Photolysis splits water.",
        )],
    ))
    document = Document(output)
    contents = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "Water splits into protons" in contents
    assert "photosynthesis.pdf" in contents
    assert "page 29" in contents


def test_llm_timeout_is_configurable_and_actionable(monkeypatch):
    monkeypatch.setenv("LLM_API_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "120")
    client = LLMClient()

    def timeout_request(*args, **kwargs):
        assert kwargs["timeout"] == (10, 120)
        raise requests.ReadTimeout("simulated timeout")

    monkeypatch.setattr("src.llm.llm_client.requests.post", timeout_request)
    with pytest.raises(TimeoutError, match="120 seconds"):
        client.generate("test prompt")
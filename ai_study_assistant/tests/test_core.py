"""Tests for helpers that do not need an API key or internet connection."""
from io import BytesIO

import pytest
from pypdf import PdfWriter

from core import features
from core.ai_service import friendly_error_message, parse_json_response, redact_secrets
from core.document_loader import (
    _validate_public_url,
    extract_pdf_text,
    html_to_text,
    split_into_chunks,
)
from core.retrieval import retrieve_relevant_chunks


# ---------- helpers ----------

def make_text_pdf(text: str) -> bytes:
    """Build a tiny one-page PDF containing selectable text (no extra libraries needed)."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{number} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        out.write(f"{offset:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return out.getvalue()


def make_blank_pdf() -> bytes:
    """A PDF with no text at all, like a scanned page."""
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


# ---------- document extraction ----------

def test_extract_pdf_text_reads_selectable_text():
    text = extract_pdf_text(make_text_pdf("Photosynthesis converts light energy into chemical energy."))
    assert "Photosynthesis" in text
    assert "[Page 1]" in text


def test_extract_pdf_text_rejects_empty_file():
    with pytest.raises(ValueError, match="empty"):
        extract_pdf_text(b"")


def test_extract_pdf_text_rejects_invalid_file():
    with pytest.raises(ValueError, match="valid"):
        extract_pdf_text(b"this is not a pdf")


def test_extract_pdf_text_explains_scanned_pdf():
    with pytest.raises(ValueError, match="scanned"):
        extract_pdf_text(make_blank_pdf())


@pytest.mark.parametrize("bad_url", ["", "example.com", "ftp://example.com/file", "http://localhost:8501"])
def test_invalid_urls_are_rejected(bad_url):
    with pytest.raises(ValueError):
        _validate_public_url(bad_url)


def test_private_ip_url_is_rejected():
    with pytest.raises(ValueError, match="Private or local"):
        _validate_public_url("http://192.168.1.1/admin")


def test_html_to_text_removes_scripts_and_navigation():
    html = """<html><head><title>Cells</title><script>alert(1)</script></head>
    <body><nav>Home | About</nav><main><h1>Cell Biology</h1><p>The cell is the unit of life.</p></main></body></html>"""
    title, text = html_to_text(html)
    assert title == "Cells"
    assert "unit of life" in text
    assert "alert" not in text
    assert "Home | About" not in text


def test_split_into_chunks_returns_content():
    chunks = split_into_chunks("alpha beta gamma delta epsilon", chunk_size=12, overlap=3)
    assert chunks
    assert "alpha" in chunks[0]
    assert "epsilon" in " ".join(chunks)


def test_retrieval_finds_relevant_chunk_and_hindi_words():
    doc = ("Paging divides memory into fixed size pages. " * 40) + ("प्रकाश संश्लेषण पौधों में होता है। " * 40)
    assert "Paging" in retrieve_relevant_chunks("What is paging?", doc, top_k=1)[0]
    assert "प्रकाश" in retrieve_relevant_chunks("प्रकाश संश्लेषण क्या है", doc, top_k=1)[0]


# ---------- JSON parsing ----------

def test_parse_json_response_with_fence():
    assert parse_json_response('```json\n{"ok": true}\n```') == {"ok": True}


def test_parse_json_response_with_extra_text():
    assert parse_json_response('Here you go: {"questions": []} Hope this helps!') == {"questions": []}


@pytest.mark.parametrize("raw", ["no json here", '{"questions": [', ""])
def test_parse_json_response_rejects_malformed(raw):
    with pytest.raises(ValueError):
        parse_json_response(raw)


# ---------- AI error messages ----------

class FakeAPIError(Exception):
    def __init__(self, code, message="error"):
        super().__init__(message)
        self.code = code


@pytest.mark.parametrize("code, expected", [
    (401, "API key"), (403, "API key"), (404, "not available"), (429, "usage limit"), (503, "busy right now"),
])
def test_friendly_error_messages(code, expected):
    assert expected in friendly_error_message(FakeAPIError(code))


def test_secrets_are_redacted(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaSyFAKEFAKEFAKEFAKEFAKEFAKE1234")
    message = redact_secrets("failed for url ?key=AIzaSyFAKEFAKEFAKEFAKEFAKEFAKE1234")
    assert "AIzaSy" not in message


def test_missing_api_key_gives_clear_error(monkeypatch):
    from core import ai_service
    monkeypatch.setenv("GEMINI_API_KEY", "")
    ai_service._client.cache_clear()
    with pytest.raises(ai_service.AIServiceError, match="GEMINI_API_KEY is missing"):
        ai_service.generate_text("hello")
    ai_service._client.cache_clear()


# ---------- PYQ topic counting ----------

def test_count_topic_frequency_is_computed_in_python():
    rows = features.clean_question_rows([
        {"year": "2023", "question": "Explain paging.", "topic": "Memory Management", "marks": "7"},
        {"year": "2022", "question": "What is a page fault?", "topic": "memory  management", "marks": None},
        {"year": None, "question": "Define thrashing.", "topic": "Memory Management."},
        {"year": "2023", "question": "Explain FCFS.", "topic": "CPU Scheduling", "marks": "5"},
        {"year": "2023", "question": "", "topic": "Ignored"},  # no question -> dropped
        "not a dict",  # malformed -> dropped
    ])
    assert len(rows) == 4
    assert rows[1]["marks"] == "Unknown" and rows[2]["year"] == "Unknown"

    table = features.count_topic_frequency(rows)
    assert table[0] == {"Topic": "Memory Management", "Questions found": 3, "Share (%)": 75.0, "Priority": "High"}
    assert table[1]["Topic"] == "CPU Scheduling" and table[1]["Priority"] == "Low"


def test_analyze_previous_papers_uses_python_counts(monkeypatch):
    fake = '{"questions":[{"year":"2024","question":"Q1","topic":"Graphs","marks":"5"},' \
           '{"year":"2024","question":"Q2","topic":"graphs","marks":"5"}],"observations":"ok"}'
    monkeypatch.setattr(features, "generate_text", lambda prompt: fake)
    result = features.analyze_previous_papers([{"name": "p.pdf", "text": "Q1 Q2"}])
    assert result["topic_rows"][0]["Questions found"] == 2


def test_smart_exam_always_has_disclaimer(monkeypatch):
    monkeypatch.setattr(features, "generate_text", lambda prompt: "Practice set")
    result = features.generate_smart_exam("notes", {"topic_rows": [], "questions": []}, "X", "Y", "Z", "Mixed")
    assert "not** a prediction" in result


# ---------- quiz ----------

def test_generate_quiz_drops_invalid_items(monkeypatch):
    fake = '{"questions":[' \
           '{"question":"Good?","options":["a","b","c","d"],"correct_index":1,"explanation":"x"},' \
           '{"question":"Dup options","options":["a","a","c","d"],"correct_index":0},' \
           '{"question":"Bad index","options":["a","b","c","d"],"correct_index":7}]}'
    monkeypatch.setattr(features, "generate_text", lambda prompt: fake)
    quiz = features.generate_quiz("source", 3)
    assert [q["question"] for q in quiz] == ["Good?"]


def test_score_quiz_counts_correct_wrong_and_unanswered():
    questions = [{"correct_index": 0}, {"correct_index": 2}, {"correct_index": 3}]
    outcome = features.score_quiz(questions, [0, 1, None])
    assert outcome["score"] == 1
    assert outcome["total"] == 3
    assert outcome["unanswered"] == 1
    assert [r["is_correct"] for r in outcome["results"]] == [True, False, False]


# ---------- busy servers: retry and backup model ----------

class FakeModels:
    """Pretends to be client.models; fails with the given codes, then answers."""
    def __init__(self, failures):
        self.failures = list(failures)
        self.models_used = []

    def generate_content(self, model, contents):
        self.models_used.append(model)
        if self.failures:
            code = self.failures.pop(0)
            message = "503 UNAVAILABLE. The model is overloaded." if code == 503 else f"{code} error"
            raise FakeAPIError(code, message)
        return type("Response", (), {"text": f"answer from {model}"})()


def use_fake_client(monkeypatch, failures):
    from core import ai_service
    fake = type("Client", (), {})()
    fake.models = FakeModels(failures)
    monkeypatch.setattr(ai_service, "_client", lambda: fake)
    monkeypatch.setattr(ai_service.time, "sleep", lambda seconds: None)  # don't really wait
    monkeypatch.setenv("GEMINI_MODEL", "main-model")
    monkeypatch.setenv("GEMINI_FALLBACK_MODEL", "backup-model")
    return fake.models


def test_busy_server_is_retried(monkeypatch):
    from core import ai_service
    models = use_fake_client(monkeypatch, [503])
    assert ai_service.generate_text("hi") == "answer from main-model"
    assert models.models_used == ["main-model", "main-model"]


def test_backup_model_used_when_main_stays_busy(monkeypatch):
    from core import ai_service
    models = use_fake_client(monkeypatch, [503, 503, 503])
    assert ai_service.generate_text("hi") == "answer from backup-model"
    assert models.models_used[-1] == "backup-model"


def test_clear_message_when_everything_is_busy(monkeypatch):
    from core import ai_service
    use_fake_client(monkeypatch, [503] * 6)
    with pytest.raises(ai_service.AIServiceError, match="busy right now"):
        ai_service.generate_text("hi")


def test_wrong_key_is_not_retried(monkeypatch):
    from core import ai_service
    models = use_fake_client(monkeypatch, [401])
    with pytest.raises(ai_service.AIServiceError, match="API key was rejected"):
        ai_service.generate_text("hi")
    assert models.models_used == ["main-model"]

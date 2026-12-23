"""Tests for picture questions. The AI is faked, so no API key or real photo is needed."""
import pytest

from core import ai_service, image_reader
from core.image_reader import answer_from_image, detect_image_type, validate_image

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 100
WEBP = b"RIFF\x00\x00\x00\x00WEBPVP8 " + b"\x00" * 100


@pytest.mark.parametrize("data, mime", [(PNG, "image/png"), (JPEG, "image/jpeg"), (WEBP, "image/webp")])
def test_detect_image_type(data, mime):
    assert detect_image_type(data) == mime


def test_non_image_file_is_rejected():
    with pytest.raises(ValueError, match="not a supported picture"):
        validate_image(b"%PDF-1.4 this is a pdf")


def test_empty_and_huge_images_are_rejected():
    with pytest.raises(ValueError, match="empty"):
        validate_image(b"")
    with pytest.raises(ValueError, match="too large"):
        validate_image(PNG + b"\x00" * image_reader.MAX_IMAGE_BYTES)


def fake_model(reply, sent=None):
    def _fake(prompt, image_bytes, mime_type):
        if sent is not None:
            sent.append((prompt, mime_type))
        return reply
    return _fake


def test_answer_from_image_returns_labelled_entry(monkeypatch):
    sent = []
    reply = '```json\n{"detected_text": "Q1. What is 2+2?", "answer": "2+2 = **4**"}\n```'
    monkeypatch.setattr(image_reader, "generate_from_image", fake_model(reply, sent))
    entry = answer_from_image(PNG, "", "Hinglish")
    assert entry["answer"] == "2+2 = **4**"
    assert entry["detected_text"] == "Q1. What is 2+2?"
    assert entry["mode"] == "image" and entry["grounded"] is False
    assert "picture" in entry["source_label"]
    assert sent[0][1] == "image/png" and "Hinglish" in sent[0][0]


def test_user_question_is_sent_with_picture(monkeypatch):
    sent = []
    monkeypatch.setattr(image_reader, "generate_from_image",
                        fake_model('{"detected_text": "notes", "answer": "ok"}', sent))
    entry = answer_from_image(JPEG, "Explain point 2")
    assert entry["question"] == "Explain point 2"
    assert "Explain point 2" in sent[0][0]


def test_picture_without_text_gives_clear_error(monkeypatch):
    monkeypatch.setattr(image_reader, "generate_from_image",
                        fake_model('{"detected_text": "NO_TEXT_FOUND", "answer": ""}'))
    with pytest.raises(ValueError, match="No readable text"):
        answer_from_image(PNG)


def test_malformed_ai_reply_gives_clear_error(monkeypatch):
    monkeypatch.setattr(image_reader, "generate_from_image", fake_model("Sorry, I can't do JSON"))
    with pytest.raises(ValueError):
        answer_from_image(PNG)


def test_missing_api_key_for_picture(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    ai_service._client.cache_clear()
    with pytest.raises(ai_service.AIServiceError, match="GEMINI_API_KEY is missing"):
        ai_service.generate_from_image("read", PNG, "image/png")
    ai_service._client.cache_clear()

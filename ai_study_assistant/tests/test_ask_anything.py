"""Tests for Ask Anything. The AI call is replaced with a fake, so no API key is needed."""
import pytest

from core import ask_anything, features
from core.ask_anything import (
    MODE_DOCUMENT,
    MODE_GENERAL,
    MODE_PASTED,
    add_chat_message,
    ask_question,
    validate_question,
)

DOCUMENT = ("Photosynthesis happens in chloroplasts and uses sunlight, water and carbon dioxide. " * 30)


@pytest.fixture
def prompts(monkeypatch):
    """Record every prompt sent to the 'AI' and return a fixed answer."""
    sent = []

    def fake_generate(prompt):
        sent.append(prompt)
        return "Fake answer"

    monkeypatch.setattr(ask_anything, "generate_text", fake_generate)
    monkeypatch.setattr(features, "generate_text", fake_generate)
    return sent


def test_general_question_works_without_document(prompts):
    entry = ask_question("What is an operating system?", MODE_GENERAL)
    assert entry["answer"] == "Fake answer"
    assert entry["grounded"] is False
    assert "not based on your uploaded document" in entry["source_label"]
    assert "general knowledge" in prompts[0]
    assert "SOURCE EXTRACTS" not in prompts[0]


def test_document_question_uses_retrieved_excerpts(prompts):
    entry = ask_question("Where does photosynthesis happen?", MODE_DOCUMENT,
                         source_text=DOCUMENT, source_name="bio.pdf")
    assert entry["grounded"] is True
    assert "bio.pdf" in entry["source_label"]
    assert "SOURCE EXTRACTS" in prompts[0]
    assert "chloroplasts" in prompts[0]
    assert features.NOT_FOUND_MESSAGE in prompts[0]  # model is told how to say "not in source"


def test_document_mode_never_falls_back_to_general(prompts):
    with pytest.raises(ValueError, match="No document is loaded"):
        ask_question("Anything?", MODE_DOCUMENT, source_text="")
    assert prompts == []  # no AI call was made


def test_pasted_text_question_is_grounded(prompts):
    entry = ask_question("What does it use?", MODE_PASTED, source_text=DOCUMENT)
    assert entry["grounded"] is True
    assert entry["source_label"] == "Answered from your pasted text"


def test_not_found_answer_is_flagged(monkeypatch):
    monkeypatch.setattr(features, "generate_text", lambda prompt: features.NOT_FOUND_MESSAGE)
    entry = ask_question("Who won the 2011 World Cup?", MODE_DOCUMENT, source_text=DOCUMENT)
    assert entry["not_found"] is True


@pytest.mark.parametrize("bad", ["", "   ", "\n\t"])
def test_empty_question_is_rejected(bad, prompts):
    with pytest.raises(ValueError, match="type a question"):
        validate_question(bad)
    with pytest.raises(ValueError):
        ask_question(bad, MODE_GENERAL)
    assert prompts == []


def test_too_long_question_is_rejected():
    with pytest.raises(ValueError, match="too long"):
        validate_question("x" * 5_000)


def test_unknown_mode_is_rejected(prompts):
    with pytest.raises(ValueError):
        ask_question("Hi?", "magic")


def test_chat_history_keeps_recent_messages_only():
    history = []
    for i in range(25):
        history = add_chat_message(history, {"question": f"q{i}"}, max_messages=20)
    assert len(history) == 20
    assert history[0]["question"] == "q5"
    assert history[-1]["question"] == "q24"


def test_add_chat_message_does_not_change_original_list():
    original = [{"question": "old"}]
    updated = add_chat_message(original, {"question": "new"})
    assert len(original) == 1 and len(updated) == 2


def test_general_follow_up_uses_only_general_history(prompts):
    history = [
        {"mode": MODE_DOCUMENT, "question": "doc q", "answer": "SECRET DOCUMENT ANSWER"},
        {"mode": MODE_GENERAL, "question": "What is RAM?", "answer": "RAM is memory."},
    ]
    ask_question("And ROM?", MODE_GENERAL, history=history)
    assert "RAM is memory." in prompts[0]
    assert "SECRET DOCUMENT ANSWER" not in prompts[0]


def test_paste_text_summary_and_explain(prompts):
    assert ask_anything.summarize_pasted_text(DOCUMENT) == "Fake answer"
    assert ask_anything.explain_text(DOCUMENT, "Hinglish") == "Fake answer"
    assert "Hinglish" in prompts[-1]
    with pytest.raises(ValueError, match="Paste some text"):
        ask_anything.explain_text("  ")

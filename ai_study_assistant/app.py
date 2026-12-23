from __future__ import annotations

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from core.ai_service import AIServiceError, get_model_name, has_api_key
from core.ask_anything import (
    GENERAL_NOTICE,
    MODE_DOCUMENT,
    MODE_GENERAL,
    MODE_PASTED,
    add_chat_message,
    ask_question,
    explain_text,
    summarize_pasted_text,
)
from core.document_loader import extract_pdf_text, extract_website_text
from core.image_reader import ALLOWED_TYPES, MODE_IMAGE, answer_from_image
from core.ui_style import apply_custom_style, show_header
from core.features import (
    analyze_previous_papers,
    generate_quiz,
    generate_smart_exam,
    generate_study_questions,
    score_quiz,
    summarize_document,
)

load_dotenv()
st.set_page_config(
    page_title="AI Study & Exam Assistant",
    page_icon="📚",
    layout="wide",
)


def init_state() -> None:
    defaults = {
        "document_text": "",
        "document_name": "",
        "pyq_analysis": None,
        "quiz_questions": [],
        "quiz_version": 0,
        "quiz_submitted": False,
        "chat_history": [],  # list of dicts made by core.ask_anything.ask_question
        "pasted_text": "",
        "paste_result": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def show_error(error: Exception) -> None:
    """Show our own friendly messages; hide raw technical details of unexpected errors."""
    if isinstance(error, (ValueError, AIServiceError)):
        st.error(str(error))
    else:
        st.error(f"Something went wrong ({type(error).__name__}). Please try again.")


def reset_document_outputs() -> None:
    """Clear results made from the old document when the user loads a different source.

    PYQ analysis is kept: it comes from the question papers, not from the notes.
    Chat history is kept too: every message is labelled with the source it used.
    """
    for key in ("summary_result", "practice_result", "smart_exam_result"):
        st.session_state.pop(key, None)
    st.session_state.quiz_questions = []
    st.session_state.quiz_submitted = False


def use_detected_text(text: str) -> None:
    """Button callback: copy text read from a picture into the paste box."""
    st.session_state.pasted_text = text
    st.session_state.paste_result = None


def clear_pasted_text() -> None:
    """Button callback: runs before the page redraws, so the text box can be emptied."""
    st.session_state.pasted_text = ""
    st.session_state.paste_result = None


init_state()

apply_custom_style()
show_header()

with st.sidebar:
    st.header("1. Add your study material")
    source_type = st.radio("Choose input", ["PDF file", "Website URL"], horizontal=False)

    if source_type == "PDF file":
        uploaded_pdf = st.file_uploader("Choose a text-based PDF", type=["pdf"], key="main_pdf")
        if st.button("Load PDF", width="stretch", disabled=uploaded_pdf is None):
            try:
                with st.spinner("Reading PDF..."):
                    text = extract_pdf_text(uploaded_pdf.getvalue())
                st.session_state.document_text = text
                st.session_state.document_name = uploaded_pdf.name
                reset_document_outputs()
                st.success("PDF loaded successfully.")
            except Exception as exc:
                show_error(exc)
    else:
        website_url = st.text_input("Public webpage URL", placeholder="https://example.com/article")
        if st.button("Load website", width="stretch", disabled=not website_url.strip()):
            try:
                with st.spinner("Reading webpage..."):
                    title, text = extract_website_text(website_url)
                st.session_state.document_text = text
                st.session_state.document_name = title
                reset_document_outputs()
                st.success("Website content loaded successfully.")
            except Exception as exc:
                show_error(exc)

    st.divider()
    if st.session_state.document_text:
        st.success(f"Loaded: {st.session_state.document_name}")
        st.caption(f"Extracted text: {len(st.session_state.document_text):,} characters")
        if st.button("Clear current document", width="stretch"):
            st.session_state.document_text = ""
            st.session_state.document_name = ""
            reset_document_outputs()
            st.rerun()
    else:
        st.info("Load a PDF or webpage to enable the study tools. You can use **Ask Anything** without one.")

    if has_api_key():
        st.caption(f"AI model: {get_model_name()}")
        st.caption("API key detected")
    else:
        st.warning("Add GEMINI_API_KEY to your .env file to enable AI features.")

ask_tab, summary_tab, questions_tab, exam_tab, quiz_tab = st.tabs(
    ["💬 Ask Anything", "📝 Summary", "❓ Generate Questions", "🎓 Smart Exam Mode", "✅ Quiz"]
)

with summary_tab:
    st.subheader("Summarize your material")
    if not st.session_state.document_text:
        st.info("First load a PDF or a website from the left sidebar.")
    else:
        language = st.selectbox("Summary language", ["Simple English", "Hindi", "Hinglish"])
        if st.button("Generate summary", type="primary", key="make_summary"):
            try:
                with st.spinner("AI is preparing your summary..."):
                    st.session_state.summary_result = summarize_document(
                        st.session_state.document_text, language
                    )
            except Exception as exc:
                show_error(exc)
        if st.session_state.get("summary_result"):
            st.markdown(st.session_state.summary_result)

with ask_tab:
    st.subheader("Ask Anything")
    st.caption("Type any study question. You don't need to upload a PDF or website first.")

    # --- Paste-text mode: summarize / explain your own notes ---
    with st.expander("📋 Paste your own text (notes, paragraph, assignment question)",
                     expanded=bool(st.session_state.pasted_text)):
        st.text_area(
            "Paste text here",
            key="pasted_text",  # stored directly in st.session_state.pasted_text
            height=180,
            placeholder="Paste your notes or an assignment question...",
        )
        paste_language = st.selectbox(
            "Language", ["Simple English", "Hindi", "Hinglish"], key="paste_language"
        )
        p1, p2, p3 = st.columns(3)
        paste_action = None
        if p1.button("Summarize text", width="stretch"):
            paste_action = "summary"
        if p2.button("Explain text", width="stretch"):
            paste_action = "explain"
        p3.button("Clear text", width="stretch", on_click=clear_pasted_text)
        if paste_action:
            try:
                with st.spinner("AI is reading your text..."):
                    if paste_action == "summary":
                        result = summarize_pasted_text(st.session_state.pasted_text, paste_language)
                    else:
                        result = explain_text(st.session_state.pasted_text, paste_language)
                st.session_state.paste_result = result
            except Exception as exc:
                show_error(exc)
        if st.session_state.paste_result:
            st.markdown(st.session_state.paste_result)
        st.caption("To ask questions about this text, choose **Answer from pasted text** below.")

    # --- Picture mode: photo of notes or a question; the AI reads the text and answers ---
    with st.expander("📷 Ask from a picture (photo of a question or notes)"):
        st.caption("On a phone you can take a photo directly. Use a clear, bright, straight photo.")
        picture = st.file_uploader("Upload a picture", type=ALLOWED_TYPES, key="question_picture")
        if picture is not None:
            st.image(picture, width=320)
        picture_question = st.text_area(
            "Your question about the picture (optional)",
            height=80,
            placeholder="Leave empty to answer every question in the picture",
            key="picture_question",
        )
        picture_language = st.selectbox(
            "Answer language", ["Simple English", "Hindi", "Hinglish"], key="picture_language"
        )
        if st.button("Read picture & answer", type="primary", disabled=picture is None):
            try:
                with st.spinner("Reading the text in your picture..."):
                    entry = answer_from_image(picture.getvalue(), picture_question, picture_language)
                st.session_state.chat_history = add_chat_message(st.session_state.chat_history, entry)
                st.success("Done! See the answer under Recent messages.")
            except Exception as exc:
                show_error(exc)

    # --- Choose where the answer comes from (never ambiguous) ---
    source_options = {}
    if st.session_state.document_text:
        source_options[f"Answer from uploaded content ({st.session_state.document_name})"] = MODE_DOCUMENT
    if st.session_state.pasted_text.strip():
        source_options["Answer from pasted text"] = MODE_PASTED
    source_options["Ask general question"] = MODE_GENERAL

    if len(source_options) > 1:
        chosen_label = st.radio("Answer source", list(source_options))
    else:
        chosen_label = "Ask general question"
        st.info("No document or pasted text yet, so answers use general knowledge (not your notes).")
    ask_mode = source_options[chosen_label]
    if ask_mode == MODE_GENERAL:
        st.caption("🌐 " + GENERAL_NOTICE)

    with st.form("ask_form", clear_on_submit=True):
        question = st.text_area(
            "Type your question here…",
            height=100,
            placeholder="e.g. What is the difference between a process and a thread?",
        )
        ask_submitted = st.form_submit_button("Ask / Send", type="primary")

    if ask_submitted:
        if not question.strip():
            st.warning("Please type a question first.")
        else:
            source_text = {
                MODE_DOCUMENT: st.session_state.document_text,
                MODE_PASTED: st.session_state.pasted_text,
            }.get(ask_mode, "")
            try:
                with st.spinner("Preparing an answer..."):
                    entry = ask_question(
                        question,
                        ask_mode,
                        source_text=source_text,
                        source_name=st.session_state.document_name,
                        history=st.session_state.chat_history,
                    )
                st.session_state.chat_history = add_chat_message(st.session_state.chat_history, entry)
            except Exception as exc:
                show_error(exc)

    # --- Chat area: newest message first, kept only for this browser session ---
    if st.session_state.chat_history:
        h1, h2 = st.columns([3, 1])
        h1.markdown("#### Recent messages")
        if h2.button("Clear chat", width="stretch"):
            st.session_state.chat_history = []
            st.rerun()
        for index, message in reversed(list(enumerate(st.session_state.chat_history))):
            with st.chat_message("user"):
                st.write(message["question"])
            with st.chat_message("assistant"):
                if message["mode"] == MODE_IMAGE:
                    icon = "📷"
                else:
                    icon = "📄" if message["grounded"] else "🌐"
                st.caption(f"{icon} {message['source_label']}")
                st.markdown(message["answer"])
                if message.get("detected_text"):
                    with st.expander("Text read from the picture (check it)"):
                        st.text(message["detected_text"])
                        st.button(
                            "Use this text in the paste box",
                            key=f"use_text_{index}",
                            on_click=use_detected_text,
                            args=(message["detected_text"],),
                        )

with questions_tab:
    st.subheader("Generate practice questions")
    if not st.session_state.document_text:
        st.info("Load study material first.")
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            q_type = st.selectbox("Question type", ["Mixed questions", "MCQs", "Short-answer questions", "Long-answer questions"])
        with c2:
            marks = st.selectbox("Marks pattern", ["Mixed", "2 marks", "5 marks", "7 marks", "10 marks"])
        with c3:
            count = st.slider("Number of questions", min_value=3, max_value=15, value=8)
        if st.button("Generate practice set", type="primary"):
            try:
                with st.spinner("Generating questions..."):
                    st.session_state.practice_result = generate_study_questions(
                        st.session_state.document_text, q_type, marks, count
                    )
            except Exception as exc:
                show_error(exc)
        if st.session_state.get("practice_result"):
            st.markdown(st.session_state.practice_result)

with exam_tab:
    st.subheader("Analyse previous-year question papers")
    st.write("Upload past question papers. The app will extract questions, group similar topics, and count how often each topic appears.")
    pyq_files = st.file_uploader(
        "Upload one or more previous-year PDFs",
        type=["pdf"],
        accept_multiple_files=True,
        key="pyq_files",
    )
    if st.button("Analyse previous papers", type="primary", disabled=not pyq_files):
        extracted_papers = []
        for pdf in pyq_files:
            try:
                extracted_papers.append({"name": pdf.name, "text": extract_pdf_text(pdf.getvalue())})
            except ValueError as exc:
                st.warning(f"Skipped {pdf.name}: {exc}")
        if not extracted_papers:
            st.error("None of the uploaded papers had readable text, so nothing was analysed.")
        else:
            try:
                with st.spinner("Analysing previous papers..."):
                    st.session_state.pyq_analysis = analyze_previous_papers(extracted_papers)
            except Exception as exc:
                show_error(exc)

    analysis = st.session_state.pyq_analysis
    if analysis:
        st.markdown("#### Topic frequency and priority")
        if analysis["topic_rows"]:
            st.dataframe(pd.DataFrame(analysis["topic_rows"]), width="stretch", hide_index=True)
            st.warning(
                "⚠️ Questions and topics were extracted by AI and may be incomplete or wrong. "
                "Counts are calculated in Python from the extracted rows below. "
                "Check them against your original papers before relying on them."
            )
            with st.expander("Review extracted questions"):
                st.dataframe(pd.DataFrame(analysis["questions"]), width="stretch", hide_index=True)
        else:
            st.warning("No questions could be confidently extracted from these papers.")
        if analysis.get("observations"):
            st.info(analysis["observations"])

        st.divider()
        st.markdown("#### Generate a practice set using PYQ trends")
        e1, e2 = st.columns(2)
        with e1:
            university = st.text_input("University / exam pattern", value="RGPV", key="exam_university")
            subject = st.text_input("Subject", placeholder="e.g. Artificial Intelligence", key="exam_subject")
        with e2:
            unit = st.text_input("Unit / syllabus scope", placeholder="e.g. Unit 1 and Unit 2", key="exam_unit")
            exam_marks = st.selectbox("Question pattern", ["Mixed", "2 marks", "5 marks", "7 marks", "10 marks"], key="exam_marks")

        st.caption("Practice only: this does not predict the real exam.")
        if st.button("Generate Smart Exam Practice", type="primary"):
            try:
                with st.spinner("Preparing exam-oriented practice questions..."):
                    st.session_state.smart_exam_result = generate_smart_exam(
                        st.session_state.document_text,
                        analysis,
                        university.strip() or "Not specified",
                        subject.strip() or "Not specified",
                        unit.strip() or "Entire supplied material",
                        exam_marks,
                    )
            except Exception as exc:
                show_error(exc)
        if st.session_state.get("smart_exam_result"):
            st.markdown(st.session_state.smart_exam_result)
    else:
        st.caption("No previous-paper analysis yet. Upload papers above and select Analyse previous papers.")

with quiz_tab:
    st.subheader("Test what you have learned")
    if not st.session_state.document_text:
        st.info("Load study material first.")
    else:
        col_a, col_b = st.columns([1, 3])
        with col_a:
            quiz_count = st.selectbox("Questions", [5, 10], index=0)
        with col_b:
            st.caption("The quiz is generated from your currently loaded study material.")
        if st.button("Generate new quiz", type="primary"):
            try:
                with st.spinner("Creating your quiz..."):
                    st.session_state.quiz_questions = generate_quiz(
                        st.session_state.document_text, quiz_count
                    )
                    st.session_state.quiz_version += 1
                    st.session_state.quiz_submitted = False
            except Exception as exc:
                show_error(exc)

        questions = st.session_state.quiz_questions
        if questions:
            version = st.session_state.quiz_version
            for i, item in enumerate(questions):
                st.markdown(f"**Q{i + 1}. {item['question']}**")
                # The radio stores the option *index*, so scoring never depends on option text.
                st.radio(
                    "Choose one answer",
                    options=list(range(len(item["options"]))),
                    format_func=lambda idx, opts=item["options"]: opts[idx],
                    index=None,
                    key=f"quiz_{version}_{i}",
                    label_visibility="collapsed",
                    disabled=st.session_state.quiz_submitted,
                )
            if not st.session_state.quiz_submitted:
                if st.button("Submit quiz", type="primary"):
                    st.session_state.quiz_submitted = True
                    st.rerun()
            else:
                selected = [st.session_state.get(f"quiz_{version}_{i}") for i in range(len(questions))]
                outcome = score_quiz(questions, selected)
                for item, result in zip(questions, outcome["results"]):
                    if result["is_correct"]:
                        status = "✅ Correct"
                    elif not result["answered"]:
                        status = "⚪ Not answered"
                    else:
                        status = "❌ Review this answer"
                    st.markdown(f"**Q{result['number']}: {status}**")
                    st.write(f"Correct answer: {item['options'][item['correct_index']]}")
                    if item.get("explanation"):
                        st.caption(item["explanation"])
                st.success(f"Your score: {outcome['score']} / {outcome['total']}")
                if outcome["unanswered"]:
                    st.caption(f"{outcome['unanswered']} question(s) were not answered.")
                if st.button("Start another quiz"):
                    st.session_state.quiz_questions = []
                    st.session_state.quiz_submitted = False
                    st.rerun()

st.divider()
st.caption("Study support only: AI-generated summaries, topic counts, and practice questions can contain mistakes. Verify important material against your original notes and question papers.")

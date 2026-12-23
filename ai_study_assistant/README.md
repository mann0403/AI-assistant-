# AI Study & Exam Assistant (MVP)

A beginner-friendly Python + Streamlit project for a 4-person college team. It supports:

- **Ask Anything**: type any question, with or without a document (see section 4a)
- **Paste your own text**: summarize or explain notes, a paragraph, or an assignment question
- **Ask from a picture**: upload a photo of a question or notes; the AI reads the text and answers it
- Uploading a text-based PDF or loading a public HTML webpage
- AI summaries in Simple English, Hindi, or Hinglish
- Questions answered from retrieved excerpts of the loaded document
- AI-generated MCQs, short answers, and long answers
- Previous-year paper analysis: extract questions, assign topics, and count topic frequency
- Smart Exam practice sets based on uploaded notes and PYQ trends
- Interactive MCQ quiz with scoring and explanations

> This is an MVP, not a fully hosted product. You must add your own AI API key, run it locally, test it with your real documents, and fix any provider/model or environment issues that arise.

## 1. Requirements

- Python 3.10 or newer
- VS Code (recommended)
- Internet connection for the AI API and website input
- A Gemini API key

## 2. Setup on Windows

Open this folder in VS Code. Open Terminal and run:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create your local environment file:

```powershell
copy .env.example .env
```

Open `.env` and replace `replace_with_your_api_key` with your Gemini API key. Never share this key and never upload `.env` to GitHub. The `.gitignore` file already excludes it.

Run the app:

```powershell
streamlit run app.py
```

Streamlit will print a local address, usually `http://localhost:8501`. Open it in your browser.

## 3. Getting the API key

Create a key using Google AI Studio: https://aistudio.google.com/app/apikey

The app uses the official `google-genai` Python SDK. The model name is configurable in `.env` through `GEMINI_MODEL`; if the default model is unavailable to your account or region, set this to a model currently enabled for your API key.

## 4. How to use the app

1. In the left sidebar, choose **PDF file** or **Website URL**.
2. Load the study material.
3. Open Ask Anything, Summary, or Generate Questions.
4. For Smart Exam Mode, upload previous-year question paper PDFs in the Exam tab and click **Analyse previous papers**.
5. Review the extracted questions and topic counts, then enter the university, subject, unit, and marks pattern to generate a practice set.
6. Open Quiz and generate an MCQ quiz from the currently loaded study material.

## 4a. Ask Anything (first tab)

You don't need to upload anything to use it. Type into **"Type your question here…"** and press **Ask / Send**.

Choose the **Answer source**. The choices only appear when there is something to choose between:

| Source | What the AI uses | Label shown on the answer |
|---|---|---|
| Answer from uploaded content | Only the most relevant excerpts of your loaded PDF/website. If the answer isn't there, it says *"I could not find this information in the uploaded material."* | 📄 Answered from uploaded content: *name* |
| Answer from pasted text | Only the text in the **Paste your own text** box | 📄 Answered from your pasted text |
| Ask general question | The AI's general knowledge, with no document | 🌐 General knowledge answer — not based on your uploaded document |

- **Paste your own text**: open the expander, paste notes or an assignment question, then click **Summarize text** or **Explain text** (Simple English, Hindi or Hinglish).
- **Ask from a picture**: open the expander, upload a PNG/JPG/WEBP/HEIC photo (under 7 MB), optionally type your own question, and click **Read picture & answer**. The answer appears in the chat with a 📷 label. Open **Text read from the picture** to check the AI read it correctly, or click **Use this text in the paste box** to summarize, explain or ask more questions about it. Gemini reads the picture itself, so no extra OCR software is needed.
- Recent messages (up to 20) stay on screen for this browser session only. Nothing is saved to a database. **Clear chat** removes them.
- General answers can be wrong or out of date. Check exam rules, dates and syllabus details with official sources.

## 5. Important limitations of this first version

- Scanned/image-only PDFs are not supported in the PDF upload. For a single page, take a photo or screenshot and use **Ask from a picture** instead.
- Text read from pictures can contain mistakes, especially with handwriting, blur or poor lighting. Always check the detected text.
- Website reading works for public, text-based HTML pages. Pages requiring login, heavy JavaScript, or anti-bot access may not work.
- Document questions in Ask Anything use lightweight keyword-based retrieval, not a vector database. It is suitable for a first MVP but may miss relevant passages in very large or complex documents.
- PYQ questions and topics are **extracted by AI and need manual checking**. The counts are calculated in Python from the extracted rows, so they are only as good as the extraction. Review the extracted question table and compare it with the original PDFs before trusting the counts.
- Smart Exam Mode creates practice material from supplied sources. It does not predict or guarantee actual exam questions.
- AI-generated content can contain mistakes. Verify answers against your official notes and papers.
- Do not upload private, confidential, or sensitive documents to an external AI service unless you have permission.

## 6. Suggested team split

| Member | Main responsibility | Files |
|---|---|---|
| 1 | Streamlit UI and integration | `app.py` |
| 2 | PDF and website extraction | `core/document_loader.py` |
| 3 | Gemini connection, summary, Ask Anything, question generation | `core/ai_service.py`, `core/ask_anything.py`, `core/features.py` (AI functions) |
| 4 | PYQ analysis, Smart Exam, Quiz | `core/features.py` (exam/quiz functions), exam UI in `app.py` |

For a short project, Member 3 and Member 4 should coordinate closely because both use the shared AI service. Member 4 should reuse Member 2's PDF extraction function rather than writing another extractor.

## 7. GitHub collaboration

1. One member creates a private GitHub repository and pushes this project, excluding `.env`.
2. Each member works on their assigned files/branch.
3. Agree on function names and input/output formats before changing shared files.
4. Merge small changes daily and run the app after each merge.
5. Never commit API keys, private PDFs, or personal documents.

## 8. Run basic tests

```powershell
.venv\Scripts\activate
python -m pytest -q
```

The tests cover PDF/HTML extraction helpers, URL validation, JSON parsing, AI error messages, PYQ topic counting, quiz scoring, picture questions (image type checks, answers, no-text and malformed replies), and Ask Anything (general question with no document, document-grounded question, empty question, chat history). They replace the AI with a fake, so they need **no API key and no internet**. They do not replace testing the full app with a real key and your own PDFs.

## 9. Troubleshooting

| Message | What to do |
|---|---|
| GEMINI_API_KEY is missing | Copy `.env.example` to `.env`, add your key, restart the app |
| API key was rejected | The key is wrong or disabled; create a new one in Google AI Studio |
| Model is not available | Set `GEMINI_MODEL` in `.env` to a model listed in Google AI Studio |
| API usage limit was reached | Wait a minute (free tier has per-minute limits) and try again |
| No selectable text / scanned PDF | The PDF is an image; use a text-based PDF (OCR is not included) |

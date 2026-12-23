# Prompt for Claude (optional project review)

I have an existing beginner-friendly college project in this folder named **AI Study & Exam Assistant**. Do NOT discard it and generate a totally different project. First inspect all files and understand the current architecture.

The project is a 4-member, 1–2 week MVP using Python, Streamlit, the official `google-genai` SDK, PyMuPDF/PDF extraction (currently pypdf), BeautifulSoup, requests, and Pandas. Current features are:
1. Upload a text-based PDF or load a public webpage URL.
2. Summarize in Simple English, Hindi, or Hinglish.
3. Ask questions grounded in relevant retrieved document excerpts.
4. Generate MCQs, short-answer and long-answer practice questions.
5. Upload previous-year papers, extract actual questions, assign normalized topics, and calculate topic frequency from extracted questions.
6. Generate a Smart Exam practice set using the supplied notes and PYQ analysis. It must never claim to predict the real exam.
7. Generate an interactive MCQ quiz and calculate the score.

Please do the following:
- Review the code for correctness, security, beginner readability, and compatibility with the current installed SDKs.
- Preserve the simple scope. Do not add login, database, vector database, voice, OCR, deployment, or unrelated features unless essential to fix a real issue.
- Identify bugs before changing code. Explain each important change briefly.
- Keep the API key in `.env`; never hardcode or print it, and ensure `.env` is ignored by Git.
- Keep modules separated so four students can work in parallel.
- Add or update lightweight tests for document extraction helpers, JSON parsing, quiz scoring, and PYQ topic counting where practical.
- Handle missing API keys, invalid PDFs, scanned PDFs, invalid URLs, unavailable models, API limits, and malformed AI responses with clear user-facing errors.
- Ensure PYQ frequencies are computed in Python from extracted question rows, and clearly label that AI extraction needs manual verification.
- Ensure document Q&A says when the source does not contain the answer instead of making up facts.
- Return a concise list of changed files and exact Windows commands to install, test, and run the app.

Do not claim the project is fully tested unless you actually run the tests and start the app successfully. Ask only if a necessary choice cannot be reasonably inferred; otherwise make a sensible MVP decision.

# Team tasks and acceptance checks

## Member 1 — UI and integration
- Own `app.py` and the overall Streamlit experience.
- Keep sidebar input, tabs, loading states, errors, and output display clear.
- Confirm every feature can be reached without editing source code.
- Run the complete app after each merge.

**Done when:** the user can load material and access all five tabs without an unhandled error.

## Member 2 — PDF and webpage extraction
- Own `core/document_loader.py`.
- Test at least two selectable-text PDFs and two public HTML pages.
- Check empty, corrupt, scanned, and unsupported inputs produce readable messages.
- Coordinate the extraction function contract with Member 4.

**Done when:** PDF and webpage content can be loaded into the app as plain text.

## Member 3 — AI features
- Own `core/ai_service.py`, `core/ask_anything.py`, `core/image_reader.py`, and summary/question-generation functions in `core/features.py`.
- Ensure API key is read from `.env`, not hardcoded.
- Test summary, Ask Anything in all three modes (uploaded content, pasted text, general), and question generation.
- Test picture questions with a clear photo, a handwritten page, and a photo with no text.
- Check that a question NOT covered by the document gets "I could not find this information..." instead of an invented answer.
- Tell the team if the selected model is unavailable and change `GEMINI_MODEL` in `.env`.

**Done when:** all AI features return usable output using a real API key, and every Ask Anything answer shows the correct source label.

## Member 4 — PYQ analysis and quiz
- Own PYQ analysis and quiz functions in `core/features.py`, and coordinate the corresponding UI with Member 1.
- Test with at least two real previous-year papers.
- Check the extracted question list manually against source papers.
- Verify that topic counts are calculated from extracted question rows, not invented numbers.
- Test quiz scoring for correct, incorrect, and unanswered items.

**Done when:** the app displays reviewable extracted PYQ questions, topic counts, a practice set, and a scored quiz.

## Daily integration rule
At the end of each day, merge working code and run `streamlit run app.py`. Do not wait until the final day to integrate everything.

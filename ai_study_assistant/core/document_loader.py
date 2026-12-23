"""Utilities for reading PDFs and simple public webpages."""
from __future__ import annotations

from io import BytesIO
import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader


MAX_WEB_CHARS = 100_000
MAX_WEB_BYTES = 3_000_000  # stop downloading pages bigger than ~3 MB
MAX_REDIRECTS = 5
MIN_PDF_TEXT_CHARS = 30  # less than this usually means a scanned/image PDF


def extract_pdf_text(file_bytes: bytes) -> str:
    """Extract selectable text from a PDF. Scanned/image-only PDFs need OCR (not included)."""
    if not file_bytes:
        raise ValueError("The PDF file is empty.")

    try:
        reader = PdfReader(BytesIO(file_bytes))
    except Exception as exc:
        raise ValueError("Could not read this file. Make sure it is a valid, uncorrupted PDF.") from exc

    if reader.is_encrypted:
        try:
            # Some PDFs are "encrypted" with an empty password and open fine.
            if not reader.decrypt(""):
                raise ValueError
        except Exception as exc:
            raise ValueError(
                "This PDF is password-protected. Remove the password and upload it again."
            ) from exc

    page_text = []
    try:
        for page_number, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception:
                text = ""  # skip one unreadable page instead of failing the whole file
            if text.strip():
                page_text.append(f"[Page {page_number}]\n{text.strip()}")
    except Exception as exc:
        raise ValueError("Could not read the pages of this PDF. The file may be damaged.") from exc

    combined = "\n\n".join(page_text).strip()
    readable_chars = sum(len(p.split("\n", 1)[-1].strip()) for p in page_text)
    if readable_chars < MIN_PDF_TEXT_CHARS:
        raise ValueError(
            "No selectable text was found. This is probably a scanned or image-only PDF; "
            "this version supports text-based PDFs only (OCR is not included)."
        )
    return combined


def _validate_public_url(url: str) -> str:
    """Allow public http(s) URLs only; reject local/private destinations."""
    candidate = (url or "").strip()
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Enter a complete public website URL beginning with http:// or https://")

    hostname = parsed.hostname.lower()
    if hostname in {"localhost", "localhost.localdomain"}:
        raise ValueError("Localhost URLs are not supported.")

    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(hostname, None)}
    except (socket.gaierror, UnicodeError) as exc:
        raise ValueError("The website address could not be found. Check the URL.") from exc

    for address in addresses:
        try:
            ip = ipaddress.ip_address(address.split("%", 1)[0])
        except ValueError as exc:
            raise ValueError("The website address could not be checked.") from exc
        if not ip.is_global:
            raise ValueError("Private or local network addresses are not supported.")
    return candidate


def _fetch_public_page(url: str) -> requests.Response:
    """Download a page, validating every redirect hop so we never reach a private address."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; StudyAssistant/1.0)"}
    current = _validate_public_url(url)
    for _ in range(MAX_REDIRECTS + 1):
        try:
            response = requests.get(
                current, headers=headers, timeout=15, allow_redirects=False, stream=True
            )
        except requests.Timeout as exc:
            raise ValueError("The website took too long to respond.") from exc
        except requests.RequestException as exc:
            raise ValueError("Could not connect to the website. Check the URL and your internet.") from exc

        if response.is_redirect or response.is_permanent_redirect:
            location = response.headers.get("Location", "")
            response.close()
            current = _validate_public_url(urljoin(current, location))
            continue

        if response.status_code >= 400:
            response.close()
            raise ValueError(f"The website returned an error (HTTP {response.status_code}).")

        # Read at most MAX_WEB_BYTES so a huge file cannot freeze the app.
        body = b""
        for block in response.iter_content(chunk_size=65_536):
            body += block
            if len(body) > MAX_WEB_BYTES:
                break
        response.close()
        response._content = body[:MAX_WEB_BYTES]
        return response
    raise ValueError("The website redirected too many times.")


def html_to_text(html: str, fallback_title: str = "Webpage") -> tuple[str, str]:
    """Return (title, readable text) from an HTML string. Separate from the download for easy testing."""
    soup = BeautifulSoup(html, "html.parser")
    for element in soup(["script", "style", "noscript", "svg", "nav", "footer", "header", "form"]):
        element.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    main = soup.find("main") or soup.find("article") or soup.body or soup
    text = "\n".join(line.strip() for line in main.get_text("\n").splitlines() if line.strip())
    return title or fallback_title, text


def extract_website_text(url: str, max_chars: int = MAX_WEB_CHARS) -> tuple[str, str]:
    """Extract readable text from a public, text-based webpage."""
    response = _fetch_public_page(url)
    content_type = response.headers.get("Content-Type", "").lower()
    if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
        raise ValueError(
            "This URL did not return an HTML webpage. For PDF links, download the PDF and upload it instead."
        )

    title, text = html_to_text(response.text, fallback_title=url.strip())
    text = text[:max_chars].strip()
    if len(text) < 80:
        raise ValueError(
            "Very little readable text was found. The page may rely on JavaScript, "
            "require login, or block automated access."
        )
    return title, text


def split_into_chunks(text: str, chunk_size: int = 1_800, overlap: int = 250) -> list[str]:
    """Split text into overlapping character chunks for lightweight retrieval."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("chunk_size must be positive and overlap must be smaller than chunk_size")

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + chunk_size, len(cleaned))
        # Prefer ending at a word boundary.
        if end < len(cleaned):
            boundary = cleaned.rfind(" ", start + chunk_size // 2, end)
            if boundary > start:
                end = boundary
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start = max(end - overlap, start + 1)
    return chunks

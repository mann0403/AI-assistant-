"""Simple keyword-based retrieval for a small first-version document assistant."""
from __future__ import annotations

import re
from collections import Counter

from core.document_loader import split_into_chunks

STOP_WORDS = {
    "the", "and", "for", "are", "was", "were", "with", "from", "that", "this",
    "what", "which", "when", "where", "why", "how", "does", "did", "can", "could",
    "about", "into", "your", "you", "the", "is", "of", "to", "in", "on", "a", "an",
    "or", "it", "be", "as", "by", "at", "explain", "describe", "tell", "me",
}


def _tokens(text: str) -> list[str]:
    # \w covers letters/digits in any script; the extra range keeps Hindi vowel signs
    # (matras) inside a word, so Devanagari questions can be matched too.
    words = re.findall(r"[\wऀ-ॿ]+", text.lower())
    return [
        token for token in (word.strip("_") for word in words)
        if len(token) >= 2 and token not in STOP_WORDS
    ]


def retrieve_relevant_chunks(question: str, document_text: str, top_k: int = 5) -> list[str]:
    chunks = split_into_chunks(document_text)
    if not chunks:
        return []
    query_terms = set(_tokens(question))
    if not query_terms:
        return chunks[:top_k]

    scored: list[tuple[float, int, str]] = []
    for index, chunk in enumerate(chunks):
        counts = Counter(_tokens(chunk))
        score = sum(min(counts[term], 3) for term in query_terms)
        if score:
            scored.append((float(score), index, chunk))
    scored.sort(key=lambda item: (-item[0], item[1]))
    if not scored:
        return chunks[: min(2, top_k)]
    return [item[2] for item in scored[:top_k]]

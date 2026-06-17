"""Extract candidate technical terminology from report text.

Pure-Python, offline approach (no model downloads required):

1. Tokenize into sentences and words.
2. Build candidate n-grams (1- to 3-grams) of "content" words.
3. Score candidates by frequency, capitalization/acronym signals, and a
   small technical-suffix heuristic, while filtering stopwords.

The goal is recall of domain vocabulary that a translator would want
captured consistently, not perfect linguistic accuracy.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from typing import Iterable, List, Sequence

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "of", "to", "in",
    "on", "at", "for", "with", "by", "from", "as", "is", "are", "was",
    "were", "be", "been", "being", "this", "that", "these", "those", "it",
    "its", "we", "i", "he", "she", "they", "you", "his", "her", "their",
    "our", "not", "no", "yes", "will", "would", "should", "could", "can",
    "has", "have", "had", "do", "does", "did", "after", "before", "during",
    "while", "when", "where", "which", "who", "into", "out", "up", "down",
    "over", "under", "again", "than", "also", "per", "via", "due", "all",
    "any", "each", "more", "most", "some", "such", "only", "very", "so",
    "report", "technician", "date", "site", "customer", "found", "noted",
}

# Suffixes that often mark technical nouns/processes.
TECH_SUFFIXES = (
    "tion", "sion", "ment", "ance", "ence", "ity", "ator", "izer", "iser",
    "ing", "age", "ump", "alve", "ssor", "ircuit", "ensor", "older",
)

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9\-]*")
_SENT_RE = re.compile(r"(?<=[.!?])\s+")
_ACRONYM_RE = re.compile(r"\b[A-Z]{2,}[0-9]*\b")


@dataclass
class TermCandidate:
    term: str
    frequency: int
    score: float
    is_acronym: bool


def _sentences(text: str) -> List[str]:
    return [s.strip() for s in _SENT_RE.split(text) if s.strip()]


def _words(sentence: str) -> List[str]:
    return _WORD_RE.findall(sentence)


def _is_content_word(w: str) -> bool:
    return len(w) > 2 and w.lower() not in STOPWORDS


def _ngrams(words: Sequence[str], n: int) -> Iterable[tuple]:
    for i in range(len(words) - n + 1):
        yield tuple(words[i : i + n])


def _suffix_bonus(term: str) -> float:
    low = term.lower()
    return 1.5 if low.endswith(TECH_SUFFIXES) else 0.0


def extract_terms(
    texts: Iterable[str],
    min_freq: int = 1,
    max_ngram: int = 3,
    top_k: int | None = None,
) -> List[TermCandidate]:
    """Extract scored term candidates across a collection of texts."""
    freq: Counter[str] = Counter()
    acronyms: set[str] = set()

    for text in texts:
        for ac in _ACRONYM_RE.findall(text):
            acronyms.add(ac)
        for sentence in _sentences(text):
            words = _words(sentence)
            # Unigrams: content words only.
            for w in words:
                if _is_content_word(w):
                    freq[w.lower()] += 1
            # Multi-word terms: spans of content words.
            for n in range(2, max_ngram + 1):
                for gram in _ngrams(words, n):
                    if all(_is_content_word(w) for w in gram):
                        phrase = " ".join(g.lower() for g in gram)
                        freq[phrase] += 1

    candidates: List[TermCandidate] = []
    for term, count in freq.items():
        if count < min_freq:
            continue
        is_ac = term.upper() in acronyms
        n_words = term.count(" ") + 1
        score = (
            count
            + (n_words - 1) * 1.2          # prefer multi-word terms
            + _suffix_bonus(term)
            + (2.0 if is_ac else 0.0)      # acronyms are high-value glossary entries
        )
        display = term.upper() if is_ac else term
        candidates.append(
            TermCandidate(term=display, frequency=count, score=round(score, 2), is_acronym=is_ac)
        )

    candidates.sort(key=lambda c: (-c.score, c.term))
    if top_k is not None:
        candidates = candidates[:top_k]
    return candidates

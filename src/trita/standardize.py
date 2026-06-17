"""Standardize extracted vocabulary against a controlled term base.

Many field reports use inconsistent spellings, abbreviations, and casing
for the same concept ("hyd. pump", "hydraulic pump", "HYD PUMP"). This
module collapses such variants to a single canonical term so that the
resulting glossary — and any downstream translation memory — stays
consistent.

Two mechanisms:
* An explicit synonym map loaded from config (variant -> canonical).
* A fuzzy near-duplicate merge using a normalized edit-distance ratio,
  for variants not covered by the map.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import Dict, List

from .extract import TermCandidate


@dataclass
class StandardTerm:
    canonical: str
    variants: List[str] = field(default_factory=list)
    frequency: int = 0
    score: float = 0.0
    is_acronym: bool = False


def _normalize(term: str) -> str:
    return " ".join(term.lower().replace(".", " ").split())


def load_synonyms(path: str | Path | None) -> Dict[str, str]:
    """Load a ``{variant: canonical}`` map from JSON, normalizing keys."""
    if not path:
        return {}
    path = Path(path)
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {_normalize(k): v for k, v in raw.items()}


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def standardize(
    candidates: List[TermCandidate],
    synonyms: Dict[str, str] | None = None,
    fuzzy_threshold: float = 0.9,
) -> List[StandardTerm]:
    """Collapse candidate terms into canonical standardized terms."""
    synonyms = synonyms or {}
    groups: Dict[str, StandardTerm] = {}

    # Sort by score desc so the strongest candidate seeds each canonical form.
    for cand in sorted(candidates, key=lambda c: -c.score):
        norm = _normalize(cand.term)

        # 1) Explicit synonym mapping wins.
        if norm in synonyms:
            canonical = synonyms[norm]
            key = _normalize(canonical)
        else:
            canonical = cand.term
            key = norm

        # 2) Fuzzy merge into an existing group if close enough.
        if key not in groups:
            match_key = None
            for existing_key in groups:
                if _similar(key, existing_key) >= fuzzy_threshold:
                    match_key = existing_key
                    break
            if match_key is not None:
                key = match_key
                canonical = groups[key].canonical

        grp = groups.setdefault(key, StandardTerm(canonical=canonical))
        if cand.term not in grp.variants:
            grp.variants.append(cand.term)
        grp.frequency += cand.frequency
        grp.score = max(grp.score, cand.score)
        grp.is_acronym = grp.is_acronym or cand.is_acronym

    result = list(groups.values())
    for term in result:
        term.variants.sort()
        term.score = round(term.score, 2)
    result.sort(key=lambda t: (-t.score, t.canonical))
    return result

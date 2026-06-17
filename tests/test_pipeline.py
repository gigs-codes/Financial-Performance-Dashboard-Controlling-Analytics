"""Basic tests for the TRITA pipeline. Run with: python -m pytest -q"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from trita.extract import extract_terms
from trita.standardize import standardize
from trita.glossary import generate_all


SAMPLE = [
    "The hydraulic pump was leaking. Replaced the o-ring on the hyd pump.",
    "Pressure sensor erratic. Recalibrated the press sensor on the PLC.",
]


def test_extract_finds_multiword_terms():
    cands = extract_terms(SAMPLE, min_freq=1)
    terms = {c.term for c in cands}
    assert "hydraulic pump" in terms
    assert "pressure sensor" in terms


def test_extract_detects_acronyms():
    cands = extract_terms(SAMPLE)
    plc = [c for c in cands if c.term == "PLC"]
    assert plc and plc[0].is_acronym


def test_standardize_merges_synonyms():
    cands = extract_terms(SAMPLE)
    synonyms = {"hyd pump": "hydraulic pump", "press sensor": "pressure sensor"}
    std = standardize(cands, synonyms=synonyms)
    canonicals = {t.canonical for t in std}
    assert "hydraulic pump" in canonicals
    # The synonym variant should not appear as its own canonical term.
    assert "hyd pump" not in canonicals


def test_generate_all_writes_three_files(tmp_path):
    cands = extract_terms(SAMPLE)
    std = standardize(cands)
    paths = generate_all(std, tmp_path)
    assert len(paths) == 3
    assert all(p.exists() and p.stat().st_size > 0 for p in paths)

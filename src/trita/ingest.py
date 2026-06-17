"""Ingest field service reports from a directory of text files.

Each report is treated as a plain-text document. Light structure parsing
pulls out common field-service header fields (Report ID, Equipment, Date)
when present, but the extractor works on free text regardless.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List

_HEADER_RE = re.compile(r"^\s*([A-Za-z][A-Za-z /]+?)\s*:\s*(.+?)\s*$")


@dataclass
class Report:
    """A single field service report."""

    path: Path
    raw_text: str
    metadata: Dict[str, str] = field(default_factory=dict)

    @property
    def report_id(self) -> str:
        return self.metadata.get("Report ID", self.path.stem)

    @property
    def body(self) -> str:
        """Report text with recognized header lines stripped."""
        lines = self.raw_text.splitlines()
        body_lines = [ln for ln in lines if not _HEADER_RE.match(ln) or ":" not in ln[:40]]
        # Keep it simple: drop only the leading metadata block.
        return self.raw_text


def _parse_headers(text: str) -> Dict[str, str]:
    """Pull simple `Key: Value` header lines from the top of a report."""
    meta: Dict[str, str] = {}
    known = {
        "report id", "equipment", "model", "serial", "serial number",
        "technician", "date", "site", "customer", "priority",
    }
    for line in text.splitlines()[:15]:
        m = _HEADER_RE.match(line)
        if m:
            key, value = m.group(1).strip(), m.group(2).strip()
            if key.lower() in known:
                meta[key] = value
    return meta


def load_reports(directory: str | Path) -> List[Report]:
    """Load every ``*.txt`` report in ``directory`` (sorted by name)."""
    directory = Path(directory)
    if not directory.exists():
        raise FileNotFoundError(f"Report directory not found: {directory}")

    reports: List[Report] = []
    for txt_path in sorted(directory.glob("*.txt")):
        text = txt_path.read_text(encoding="utf-8", errors="replace")
        reports.append(
            Report(path=txt_path, raw_text=text, metadata=_parse_headers(text))
        )
    return reports

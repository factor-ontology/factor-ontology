"""Shared helpers: repo paths, JSONL loading, fiscal quarters, ontology catalog access."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY = ROOT / "ontology" / "ontology.json"
SCHEMA = ROOT / "ontology" / "ontology.schema.json"
# Instance data root. Defaults to the repo; tests point it at a fixture folder.
DATA_ROOT = Path(os.environ.get("FACTOR_ONTOLOGY_DATA", ROOT)).resolve()

QUARTER_RE = re.compile(r"^FY(\d{2})Q([1-4])$")

# Instance property -> enumeration name in ontology.json
ENUM_FIELDS = {
    "factor_type": "factor_type",
    "factor_category": "factor_category",
    "qualitative_impact": "qualitative_impact",
    "predicted_qualitative_impact": "qualitative_impact",
    "realised_qualitative_impact": "qualitative_impact",
    "expected_qualitative_move": "qualitative_move",
    "actual_qualitative_move": "qualitative_move",
    "exposure_strength": "relationship_strength",
    "impact_basis": "impact_basis",
    "outlook_source": "outlook_source",
    "change_classification": "change_classification",
    "universe_status": "universe_status",
    "review_status": "review_status",
    "document_type": "document_type",
    "relationship_status": "relationship_status",
    "relationship_strength": "relationship_strength",
    "reported_or_estimated": "reported_or_estimated",
    "impact_direction": "impact_direction",
    "entity_type": "entity_type",
    "profit_measure": "profit_measure",
    "coverage_status": "coverage_status",
}
# `status` means factor_status only on Factor records
NODE_ENUM_OVERRIDES = {"Factor": {"status": "factor_status"}}

QUALITATIVE_SCORE = {"very_negative": -2, "negative": -1, "neutral": 0, "positive": 1, "very_positive": 2}
QUALITATIVE_LABEL = {v: k for k, v in QUALITATIVE_SCORE.items()}
# How a qualitative factor plays out in a quarter, relative to its rise_means definition
MOVE_SCORE = {"strong_fall": -2, "fall": -1, "flat": 0, "rise": 1, "strong_rise": 2}
# Effect on the company when the factor rises (FactorSensitivitySnapshot.impact_direction)
DIRECTION_SIGN = {"positive": 1, "negative": -1, "neutral": 0}


def qualitative_impact(direction: str | None, move: str | None) -> str | None:
    """Quarter impact label = exposure direction x quarterly move, clamped to the 5-point scale."""
    if direction not in DIRECTION_SIGN or move not in MOVE_SCORE:
        return None
    score = max(-2, min(2, DIRECTION_SIGN[direction] * MOVE_SCORE[move]))
    return QUALITATIVE_LABEL[score]


def load_catalog() -> dict:
    return json.loads(ONTOLOGY.read_text())


def node_types(catalog: dict) -> dict:
    return {n["type"]: n for n in catalog["node_types"]}


def edge_types(catalog: dict) -> dict:
    return {e["type"]: e for e in catalog["edge_types"]}


def record_types(catalog: dict) -> dict:
    """Record shapes that are not graph nodes or edges (factor_coverage, sensitivity_input)."""
    return {r["type"]: r for r in catalog.get("record_types", [])}


def read_jsonl(path: Path) -> list[tuple[int, dict]]:
    """Return (line_number, record) pairs; raises ValueError with location on bad JSON."""
    out = []
    if not path.exists():
        return out
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        try:
            out.append((i, json.loads(line)))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{rel(path)}:{i}: invalid JSON ({exc.msg})") from exc
    return out


def read_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def quarter_bounds(label: str) -> tuple[dt.date, dt.date]:
    """Indian fiscal quarter: FY27Q1 = 2026-04-01..2026-06-30."""
    m = QUARTER_RE.match(label or "")
    if not m:
        raise ValueError(f"bad fiscal quarter label {label!r} (expected like FY27Q2)")
    fy, q = int(m.group(1)), int(m.group(2))
    start_year = 2000 + fy - 1
    start_month = 4 + 3 * (q - 1)
    year = start_year + (start_month - 1) // 12
    month = (start_month - 1) % 12 + 1
    start = dt.date(year, month, 1)
    end_month = month + 2
    end_year = year
    nxt = dt.date(end_year + (end_month // 12), end_month % 12 + 1, 1)
    end = nxt - dt.timedelta(days=1)
    return start, end


def quarter_sort_key(label: str) -> tuple[int, int]:
    m = QUARTER_RE.match(label)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def parse_date(value) -> dt.date | None:
    if value in (None, ""):
        return None
    return dt.date.fromisoformat(value)


def company_dirs() -> list[Path]:
    base = DATA_ROOT / "companies"
    if not base.exists():
        return []
    return sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith(("_", ".")))


def rel(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(DATA_ROOT))
    except ValueError:
        return str(path)

#!/usr/bin/env python3
"""Validate the ontology catalog (ontology/ontology.json) against its JSON Schema and consistency rules.

Usage: python3 tools/validate_ontology.py [ontology.json] [ontology.schema.json]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ONTOLOGY, SCHEMA  # noqa: E402

PROVENANCE = {"source_name", "source_url", "as_of_date", "confidence_score"}
DATED = {"from_date", "to_date", "relationship_status", "relationship_strength"}


def validate(catalog_path: Path, schema_path: Path) -> list[str]:
    errors: list[str] = []
    try:
        catalog = json.loads(catalog_path.read_text())
        schema = json.loads(schema_path.read_text())
    except json.JSONDecodeError as exc:
        return [f"JSON syntax error: {exc}"]

    try:
        import jsonschema
        validator = jsonschema.Draft202012Validator(schema)
        for err in sorted(validator.iter_errors(catalog), key=lambda e: list(e.path)):
            loc = "/".join(str(p) for p in err.path) or "<root>"
            errors.append(f"schema: {loc}: {err.message}")
    except ImportError:
        print("note: jsonschema not installed; skipping schema validation", file=sys.stderr)

    nodes = catalog.get("node_types", [])
    edges = catalog.get("edge_types", [])
    node_names = [n["type"] for n in nodes]
    edge_names = [e["type"] for e in edges]
    for kind, names in (("node", node_names), ("edge", edge_names)):
        dupes = {n for n in names if names.count(n) > 1}
        if dupes:
            errors.append(f"duplicate {kind} types: {sorted(dupes)}")

    known = set(node_names)
    freqs = set(catalog.get("temporal_model", {}).get("supported_snapshot_frequencies", []))
    for n in nodes:
        missing = PROVENANCE - set(n.get("required_properties", []))
        if missing:
            errors.append(f"node {n['type']}: missing provenance fields {sorted(missing)}")
        if n.get("temporal_strategy") == "snapshot_node":
            bad = set(n.get("default_frequencies", [])) - freqs
            if bad:
                errors.append(f"node {n['type']}: unsupported frequencies {sorted(bad)}")
        overlap = set(n.get("required_properties", [])) & set(n.get("optional_properties", []))
        if overlap:
            errors.append(f"node {n['type']}: properties both required and optional {sorted(overlap)}")

    for e in edges:
        for end in ("from", "to"):
            unknown = set(e.get(end, [])) - known
            if unknown:
                errors.append(f"edge {e['type']}: unknown {end} node types {sorted(unknown)}")
        missing = (PROVENANCE | DATED) - set(e.get("required_properties", []))
        if missing:
            errors.append(f"edge {e['type']}: missing required fields {sorted(missing)}")

    enums = catalog.get("enumerations", {})
    for name in ("factor_type", "qualitative_impact", "qualitative_move", "impact_basis"):
        if name not in enums:
            errors.append(f"enumeration {name} missing (required by factor-impact layer)")
    return errors


def main() -> int:
    catalog = Path(sys.argv[1]) if len(sys.argv) > 1 else ONTOLOGY
    schema = Path(sys.argv[2]) if len(sys.argv) > 2 else SCHEMA
    errors = validate(catalog, schema)
    if errors:
        print(f"FAIL: {len(errors)} problem(s) in {catalog.name}")
        for e in errors:
            print("  -", e)
        return 1
    c = json.loads(catalog.read_text())
    print(f"OK: {catalog.name} v{c['version']} — {len(c['node_types'])} node types, {len(c['edge_types'])} edge types")
    return 0


if __name__ == "__main__":
    sys.exit(main())

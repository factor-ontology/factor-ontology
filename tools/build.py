#!/usr/bin/env python3
"""Validate, compute impacts, write aggregate_impact.json per company-quarter, and compile DuckDB + dashboard data.

Usage:
  python3 tools/build.py              validate + write aggregates + build/factor_ontology.duckdb + build/dashboard_data.json
  python3 tools/build.py --check      validate + compute, but write nothing (CI / dry run)

Outputs under build/ are regenerated and git-ignored. aggregate_impact.json files ARE committed:
they are the signed-off record of each quarter's expected impact.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA_ROOT, quarter_sort_key  # noqa: E402
import impact  # noqa: E402
import repo_data  # noqa: E402
import validate_instances  # noqa: E402


def compute(data: repo_data.RepoData):
    oidx = impact.index_outlooks([r.data for r in data.of("FactorOutlookSnapshot")])
    fin = defaultdict(list)
    for r in data.of("CorporateFinancialProfileSnapshot"):
        fin[r.folder_entity].append(r.data)
    by_eq = defaultdict(list)
    for r in data.of("FactorSensitivitySnapshot"):
        by_eq[(r.data["entity_id"], r.data["fiscal_quarter_label"])].append(r.data)

    aggregates, rows = [], []
    for (eid, q), recs in sorted(by_eq.items(), key=lambda kv: (kv[0][0], quarter_sort_key(kv[0][1]))):
        base = impact.financial_base(fin[eid], q)
        contribs = []
        for s in sorted(recs, key=lambda s: s["factor_id"]):
            o = impact.pick_outlook(oidx, eid, s["factor_id"], q)
            c = impact.contribution(s, o, base)
            contribs.append(c)
            rows.append({**s, "computed_revenue_impact_pct": c.revenue_impact_pct,
                         "computed_ebitda_impact_pct": c.ebitda_impact_pct,
                         "applied_expected_move_pct": c.expected_move_pct,
                         "applied_probability": c.probability,
                         "applied_execution_fraction": c.execution_fraction,
                         "applied_outlook_id": c.outlook_id,
                         "applied_qualitative_move": c.qualitative_move,
                         "computed_qualitative_impact": c.qualitative_impact,
                         "impact_direction": s.get("impact_direction"),
                         "exposure_strength": s.get("exposure_strength"),
                         # optional since v0.5.0; carried through, never used in the aggregate
                         **{k: s.get(k) for k in validate_instances.RANGE_FIELDS},
                         "inputs": s.get("inputs"),
                         "included_in_aggregate": c.included,
                         "computation_notes": "; ".join(c.notes) or None})
        aggregates.append(impact.aggregate(eid, q, contribs, base, recs))
    return aggregates, rows


def write_aggregates(aggregates):
    for a in aggregates:
        path = DATA_ROOT / "companies" / a["entity_id"] / "quarters" / a["fiscal_quarter_label"] / "aggregate_impact.json"
        text = json.dumps(a, indent=2, ensure_ascii=False) + "\n"
        if not path.exists() or path.read_text() != text:
            path.write_text(text)


def financial_rows(data):
    return [dict(r.data, entity_id=r.folder_entity, profit_measure=r.data.get("profit_measure"))
            for r in data.of("CorporateFinancialProfileSnapshot")]


def build_duckdb(data, aggregates, rows, out: Path):
    import duckdb  # imported lazily so --check works without it

    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    con = duckdb.connect(str(out))

    def table(name, records):
        tmp = out.parent / f"_{name}.json"
        tmp.write_text(json.dumps(records or [{}], default=str))
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_json_auto('{tmp}', union_by_name=true)")
        if not records:
            con.execute(f"DELETE FROM {name}")
        tmp.unlink()

    nodes = lambda t: [dict(r.data, _file=r.where) for r in data.of(t)]  # noqa: E731
    table("factors", nodes("Factor"))
    table("entities", nodes("CorporateEntity"))
    table("financials", financial_rows(data))
    table("sensitivities", [dict(r, inputs=json.dumps(r["inputs"]) if r["inputs"] else None) for r in rows])
    table("outlooks", nodes("FactorOutlookSnapshot"))
    table("actuals", nodes("FactorActualSnapshot"))
    table("sources", nodes("SourceDocument"))
    table("aggregates", [{k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in a.items()}
                         for a in aggregates])

    # factors checked and ruled out; a factor with neither a sensitivity nor a row here is "not studied"
    cols = ("id", "entity_id", "fiscal_quarter_label", "factor_id", "coverage_status", "reason", "as_of_date")
    con.execute(f"CREATE TABLE coverage ({', '.join(c + ' VARCHAR' for c in cols)})")
    for r in data.coverage:
        con.execute(f"INSERT INTO coverage VALUES ({', '.join('?' * len(cols))})", [r.data.get(c) for c in cols])

    # materialise edges: authored + derived from foreign keys
    edges = [dict(r.data) for r in data.edges]
    for r in data.of("FactorSensitivitySnapshot") + data.of("FactorOutlookSnapshot") + data.of("FactorActualSnapshot"):
        d = r.data
        edges.append({"edge_type": "MEASURES_FACTOR", "from_type": d["node_type"], "from_id": d["id"],
                      "to_type": "Factor", "to_id": d["factor_id"], "derived": True})
        for doc in d.get("evidence_document_ids") or []:
            edges.append({"edge_type": "EVIDENCED_BY", "from_type": d["node_type"], "from_id": d["id"],
                          "to_type": "SourceDocument", "to_id": doc, "derived": True})
    for f in data.of("Factor"):
        if f.data.get("parent_factor_id"):
            edges.append({"edge_type": "CHILD_OF_FACTOR", "from_type": "Factor", "from_id": f.data["id"],
                          "to_type": "Factor", "to_id": f.data["parent_factor_id"], "derived": True})
    table("edges", edges)

    con.execute("""
        CREATE VIEW exposure AS
        SELECT s.fiscal_quarter_label AS quarter, s.factor_id, f.factor_name, f.factor_category, s.factor_type,
               s.entity_id, s.revenue_elasticity, s.ebitda_elasticity, s.event_magnitude,
               TRY_CAST(s.revenue_elasticity_low AS DOUBLE) AS revenue_elasticity_low,
               TRY_CAST(s.revenue_elasticity_high AS DOUBLE) AS revenue_elasticity_high,
               TRY_CAST(s.ebitda_elasticity_low AS DOUBLE) AS ebitda_elasticity_low,
               TRY_CAST(s.ebitda_elasticity_high AS DOUBLE) AS ebitda_elasticity_high,
               s.impact_direction, s.exposure_strength, s.applied_qualitative_move AS qualitative_move,
               s.computed_qualitative_impact AS qualitative_impact,
               s.computed_revenue_impact_pct, s.computed_ebitda_impact_pct, s.change_classification, s.confidence_score
        FROM sensitivities s LEFT JOIN factors f USING (factor_id)
    """)
    con.close()


def dashboard_payload(data, aggregates, rows):
    def clean(d):
        return {k: v for k, v in d.items() if k not in ("source_url",)}
    return {
        "factors": [clean(r.data) for r in data.of("Factor")],
        "entities": [clean(r.data) for r in data.of("CorporateEntity")],
        "universe": [r.data for r in data.edges if r.data.get("edge_type") == "IN_UNIVERSE"],
        "financials": [clean(f) for f in financial_rows(data)],
        "sensitivities": rows,
        "coverage": [r.data for r in data.coverage],
        "outlooks": [r.data for r in data.of("FactorOutlookSnapshot")],
        "aggregates": aggregates,
        "actuals": [r.data for r in data.of("FactorActualSnapshot")],
    }


def main() -> int:
    check_only = "--check" in sys.argv
    data = repo_data.load()
    rep = validate_instances.validate(data)
    for w in rep.warnings:
        print("WARN ", w)
    for e in rep.errors:
        print("ERROR", e)
    if rep.errors:
        print(f"\nBuild stopped: {len(rep.errors)} validation error(s).")
        return 1
    aggregates, rows = compute(data)
    for a in aggregates:
        print(f"{a['entity_id']:<20} {a['fiscal_quarter_label']}  revenue {a['net_revenue_impact_pct']:+7.2f}%  "
              f"EBITDA {a['net_ebitda_impact_pct']:+7.2f}%  qualitative {a['qualitative_net_label']}")
    if check_only:
        print(f"\nCheck OK ({len(aggregates)} company-quarters, {len(rep.warnings)} warning(s)); nothing written.")
        return 0
    write_aggregates(aggregates)
    out = DATA_ROOT / "build"
    build_duckdb(data, aggregates, rows, out / "factor_ontology.duckdb")
    (out / "dashboard_data.json").write_text(json.dumps(dashboard_payload(data, aggregates, rows), indent=1, default=str))
    print(f"\nBuilt {len(aggregates)} company-quarters → build/factor_ontology.duckdb, build/dashboard_data.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Validate, compute impacts, write aggregate_impact.json per company-quarter, and compile DuckDB + dashboard data.

Usage:
  python3 tools/build.py              validate + write aggregates + build/factor_ontology.duckdb,
                                      build/dashboard_data.json, build/graph.json (input to export_neo4j.py)
  python3 tools/build.py --check      validate + compute, but write nothing (CI / dry run)

Outputs under build/ are regenerated and git-ignored. aggregate_impact.json files ARE committed:
they are the signed-off record of each quarter's expected impact.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA_ROOT, quarter_sort_key  # noqa: E402
import graph  # noqa: E402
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
                         **{f"computed_{k}": getattr(c, k) for k in impact.EARNINGS_OUT},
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


# Columns that views and downstream tools rely on. Tables always get these, even when empty or when no
# record happens to carry the field (e.g. no event factors yet -> no event_magnitude column).
TABLE_COLUMNS = {
    "factors": {"id": "VARCHAR", "factor_id": "VARCHAR", "factor_name": "VARCHAR", "factor_category": "VARCHAR",
                "factor_type": "VARCHAR", "status": "VARCHAR"},
    "entities": {"id": "VARCHAR", "entity_id": "VARCHAR", "legal_name": "VARCHAR"},
    "ecosystem_nodes": {"id": "VARCHAR", "node_type": "VARCHAR", "owner_entity_id": "VARCHAR"},
    "financials": {"id": "VARCHAR", "entity_id": "VARCHAR", "revenue": "DOUBLE", "ebitda": "DOUBLE",
                   "profit_measure": "VARCHAR"},
    "sensitivities": {"id": "VARCHAR", "entity_id": "VARCHAR", "factor_id": "VARCHAR", "factor_type": "VARCHAR",
                      "fiscal_quarter_label": "VARCHAR", "revenue_elasticity": "DOUBLE",
                      "ebitda_elasticity": "DOUBLE", "event_magnitude": "DOUBLE", "revenue_elasticity_low": "DOUBLE",
                      "revenue_elasticity_high": "DOUBLE", "ebitda_elasticity_low": "DOUBLE",
                      "ebitda_elasticity_high": "DOUBLE", "inputs": "VARCHAR", "impact_direction": "VARCHAR",
                      "exposure_strength": "VARCHAR", "applied_qualitative_move": "VARCHAR",
                      "computed_qualitative_impact": "VARCHAR",
                      "computed_revenue_impact_pct": "DOUBLE", "computed_ebitda_impact_pct": "DOUBLE",
                      "computed_pat_impact_inr_cr": "DOUBLE", "computed_pat_impact_pct": "DOUBLE",
                      "computed_credit_cost_inr_cr": "DOUBLE", "computed_gnpa_change_pp": "DOUBLE",
                      "change_classification": "VARCHAR", "confidence_score": "DOUBLE"},
    "outlooks": {"id": "VARCHAR", "entity_id": "VARCHAR", "factor_id": "VARCHAR", "fiscal_quarter_label": "VARCHAR",
                 "expected_move_pct": "DOUBLE", "probability": "DOUBLE"},
    "actuals": {"id": "VARCHAR", "entity_id": "VARCHAR", "factor_id": "VARCHAR", "fiscal_quarter_label": "VARCHAR"},
    "sources": {"id": "VARCHAR", "document_id": "VARCHAR", "entity_id": "VARCHAR"},
    "aggregates": {"id": "VARCHAR", "entity_id": "VARCHAR", "fiscal_quarter_label": "VARCHAR",
                   "net_revenue_impact_pct": "DOUBLE", "net_ebitda_impact_pct": "DOUBLE"},
    "edges": {"edge_type": "VARCHAR", "from_type": "VARCHAR", "from_id": "VARCHAR", "to_type": "VARCHAR",
              "to_id": "VARCHAR", "derived": "BOOLEAN"},
}

ECOSYSTEM_SKIP = {"CorporateEntity", "Factor", "FactorSensitivitySnapshot", "FactorOutlookSnapshot",
                  "FactorActualSnapshot", "AggregateImpactSnapshot", "SourceDocument", "InvestmentUniverse",
                  "CorporateFinancialProfileSnapshot"}


def ecosystem_nodes(data):
    return [dict(r.data, owner_entity_id=r.folder_entity) for r in data.nodes
            if r.data.get("node_type") not in ECOSYSTEM_SKIP]


def financial_rows(data):
    return [dict(r.data, entity_id=r.folder_entity, profit_measure=r.data.get("profit_measure"))
            for r in data.of("CorporateFinancialProfileSnapshot")]


def build_duckdb(data, aggregates, rows, g, out: Path):
    import duckdb  # imported lazily so --check works without it

    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    con = duckdb.connect(str(out))

    def table(name, records):
        cols = TABLE_COLUMNS.get(name, {"id": "VARCHAR"})
        if records:
            tmp = out.parent / f"_{name}.json"
            tmp.write_text(json.dumps(records, default=str))
            try:
                con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_json_auto('{tmp}', union_by_name=true)")
            finally:
                tmp.unlink()
            have = {r[0] for r in con.execute(f"DESCRIBE {name}").fetchall()}
            for c, t in cols.items():
                if c not in have:
                    con.execute(f'ALTER TABLE {name} ADD COLUMN "{c}" {t}')
        else:
            con.execute(f"CREATE TABLE {name} (" + ", ".join(f'"{c}" {t}' for c, t in cols.items()) + ")")

    nodes = lambda t: [dict(r.data, _file=r.where) for r in data.of(t)]  # noqa: E731
    table("factors", nodes("Factor"))
    table("entities", nodes("CorporateEntity"))
    table("ecosystem_nodes", ecosystem_nodes(data))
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

    table("edges", g["edges"])

    con.execute("""
        CREATE VIEW exposure AS
        SELECT s.fiscal_quarter_label AS quarter, s.factor_id, f.factor_name, f.factor_category, s.factor_type,
               s.entity_id, s.revenue_elasticity, s.ebitda_elasticity, s.event_magnitude,
               s.revenue_elasticity_low,
               s.revenue_elasticity_high,
               s.ebitda_elasticity_low,
               s.ebitda_elasticity_high,
               s.impact_direction, s.exposure_strength, s.applied_qualitative_move AS qualitative_move,
               s.computed_qualitative_impact AS qualitative_impact,
               s.computed_revenue_impact_pct, s.computed_ebitda_impact_pct,
               TRY_CAST(s.computed_pat_impact_inr_cr AS DOUBLE) AS computed_pat_impact_inr_cr,
               TRY_CAST(s.computed_pat_impact_pct AS DOUBLE) AS computed_pat_impact_pct,
               TRY_CAST(s.computed_credit_cost_inr_cr AS DOUBLE) AS computed_credit_cost_inr_cr,
               TRY_CAST(s.computed_gnpa_change_pp AS DOUBLE) AS computed_gnpa_change_pp, s.change_classification, s.confidence_score
        FROM sensitivities s LEFT JOIN factors f ON f.factor_id = s.factor_id
    """)
    con.close()


def quarter_bases(data, aggregates):
    """The base each company-quarter was computed on, so the page's scenario engine uses the same one."""
    fin = defaultdict(list)
    for r in data.of("CorporateFinancialProfileSnapshot"):
        fin[r.folder_entity].append(r.data)
    out = []
    for a in aggregates:
        b = impact.financial_base(fin[a["entity_id"]], a["fiscal_quarter_label"])
        out.append({"entity_id": a["entity_id"], "quarter": a["fiscal_quarter_label"], "q_revenue": b.q_revenue,
                    "q_ebitda": b.q_ebitda, "q_pat": b.q_pat, "tax_rate_pct": b.tax_rate_pct,
                    "measure": b.profit_measure, "lender": b.is_lender})
    return out


def dashboard_payload(data, aggregates, rows, g):
    def clean(d):
        return {k: v for k, v in d.items() if k not in ("source_url", "sha256")}
    graph_edges = [e for e in g["edges"] if e["edge_type"] in (
        "SENSITIVE_TO", "REPRESENTS", "CHILD_OF_FACTOR", "SUPPLIES_TO", "CONSUMES", "CONSUMES_RESOURCE",
        "GENERATES_REVENUE_FROM", "OWNS_FACILITY", "OPERATES_FACILITY", "SERVES_CUSTOMER_SEGMENT",
        "SUBJECT_TO_REGIME", "EXPOSED_TO_SHOCK", "COMPETES_WITH", "DEPENDS_ON", "IS_VENDOR_FOR", "PARTNERS_WITH")]
    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "commit": os.environ.get("GITHUB_SHA") or _git_head(),
        "factors": [clean(r.data) for r in data.of("Factor")],
        "entities": [clean(r.data) for r in data.of("CorporateEntity")],
        "ecosystem_nodes": [clean(n) for n in ecosystem_nodes(data)],
        "universe": [r.data for r in data.edges if r.data.get("edge_type") == "IN_UNIVERSE"],
        "financials": [clean(f) for f in financial_rows(data)],
        "sensitivities": rows,
        "coverage": [r.data for r in data.coverage],
        "outlooks": [r.data for r in data.of("FactorOutlookSnapshot")],
        "aggregates": aggregates,
        "bases": quarter_bases(data, aggregates),
        "actuals": [r.data for r in data.of("FactorActualSnapshot")],
        "sources": [clean(r.data) for r in data.of("SourceDocument")],
        "graph_edges": [{k: v for k, v in e.items() if k not in ("source_url",)} for e in graph_edges],
    }


def _git_head():
    try:
        return subprocess.run(["git", "-C", str(DATA_ROOT), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, timeout=5).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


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
    g = graph.build_graph(data, aggregates, rows)
    build_duckdb(data, aggregates, rows, g, out / "factor_ontology.duckdb")
    (out / "graph.json").write_text(json.dumps(g, indent=1, default=str))
    (out / "dashboard_data.json").write_text(json.dumps(dashboard_payload(data, aggregates, rows, g), indent=1,
                                                        default=str))
    print(f"\nBuilt {len(aggregates)} company-quarters, {len(g['nodes'])} nodes, {len(g['edges'])} edges → "
          "build/factor_ontology.duckdb, build/graph.json, build/dashboard_data.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())

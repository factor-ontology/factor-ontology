"""One graph view of the repo: every node and every edge, authored plus derived.

Used by build.py (DuckDB `edges` table, build/graph.json, dashboard data) and by export_neo4j.py.
Derived edges are materialised from foreign-key fields, so nobody writes them by hand:

  HAS_FACTOR_SENSITIVITY  company  -> sensitivity snapshot
  HAS_FACTOR_OUTLOOK      company  -> company-specific outlook, Factor -> shared outlook
  HAS_AGGREGATE_IMPACT    company  -> aggregate impact snapshot
  HAS_FACTOR_ACTUAL       company  -> actual snapshot
  HAS_PROFILE             company  -> financial base snapshot
  MEASURES_FACTOR         sensitivity / outlook / actual -> Factor
  EVIDENCED_BY            sensitivity / outlook / actual -> SourceDocument
  CHILD_OF_FACTOR         Factor -> parent Factor
  SENSITIVE_TO            company -> Factor (only when no authored edge exists)

Every SENSITIVE_TO edge (authored or derived) is enriched with the latest quarter's numbers so a graph
viewer can size and colour it: ebitda_elasticity, abs_ebitda_elasticity, computed impacts, impact_sign
(positive / negative / neutral) and impact_score (+1 / -1 / 0).

Every node also gets `display_name`, one readable caption whatever its type.
"""
from __future__ import annotations

from common import DIRECTION_SIGN, quarter_sort_key

DERIVED_PROV = {"source_name": "tools/build.py (derived)", "source_url": "repo://tools/graph.py"}


def _edge(et, ft, fid, tt, tid, **props):
    return {"edge_type": et, "from_type": ft, "from_id": fid, "to_type": tt, "to_id": tid, "derived": True,
            **props}


NAME_KEYS = ("short_name", "legal_name", "factor_name", "universe_name", "commodity_name", "material_name",
             "resource_name", "facility_name", "market_name", "customer_segment_name", "regime_name", "shock_name",
             "output_product_segment_name", "segment_name", "region_name", "event_name")


def display_name(d: dict) -> str:
    nt = d.get("node_type")
    if nt == "FactorSensitivitySnapshot":
        return f"{d.get('entity_id')} · {d.get('factor_id')} · {d.get('fiscal_quarter_label')}"
    if nt == "FactorOutlookSnapshot":
        return f"outlook · {d.get('factor_id')} · {d.get('fiscal_quarter_label')}"
    if nt == "AggregateImpactSnapshot":
        return f"{d.get('entity_id')} · {d.get('fiscal_quarter_label')} net impact"
    if nt == "FactorActualSnapshot":
        return f"actual · {d.get('entity_id')} · {d.get('factor_id')} · {d.get('fiscal_quarter_label')}"
    if nt == "CorporateFinancialProfileSnapshot":
        return f"{d.get('id', '').split(':', 1)[-1].replace(':', ' ')} financials"
    if nt == "SourceDocument":
        return d.get("source_name") or d.get("file_name") or d.get("id")
    for k in NAME_KEYS:
        if d.get(k):
            return d[k]
    for k, v in d.items():
        if k.endswith("_name") and k != "source_name" and isinstance(v, str) and v:
            return v
    return d.get("id")


def impact_sign(row: dict) -> str:
    """Direction of exposure (does the company gain when the factor rises?), for red/green colouring."""
    ft = row.get("factor_type")
    if ft == "continuous":
        v = row.get("ebitda_elasticity")
        if not v:
            v = row.get("revenue_elasticity")
    elif ft == "event":
        v = row.get("event_magnitude")
    else:
        v = DIRECTION_SIGN.get(row.get("impact_direction"), 0)
    if not v:
        return "neutral"
    return "positive" if v > 0 else "negative"


def build_graph(data, aggregates: list[dict], sens_rows: list[dict]) -> dict:
    """Return {"nodes": [...], "edges": [...]} with node `id` unique across the repo."""
    sens_by_id = {r["id"]: r for r in sens_rows}
    nodes = []
    for r in data.nodes:
        d = r.data
        if d.get("node_type") == "FactorSensitivitySnapshot" and d.get("id") in sens_by_id:
            d = sens_by_id[d["id"]]          # carries computed_* impact fields
        nodes.append(dict(d))
    nodes += [dict(a) for a in aggregates]
    for n in nodes:
        n["display_name"] = display_name(n)

    edges = [dict(r.data) for r in data.edges]

    # snapshot links
    for r in data.of("CorporateFinancialProfileSnapshot"):
        edges.append(_edge("HAS_PROFILE", "CorporateEntity", r.folder_entity,
                           "CorporateFinancialProfileSnapshot", r.data["id"]))
    for a in aggregates:
        edges.append(_edge("HAS_AGGREGATE_IMPACT", "CorporateEntity", a["entity_id"],
                           "AggregateImpactSnapshot", a["id"], fiscal_quarter_label=a["fiscal_quarter_label"]))
    for kind, et in (("FactorSensitivitySnapshot", "HAS_FACTOR_SENSITIVITY"),
                     ("FactorOutlookSnapshot", "HAS_FACTOR_OUTLOOK"),
                     ("FactorActualSnapshot", "HAS_FACTOR_ACTUAL")):
        for r in data.of(kind):
            d = r.data
            q = d.get("fiscal_quarter_label")
            if d.get("entity_id"):
                edges.append(_edge(et, "CorporateEntity", d["entity_id"], kind, d["id"], fiscal_quarter_label=q))
            elif kind == "FactorOutlookSnapshot":
                edges.append(_edge(et, "Factor", d["factor_id"], kind, d["id"], fiscal_quarter_label=q))
            edges.append(_edge("MEASURES_FACTOR", kind, d["id"], "Factor", d["factor_id"], fiscal_quarter_label=q))
            for doc in d.get("evidence_document_ids") or []:
                edges.append(_edge("EVIDENCED_BY", kind, d["id"], "SourceDocument", doc,
                                   evidence_locator=d.get("evidence_locator")))
    for f in data.of("Factor"):
        if f.data.get("parent_factor_id"):
            edges.append(_edge("CHILD_OF_FACTOR", "Factor", f.data["id"], "Factor", f.data["parent_factor_id"]))

    # SENSITIVE_TO: enrich authored edges with the latest quarter's numbers, derive missing ones
    latest: dict[tuple, dict] = {}
    for s in sens_rows:
        k = (s["entity_id"], s["factor_id"])
        if k not in latest or quarter_sort_key(s["fiscal_quarter_label"]) > \
                quarter_sort_key(latest[k]["fiscal_quarter_label"]):
            latest[k] = s
    authored = {(e["from_id"], e["to_id"]) for e in edges if e["edge_type"] == "SENSITIVE_TO"}
    for (eid, fid), s in latest.items():
        if (eid, fid) not in authored:
            edges.append(_edge("SENSITIVE_TO", "CorporateEntity", eid, "Factor", fid,
                               from_date=s.get("period_start_date"), to_date=None,
                               relationship_status="retired" if s.get("change_classification") == "retired"
                               else "active", **DERIVED_PROV,
                               as_of_date=s.get("as_of_date"), confidence_score=s.get("confidence_score")))
    for e in edges:
        if e["edge_type"] != "SENSITIVE_TO":
            continue
        s = latest.get((e["from_id"], e["to_id"]))
        if not s:
            continue
        ee = s.get("ebitda_elasticity")
        ei = s.get("computed_ebitda_impact_pct")
        e.update({
            "latest_quarter": s["fiscal_quarter_label"],
            "factor_type": s.get("factor_type"),
            "revenue_elasticity": s.get("revenue_elasticity"),
            "ebitda_elasticity": ee,
            "abs_ebitda_elasticity": abs(ee) if isinstance(ee, (int, float)) else None,
            "event_magnitude": s.get("event_magnitude"),
            "impact_direction": s.get("impact_direction"),
            "exposure_strength": s.get("exposure_strength"),
            "qualitative_move": s.get("applied_qualitative_move"),
            "qualitative_impact": s.get("computed_qualitative_impact"),
            "computed_revenue_impact_pct": s.get("computed_revenue_impact_pct"),
            "computed_ebitda_impact_pct": ei,
            "abs_ebitda_impact_pct": abs(ei) if isinstance(ei, (int, float)) else None,
            "impact_sign": impact_sign(s),
            "impact_score": {"positive": 1, "negative": -1}.get(impact_sign(s), 0),
        })
    return {"nodes": nodes, "edges": edges}

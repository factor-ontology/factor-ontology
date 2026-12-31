#!/usr/bin/env python3
"""Render the dashboard pages from build/dashboard_data.json.

  python3 tools/build.py && python3 tools/dashboard.py      -> build/dashboard.html and build/app.html
  python3 tools/dashboard.py --public                       -> build/site/index.html, for GitHub Pages

dashboard.html is the Factor Impact Console. app.html is the five-screen scenario app; it reuses the
Console's data and engine (the engine:a and engine:b blocks in template.html), so the two always agree.

The page is self-contained (data embedded) and is published as a private claude.ai artifact.
Its URL lives in dashboard/artifact.json so every chat republishes to the same link (docs/workflow.md).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA_ROOT, ROOT  # noqa: E402

TEMPLATE = ROOT / "dashboard" / "template.html"
APP = ROOT / "dashboard" / "app.html"
PLACEHOLDER = "/*__DASHBOARD_DATA__*/null"
ENGINE = "/*__ENGINE__*/"
HEAD = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Factor Impact Console</title>
<meta name="claude:search" content="Equity research dashboard for a universe of NSE-listed companies. Pick factors from a library, set how far each moves, and see the effect on revenue, operating profit, earnings and, for lenders, NPA. Also a heatmap of the approved forecast, with waterfall, calculation, evidence and actuals for each company.">
<style>body{margin:0}[hidden]{display:none!important}</style></head><body>
"""
APP_HEAD = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Factor scenarios</title>
<meta name="claude:search" content="Scenario app for a universe of NSE-listed companies, in five screens: set how far factors move and see who gains or loses, a sales desk with call notes, company detail with the working behind each number, a review list of what to challenge, and a searchable factor library. Also known as a stress test or what-if tool.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Libre+Caslon+Text&display=swap">
<style>body{margin:0}[hidden]{display:none!important}</style></head><body>
"""

KEEP = {
    "factors": ["id", "factor_name", "factor_category", "factor_type", "unit", "status", "description", "rise_means",
                "aliases", "parent_factor_id"],
    "entities": ["id", "legal_name", "short_name", "ticker", "exchange"],
    "ecosystem_nodes": ["id", "node_type", "owner_entity_id"],
    "universe": ["from_id", "universe_status", "position_weight_pct", "to_date"],
    "financials": ["id", "entity_id", "snapshot_frequency", "period_end_date", "revenue", "ebitda", "net_income", "gross_npa_pct", "fiscal_year",
                   "profit_measure", "effective_from_quarter"],
    "coverage": ["entity_id", "factor_id", "fiscal_quarter_label", "coverage_status", "reason"],
    "sensitivities": ["id", "entity_id", "factor_id", "fiscal_quarter_label", "factor_type", "impact_basis",
                      "change_classification", "review_status", "rationale", "calculation", "previous_value_note",
                      "revenue_elasticity", "ebitda_elasticity", "event_magnitude", "event_ebitda_margin_pct",
                      "execution_profile", "revenue_elasticity_low", "revenue_elasticity_high", "ebitda_elasticity_low",
                      "ebitda_elasticity_high", "inputs", "below_ebitda_inr_cr_per_1pct", "below_ebitda_inr_cr",
                      "credit_cost_inr_cr_per_1pct", "credit_cost_inr_cr", "gnpa_change_pp_per_1pct",
                      "gnpa_change_pp", "impact_direction", "exposure_strength",
                      "applied_qualitative_move", "computed_qualitative_impact", "include_in_aggregate", "evidence_document_ids",
                      "evidence_locator", "confidence_score", "as_of_date", "computed_revenue_impact_pct",
                      "computed_ebitda_impact_pct", "computed_pat_impact_inr_cr", "computed_pat_impact_pct",
                      "computed_credit_cost_inr_cr", "computed_gnpa_change_pp", "applied_expected_move_pct", "applied_probability",
                      "applied_execution_fraction", "applied_outlook_id", "included_in_aggregate",
                      "computation_notes"],
    "outlooks": ["id", "entity_id", "factor_id", "fiscal_quarter_label", "outlook_source", "expected_move_pct",
                 "probability", "rationale", "confidence_score"],
    "bases": ["entity_id", "quarter", "q_revenue", "q_ebitda", "q_pat", "tax_rate_pct", "measure", "lender"],
    "aggregates": ["id", "entity_id", "fiscal_quarter_label", "net_revenue_impact_pct", "net_ebitda_impact_pct",
                   "net_pat_impact_inr_cr", "net_pat_impact_pct", "net_credit_cost_inr_cr", "net_gnpa_change_pp",
                   "earnings_missing_factor_ids", "qualitative_tally", "qualitative_net_label", "base_quarterly_revenue_inr_cr",
                   "base_quarterly_ebitda_inr_cr", "confidence_score", "warnings"],
    "actuals": ["id", "entity_id", "factor_id", "fiscal_quarter_label", "actual_move_pct",
                "predicted_ebitda_impact_pct", "realised_ebitda_impact_pct", "actual_qualitative_move",
                "predicted_qualitative_impact", "realised_qualitative_impact", "error_note", "recalibration_flag"],
    "sources": ["id", "entity_id", "document_type", "document_date", "file_name", "fiscal_quarter_label",
                "source_name", "pages"],
    "graph_edges": ["edge_type", "from_type", "from_id", "to_type", "to_id", "relationship_strength",
                    "percent_of_total_corporate_revenue", "volume_share", "abs_ebitda_elasticity",
                    "ebitda_elasticity", "impact_sign", "computed_ebitda_impact_pct", "derived"],
}


def slim(payload: dict) -> dict:
    out = {"generated_at": payload.get("generated_at"), "commit": payload.get("commit")}
    for key, fields in KEEP.items():
        rows = []
        for r in payload.get(key, []):
            row = {f: r[f] for f in fields if r.get(f) not in (None, "", [])}
            if key == "ecosystem_nodes":
                row["name"] = next((v for k, v in r.items() if k.endswith("_name") and k != "source_name"
                                    and isinstance(v, str) and v), r.get("id"))
            rows.append(row)
        out[key] = rows
    return out


def engine() -> str:
    """The Console's helpers and scenario arithmetic, cut out of its template."""
    parts = re.findall(r"/\* engine:([ab]):start.*?\*/\n(.*?)/\* engine:\1:end \*/", TEMPLATE.read_text(), re.S)
    if [p[0] for p in parts] != ["a", "b"]:
        raise SystemExit(f"{TEMPLATE} must hold one engine:a block, then one engine:b block")
    return "\n".join(p[1] for p in parts)


def public(payload: dict) -> dict:
    """What the public site may hold: no universe or position data, file names or broker research."""
    out = {**payload, "universe": []}
    broker = {s["id"] for s in payload["sources"] if s.get("document_type") == "broker_report"}
    rest = json.dumps({k: v for k, v in payload.items() if k != "sources"}, ensure_ascii=False)
    cited = sorted(b for b in broker if b in rest)
    if cited:
        raise SystemExit(f"Not published: the data cites broker research, which can't go on a public page: {', '.join(cited)}")
    out["sources"] = [{**{k: v for k, v in s.items() if k != "file_name"},
                       **({"source_name": "Internal research note"} if s.get("document_type") == "business_model_note" else {})}
                      for s in payload["sources"] if s["id"] not in broker]
    return out


def render_app(data_path: Path, out_path: Path, is_public: bool = False) -> Path:
    payload = slim(json.loads(data_path.read_text()))
    if is_public:
        payload = public(payload)
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    data = data.replace("</", "<\\/").replace("<!--", "<\\!--")
    html = APP.read_text()
    for mark in (PLACEHOLDER, ENGINE):
        if html.count(mark) != 1:
            raise SystemExit(f"{APP} must hold {mark} once")
    html = html.replace(ENGINE, engine()).replace(PLACEHOLDER, data)
    out_path.write_text(APP_HEAD + html + "\n</body></html>\n")
    return out_path


def render(data_path: Path, out_path: Path) -> Path:
    payload = json.loads(data_path.read_text())
    data = json.dumps(slim(payload), ensure_ascii=False, separators=(",", ":"))
    data = data.replace("</", "<\\/").replace("<!--", "<\\!--")
    html = TEMPLATE.read_text()
    if PLACEHOLDER not in html:
        raise SystemExit(f"{TEMPLATE} lacks the data placeholder {PLACEHOLDER}")
    html = html.replace("<title>Factor Impact Console</title>\n", "", 1).replace(PLACEHOLDER, data)
    out_path.write_text(HEAD + html + "\n</body></html>\n")
    return out_path


def main() -> int:
    src = DATA_ROOT / "build" / "dashboard_data.json"
    if "--public" in sys.argv[1:] and src.exists():
        site = DATA_ROOT / "build" / "site"
        site.mkdir(exist_ok=True)
        out = render_app(src, site / "index.html", is_public=True)
        print(f"wrote {out.relative_to(DATA_ROOT)} ({out.stat().st_size / 1024:.0f} KB), for the public site")
        return 0
    if not src.exists():
        print("build/dashboard_data.json not found — run python3 tools/build.py first.")
        return 1
    for fn, name in ((render, "dashboard.html"), (render_app, "app.html")):
        out = fn(src, DATA_ROOT / "build" / name)
        print(f"wrote {out.relative_to(DATA_ROOT)} ({out.stat().st_size / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

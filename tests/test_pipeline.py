#!/usr/bin/env python3
"""End-to-end test on a synthetic company. Run: python3 tests/test_pipeline.py

Builds a throwaway data folder, runs validation + build against it, and checks the impact maths by hand.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROV = {"source_name": "synthetic test", "source_url": "test://", "as_of_date": "2026-10-15", "confidence_score": 0.7}
Q3 = {"snapshot_frequency": "quarterly", "fiscal_quarter_label": "FY27Q3",
      "period_start_date": "2026-10-01", "period_end_date": "2026-12-31"}
E = "demo_engineering"


def factor(fid, name, cat, ftype, unit, **kw):
    return {"node_type": "Factor", "id": fid, "factor_id": fid, "factor_name": name, "factor_category": cat,
            "factor_type": ftype, "unit": unit, "status": "active", "first_seen_quarter": "FY27Q3", **kw, **PROV}


def sens(fid, ftype, basis, **kw):
    return {"node_type": "FactorSensitivitySnapshot", "id": f"sens:{E}:{fid}:FY27Q3", **Q3, "entity_id": E,
            "factor_id": fid, "factor_type": ftype, "impact_basis": basis, "change_classification": "new",
            "review_status": "approved", "rationale": "test", **kw, **PROV}


def outlook(fid, entity=None, **kw):
    return {"node_type": "FactorOutlookSnapshot", "id": f"out:{entity or 'shared'}:{fid}:FY27Q3", **Q3,
            "factor_id": fid, "entity_id": entity, "outlook_source": "inferred", "rationale": "test", **kw, **PROV}


def write(root, rel, records, single=False):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(records[0], indent=2) if single else "\n".join(json.dumps(r) for r in records) + "\n")


def make(root: Path):
    write(root, "registry/factors.jsonl", [
        factor("steel_hrc_price", "Steel HRC price", "commodity", "continuous", "INR/tonne", aliases=["HRC"]),
        factor("inr_per_usd", "INR per USD", "currency", "continuous", "INR"),
        factor("demo_customer_orders", "Demo customer order inflow", "order_book", "event", "INR crore"),
        factor("us_clean_energy_policy", "US clean-energy policy", "policy_regulation", "qualitative", "scale"),
    ])
    write(root, "registry/entities.jsonl", [])
    write(root, "registry/universe.jsonl", [
        {"node_type": "InvestmentUniverse", "id": "main", "universe_id": "main", "universe_name": "Main", **PROV},
        {"edge_type": "IN_UNIVERSE", "from_type": "CorporateEntity", "from_id": E, "to_type": "InvestmentUniverse",
         "to_id": "main", "from_date": "2026-10-01", "to_date": None, "relationship_status": "active",
         "relationship_strength": "high", "universe_status": "invested", "position_weight_pct": 4.0, **PROV},
    ])
    write(root, "registry/outlook/FY27Q3.jsonl", [
        outlook("steel_hrc_price", expected_move_pct=5.0),
        outlook("inr_per_usd", expected_move_pct=-2.0),
    ])
    write(root, "sources/sources.jsonl", [
        {"node_type": "SourceDocument", "id": "doc1", "document_id": "doc1", "entity_id": E,
         "document_type": "concall_transcript", "document_date": "2026-08-10", "file_name": "q1.pdf",
         "sha256": "a" * 64, "fiscal_quarter_label": "FY27Q1", **PROV}])
    c = f"companies/{E}"
    write(root, f"{c}/entity.json", [{"node_type": "CorporateEntity", "id": E, "entity_id": E,
                                      "legal_name": "Demo Engineering Ltd", "jurisdiction_iso": "IN",
                                      "ticker": "DEMO", "exchange": "NSE", **PROV}], single=True)
    write(root, f"{c}/edges.jsonl", [])
    write(root, f"{c}/financials.jsonl", [
        {"node_type": "CorporateFinancialProfileSnapshot", "id": f"fin:{E}:FY26", "snapshot_frequency": "annual",
         "period_start_date": "2025-04-01", "period_end_date": "2026-03-31", "currency_iso": "INR",
         "revenue": 600.0, "ebitda": 120.0, "fiscal_year": 2026, **PROV}])
    q = f"{c}/quarters/FY27Q3"
    write(root, f"{q}/factor_sensitivities.jsonl", [
        sens("steel_hrc_price", "continuous", "elasticity_pct_per_1pct", revenue_elasticity=0.0, ebitda_elasticity=-0.6),
        sens("inr_per_usd", "continuous", "elasticity_pct_per_1pct", revenue_elasticity=0.4, ebitda_elasticity=0.9),
        sens("demo_customer_orders", "event", "pct_of_last_fy_revenue", event_magnitude=5.0,
             event_ebitda_margin_pct=25.0, execution_profile={"FY27Q3": 0.2, "FY27Q4": 0.3, "FY28Q1": 0.5},
             evidence_document_ids=["doc1"]),
        sens("us_clean_energy_policy", "qualitative", "qualitative_scale", qualitative_impact="positive"),
    ])
    write(root, f"{q}/factor_outlook.jsonl", [outlook("demo_customer_orders", entity=E, probability=0.8)])


def run(root, *args):
    env = dict(os.environ, FACTOR_ONTOLOGY_DATA=str(root))
    return subprocess.run([sys.executable, str(REPO / "tools" / "build.py"), *args], env=env,
                          capture_output=True, text=True)


def main():
    failures = []

    def check(cond, msg):
        if not cond:
            failures.append(msg)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        make(root)
        res = run(root)
        check(res.returncode == 0, f"build failed:\n{res.stdout}\n{res.stderr}")
        agg = json.loads((root / f"companies/{E}/quarters/FY27Q3/aggregate_impact.json").read_text())
        # steel: rev 0, ebitda -0.6*5 = -3.0 ; inr: rev 0.4*-2 = -0.8, ebitda 0.9*-2 = -1.8
        # order: rev 5*0.2*0.8*4 = 3.2 ; amount 0.05*600*0.2*0.8 = 4.8 cr ; ebitda 4.8*0.25/30*100 = 4.0
        check(abs(agg["net_revenue_impact_pct"] - 2.4) < 1e-6, f"revenue {agg['net_revenue_impact_pct']} != 2.4")
        check(abs(agg["net_ebitda_impact_pct"] - (-0.8)) < 1e-6, f"ebitda {agg['net_ebitda_impact_pct']} != -0.8")
        check(agg["qualitative_tally"]["positive"] == 1 and agg["qualitative_net_label"] == "net_positive",
              "qualitative tally wrong")
        check(agg["top_positive_factor_id"] == "demo_customer_orders", "top positive wrong")
        check(agg["top_negative_factor_id"] == "steel_hrc_price", "top negative wrong")
        check(agg["base_quarterly_revenue_inr_cr"] == 150.0, "quarterly base wrong")
        check((root / "build/factor_ontology.duckdb").exists(), "duckdb not built")

        import duckdb
        con = duckdb.connect(str(root / "build/factor_ontology.duckdb"), read_only=True)
        n = con.execute("SELECT count(*) FROM exposure WHERE factor_id='inr_per_usd'").fetchone()[0]
        check(n == 1, "exposure view query failed")
        con.close()

        # graph.json: derived edges and enriched SENSITIVE_TO
        g = json.loads((root / "build/graph.json").read_text())
        et = [e["edge_type"] for e in g["edges"]]
        for t in ("HAS_FACTOR_SENSITIVITY", "MEASURES_FACTOR", "EVIDENCED_BY", "HAS_AGGREGATE_IMPACT",
                  "HAS_PROFILE", "HAS_FACTOR_OUTLOOK", "SENSITIVE_TO", "IN_UNIVERSE"):
            check(t in et, f"graph.json missing {t} edges")
        st = {e["to_id"]: e for e in g["edges"] if e["edge_type"] == "SENSITIVE_TO"}
        check(st["steel_hrc_price"]["abs_ebitda_elasticity"] == 0.6 and
              st["steel_hrc_price"]["impact_sign"] == "negative", "SENSITIVE_TO not enriched")
        ids = [n["id"] for n in g["nodes"]]
        check(len(ids) == len(set(ids)), "graph.json node ids not unique")
        sens_node = next(n for n in g["nodes"] if n["id"] == f"sens:{E}:inr_per_usd:FY27Q3")
        check(abs(sens_node["computed_ebitda_impact_pct"] + 1.8) < 1e-9, "sensitivity node lacks computed impact")
        dash = json.loads((root / "build/dashboard_data.json").read_text())
        check(dash["sources"] and dash["graph_edges"] and dash["financials"], "dashboard data incomplete")

        # user override takes precedence over shared outlook
        write(root, "registry/outlook/FY27Q3.jsonl", [
            outlook("steel_hrc_price", expected_move_pct=5.0),
            dict(outlook("steel_hrc_price", expected_move_pct=-10.0), id="out:ovr:steel", outlook_source="user_override"),
            outlook("inr_per_usd", expected_move_pct=-2.0),
        ])
        run(root)
        agg = json.loads((root / f"companies/{E}/quarters/FY27Q3/aggregate_impact.json").read_text())
        check(abs(agg["net_ebitda_impact_pct"] - (6.0 - 1.8 + 4.0)) < 1e-6, "user override not applied")

        # negative cases must fail validation
        q = root / f"companies/{E}/quarters/FY27Q3/factor_sensitivities.jsonl"
        good = q.read_text()
        bad = [
            sens("us_clean_energy_policy", "qualitative", "qualitative_scale", qualitative_impact="positive",
                 revenue_elasticity=1.0),
        ]
        q.write_text(good.replace(json.dumps(sens("us_clean_energy_policy", "qualitative", "qualitative_scale",
                                                   qualitative_impact="positive")), json.dumps(bad[0])))
        check(run(root, "--check").returncode == 1, "qualitative with numeric field should fail")
        q.write_text(good.replace('"FY28Q1": 0.5', '"FY28Q1": 0.9'))
        check(run(root, "--check").returncode == 1, "execution profile > 1 should fail")
        q.write_text(good.replace('"factor_id": "inr_per_usd"', '"factor_id": "inr_usd_typo"'))
        check(run(root, "--check").returncode == 1, "unknown factor should fail")
        q.write_text(good)
        check(run(root, "--check").returncode == 0, "restored data should pass")

    # empty tables and missing columns must not crash the build (regression: build.py on empty sensitivities)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        make(root)
        q = root / f"companies/{E}/quarters/FY27Q3"
        (q / "factor_sensitivities.jsonl").write_text("")
        (q / "factor_outlook.jsonl").write_text("")
        res = run(root)
        check(res.returncode == 0, f"build on empty sensitivities failed:\n{res.stdout}\n{res.stderr}")
        # only continuous factors: no event_magnitude column anywhere
        make(root)
        lines = [ln for ln in (q / "factor_sensitivities.jsonl").read_text().splitlines()
                 if '"continuous"' in ln]
        (q / "factor_sensitivities.jsonl").write_text("\n".join(lines) + "\n")
        (q / "factor_outlook.jsonl").write_text("")
        res = run(root)
        check(res.returncode == 0, f"build with continuous-only sensitivities failed:\n{res.stdout}\n{res.stderr}")
        # no companies at all
        import shutil
        shutil.rmtree(root / "companies")
        uni = (root / "registry/universe.jsonl").read_text().splitlines()
        (root / "registry/universe.jsonl").write_text(uni[0] + "\n")
        for p in (root / "sources/sources.jsonl", root / "registry/outlook/FY27Q3.jsonl"):
            p.write_text("")
        res = run(root)
        check(res.returncode == 0, f"build with no companies failed:\n{res.stdout}\n{res.stderr}")

    # file placement rules
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        make(root)
        commodity = {"node_type": "InputCommodity", "id": "hrc_coil", "commodity_name": "HRC coil", **PROV}
        write(root, "registry/entities.jsonl", [commodity])
        check(run(root, "--check").returncode == 1, "non-company node in registry/entities.jsonl should fail")
        write(root, "registry/entities.jsonl", [])
        write(root, "registry/ecosystem.jsonl", [commodity])
        write(root, f"companies/{E}/nodes.jsonl", [
            {"node_type": "OperationalFacility", "id": "demo_plant", "facility_name": "Demo plant",
             "facility_type": "plant", **PROV}])
        res = run(root, "--check")
        check(res.returncode == 0, f"ecosystem.jsonl / nodes.jsonl should load:\n{res.stdout}")

    if failures:
        print("FAILED:\n  " + "\n  ".join(failures))
        return 1
    print("All pipeline tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

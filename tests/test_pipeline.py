#!/usr/bin/env python3
"""End-to-end test on a synthetic company. Run: python3 tests/test_pipeline.py

Builds a throwaway data folder, runs validation + build against it, and checks the impact maths by hand.
"""
import json
import os
import re
import shutil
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


QUAL = sens("us_clean_energy_policy", "qualitative", "qualitative_scale", impact_direction="positive",
            exposure_strength="high")


def write(root, rel, records, single=False):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(records[0], indent=2) if single else "\n".join(json.dumps(r) for r in records) + "\n")


def make(root: Path):
    write(root, "registry/factors.jsonl", [
        factor("steel_hrc_price", "Steel HRC price", "commodity", "continuous", "INR/tonne", aliases=["HRC"]),
        factor("inr_per_usd", "INR per USD", "currency", "continuous", "INR"),
        factor("demo_customer_orders", "Demo customer order inflow", "order_book", "event", "INR crore"),
        factor("us_clean_energy_policy", "US clean-energy policy", "policy_regulation", "qualitative", "scale",
               rise_means="US policy becomes more supportive of clean energy"),
        factor("demo_price_competition", "Demo price competition", "competition", "qualitative", "scale",
               rise_means="price competition intensifies"),
        factor("demo_no_outlook_theme", "Demo theme without outlook", "macro", "qualitative", "scale",
               rise_means="theme strengthens"),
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
        outlook("us_clean_energy_policy", expected_qualitative_move="rise"),
        outlook("demo_price_competition", expected_qualitative_move="strong_rise"),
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
        QUAL,
        sens("demo_price_competition", "qualitative", "qualitative_scale", impact_direction="negative",
             exposure_strength="medium"),
        sens("demo_no_outlook_theme", "qualitative", "qualitative_scale", impact_direction="positive",
             exposure_strength="low"),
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
        # qualitative = exposure direction x quarterly move: positive x rise -> positive; negative x strong_rise ->
        # very_negative; no outlook -> not assessed (not tallied). Net score 1 - 2 = -1 -> net_negative.
        qc = {c["factor_id"]: c for c in agg["contributions"]}
        check(qc["us_clean_energy_policy"]["qualitative_impact"] == "positive", "positive x rise should be positive")
        check(qc["demo_price_competition"]["qualitative_impact"] == "very_negative",
              "negative x strong_rise should be very_negative")
        check(qc["demo_no_outlook_theme"]["qualitative_impact"] is None, "no outlook should leave impact unassessed")
        check(agg["qualitative_tally"]["positive"] == 1 and agg["qualitative_tally"]["very_negative"] == 1
              and sum(agg["qualitative_tally"].values()) == 2 and agg["qualitative_net_label"] == "net_negative",
              f"qualitative tally wrong: {agg['qualitative_tally']} {agg['qualitative_net_label']}")
        check(any("demo_no_outlook_theme" in w for w in agg["warnings"]), "missing qualitative outlook not warned")
        check(agg["top_positive_factor_id"] == "demo_customer_orders", "top positive wrong")
        check(agg["top_negative_factor_id"] == "steel_hrc_price", "top negative wrong")
        check(agg["base_quarterly_revenue_inr_cr"] == 150.0, "quarterly base wrong")
        check((root / "build/factor_ontology.duckdb").exists(), "duckdb not built")

        import duckdb
        con = duckdb.connect(str(root / "build/factor_ontology.duckdb"), read_only=True)
        n = con.execute("SELECT count(*) FROM exposure WHERE factor_id='inr_per_usd'").fetchone()[0]
        check(n == 1, "exposure view query failed")
        row = con.execute("SELECT impact_direction, qualitative_move, qualitative_impact FROM exposure "
                          "WHERE factor_id='demo_price_competition'").fetchone()
        check(row == ("negative", "strong_rise", "very_negative"), f"exposure view qualitative columns wrong: {row}")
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
            outlook("us_clean_energy_policy", expected_qualitative_move="rise"),
            outlook("demo_price_competition", expected_qualitative_move="strong_rise"),
        ])
        run(root)
        agg = json.loads((root / f"companies/{E}/quarters/FY27Q3/aggregate_impact.json").read_text())
        check(abs(agg["net_ebitda_impact_pct"] - (6.0 - 1.8 + 4.0)) < 1e-6, "user override not applied")

        # v0.5.0 optional fields: the documented templates build, and leave the aggregate unchanged
        q = root / f"companies/{E}/quarters/FY27Q3/factor_sensitivities.jsonl"
        fin, cov = root / f"companies/{E}/financials.jsonl", q.parent / "coverage.jsonl"
        plain, plain_fin = q.read_text(), fin.read_text()
        blocks = [json.loads(b) for b in re.findall(r"```json\n(.*?)```", (REPO / "docs/record-templates.md").read_text(),
                                                    re.S)]
        by_id = {b.get("id"): b for b in blocks}
        steel = by_id[f"sens:{E}:steel_hrc_price:FY27Q3"]
        coverage = by_id[f"cov:{E}:india_monsoon:FY27Q3"]

        def put(record, cov_record=coverage, base=None):
            lines = [json.loads(x) for x in plain.splitlines()]
            q.write_text("\n".join(json.dumps(record if x["id"] == record["id"] else x) for x in lines) + "\n")
            cov.write_text(json.dumps(cov_record) + "\n")
            fin.write_text("\n".join(json.dumps(b) for b in base or
                                     [by_id[f"fin:{E}:FY26"], by_id[f"fin:{E}:FY27Q2"]]) + "\n")

        fpath = root / "registry/factors.jsonl"
        fbase = fpath.read_text()
        fpath.write_text(fbase + json.dumps(factor("india_monsoon", "India monsoon", "macro", "qualitative",
                                                   "scale", rise_means="rainfall improves")) + "\n")
        put(steel)
        res = run(root)
        check(res.returncode == 0, f"v0.5.0 templates should build:\n{res.stdout}\n{res.stderr}")
        check("not in ontology" not in res.stdout, f"templates use unknown properties:\n{res.stdout}")
        new = json.loads((root / f"companies/{E}/quarters/FY27Q3/aggregate_impact.json").read_text())
        strip = lambda cs: [{k: v for k, v in c.items() if not k.startswith("pat_impact")} for c in cs]  # noqa: E731
        check(strip(new["contributions"]) == agg["contributions"], "optional fields changed contributions")
        for k in ("net_revenue_impact_pct", "net_ebitda_impact_pct", "qualitative_tally",
                  "base_quarterly_revenue_inr_cr"):
            check(new[k] == agg[k], f"optional fields changed aggregate {k}")
        con = duckdb.connect(str(root / "build/factor_ontology.duckdb"), read_only=True)
        check(con.execute("SELECT ebitda_elasticity_low, ebitda_elasticity_high FROM exposure "
                          "WHERE factor_id='steel_hrc_price'").fetchone() == (-0.84, -0.36), "range not in exposure view")
        check(con.execute("SELECT factor_id, coverage_status FROM coverage").fetchall()
              == [("india_monsoon", "not_applicable")], "coverage table wrong")
        con.close()
        dash = json.loads((root / "build/dashboard_data.json").read_text())
        check(len(dash["coverage"]) == 1 and dash["financials"][0]["profit_measure"] == "ebitda",
              "coverage or profit_measure missing from dashboard data")

        sourced, assumed = steel["inputs"][0], steel["inputs"][1]
        less = lambda d, *ks: {k: v for k, v in d.items() if k not in ks}  # noqa: E731
        for args, msg in [
            ((dict(steel, inputs=[less(sourced, "locator")]),), "sourced input without locator should fail"),
            ((dict(steel, inputs=[dict(sourced, document_id="nope")]),), "sourced input with unknown document should fail"),
            ((dict(steel, inputs=[less(assumed, "reason")]),), "assumed input without reason should fail"),
            ((dict(steel, inputs=[less(assumed, "low")]),), "assumed input without range should fail"),
            ((dict(steel, inputs=[dict(assumed, value=0.9)]),), "input value outside its range should fail"),
            ((dict(steel, inputs=[dict(sourced, status="guess")]),), "unknown input status should fail"),
            ((less(steel, "ebitda_elasticity_high"),), "one-sided range should fail"),
            ((dict(steel, ebitda_elasticity_low=-0.36, ebitda_elasticity_high=-0.84),), "reversed range should fail"),
            ((dict(QUAL, ebitda_elasticity_low=0, ebitda_elasticity_high=1),), "range on qualitative should fail"),
            ((steel, less(coverage, "reason")), "coverage without reason should fail"),
            ((steel, dict(coverage, coverage_status="not_studied")), "coverage other than not_applicable should fail"),
            ((steel, dict(coverage, factor_id="steel_hrc_price")), "coverage of a linked factor should fail"),
            ((steel, dict(coverage, fiscal_quarter_label="FY27Q4")), "coverage in the wrong folder should fail"),
            ((steel, coverage, [dict(by_id[f"fin:{E}:FY26"], profit_measure="pat")]), "unknown profit_measure should fail"),
        ]:
            put(*args)
            res = run(root, "--check")
            check(res.returncode == 1 and "ERROR" in res.stdout, msg)
        put(dict(steel, ebitda_elasticity_high=0.1))
        res = run(root, "--check")
        check(res.returncode == 0 and "crosses zero" in res.stdout, "range crossing zero should warn, not fail")
        # v0.6.0 earnings. Steel (user override, move -10%): EBITDA +6% of 30 = +1.8 cr, nothing below,
        # tax 25% -> +1.35 cr = 9% of the PAT base of 15.
        # INR: EBITDA -1.8% = -0.54; below 0.2 x -2 = -0.4 -> -0.705. Order: +1.2, below -1.0 x 0.2 x 0.8 -> +0.78. Net 1.425 = 9.5%.
        def rewrite(**extra):
            lines = [json.loads(x) for x in q.read_text().splitlines()]
            q.write_text("\n".join(json.dumps({**x, **extra.get(x["factor_id"], {})}) for x in lines) + "\n")

        def read_agg():
            return json.loads((root / f"companies/{E}/quarters/FY27Q3/aggregate_impact.json").read_text())

        put(steel)
        run(root)
        got = read_agg()
        cs = {c["factor_id"]: c for c in got["contributions"]}
        check(cs["steel_hrc_price"]["pat_impact_inr_cr"] == 1.35 and cs["steel_hrc_price"]["pat_impact_pct"] == 9.0,
              f"steel earnings wrong: {cs['steel_hrc_price']}")
        check(got["net_pat_impact_inr_cr"] is None
              and got["earnings_missing_factor_ids"] == ["demo_customer_orders", "inr_per_usd"],
              "partial earnings must leave the total blank and name the gaps")
        rewrite(inr_per_usd={"below_ebitda_inr_cr_per_1pct": 0.2}, demo_customer_orders={"below_ebitda_inr_cr": -1.0})
        res = run(root)
        got = read_agg()
        check(res.returncode == 0 and got["net_pat_impact_inr_cr"] == 1.425 and got["net_pat_impact_pct"] == 9.5,
              f"net earnings wrong: {got.get('net_pat_impact_inr_cr')} {got.get('net_pat_impact_pct')}\n{res.stdout}")
        check("net_gnpa_change_pp" not in got, "NPA shown for a non-lender")
        full = q.read_text()
        for pat in (-15.6, 5.0):  # loss-making, or PAT under 2% of revenue: rupees only
            put(steel, base=[dict(by_id[f"fin:{E}:FY26"], net_income=pat)])
            q.write_text(full)
            check(run(root).returncode == 0 and read_agg()["net_pat_impact_inr_cr"] == 1.425
                  and read_agg()["net_pat_impact_pct"] is None, f"% earnings should be blank for PAT {pat}")
        lend = by_id["fin:demo_lender:FY26"]
        for m in ("ebitda", "operating_profit_before_tax"):  # NPA is for lenders only, so not wealth managers
            put(dict(steel, credit_cost_inr_cr_per_1pct=1.0), base=[dict(by_id[f"fin:{E}:FY26"], profit_measure=m)])
            res = run(root, "--check")
            check(res.returncode == 1 and "lenders only" in res.stdout, f"credit cost should fail for {m}")
            put(steel, base=[dict(by_id[f"fin:{E}:FY26"], profit_measure=m, gross_npa_pct=1.0)])
            check(run(root, "--check").returncode == 1, f"gross_npa_pct should fail for {m}")
        for bad, msg in [(dict(steel, below_ebitda_inr_cr=1.0), "event field on a continuous factor should fail"),
                         (dict(QUAL, below_ebitda_inr_cr_per_1pct=1.0), "earnings field on qualitative should fail"),
                         (dict(steel, below_ebitda_inr_cr_per_1pct="0"), "text amount should fail")]:
            put(bad)
            check(run(root, "--check").returncode == 1, msg)
        put(steel, base=[dict(by_id[f"fin:{E}:FY26"], effective_tax_rate_pct=125)])
        check(run(root, "--check").returncode == 1, "tax rate over 100 should fail")

        # lender template: collections +2% -> PPOP +1.5, credit cost -16, GNPA -0.5pp, PAT (1.5 + 16) x 0.75 = 13.125 cr
        col = dict(by_id["sens:demo_lender:demo_collection_efficiency:FY27Q3"], evidence_document_ids=[])
        L = "demo_lender"
        write(root, f"companies/{L}/entity.json", [{"node_type": "CorporateEntity", "id": L, "entity_id": L,
              "legal_name": "Demo Lender Ltd", "jurisdiction_iso": "IN", **PROV}], single=True)
        write(root, f"companies/{L}/financials.jsonl", [lend])
        write(root, f"companies/{L}/quarters/FY27Q3/factor_sensitivities.jsonl", [col])
        write(root, f"companies/{L}/quarters/FY27Q3/factor_outlook.jsonl", [
            outlook("demo_collection_efficiency", entity=L, expected_move_pct=2.0)])
        fkeep = fpath.read_text()
        fpath.write_text(fkeep + json.dumps(factor("demo_collection_efficiency", "Demo collection efficiency",
                                                   "company_specific", "continuous", "%")) + "\n")
        put(steel)
        res = run(root)
        check(res.returncode == 0 and "not in ontology" not in res.stdout, f"lender template should build:\n{res.stdout}")
        got = json.loads((root / f"companies/{L}/quarters/FY27Q3/aggregate_impact.json").read_text())
        check((got["net_pat_impact_inr_cr"], got["net_credit_cost_inr_cr"], got["net_gnpa_change_pp"],
               got["net_pat_impact_pct"]) == (13.125, -16.0, -0.5, 17.5), f"lender earnings wrong: {got}")
        shutil.rmtree(root / f"companies/{L}")
        fpath.write_text(fkeep)

        # v0.5.2: an event that moves EBITDA but not revenue; amount 12 x 0.5 x 0.8 = 4.8 cr = 16% of the base of 30
        refund = by_id[f"sens:{E}:demo_duty_refund:FY27Q3"]
        ofile = q.parent / "factor_outlook.jsonl"
        oplain, fnow = ofile.read_text(), fpath.read_text()
        fpath.write_text(fnow + json.dumps(factor("demo_duty_refund", "Demo duty refund", "company_specific", "event",
                                                  "INR crore EBITDA")) + "\n")
        ofile.write_text(oplain + json.dumps(outlook("demo_duty_refund", entity=E, probability=0.8)) + "\n")
        put(steel)
        with_steel = q.read_text()
        for sign in (1, -1):
            q.write_text(with_steel + json.dumps(dict(refund, event_magnitude=sign * 12.0)) + "\n")
            res = run(root)
            check(res.returncode == 0, f"EBITDA-only event should build:\n{res.stdout}\n{res.stderr}")
            got = json.loads((root / f"companies/{E}/quarters/FY27Q3/aggregate_impact.json").read_text())
            check(got["net_revenue_impact_pct"] == agg["net_revenue_impact_pct"], "EBITDA-only event moved revenue")
            check(abs(got["net_ebitda_impact_pct"] - agg["net_ebitda_impact_pct"] - sign * 16.0) < 1e-6,
                  "EBITDA-only event impact wrong")
        for bad, msg in [(dict(refund, event_ebitda_margin_pct=100.0), "EBITDA-only event with a margin should fail"),
                         (less(refund, "event_magnitude"), "EBITDA-only event without amount should fail")]:
            q.write_text(with_steel + json.dumps(bad) + "\n")
            res = run(root, "--check")
            check(res.returncode == 1 and "ERROR" in res.stdout, msg)
        ofile.write_text(oplain)
        fpath.write_text(fnow)

        # v0.5.1: a restated base applies from its quarter on; earlier quarters keep the original
        orig, restated = by_id[f"fin:{E}:FY26"], by_id[f"fin:{E}:FY26:from-FY27Q4"]
        q4 = {"fiscal_quarter_label": "FY27Q4", "period_start_date": "2027-01-01", "period_end_date": "2027-03-31"}
        inr = dict(sens("inr_per_usd", "continuous", "elasticity_pct_per_1pct", revenue_elasticity=0.4,
                        ebitda_elasticity=0.9), id=f"sens:{E}:inr_per_usd:FY27Q4", **q4)
        for order in ([orig, restated], [restated, orig]):
            put(steel, base=order)
            write(root, f"companies/{E}/quarters/FY27Q4/factor_sensitivities.jsonl", [inr])
            res = run(root)
            check(res.returncode == 0, f"restated base should build:\n{res.stdout}\n{res.stderr}")
            got = {x: json.loads((root / f"companies/{E}/quarters/{x}/aggregate_impact.json").read_text())
                   for x in ("FY27Q3", "FY27Q4")}
            check(got["FY27Q3"]["base_quarterly_revenue_inr_cr"] == 150.0
                  and got["FY27Q3"]["net_ebitda_impact_pct"] == agg["net_ebitda_impact_pct"],
                  "restated base changed an earlier quarter")
            check((got["FY27Q4"]["base_quarterly_revenue_inr_cr"], got["FY27Q4"]["base_quarterly_ebitda_inr_cr"])
                  == (125.0, 27.5), "restated base not used from its quarter")
        for base, msg in [
            ([orig, less(restated, "effective_from_quarter")], "two bases for one year should fail"),
            ([orig, dict(restated, effective_from_quarter="Q4")], "bad effective_from_quarter should fail"),
            ([orig, dict(by_id[f"fin:{E}:FY27Q2"], effective_from_quarter="FY27Q4")],
             "effective_from_quarter on a quarterly record should fail"),
        ]:
            put(steel, base=base)
            res = run(root, "--check")
            check(res.returncode == 1 and "ERROR" in res.stdout, msg)
        shutil.rmtree(root / f"companies/{E}/quarters/FY27Q4")
        q.write_text(plain)
        fin.write_text(plain_fin)
        fpath.write_text(fbase)
        cov.unlink()

        # negative cases must fail validation
        q = root / f"companies/{E}/quarters/FY27Q3/factor_sensitivities.jsonl"
        good = q.read_text()
        for bad, msg in [
            (dict(QUAL, revenue_elasticity=1.0), "qualitative with numeric field should fail"),
            (dict(QUAL, qualitative_impact="positive"), "authored qualitative_impact (pre-v0.4.0) should fail"),
            (dict(QUAL, impact_direction="mixed"), "impact_direction mixed should fail"),
            ({k: v for k, v in QUAL.items() if k != "exposure_strength"}, "missing exposure_strength should fail"),
        ]:
            q.write_text(good.replace(json.dumps(QUAL), json.dumps(bad)))
            check(run(root, "--check").returncode == 1, msg)
        q.write_text(good)
        fpath = root / "registry/factors.jsonl"
        fgood = fpath.read_text()
        fpath.write_text(fgood.replace('"rise_means": "price competition intensifies", ', ""))
        check(run(root, "--check").returncode == 1, "qualitative factor without rise_means should fail")
        fpath.write_text(fgood)
        opath = root / "registry/outlook/FY27Q3.jsonl"
        ogood = opath.read_text()
        opath.write_text(ogood.replace('"expected_qualitative_move": "rise", ', ""))
        check(run(root, "--check").returncode == 1, "qualitative outlook without move should fail")
        opath.write_text(ogood.replace('"expected_move_pct": -2.0', '"expected_move_pct": -2.0, "expected_qualitative_move": "rise"'))
        check(run(root, "--check").returncode == 1, "qualitative move on a continuous outlook should fail")
        opath.write_text(ogood)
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
        res = run(root, "--check")
        check(res.returncode == 0 and "external companies only" in res.stdout,
              "non-company node in registry/entities.jsonl should warn")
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

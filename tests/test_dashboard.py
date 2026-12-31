#!/usr/bin/env python3
"""The page's scenario engine must give the build's own numbers when every factor sits at its recorded outlook.

Run: python3 tests/test_dashboard.py [dashboard.html]     (needs playwright; skipped when it is not installed)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tests"))
import test_pipeline as tp  # noqa: E402

PARITY = """() => { const S = window.__scenario, bad = []; let n = 0;
  const near = (a, b) => (a == null) === (b == null) && (a == null || Math.abs(a - b) < 1e-9 * Math.max(1, Math.abs(b)));
  for (const c of Object.keys(S.model)) for (const s of S.model[c]) { if (s.factor_type === "qualitative") continue;
    const e = S.effect(s, S.outlookOf(s)); n++;
    for (const [k, f] of [["rev", "computed_revenue_impact_pct"], ["eb", "computed_ebitda_impact_pct"], ["pat", "computed_pat_impact_inr_cr"],
      ["loss", "computed_credit_cost_inr_cr"], ["npa", "computed_gnpa_change_pp"]]) if (!near(e[k], s[f] ?? null)) bad.push([s.id, k, e[k], s[f] ?? null]); }
  return { n, bad }; }"""
NET = """() => { const S = window.__scenario, out = {};
  for (const c of Object.keys(S.model)) { S.sc.items = {}; const s = S.model[c][0]; S.sc.items[s.factor_id] = S.outlookOf(s); S.sc.plus = true;
    const r = S.company(c); out[c] = [r.rev, r.eb, r.pat]; } return out; }"""


def synthetic(root: Path):
    """Demo company plus a lender, with every earnings field filled in."""
    import re
    tp.make(root)
    by = {b.get("id"): b for b in map(json.loads, re.findall(r"```json\n(.*?)```",
          (REPO / "docs/record-templates.md").read_text(), re.S))}
    E, L = tp.E, "demo_lender"
    f = root / "registry/factors.jsonl"
    f.write_text(f.read_text() + "\n".join(json.dumps(x) for x in (
        tp.factor("demo_collection_efficiency", "Demo collections", "company_specific", "continuous", "%"),
        tp.factor("demo_duty_refund", "Demo refund", "company_specific", "event", "INR crore"))) + "\n")
    tp.write(root, f"companies/{E}/financials.jsonl", [by[f"fin:{E}:FY26"]])
    q = root / f"companies/{E}/quarters/FY27Q3/factor_sensitivities.jsonl"
    extra = {"inr_per_usd": {"below_ebitda_inr_cr_per_1pct": 0.2}, "steel_hrc_price": {"below_ebitda_inr_cr_per_1pct": 0},
             "demo_customer_orders": {"below_ebitda_inr_cr": -1.0}}
    rows = [json.loads(x) for x in q.read_text().splitlines()]
    q.write_text("\n".join(json.dumps({**r, **extra.get(r["factor_id"], {})}) for r in rows) + "\n"
                 + json.dumps({**by[f"sens:{E}:demo_duty_refund:FY27Q3"], "below_ebitda_inr_cr": 0}) + "\n")
    tp.write(root, f"companies/{L}/entity.json", [{"node_type": "CorporateEntity", "id": L, "entity_id": L,
             "legal_name": "Demo Lender", "jurisdiction_iso": "IN", **tp.PROV}], single=True)
    tp.write(root, f"companies/{L}/financials.jsonl", [by[f"fin:{L}:FY26"]])
    tp.write(root, f"companies/{L}/quarters/FY27Q3/factor_sensitivities.jsonl",
             [by[f"sens:{L}:demo_collection_efficiency:FY27Q3"]])
    tp.write(root, f"companies/{L}/quarters/FY27Q3/factor_outlook.jsonl",
             [tp.outlook("demo_collection_efficiency", entity=L, expected_move_pct=2.0)])


def check(page, html, aggregates, label):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(html.resolve().as_uri(), wait_until="domcontentloaded")
    page.wait_for_timeout(400)
    r, net = page.evaluate(PARITY), page.evaluate(NET)
    bad = list(r["bad"]) + errors
    last = {}
    for a in aggregates:
        last[a["entity_id"]] = a   # sorted by quarter
    for c, (rev, eb, pat) in net.items():
        a = last[c]
        for got, want in ((rev, a["net_revenue_impact_pct"]), (eb, a["net_ebitda_impact_pct"])):
            if got is not None and abs(got - want) > 6e-4:
                bad.append([c, "net", got, want])
        want = a.get("net_pat_impact_inr_cr")
        if want is not None and (pat is None or abs(pat - want) > 6e-4):
            bad.append([c, "net PAT", pat, want])
    print(f"{label}: {r['n']} factor records and {len(net)} company totals compared, {len(bad)} difference(s)")
    return bad


def main():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright not installed; dashboard test skipped")
        return 0
    import dashboard
    bad = []
    with sync_playwright() as p, tempfile.TemporaryDirectory() as tmp:
        browser = p.chromium.launch()
        root = Path(tmp)
        synthetic(root)
        res = tp.run(root)
        if res.returncode:
            print(res.stdout, res.stderr)
            return 1
        data = root / "build/dashboard_data.json"
        for fn, page in ((dashboard.render, "Console"), (dashboard.render_app, "app")):
            bad += check(browser.new_page(), fn(data, root / "d.html"),
                         json.loads(data.read_text())["aggregates"], f"{page}, synthetic")
        real = REPO / "build/dashboard_data.json"
        if real.exists():
            for fn, page in ((dashboard.render, "Console"), (dashboard.render_app, "app")):
                bad += check(browser.new_page(), fn(real, root / "r.html"),
                             json.loads(real.read_text())["aggregates"], f"{page}, repo data")
        browser.close()
    for b in bad:
        print("DIFF", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

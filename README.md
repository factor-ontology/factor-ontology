# factor-ontology

Forward-looking factor-impact graph for an NSE invested and watchlist universe. For each company and fiscal quarter it records which factors drive revenue and EBITDA, how strongly, what each factor is expected to do, and the net expected impact. History builds up one quarter at a time; after results, actuals are scored against predictions.

Built on the Investment Ecosystem Ontology (v0.2.0), extended to **v0.3.0** with a factor-impact layer (v0.4.0: qualitative exposure separated from the quarterly reading; v0.5.0: optional input tags, elasticity ranges, profit measure and coverage).

## Layout

```
ontology/            ontology.json (catalog v0.6.0), ontology.schema.json, ontology.md (spec; factor layer = section 11)
registry/
  factors.jsonl      master factor list, shared across companies (grows; never deleted, only retired)
  entities.jsonl     external companies only: customers, suppliers, competitors (any market, listed or private)
  ecosystem.jsonl    shared non-company nodes: commodities, inputs, markets, customer segments, regimes, shocks
  universe.jsonl     universe node + IN_UNIVERSE edges (invested / watchlist / exited)
  outlook/FYxxQn.jsonl   shared factor outlooks per quarter (crude, INR, steel ...)
companies/<entity_id>/
  entity.json, nodes.jsonl (company-owned plants, mines, segments), edges.jsonl, financials.jsonl
  quarters/FYxxQn/   factor_sensitivities.jsonl, factor_outlook.jsonl, coverage.jsonl (factors ruled out), aggregate_impact.json (generated), actuals.jsonl
sources/sources.jsonl  every processed document, fingerprinted (never re-uploaded)
tools/               validators, impact engine, build, Neo4j export, dashboard renderer
bloom/               Bloom perspective + Cypher cheat-sheet (see docs/graph.md)
dashboard/           template.html (Factor Impact Console), app.html (five-screen scenario app), artifact URL
docs/                workflow.md, record-templates.md, project-instructions.md
tests/               end-to-end test on a synthetic company
build/               generated, git-ignored: factor_ontology.duckdb, graph.json, dashboard_data.json, dashboard.html
```

## Impact model (summary)

| Factor type | Sensitivity | Outlook | Quarterly impact |
|---|---|---|---|
| continuous | elasticity (% per 1% move) for revenue and EBITDA | expected move % | elasticity × move |
| event | magnitude (% of last FY revenue or INR crore), incremental margin, execution profile | probability | magnitude × share executing this quarter × probability |
| qualitative | exposure: direction when the factor rises + strength | how it plays out: strong_fall … strong_rise | direction × move → very negative … very positive; separate tally, never summed |

Numeric impacts are % of the quarterly base (last FY ÷ 4). Fiscal quarters follow the Indian FY: FY27Q3 = Oct–Dec 2026.

## Commands

```bash
pip install -r requirements.txt
python3 tools/validate_ontology.py      # catalog vs schema + consistency
python3 tools/validate_instances.py     # all data vs ontology and factor rules
python3 tools/build.py                  # validate, write aggregate_impact.json files, build DuckDB + dashboard data
python3 tools/build.py --check          # same checks, writes nothing
python3 tests/test_pipeline.py          # end-to-end test with hand-checked maths
python3 tests/test_dashboard.py         # scenario arithmetic on the page = the build's (needs playwright)
python3 tools/dashboard.py              # render build/dashboard.html (published as a private artifact) and build/app.html
python3 tools/export_neo4j.py --dry-run # what would load into Neo4j (CI does the real export on merge)
```

Query example (DuckDB):

```sql
-- Who is exposed to the rupee next quarter, and how much?
SELECT entity_id, ebitda_elasticity, computed_ebitda_impact_pct
FROM exposure WHERE factor_id = 'inr_per_usd' AND quarter = 'FY27Q3'
ORDER BY computed_ebitda_impact_pct;
```

## Graph and dashboard

- Neo4j (AuraDB) is refreshed from `main` on every merge by `.github/workflows/neo4j-sync.yml`; explore it with Bloom using `bloom/perspective.json`. See `docs/graph.md`.
- The dashboard is a private claude.ai artifact (URL in `dashboard/artifact.json`), republished after each merged data PR.
- The scenario app (`dashboard/app.html`) shows the same data in five screens: scenario, sales desk, companies, review and factor library. It reuses the Console's engine, so change the arithmetic only in `template.html`. To open it: download `factor-scenarios` from the latest `validate` run under Actions, unzip it and open `app.html`.
- **Public site:** `.github/workflows/pages.yml` publishes the scenario app on GitHub Pages after every merge to `main`. Anyone can open it and read all the company models in it. It leaves out universe and position data and file names, and it stops if a model cites broker research.

## Process

See `docs/workflow.md`. In short: documents are uploaded into a chat, Claude writes the records on a branch and opens a pull request with a summary, CI validates it, and the owner's merge signs off the quarter.

# Workflow

How every chat in the "Graph/Ontology/Relationship" project uses this repo. The repo is the only memory: never rely on chat history for data.

## Chat types

| Chat | Name it | Does |
|---|---|---|
| Control | (the original design chat) | Ontology, tooling, dashboard and workflow changes. No company data. |
| Build | `Build – <COMPANY>` | First-time build of one company. |
| Update | `<FYxxQn> – <batch or company name>` | Quarterly update for one company or 5–10 companies, ideally one sector. |

## Quarter convention

A quarter folder holds the **forecast for that quarter**, built from the previous quarter's documents, plus its **actuals** once results are out.
Example: after Q2 FY27 results (Oct–Nov 2026), build `quarters/FY27Q3/` from the Q2 concall and presentation. When Q3 results arrive, write `quarters/FY27Q3/actuals.jsonl` and build `quarters/FY27Q4/`.

## Working in several chats at once

Every chat writes to the same shared files: `registry/factors.jsonl`, `registry/entities.jsonl`, `registry/ecosystem.jsonl`, `registry/universe.jsonl`, `registry/outlook/<FYxxQn>.jsonl` and `sources/sources.jsonl`.

1. Pull the latest `main` before starting.
2. One branch and one pull request per company, or per batch.
3. Before opening the pull request, bring in the latest `main` again. Check each new factor against names and aliases added since you started, and reuse the merged one if it is the same driver.
4. If a shared outlook for that factor and quarter already exists, use it. If you disagree with it, say so in the pull request; do not add a second one or change it silently.
5. On a conflict in a shared file, keep the records from both sides, remove duplicates by `id`, then run the build again.
6. The user merges one pull request at a time. Open pull requests then repeat step 3.

## Build chat (new company)

Inputs from the user: last 4 concall transcripts, latest investor presentation(s), last annual numbers, any business-model note or sample report.

1. **Pull** the repo. Check that the company isn't already in `companies/` or in an open pull request. Read `registry/factors.jsonl`, `registry/entities.jsonl`, `registry/ecosystem.jsonl`, `docs/record-templates.md`.
2. **Log sources.** For each uploaded file, compute sha256. If it is already in `sources/sources.jsonl`, skip it. Otherwise add a `SourceDocument` record (`document_id` like `<entity_id>-<fyq>-<type>`).
3. **Entity.** Write `companies/<entity_id>/entity.json` (NSE ticker, ISIN if known). `entity_id` is lowercase, e.g. `mtar_technologies`.
4. **Financial base.** Write the last full fiscal year to `financials.jsonl` as a `CorporateFinancialProfileSnapshot` (annual; revenue and operating profit in INR crore), and name the profit measure used (see "Profit measure" below). Add PAT (`net_income`) and `effective_tax_rate_pct`; lenders also add gross and net NPA and credit cost. Add the latest reported quarter as a second, quarterly snapshot.
5. **Business model.** Write dated edges to `edges.jsonl`: key customers/suppliers (`SUPPLIES_TO`, with `volume_share` or revenue share), segments, inputs, regulatory exposure. Where nodes live:
   - external companies (e.g. Bloom Energy) → `registry/entities.jsonl` (CorporateEntity only), written once and reused by every company;
   - shared ecosystem nodes (commodities, raw materials, markets, customer segments, regulatory regimes, shocks, regions) → `registry/ecosystem.jsonl`; reuse an existing id (e.g. `soda_ash`) before adding one;
   - nodes owned by this company (its plants, mines, brands, reportable segments) → `companies/<entity_id>/nodes.jsonl`.
6. **Factors.** From what management repeatedly says moves revenue and margins:
   - Match against existing factor names **and aliases** first. Reuse when it is the same driver.
   - Genuinely new → add to `registry/factors.jsonl` with `status: "proposed"`, and a `REPRESENTS` edge to the node it measures where one exists. Qualitative factors also need `rise_means`.
   - Aim for 5–15 material factors.
   - Record shared factors you checked and ruled out as `not_applicable`, with a reason.
7. **Sensitivities** for the forecast quarter (`quarters/<FYxxQn>/factor_sensitivities.jsonl`), using the three impact types (see "Impact rules" below). Every record needs a `rationale`, `evidence_document_ids`, `evidence_locator` (page or timestamp) and an honest `confidence_score`. Numbers also need a shown `calculation`, tagged inputs and a range (see "Inputs and ranges"). Use `change_classification: "new"` and `review_status: "draft"`.
8. **Outlooks.** Shared factors (crude, INR, steel, market-wide policy...) → `registry/outlook/<FYxxQn>.jsonl` (one per factor per quarter, reused by every company). Company-specific factors (a customer's orders) → the company's `factor_outlook.jsonl`. Source is `inferred` unless guidance states it (`management_guidance`).
9. **Universe.** Add an `IN_UNIVERSE` edge to `registry/universe.jsonl` with `universe_status` invested or watchlist.
10. **Build and check:** `python3 tools/build.py`. Fix all errors; explain any warnings left.
11. **Pull request** on a branch `build/<entity_id>`, summary at the top (see "PR summary").
12. **Hand over** (see "Finishing a chat").
13. **After the merge: republish the dashboard** (see "Dashboard and graph").

## Update chat (each quarter, per company in the batch)

1. **Pull** the repo. Load the company's latest quarter folder, its edges and the factor list.
2. **Log sources** (skip already-fingerprinted files).
3. **Actuals** for the quarter just reported → `quarters/<that quarter>/actuals.jsonl`: actual factor move, realised vs predicted impact, `recalibration_flag` when far off. Say in `error_note` whether the **move** or the **sensitivity** was wrong. If a realised figure was worked out from the modelled elasticity and not observed, say so.
4. **Financial base.** Add the newly reported quarter to `financials.jsonl`. After Q4 results, add the full year.
5. **Business model changes** → close old edges with `to_date`, add new ones (new customer, segment, plant, acquisition).
6. **New forecast quarter folder.** For every factor in the previous quarter, write a record with `change_classification`:
   - `unchanged` — carried forward as is
   - `reweighted` — sensitivity changed; say why in `previous_value_note`
   - `retired` — no longer relevant (and set `retired_quarter` in the registry if retired everywhere)
   - `new` — newly identified factor
7. **Outlooks** for the new quarter (shared outlooks only need writing once per quarter across all companies).
8. **Build, check, PR** on branch `update/<FYxxQn>-<batch>`, then hand over.
9. **After the merge: republish the dashboard** once for the batch (see "Dashboard and graph").

Never edit a quarter folder after its PR is merged, except to add `actuals.jsonl`. Corrections to a signed-off view go in the next quarter with a note. The only other exception is a format-only migration in a Control PR that leaves every signed-off result unchanged and says so.

## Finishing a chat

A chat is finished when it has given the user one of these:

- **Pull request:** its number, the company, the quarter, and any factors waiting for approval.
- **No access to GitHub:** say so plainly, then give a ZIP of every new or changed file in the repo's folder layout. List the shared files it touches, and give only the new records for those, so they can be added without overwriting other companies' work.

If the user asks to push a model that a chat already built, do not rebuild it or change any numbers. Check whether it is merged, bring in the latest `main`, match factors, run the build and open the pull request.

## Dashboard and graph

Both are read-only copies of `main`; never edit data in them.

- **Neo4j** refreshes itself: every merge to `main` runs `.github/workflows/neo4j-sync.yml` (build → wipe and reload → verify). Nothing to do in the chat. See `docs/graph.md`.
- **Dashboard** (private claude.ai artifact; URL in `dashboard/artifact.json`): after the user merges the PR, in the same chat
  1. `git checkout main && git pull`
  2. `python3 tools/build.py && python3 tools/dashboard.py`
  3. publish `build/dashboard.html` with the Artifact tool, passing `url` from `dashboard/artifact.json` and `capabilities: {"sample": {}, "db": {}, "user": {}}`, so the link and saved scenarios stay.
  Scenarios on the page are the viewer's own what-ifs, saved privately. They are never copied into the repo or treated as an outlook unless the user asks.
  If the merge happens later, the next chat that touches the repo does this first.

## Impact rules

| Type | When | Sensitivity fields | Outlook |
|---|---|---|---|
| continuous | Commodity, FX, rates, prices | `revenue_elasticity`, `ebitda_elasticity` = % change per 1% factor move | `expected_move_pct` |
| event | Order book, key customer orders, commissioning, capacity, one-offs | `event_magnitude` (% of last FY revenue, or INR crore), `event_ebitda_margin_pct`, `execution_profile` {quarter: share} | `probability` 0–1 |
| qualitative | Policy, regulation, sentiment, competition | Exposure only: `impact_direction` (positive, negative, neutral) and `exposure_strength` (low, medium, high) | `expected_qualitative_move`: strong_fall, fall, flat, rise, strong_rise |

- Rates use percentage points: `rbi_repo_rate` move 0.25 = 25 bps; elasticity is per 1 percentage point.
- **Timing:** `expected_move_pct` compares the quarter's average with the previous quarter's average, not the end points. For slow effects such as loan repricing, record only what lands in the quarter and give the full-year effect in the rationale.
- **Events without revenue:** for a refund, cost reversal or one-off cost use `impact_basis: "inr_crore_ebitda_only"`. `event_magnitude` is then the EBITDA amount (cost = negative) and there is no margin field.
- **Signs:** a positive elasticity means the metric rises when the factor rises. Event magnitude is negative for losses (cancelled order, plant shutdown).
- **Deriving elasticities:** show the arithmetic. Example: steel is 30% of revenue as raw material cost, EBITDA margin 20%, 50% pass-through with a lag → EBITDA elasticity ≈ −0.30 × 0.5 / 0.20 = −0.75.
- **Qualitative factors:** `impact_direction` answers "if this factor rises, as `rise_means` defines it, does the company gain or lose?" It is not the outlook for the quarter. The build derives `qualitative_impact` (very_negative … very_positive) as exposure × move. Never write it by hand.
- **No double counting:** if a policy's money effect flows through another factor (US fuel-cell policy → Bloom orders), keep the policy qualitative and quantify only the order factor. For numeric parent/child pairs set `include_in_aggregate: false` on one.
- **Never** turn qualitative ratings into numbers inside the aggregate.

## Inputs and ranges

For every numeric sensitivity, list each input to the calculation as one of:

- **sourced** — disclosed by the company, a rating agency or a regulator; give the document and page.
- **assumed** — not disclosed; give the reason and a low–high range.

Work out the low and high elasticity from the input ranges. If the range crosses zero, say that the direction is uncertain and lower `confidence_score`. Do not mix parent-only and group figures in one calculation.

## Profit measure

Fields named `ebitda` hold the measure below. Use one measure for a company throughout, and compare like with like.

| Business | Revenue | Operating profit |
|---|---|---|
| Most companies | Revenue from operations | EBITDA before other income |
| Lenders (banks, NBFCs, microfinance, home finance) | Net income after interest cost | Pre-provision operating profit |
| Wealth and asset managers | Revenue from operations | Operating profit before tax, before other income |

For lenders, loan losses are not in this measure. Say so, and flag any factor that acts mainly through loan losses.

Do not change the measure in signed-off quarters. If a company was built on another measure, tell the user and make the change in the next forecast quarter: keep the old annual record in `financials.jsonl`, add a second one for the same year with `effective_from_quarter` set to that quarter, and mark the affected sensitivities `reweighted`.

## Earnings and NPA

For every numeric factor, also record what it does below operating profit (`ontology.md` section 11.11 has the fields and the formula):

- **All companies:** interest, depreciation and other income. Record 0 if there is no effect.
- **Lenders only:** extra credit cost, and the change in the gross NPA ratio in percentage points.
- **Wealth and asset managers:** no NPA fields.

The build then works out the change in earnings. Leave the field out only when it has not been studied; the total then stays blank and names the gap.

## PR summary (top of every pull request)

```
<COMPANY> <FYxxQn>
Factors: 9 (2 new, 1 reweighted, 5 unchanged, 1 retired); 1 new factor proposed for the registry
Expected impact: revenue +2.4%, EBITDA −0.8% vs quarterly base; qualitative net positive (2+, 1−)
Earnings: PAT +₹3.1 cr, +2.0% (lenders: also credit cost and gross NPA change; list factors with no earnings figure)
Profit measure: EBITDA; base FY26 average quarter; latest quarter is 12% above base
Key shifts: Bloom concentration 38% → 45% of revenue; steel elasticity cut after price pass-through clause
Assumptions to check: <each assumed input, with its range>
Low-confidence items: <list>
Shared files changed: <factors, outlooks, entities added>
Warnings left: <list or none>
```

The user's merge is the sign-off for that company and quarter. It does not approve new factors: proposed factors become `active` only when the user approves them (change `status`, add `approved_by`, `approved_date`).

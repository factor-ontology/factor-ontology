# Workflow

How every chat in the "Graph/Ontology/Relationship" project uses this repo. The repo is the only memory: never rely on chat history for data.

## Chat types

| Chat | Name it | Does |
|---|---|---|
| Control | (the original design chat) | Ontology, tooling, dashboard and workflow changes. No company data. |
| Build | `Build – <COMPANY>` | First-time build of one company. |
| Update | `<FYxxQn> – <batch name>` | Quarterly update for 5–10 companies, ideally one sector. |

## Quarter convention

A quarter folder holds the **forecast for that quarter**, built from the previous quarter's documents, plus its **actuals** once results are out.
Example: after Q2 FY27 results (Oct–Nov 2026), build `quarters/FY27Q3/` from the Q2 concall and presentation. When Q3 results arrive, write `quarters/FY27Q3/actuals.jsonl` and build `quarters/FY27Q4/`.

## Build chat (new company)

Inputs from the user: last 4 concall transcripts, latest investor presentation(s), last annual numbers, any business-model note or sample report.

1. **Pull** the repo. Read `registry/factors.jsonl`, `registry/entities.jsonl`, `docs/record-templates.md`.
2. **Log sources.** For each uploaded file, compute sha256. If it is already in `sources/sources.jsonl`, skip it. Otherwise add a `SourceDocument` record (`document_id` like `<entity_id>-<fyq>-<type>`).
3. **Entity.** Write `companies/<entity_id>/entity.json` (NSE ticker, ISIN if known). `entity_id` is lowercase, e.g. `mtar_technologies`.
4. **Financial base.** Write the last full fiscal year to `financials.jsonl` as a `CorporateFinancialProfileSnapshot` (annual; revenue and EBITDA in INR crore).
5. **Business model.** Write dated edges to `edges.jsonl`: key customers/suppliers (`SUPPLIES_TO`, with `volume_share` or revenue share), segments, inputs, regulatory exposure. External companies (e.g. Bloom Energy) go once into `registry/entities.jsonl` and are reused by every company.
6. **Factors.** From what management repeatedly says moves revenue and margins:
   - Match against existing factor names **and aliases** first. Reuse when it is the same driver.
   - Genuinely new → add to `registry/factors.jsonl` with `status: "proposed"`, and a `REPRESENTS` edge to the node it measures where one exists.
   - Aim for 5–15 material factors.
7. **Sensitivities** for the forecast quarter (`quarters/<FYxxQn>/factor_sensitivities.jsonl`), using the three impact types (see "Impact rules" below). Every record needs a `rationale`, a shown `calculation` for numbers, `evidence_document_ids` and `evidence_locator` (page or timestamp), and an honest `confidence_score`. Use `change_classification: "new"` and `review_status: "draft"`.
8. **Outlooks.** Shared factors (crude, INR, steel...) → `registry/outlook/<FYxxQn>.jsonl` (one per factor per quarter, reused by every company). Company-specific factors (a customer's orders) → the company's `factor_outlook.jsonl`. Source is `inferred` unless guidance states it (`management_guidance`).
9. **Universe.** Add an `IN_UNIVERSE` edge to `registry/universe.jsonl` with `universe_status` invested or watchlist.
10. **Build and check:** `python3 tools/build.py`. Fix all errors; explain any warnings left.
11. **Pull request** on a branch `build/<entity_id>`, summary at the top (see "PR summary").

## Update chat (each quarter, per company in the batch)

1. **Pull** the repo. Load the company's latest quarter folder, its edges and the factor list.
2. **Log sources** (skip already-fingerprinted files).
3. **Actuals** for the quarter just reported → `quarters/<that quarter>/actuals.jsonl`: actual factor move, realised vs predicted impact, `recalibration_flag` when far off.
4. **Business model changes** → close old edges with `to_date`, add new ones (new customer, segment, plant, acquisition).
5. **New forecast quarter folder.** For every factor in the previous quarter, write a record with `change_classification`:
   - `unchanged` — carried forward as is
   - `reweighted` — sensitivity changed; say why in `previous_value_note`
   - `retired` — no longer relevant (and set `retired_quarter` in the registry if retired everywhere)
   - `new` — newly identified factor
6. **Outlooks** for the new quarter (shared outlooks only need writing once per quarter across all companies).
7. **Build, check, PR** on branch `update/<FYxxQn>-<batch>`.

Never edit a quarter folder after its PR is merged, except to add `actuals.jsonl`. Corrections to a signed-off view go in the next quarter with a note.

## Impact rules

| Type | When | Fields | Outlook |
|---|---|---|---|
| continuous | Commodity, FX, rates, prices | `revenue_elasticity`, `ebitda_elasticity` = % change per 1% factor move | `expected_move_pct` |
| event | Order book, key customer orders, commissioning, capacity, one-offs | `event_magnitude` (% of last FY revenue, or INR crore), `event_ebitda_margin_pct`, `execution_profile` {quarter: share} | `probability` 0–1 |
| qualitative | Policy, regulation, sentiment, competition | Exposure: `impact_direction` (effect when the factor rises, per its `rise_means`) + `exposure_strength` | `expected_qualitative_move`: strong_fall … strong_rise (required) |

- Rates use percentage points: `rbi_repo_rate` move 0.25 = 25 bps; elasticity is per 1 percentage point.
- **Signs:** a positive elasticity means the metric rises when the factor rises. Event magnitude is negative for losses (cancelled order, plant shutdown).
- **Deriving elasticities:** show the arithmetic. Example: steel is 30% of revenue as raw material cost, EBITDA margin 20%, 50% pass-through with a lag → EBITDA elasticity ≈ −0.30 × 0.5 / 0.20 = −0.75.
- **No double counting:** if a policy's money effect flows through another factor (US fuel-cell policy → Bloom orders), keep the policy qualitative and quantify only the order factor. For numeric parent/child pairs set `include_in_aggregate: false` on one.
- **Qualitative = exposure × how the factor plays out.** Keep the two apart as for continuous factors: the sensitivity says which way the company is exposed (FPI inflows help 360 ONE → `positive`); the outlook says what the factor does this quarter (FPI selling → `fall`). The build derives the label (`negative`). Never write `qualitative_impact` by hand. Put market-wide readings in the shared outlook file so all exposed companies agree.
- **Never** turn qualitative ratings into numbers inside the aggregate.

## PR summary (top of every pull request)

```
<COMPANY> <FYxxQn>
Factors: 9 (2 new, 1 reweighted, 5 unchanged, 1 retired); 1 new factor proposed for the registry
Expected impact: revenue +2.4%, EBITDA −0.8% vs quarterly base; qualitative net positive (2+, 1−)
Key shifts: Bloom concentration 38% → 45% of revenue; steel elasticity cut after price pass-through clause
Low-confidence items: <list>
Warnings left: <list or none>
```

The user's merge is the sign-off. Proposed factors become `active` only when the user approves them (change `status`, add `approved_by`, `approved_date`).

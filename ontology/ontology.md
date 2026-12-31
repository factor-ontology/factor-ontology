# Investment Ecosystem Ontology Specification

> Version 0.6.0 (31 December 2026): earnings for every company, and NPA and credit cost for lenders, all optional. See section 11.11.
>
> Version 0.5.2 (31 December 2026): events that move operating profit but not revenue (`inr_crore_ebitda_only`). See section 11.3.
>
> Version 0.5.1 (31 December 2026): a restated annual base can start from a chosen quarter (`effective_from_quarter`). See section 11.6.
>
> Version 0.5.0 (31 December 2026): section 11 adds input tags and ranges, a profit measure per business type, and coverage status, all optional. Sections 1–10 are unchanged. `ontology.json` holds the version number and the required fields.
>
> Version 0.4.0: qualitative factors split into exposure (sensitivity: `impact_direction`, `exposure_strength`) and quarterly reading (outlook: `expected_qualitative_move`); the quarter's `qualitative_impact` is derived. Factor gains `rise_means`. See section 11.3.
>
> Version 0.3.0 additions: factor-impact layer (factor registry, quarterly factor sensitivity, outlook, aggregate impact and actuals, source documents, investment universe). See section 11.
>
> Version 0.2.0 additions: valuation, ownership, executives, analyst estimates, management guidance, ESG, carbon emissions, credit ratings, employee headcount, intellectual property, auditors, hedges, related-party links, succession, and event linkage. See `ontology.json` `changelog` for details.

## 1. Purpose

This ontology defines a reusable graph model for companies tracked for investment research. It is intended to represent business models, operating assets, supply chains, revenue pools, competitors, geographies, macro regimes, external shocks, sentiment, and growth drivers.

The model is graph-database-agnostic. It can later be mapped to Neo4j labels and relationship types, RDF classes and predicates, or document-based graph exports.

## 2. Universal modeling principles

### 2.1 Stable entity nodes

Use stable nodes for durable concepts whose identity persists over time:

- Companies and corporate entities.
- Facilities and operating assets.
- Sectors and industries.
- Products, commodities, technologies, and resources.
- Geographic regions and choke points.
- Markets, jurisdictions, and reference taxonomies.

### 2.2 Historical snapshot nodes

Use snapshot nodes for values that are measured, reported, estimated, or reclassified on a recurring or event-driven cadence:

- Corporate financial profile.
- Revenue segment share.
- Segment performance profile.
- Market share by segment.
- Entity status.
- Macro regime.
- Market sentiment regime.
- Growth engine metrics.
- Unit economics.
- Risk exposure scores.

Supported snapshot frequencies:

- `annual`
- `quarterly`
- `monthly`
- `event_driven`

### 2.3 Dated relationship edges

Use dated edges when the relationship itself changes over time:

- Supplier/customer relationships.
- Ownership or control.
- Facility operation.
- Competitive relationships.
- Revenue generation links.
- Input consumption dependencies.
- Regional exposure.
- Vendor relationships.
- Shock exposure.

Every dated edge should include:

- `from_date`
- `to_date`
- `relationship_status`
- `relationship_strength`
- provenance fields

Use `to_date: null` for currently active relationships.

### 2.4 Provenance requirement

Every node type, snapshot node type, and relationship edge type requires:

| Field | Meaning |
|---|---|
| `source_name` | Human-readable source name. |
| `source_url` | URL or document reference. |
| `as_of_date` | Date the fact was observed, published, or validated. |
| `confidence_score` | Decimal confidence score from `0.0` to `1.0`. |

### 2.5 Naming conventions

- Node types use `PascalCase`.
- Edge types use `UPPER_SNAKE_CASE`.
- Properties use `snake_case`.
- Date fields use ISO-8601 strings: `YYYY-MM-DD`.
- Currency fields should use ISO-4217 codes.
- Jurisdiction fields should use ISO-3166 alpha-2 codes in `jurisdiction_iso`.

## 3. Core node library

| Node type | Category | Temporal strategy | Purpose |
|---|---|---|---|
| `CorporateEntity` | Entity | Stable node | Legal entity, listed company, private company, subsidiary, JV, or state-owned company. |
| `CorporateFinancialProfileSnapshot` | Snapshot | Snapshot node | Company-level financial profile by period. |
| `OperationalFacility` | Asset | Stable node | Factory, plant, mine, refinery, warehouse, data center, port terminal, R&D center, or sales office. |
| `Sector` | Taxonomy | Reference node | Custom sector classification with optional external taxonomy codes. |
| `Industry` | Taxonomy | Reference node | Custom industry/subindustry classification. |
| `RevenueSegment` | Business model | Stable node | Reportable revenue segment or management-defined business line. |
| `RevenueSegmentShareSnapshot` | Snapshot | Snapshot node | Revenue share and growth of a segment for a period. |
| `SegmentPerformanceProfileSnapshot` | Snapshot | Snapshot node | Segment revenue, margin, growth, capital intensity, and profitability. |
| `Market` | Market | Stable node | Addressable market or demand pool. |
| `MarketShareSnapshot` | Snapshot | Snapshot node | Market share for a company, product, or segment by period. |
| `InputRawMaterial` | Input | Stable node | Physical input material consumed in operations. |
| `InputCommodity` | Input | Stable node | Exchange-traded or benchmarked input commodity. |
| `InputTechnologyProduct` | Input | Stable node | Technology product, component, software, semiconductor, or IP input. |
| `NaturalResource` | Input | Stable node | Land, water, mineral reserve, spectrum, energy access, or resource right. |
| `ProductSegment` | Output | Stable node | Product family, service line, platform, or commercial offering category. |
| `OutputCommodity` | Output | Stable node | Commodity output sold by a company or segment. |
| `OutputProductSegment` | Output | Stable node | Finished/semi-finished product or service output segment. |
| `OutputTechnologyProduct` | Output | Stable node | Technology output product, platform, model, chip, software, API, or IP. |
| `GeographicRegion` | Geography | Reference node | Country, state, city, trade bloc, basin, route, or demand region. |
| `GeographicChokePoint` | Geography | Stable node | Strait, canal, port cluster, border crossing, grid node, pipeline, or logistics bottleneck. |
| `ManufacturingLocation` | Geography | Stable node | Manufacturing geography used for production footprint analysis. |
| `SalesLocation` | Geography | Stable node | Sales or demand geography. |
| `Jurisdiction` | Geography | Reference node | Legal or regulatory jurisdiction identified by `jurisdiction_iso`. |
| `ExogenousShock` | Event | Event node | External shock such as war, pandemic, tariff, strike, weather, regulation, cyber incident, or commodity spike. |
| `EcosystemEvent` | Event | Event node | Company or ecosystem event such as M&A, launch, shutdown, contract award, capacity expansion, recall, or lawsuit. |
| `EntityStatusSnapshot` | Snapshot | Snapshot node | Operating, listed, bankrupt, delisted, acquired, suspended, sanctioned, or under review status. |
| `MacroRegimeSnapshot` | Snapshot | Snapshot node | Inflation, rate, FX, liquidity, cycle, policy, or macro demand regime. |
| `MarketSentimentRegimeSnapshot` | Snapshot | Snapshot node | Investor sentiment, valuation, positioning, or narrative regime. |
| `GrowthEngineMetricSnapshot` | Snapshot | Snapshot node | Growth driver metrics such as volume, pricing, retention, utilization, backlog, TAM, order book, or adoption. |
| `UnitEconomicsSnapshot` | Snapshot | Snapshot node | ASP, COGS, gross margin, contribution margin, CAC, LTV, payback, yield, or utilization. |
| `RegulatoryRegime` | Regime | Stable node | Regulatory framework affecting a sector, geography, product, or company. |
| `TechnologyStandard` | Technology | Stable node | Standard, protocol, architecture, process node, chemistry, or technical requirement. |
| `CustomerSegment` | Market | Stable node | Customer group, buyer type, end-market, demographic, enterprise vertical, or channel. |
| `SupplierCategory` | Supply chain | Stable node | Supplier tier/category such as foundry, OEM, distributor, mine, logistics provider, or cloud provider. |
| `DistributionChannel` | Go-to-market | Stable node | Dealer, direct sales, marketplace, distributor, app store, ecommerce, or broker channel. |
| `CapitalProvider` | Financing | Stable node | Bank, bondholder, sovereign fund, PE sponsor, VC, government lender, or strategic investor. |
| `RiskFactor` | Risk | Stable node | Structural risk such as concentration, leverage, cyclicality, regulation, climate, FX, litigation, or technology substitution. |
| `Catalyst` | Investment | Event node | Investment-relevant catalyst such as spin-off, buyback, rate cut, approval, index inclusion, product cycle, or earnings inflection. |

## 4. Core edge library

| Edge type | Temporal strategy | From | To | Purpose |
|---|---|---|---|---|
| `HAS_PROFILE` | Dated edge | `CorporateEntity` | Snapshot nodes | Connects an entity to financial, status, growth, sentiment, or unit economics snapshots. |
| `CLASSIFIED_AS` | Dated edge | `CorporateEntity`/`RevenueSegment`/`ProductSegment` | `Sector`/`Industry` | Assigns custom and optional external classification over time. |
| `HAS_REVENUE_SEGMENT` | Dated edge | `CorporateEntity` | `RevenueSegment` | Links company to reportable segment. |
| `GENERATES_REVENUE_FROM` | Dated edge | `CorporateEntity`/`RevenueSegment` | Output nodes | Captures revenue generation from products, commodities, or technology products. |
| `HAS_REVENUE_SHARE_SNAPSHOT` | Dated edge | `RevenueSegment` | `RevenueSegmentShareSnapshot` | Links segment to period revenue-share snapshot. |
| `HAS_SEGMENT_PERFORMANCE` | Dated edge | `RevenueSegment` | `SegmentPerformanceProfileSnapshot` | Links segment to performance snapshot. |
| `HAS_MARKET_SHARE` | Dated edge | `CorporateEntity`/`RevenueSegment`/Output nodes | `MarketShareSnapshot` | Links entity or offering to market share snapshot. |
| `COMPETES_IN_SEGMENT` | Dated edge | `CorporateEntity` | `RevenueSegment`/`ProductSegment`/`Market` | Shows participation in a competitive arena. |
| `COMPETES_WITH` | Dated edge | `CorporateEntity`/`ProductSegment` | `CorporateEntity`/`ProductSegment`/`Sector` | Represents competitive relationship. |
| `SUPPLIES_TO` | Dated edge | `CorporateEntity`/Facility/Output nodes | `CorporateEntity`/`Sector`/`Market`/Facility | Supplier, customer, or sector supply relationship. |
| `IS_VENDOR_FOR` | Dated edge | `CorporateEntity` | `CorporateEntity`/Facility/RevenueSegment | Vendor relationship with scope and criticality. |
| `CONSUMES` | Dated edge | `CorporateEntity`/Facility/RevenueSegment | Input nodes | Operational input consumption. |
| `CONSUMES_RESOURCE` | Dated edge | `CorporateEntity`/Facility | `NaturalResource` | Resource dependency. |
| `DEPENDS_ON` | Dated edge | `CorporateEntity`/Segment/Facility | Companies, sectors, products, locations, resources, technologies | Dependency relationship. |
| `DRIVES_UNIT_ECONOMICS` | Dated edge | Input/output/resource/technology/region | `UnitEconomicsSnapshot` | Connects drivers to unit economics. |
| `OWNS_FACILITY` | Dated edge | `CorporateEntity` | `OperationalFacility` | Ownership or lease/control over facility. |
| `OPERATES_FACILITY` | Dated edge | `CorporateEntity` | `OperationalFacility` | Operational control. |
| `SUPPLIES_FACILITY` | Dated edge | `CorporateEntity`/Facility | `OperationalFacility` | Facility-level supply relationship. |
| `LOCATED_IN` | Dated edge | Entity/facility/market/choke point/location | `GeographicRegion`/`Jurisdiction` | Geographic location or jurisdiction. |
| `SELLS_IN` | Dated edge | `CorporateEntity`/Segment/Product | `SalesLocation`/`GeographicRegion`/`Market` | Sales exposure. |
| `MANUFACTURES_IN` | Dated edge | `CorporateEntity`/Segment/Product | `ManufacturingLocation`/`OperationalFacility` | Manufacturing exposure. |
| `ROUTES_THROUGH` | Dated edge | Company/facility/product/input | `GeographicChokePoint` | Logistics choke point dependency. |
| `EXPOSED_TO_SHOCK` | Dated edge | Company/segment/facility/market/region | `ExogenousShock` | Exposure to a discrete shock. |
| `IMPACTS` | Dated edge | `ExogenousShock`/`EcosystemEvent`/`MacroRegimeSnapshot` | Entity/segment/product/market/region | Impact relationship. |
| `TRIGGERS` | Instant edge | `ExogenousShock`/`EcosystemEvent`/`Catalyst` | `EcosystemEvent`/`MacroRegimeSnapshot`/`MarketSentimentRegimeSnapshot` | Event causality. |
| `HAS_STATUS` | Dated edge | `CorporateEntity` | `EntityStatusSnapshot` | Entity status history. |
| `SUBJECT_TO_REGIME` | Dated edge | Entity/sector/product/region | `RegulatoryRegime`/`MacroRegimeSnapshot` | Regulatory or macro regime exposure. |
| `INFLUENCES_SENTIMENT` | Dated edge | Event/regime/catalyst/risk factor | `MarketSentimentRegimeSnapshot` | Sentiment driver. |
| `HAS_GROWTH_ENGINE` | Dated edge | `CorporateEntity`/Segment/Product | `GrowthEngineMetricSnapshot` | Growth engine tracking. |
| `USES_TECHNOLOGY_STANDARD` | Dated edge | Company/facility/product | `TechnologyStandard` | Technology dependence or compatibility. |
| `SERVES_CUSTOMER_SEGMENT` | Dated edge | Company/segment/product/channel | `CustomerSegment` | End-customer exposure. |
| `DISTRIBUTES_THROUGH` | Dated edge | Company/product/segment | `DistributionChannel` | Go-to-market channel. |
| `FINANCED_BY` | Dated edge | Company/facility/project | `CapitalProvider` | Financing relationship. |
| `HAS_RISK_FACTOR` | Dated edge | Company/segment/product/region | `RiskFactor` | Structural risk exposure. |
| `HAS_CATALYST` | Dated edge | Company/segment/product/sector | `Catalyst` | Investment catalyst linkage. |
| `PART_OF` | Dated edge | Subsidiary/facility/segment/product/region | Parent entity/segment/market/region | Hierarchical composition. |
| `ACQUIRED_BY` | Dated edge | `CorporateEntity` | `CorporateEntity` | Acquisition relationship. |
| `PARTNERS_WITH` | Dated edge | `CorporateEntity` | `CorporateEntity` | JV, commercial, R&D, distribution, or ecosystem partnership. |
| `SUBSTITUTES_FOR` | Dated edge | Product/commodity/technology | Product/commodity/technology | Substitution relationship. |
| `COMPLEMENTS` | Dated edge | Product/technology/company | Product/technology/company | Complementary ecosystem relationship. |

## 5. Snapshot node guidance

| Snapshot type | Recommended period fields | Typical metrics |
|---|---|---|
| `CorporateFinancialProfileSnapshot` | `period_type`, `fiscal_year`, `fiscal_quarter`, `period_start_date`, `period_end_date` | Revenue, EBITDA, EBIT, net income, FCF, capex, debt, cash, ROIC. |
| `RevenueSegmentShareSnapshot` | Same | Percentage of company revenue, YoY growth, sequential growth. |
| `SegmentPerformanceProfileSnapshot` | Same | Segment revenue, margin, growth, capex, backlog, volume. |
| `MarketShareSnapshot` | Same | Market share percentage, rank, market size, share change. |
| `EntityStatusSnapshot` | `period_type`, `effective_date` | Entity status, listing status, sanctions status, restructuring status. |
| `MacroRegimeSnapshot` | `period_type`, `period_start_date`, `period_end_date` | Inflation, rates, FX, liquidity, policy, macro cycle. |
| `MarketSentimentRegimeSnapshot` | Same | Sentiment label, valuation regime, positioning, narrative. |
| `GrowthEngineMetricSnapshot` | Same | Volume, price, adoption, backlog, retention, utilization, TAM, orders. |
| `UnitEconomicsSnapshot` | Same | ASP, COGS, margin, yield, utilization, CAC, LTV, payback. |

## 6. Required edge property groups

### 6.1 All relationship edges

- `from_date`
- `to_date`
- `relationship_status`
- `relationship_strength`
- `source_name`
- `source_url`
- `as_of_date`
- `confidence_score`

### 6.2 Revenue-generating edges

Additional recommended properties:

- `percent_of_total_corporate_revenue`
- `year_over_year_growth_rate`
- `currency_iso`
- `reported_or_estimated`

### 6.3 Dependency and supply edges

Additional recommended properties:

- `criticality`
- `switching_cost`
- `supplier_tier`
- `volume_share`
- `contract_type`
- `contract_expiry_date`

### 6.4 Impact and shock edges

Additional recommended properties:

- `impact_direction`
- `impact_magnitude`
- `impact_channel`
- `expected_duration`
- `lag_days`

## 7. Corporate entity identifiers

`CorporateEntity` supports public and private entities.

Required:

- `entity_id`
- `legal_name`
- `jurisdiction_iso`
- provenance fields

Optional:

- `company_website`
- `ticker`
- `exchange`
- `isin`
- `cusip`
- `lei`

## 8. Classification strategy

Use custom taxonomy as the canonical ontology layer. Store optional external taxonomy mappings as properties:

- `gics_code`
- `naics_code`
- `sic_code`
- `nace_code`
- `isic_code`

This prevents a single classification system from constraining cross-sector ecosystem analysis.

## 9. Neo4j mapping notes

The ontology remains platform-agnostic, but maps naturally to Neo4j:

- Node type names can become Neo4j labels, e.g. `:CorporateEntity`.
- Edge type names can become Neo4j relationship types, e.g. `[:SUPPLIES_TO]`.
- Use a universal `id` property for all nodes.
- Use `from_date` and `to_date` on dated edges.
- Use indexes/constraints on `id`, `entity_id`, and selected taxonomy code fields.
- Keep snapshots as nodes rather than edge properties when values recur by period.

## 10. Implementation guardrails

- Do not store frequently changing financial metrics directly on `CorporateEntity`.
- Do not overload `SUPPLIES_TO`; use `IS_VENDOR_FOR`, `SUPPLIES_FACILITY`, or `DISTRIBUTES_THROUGH` when scope matters.
- Prefer a snapshot node when a metric can have multiple observations per period, source, or confidence score.
- Prefer a dated edge when the start/end of a relationship matters for investment interpretation.
- Keep reported values and estimated values distinguishable via `reported_or_estimated`.


## 11. Factor-impact layer

The ecosystem nodes above describe *what a company is connected to*. The factor-impact layer answers *what moves its revenue and operating profit, how strongly, and what is expected this quarter*.

### 11.1 New nodes

| Node type | Temporal strategy | Purpose |
|---|---|---|
| `Factor` | Stable node | One entry in the shared, growing factor registry. Never deleted, only retired. Qualitative factors define `rise_means`. |
| `FactorSensitivitySnapshot` | Snapshot (quarterly) | Strength of one factor on one company in one fiscal quarter. For qualitative factors, exposure only. |
| `FactorOutlookSnapshot` | Snapshot (quarterly) | Expected move of a factor in a quarter (shared, or company-specific). |
| `AggregateImpactSnapshot` | Snapshot (quarterly, derived) | Net numeric impact on revenue and EBITDA, plus separate qualitative tally. |
| `FactorActualSnapshot` | Snapshot (quarterly) | After results: realised versus predicted, for recalibration. |
| `SourceDocument` | Stable node | A processed document, fingerprinted so it is never re-processed. |
| `InvestmentUniverse` | Stable node | The tracked universe (invested and watchlist). |

### 11.2 New edges

| Edge type | From | To | Purpose |
|---|---|---|---|
| `REPRESENTS` | `Factor` | Ecosystem nodes (company, commodity, regime, market...) | Ties the factor layer back to the ecosystem graph, e.g. "Bloom Energy order inflow" → Bloom Energy. |
| `CHILD_OF_FACTOR` | `Factor` | `Factor` | Hierarchy; only one level of an overlapping pair is summed. |
| `SENSITIVE_TO` | `CorporateEntity` | `Factor` | Exposure over a date range. |
| `IN_UNIVERSE` | `CorporateEntity` | `InvestmentUniverse` | Invested / watchlist / exited status and weight over time. |
| `HAS_FACTOR_SENSITIVITY`, `HAS_FACTOR_OUTLOOK`, `HAS_AGGREGATE_IMPACT`, `HAS_FACTOR_ACTUAL`, `MEASURES_FACTOR` | — | — | Snapshot links. Materialised at build time from `entity_id` / `factor_id` fields, so they are not hand-written. |
| `EVIDENCED_BY` | Factor records | `SourceDocument` | Provenance to the exact document (materialised from `evidence_document_ids`). |

### 11.3 Three impact types

| `factor_type` | `impact_basis` | Sensitivity fields | Outlook field | Quarterly impact |
|---|---|---|---|---|
| `continuous` | `elasticity_pct_per_1pct` | `revenue_elasticity`, `ebitda_elasticity` | `expected_move_pct` | elasticity × expected move (% of quarterly base) |
| `event` | `pct_of_last_fy_revenue` or `inr_crore` | `event_magnitude`, `event_ebitda_margin_pct`, `execution_profile` | `probability` | magnitude × share executing this quarter × probability, expressed as % of quarterly base |
| `event`, no revenue | `inr_crore_ebitda_only` | `event_magnitude` (INR crore of EBITDA), `execution_profile`; no margin | `probability` | revenue 0; EBITDA = magnitude × share executing this quarter × probability, as % of quarterly EBITDA base |
| `qualitative` | `qualitative_scale` | `impact_direction`, `exposure_strength` | `expected_qualitative_move` | **No number.** The build derives a label, counted in a separate tally and never summed with numbers. |

**Qualitative factors** keep three things apart:

1. **Meaning** (`Factor.rise_means`): what a rise in the factor is, e.g. "rules become tighter". The same for every company.
2. **Exposure** (`FactorSensitivitySnapshot`): whether a rise helps or hurts this company (`impact_direction`: positive, negative, neutral) and how much it matters (`exposure_strength`: low, medium, high). For a two-sided factor, record the net direction and explain both sides in the rationale. `critical` stays valid only because signed-off FY27Q2 records use it; do not use it in new records.
3. **Outlook** (`FactorOutlookSnapshot`): how the factor plays out this quarter (`expected_qualitative_move`: strong_fall, fall, flat, rise, strong_rise). Shared across companies for market-wide themes.

The build derives `qualitative_impact` (very_negative … very_positive) as exposure × move. A fall in a factor whose rise helps is negative; a fall in one whose rise hurts is positive; flat is neutral. Never write the label by hand.

The label is sign(direction) × move score (strong_fall −2, fall −1, flat 0, rise +1, strong_rise +2). `exposure_strength` is shown next to it and does not change it. Without an outlook the impact is not assessed: it is left out of the tally, with a warning.

Actuals record `actual_qualitative_move` with `predicted_qualitative_impact` and `realised_qualitative_impact`.

**Quarterly base** = last full fiscal year revenue (or operating profit) ÷ 4, taken from the latest annual `CorporateFinancialProfileSnapshot` that ends before the quarter starts and is in effect for that quarter (section 11.6). Also store the latest reported quarter, and state in the PR how far it is from the base. For a fast-growing company the percentages overstate the effect on today's business.

Event EBITDA impact = event revenue amount × `event_ebitda_margin_pct`, as % of quarterly EBITDA base.

Use `inr_crore_ebitda_only` for a cost reversal, refund or one-off cost, e.g. a refund of duties booked in operating expenses. A gain is positive, a cost negative. A one-off booked in other income is outside operating profit (section 11.6): do not record it as an event; mention it in the PR.

### 11.4 Overlap rule

When a policy or theme has a money effect that flows through another factor (e.g. US fuel-cell policy → Bloom orders), the policy stays qualitative and the money is counted only in the numeric factor. For numeric parent/child pairs, set `include_in_aggregate: false` on one level. The validator warns if both levels are included for the same company and quarter.

### 11.5 Fiscal quarters

Indian fiscal year: `FY27Q1` = 1 Apr–30 Jun 2026, `FY27Q2` = Jul–Sep 2026, `FY27Q3` = Oct–Dec 2026, `FY27Q4` = Jan–Mar 2027. A quarter folder holds the *forecast* for that quarter (built from the previous quarter's documents) and, once results are out, its actuals.

### 11.6 Profit measure

Fields named `ebitda` hold operating profit on the measure that suits the business, named in `profit_measure`:

| Business | Revenue | `profit_measure` |
|---|---|---|
| Most companies | Revenue from operations | `ebitda` (before other income) |
| Lenders (banks, NBFCs, microfinance, home finance) | Net income after interest cost | `pre_provision_operating_profit` |
| Wealth and asset managers | Revenue from operations | `operating_profit_before_tax` (before other income) |

Loan losses are outside the lenders' measure and must be flagged where they matter. A change of measure starts in a new forecast quarter, never in a signed-off one.

To change the base, keep the old annual record and add a second one for the same year with its own `id` and `effective_from_quarter`. The build uses the new record from that quarter on and the old one for every earlier quarter, so signed-off results do not move. Without `effective_from_quarter` a record applies to every quarter after its year ends. Never edit the old record. Elasticities depend on the base, so rework them in the quarter where the new base starts.

### 11.7 Inputs and ranges

Each input to a numeric sensitivity is `sourced` (document and page) or `assumed` (reason, low and high). The low and high elasticities follow from the input ranges. A range that crosses zero means the direction is uncertain.

### 11.8 Coverage status

| Status | Meaning | Recorded as |
|---|---|---|
| Linked | The factor affects the company | A `FactorSensitivitySnapshot` for the quarter |
| Not applicable | Checked, and it does not affect the company | A record in `coverage.jsonl`, with a reason |
| Not studied | Nobody has checked | No record |

Tools and dashboards must never show "not studied" as "no impact".

### 11.9 Instance file layout

```
registry/factors.jsonl                      Factor
registry/entities.jsonl                     CorporateEntity only (external: customers, suppliers, competitors)
registry/ecosystem.jsonl                    shared non-company nodes (commodities, inputs, markets, segments, regimes, shocks, regions)
registry/universe.jsonl                     InvestmentUniverse + IN_UNIVERSE edges
registry/outlook/<FYxxQn>.jsonl             FactorOutlookSnapshot for shared factors
companies/<entity_id>/entity.json           CorporateEntity
companies/<entity_id>/nodes.jsonl           nodes owned by the company (plants, mines, brands, segments)
companies/<entity_id>/edges.jsonl           dated ecosystem edges (SUPPLIES_TO, SENSITIVE_TO, REPRESENTS ...)
companies/<entity_id>/financials.jsonl      CorporateFinancialProfileSnapshot (annual base, latest quarter)
companies/<entity_id>/quarters/<FYxxQn>/
    factor_sensitivities.jsonl              FactorSensitivitySnapshot
    factor_outlook.jsonl                    FactorOutlookSnapshot (company-specific factors)
    coverage.jsonl                          factor_coverage: factors checked and ruled out
    aggregate_impact.json                   AggregateImpactSnapshot (generated by tools/build.py)
    actuals.jsonl                           FactorActualSnapshot (after results)
sources/sources.jsonl                       SourceDocument
```

Every node and edge record carries `node_type` (or `edge_type`) plus the required properties listed in `ontology.json`, including provenance.

### 11.10 Fields added in v0.5.0

`inputs`, `revenue_elasticity_low`, `revenue_elasticity_high`, `ebitda_elasticity_low`, `ebitda_elasticity_high`, `profit_measure` and `coverage.jsonl` were added in v0.5.0. All are optional, so earlier records stay valid. When present, the build checks them:

- `inputs`: each has a `name`, a numeric `value` and a `status`. `sourced` needs `document_id` (logged in `sources.jsonl`) and `locator`; `assumed` needs `reason`, `low` and `high`, with the value inside the range.
- Elasticity ranges: `_low` and `_high` come as a pair, on continuous factors only, with the central elasticity inside. A range that crosses zero gives a warning.
- `profit_measure`: one of the three values in section 11.6.
- `coverage.jsonl`: `not_applicable` only, with a reason, and not for a factor that also has a sensitivity that quarter.

None of these fields changes `aggregate_impact.json`. They reach the DuckDB file and the dashboard data.

### 11.11 Earnings and asset quality (v0.6.0)

Which results a company shows:

| Business | Results |
|---|---|
| Most companies | Revenue, EBITDA, earnings (PAT) |
| Wealth and asset managers | Revenue, operating profit before tax, earnings. No NPA fields, even with a lending book |
| Lenders | Net income, pre-provision operating profit, credit cost, gross NPA, earnings |

**Formula, per factor, INR crore for the quarter:**

PAT change = (operating profit change + other pre-tax items below it − extra credit cost) × (1 − tax rate)

**Annual financial record:** `net_income` (PAT) and `effective_tax_rate_pct` (tax ÷ profit before tax, excluding one-offs; give the calculation in `source_name`). Lenders add `gross_npa_pct`, `net_npa_pct` and `credit_cost` (INR crore for the year).

**Sensitivity:**

| Meaning | Continuous (per 1% move) | Event (whole event) |
|---|---|---|
| Interest, depreciation and other income between operating profit and tax, excluding credit cost; a gain is positive | `below_ebitda_inr_cr_per_1pct` | `below_ebitda_inr_cr` |
| Extra loan losses, lenders only; a higher loss is positive | `credit_cost_inr_cr_per_1pct` | `credit_cost_inr_cr` |
| Change in the gross NPA ratio in percentage points, lenders only | `gnpa_change_pp_per_1pct` | `gnpa_change_pp` |

Amounts are for one quarter for continuous factors. For events they are spread by `execution_profile` and weighted by `probability`, like the event itself. A rate factor measured in percentage points is per 1 percentage point.

**Rules**

- Record **0** when a factor has no effect on a line. A missing field means "not recorded", and that factor gets no earnings figure.
- Totals appear only when every summed factor has the figure. Otherwise the total is null and `earnings_missing_factor_ids` lists the gaps.
- Earnings are always shown in INR crore. The percentage is left out when last year's PAT was negative or below 2% of revenue, because it would mislead.
- For wealth managers and lenders, some interest or depreciation is already inside operating profit. Put only what falls below that measure in the below-EBITDA field.
- Earnings changes are before minority interest. Where minorities own a large part of the business affected, say so in the rationale and the PR.
- Do not count the same loss twice: interest reversed on bad loans is inside pre-provision operating profit; the provision is credit cost.
- Qualitative factors carry none of these fields.
- Existing signed-off quarters stay without earnings. The fields start in the next forecast quarter.

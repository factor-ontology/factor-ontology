# Investment Ecosystem Ontology Specification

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


## 11. Factor-impact layer (v0.3.0, qualitative split v0.4.0)

The ecosystem nodes above describe *what a company is connected to*. The factor-impact layer answers *what moves its revenue and EBITDA, how strongly, and what is expected this quarter*.

### 11.1 New nodes

| Node type | Temporal strategy | Purpose |
|---|---|---|
| `Factor` | Stable node | One entry in the shared, growing factor registry. Never deleted, only retired. |
| `FactorSensitivitySnapshot` | Snapshot (quarterly) | Strength of one factor on one company in one fiscal quarter. |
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

| `factor_type` | `impact_basis` | Sensitivity fields | Outlook field | Quarterly numeric impact |
|---|---|---|---|---|
| `continuous` | `elasticity_pct_per_1pct` | `revenue_elasticity`, `ebitda_elasticity` | `expected_move_pct` | elasticity × expected move (% of quarterly base) |
| `event` | `pct_of_last_fy_revenue` or `inr_crore` | `event_magnitude`, `event_ebitda_margin_pct`, `execution_profile` | `probability` | magnitude × share executing this quarter × probability, expressed as % of quarterly base |
| `qualitative` | `qualitative_scale` | `impact_direction` (positive / negative / neutral when the factor rises) and `exposure_strength` | `expected_qualitative_move` (strong_fall … strong_rise) | **None.** Derived label `qualitative_impact` = direction × move, counted in a separate qualitative tally; never summed with numbers. |

Quarterly base = last full fiscal year revenue (or EBITDA) ÷ 4, taken from the latest annual `CorporateFinancialProfileSnapshot` that ends before the quarter starts.

Event EBITDA impact = event revenue amount × `event_ebitda_margin_pct`, as % of quarterly EBITDA base.

**Qualitative factors (v0.4.0).** Exposure and the quarter's reading are separate records, as for continuous factors:

- `Factor.rise_means` (required for qualitative factors) defines what a *rise* is, e.g. "net FPI buying of Indian equities increases".
- The sensitivity holds exposure: `impact_direction` (the effect on the company when the factor rises) and `exposure_strength` (low, medium, high, critical). It never holds `qualitative_impact`.
- The outlook holds how the factor plays out in the quarter: `expected_qualitative_move` on the `qualitative_move` scale (strong_fall −2, fall −1, flat 0, rise +1, strong_rise +2). Market-wide themes take a shared outlook, so every exposed company reads the same move.
- The build derives `qualitative_impact` = sign(direction) × move score, clamped to −2 … +2 and labelled very_negative … very_positive. Without an outlook the impact is not assessed and is left out of the tally, with a warning.
- Actuals record `actual_qualitative_move` with `predicted_qualitative_impact` and `realised_qualitative_impact`.

Example: FPI flows for a wealth manager. Exposure `positive` (inflows lift AUM and mandates); FY27Q2 outlook `fall` → impact `negative`. The same factor for a company hurt by inflows would carry `negative` exposure and read `positive` from the same shared outlook.

### 11.4 Overlap rule

When a policy or theme has a money effect that flows through another factor (e.g. US fuel-cell policy → Bloom orders), the policy stays qualitative and the money is counted only in the numeric factor. For numeric parent/child pairs, set `include_in_aggregate: false` on one level. The validator warns if both levels are included for the same company and quarter.

### 11.5 Fiscal quarters

Indian fiscal year: `FY27Q1` = 1 Apr–30 Jun 2026, `FY27Q2` = Jul–Sep 2026, `FY27Q3` = Oct–Dec 2026, `FY27Q4` = Jan–Mar 2027. A quarter folder holds the *forecast* for that quarter (built from the previous quarter's documents) and, once results are out, its actuals.

### 11.6 Instance file layout

```
registry/factors.jsonl                      Factor
registry/entities.jsonl                     CorporateEntity (external: customers, suppliers, competitors)
registry/universe.jsonl                     InvestmentUniverse + IN_UNIVERSE edges
registry/outlook/<FYxxQn>.jsonl             FactorOutlookSnapshot for shared factors
companies/<entity_id>/entity.json           CorporateEntity
companies/<entity_id>/edges.jsonl           dated ecosystem edges (SUPPLIES_TO, SENSITIVE_TO, REPRESENTS ...)
companies/<entity_id>/financials.jsonl      CorporateFinancialProfileSnapshot (annual base)
companies/<entity_id>/quarters/<FYxxQn>/
    factor_sensitivities.jsonl              FactorSensitivitySnapshot
    factor_outlook.jsonl                    FactorOutlookSnapshot (company-specific factors)
    aggregate_impact.json                   AggregateImpactSnapshot (generated by tools/build.py)
    actuals.jsonl                           FactorActualSnapshot (after results)
sources/sources.jsonl                       SourceDocument
```

Every record carries `node_type` (or `edge_type`) plus the required properties listed in `ontology.json`, including provenance.

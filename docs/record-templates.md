# Record templates

Illustrative records (synthetic company `demo_engineering`, synthetic numbers). Each record is one line in a `.jsonl` file; shown pretty-printed here. Required fields per type are listed in `ontology/ontology.json`.

Fields marked **new** were added in ontology v0.5.0 (31 December 2026): `inputs`, the `_low` and `_high` elasticities, `profit_measure` and the coverage record. The build accepts records without them, and checks them when they are present. Use them in every new record.

## Factor: numeric — `registry/factors.jsonl`

```json
{
  "node_type": "Factor",
  "id": "steel_hrc_price",
  "factor_id": "steel_hrc_price",
  "factor_name": "Steel HRC price",
  "factor_category": "commodity",
  "factor_type": "continuous",
  "unit": "INR/tonne",
  "status": "active",
  "first_seen_quarter": "FY27Q3",
  "aliases": [
    "HRC"
  ],
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Factor: qualitative — `registry/factors.jsonl`

`rise_means` is required for qualitative factors.

```json
{
  "node_type": "Factor",
  "id": "us_clean_energy_policy",
  "factor_id": "us_clean_energy_policy",
  "factor_name": "US clean energy policy",
  "factor_category": "policy_regulation",
  "factor_type": "qualitative",
  "unit": "scale",
  "rise_means": "US policy support for clean energy becomes stronger",
  "status": "proposed",
  "first_seen_quarter": "FY27Q3",
  "aliases": [
    "US clean energy credits"
  ],
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## External company — `registry/entities.jsonl` (CorporateEntity only)

```json
{
  "node_type": "CorporateEntity",
  "id": "example_customer_inc",
  "entity_id": "example_customer_inc",
  "legal_name": "Example Customer Inc",
  "jurisdiction_iso": "US",
  "ticker": "EXMP",
  "exchange": "NYSE",
  "entity_type": "public_company",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Shared ecosystem node — `registry/ecosystem.jsonl`

Commodities, raw materials, markets, customer segments, regulatory regimes, shocks and regions that several companies can point at. Reuse an existing id before adding one. No `CorporateEntity`, factor-layer or snapshot-of-a-company records here.

```json
{
  "node_type": "InputCommodity",
  "id": "thermal_coal_imported",
  "commodity_name": "Imported thermal coal",
  "benchmark_name": "Seaborne thermal coal index",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Company-owned node — `companies/<entity_id>/nodes.jsonl`

Plants, mines, brands and reportable segments that belong to one company.

```json
{
  "node_type": "OperationalFacility",
  "id": "demo_engineering_pune_plant",
  "facility_name": "Demo Engineering Pune machining plant",
  "facility_type": "plant",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Universe membership edge — `registry/universe.jsonl`

```json
{
  "edge_type": "IN_UNIVERSE",
  "from_type": "CorporateEntity",
  "from_id": "demo_engineering",
  "to_type": "InvestmentUniverse",
  "to_id": "main",
  "from_date": "2026-10-01",
  "to_date": null,
  "relationship_status": "active",
  "relationship_strength": "high",
  "universe_status": "invested",
  "position_weight_pct": 4.0,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Shared outlook: numeric — `registry/outlook/FY27Q3.jsonl`

```json
{
  "node_type": "FactorOutlookSnapshot",
  "id": "out:shared:steel_hrc_price:FY27Q3",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q3",
  "period_start_date": "2026-10-01",
  "period_end_date": "2026-12-31",
  "factor_id": "steel_hrc_price",
  "entity_id": null,
  "outlook_source": "inferred",
  "rationale": "test",
  "expected_move_pct": 5.0,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Shared outlook: qualitative — `registry/outlook/FY27Q3.jsonl`

`expected_qualitative_move` is `strong_fall`, `fall`, `flat`, `rise` or `strong_rise`.

```json
{
  "node_type": "FactorOutlookSnapshot",
  "id": "out:shared:us_clean_energy_policy:FY27Q3",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q3",
  "period_start_date": "2026-10-01",
  "period_end_date": "2026-12-31",
  "factor_id": "us_clean_energy_policy",
  "entity_id": null,
  "outlook_source": "inferred",
  "rationale": "test",
  "expected_qualitative_move": "rise",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Source document — `sources/sources.jsonl`

```json
{
  "node_type": "SourceDocument",
  "id": "doc1",
  "document_id": "doc1",
  "entity_id": "demo_engineering",
  "document_type": "concall_transcript",
  "document_date": "2026-08-10",
  "file_name": "q1.pdf",
  "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "fiscal_quarter_label": "FY27Q1",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Company — `companies/<entity_id>/entity.json`

```json
{
  "node_type": "CorporateEntity",
  "id": "demo_engineering",
  "entity_id": "demo_engineering",
  "legal_name": "Demo Engineering Ltd",
  "jurisdiction_iso": "IN",
  "ticker": "DEMO",
  "exchange": "NSE",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Financial base: last full year — `companies/<entity_id>/financials.jsonl`

`ebitda` holds the profit measure for the type of business. `profit_measure` (**new**) names it: `ebitda`, `pre_provision_operating_profit` or `operating_profit_before_tax`.

```json
{
  "node_type": "CorporateFinancialProfileSnapshot",
  "id": "fin:demo_engineering:FY26",
  "snapshot_frequency": "annual",
  "period_start_date": "2025-04-01",
  "period_end_date": "2026-03-31",
  "currency_iso": "INR",
  "revenue": 600.0,
  "ebitda": 120.0,
  "net_income": 60.0,
  "effective_tax_rate_pct": 25.0,
  "profit_measure": "ebitda",
  "fiscal_year": 2026,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Financial base: lender — `companies/<entity_id>/financials.jsonl`

`gross_npa_pct`, `net_npa_pct` and `credit_cost` (INR crore for the year) are for lenders only.

```json
{
  "node_type": "CorporateFinancialProfileSnapshot",
  "id": "fin:demo_lender:FY26",
  "snapshot_frequency": "annual",
  "period_start_date": "2025-04-01",
  "period_end_date": "2026-03-31",
  "currency_iso": "INR",
  "revenue": 1000.0,
  "ebitda": 600.0,
  "credit_cost": 200.0,
  "net_income": 300.0,
  "effective_tax_rate_pct": 25.0,
  "gross_npa_pct": 3.2,
  "net_npa_pct": 1.1,
  "profit_measure": "pre_provision_operating_profit",
  "fiscal_year": 2026,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Financial base: restated from a later quarter — `companies/<entity_id>/financials.jsonl`

Only when the revenue or profit measure changes. Keep the original record unchanged and add this one. The build uses it from `effective_from_quarter` on.

```json
{
  "node_type": "CorporateFinancialProfileSnapshot",
  "id": "fin:demo_engineering:FY26:from-FY27Q4",
  "snapshot_frequency": "annual",
  "effective_from_quarter": "FY27Q4",
  "period_start_date": "2025-04-01",
  "period_end_date": "2026-03-31",
  "currency_iso": "INR",
  "revenue": 500.0,
  "ebitda": 110.0,
  "profit_measure": "ebitda",
  "fiscal_year": 2026,
  "source_name": "synthetic test: restated without other income",
  "source_url": "test://",
  "as_of_date": "2026-12-31",
  "confidence_score": 0.7
}
```

## Financial base: latest quarter — `companies/<entity_id>/financials.jsonl`

For comparison only. The quarterly base used by the build stays the last full year ÷ 4.

```json
{
  "node_type": "CorporateFinancialProfileSnapshot",
  "id": "fin:demo_engineering:FY27Q2",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q2",
  "period_start_date": "2026-07-01",
  "period_end_date": "2026-09-30",
  "currency_iso": "INR",
  "revenue": 170.0,
  "ebitda": 34.0,
  "profit_measure": "ebitda",
  "fiscal_year": 2027,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Customer edge — `companies/<entity_id>/edges.jsonl`

```json
{
  "edge_type": "SUPPLIES_TO",
  "from_type": "CorporateEntity",
  "from_id": "demo_engineering",
  "to_type": "CorporateEntity",
  "to_id": "example_customer_inc",
  "from_date": "2023-04-01",
  "to_date": null,
  "relationship_status": "active",
  "relationship_strength": "critical",
  "volume_share": 0.42,
  "criticality": "high",
  "contract_type": "long_term_supply",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Factor-to-ecosystem edge — `companies/<entity_id>/edges.jsonl`

```json
{
  "edge_type": "REPRESENTS",
  "from_type": "Factor",
  "from_id": "demo_customer_orders",
  "to_type": "CorporateEntity",
  "to_id": "example_customer_inc",
  "from_date": "2026-10-01",
  "to_date": null,
  "relationship_status": "active",
  "relationship_strength": "high",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Sensitivity: continuous — `quarters/<FYxxQn>/factor_sensitivities.jsonl`

`inputs` and the `_low` and `_high` fields are **new**. Low is the lower number, so for a cost it is the larger loss. `below_ebitda_inr_cr_per_1pct` is the pre-tax effect on interest, depreciation and other income for the quarter; write 0 when there is none.

```json
{
  "node_type": "FactorSensitivitySnapshot",
  "id": "sens:demo_engineering:steel_hrc_price:FY27Q3",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q3",
  "period_start_date": "2026-10-01",
  "period_end_date": "2026-12-31",
  "entity_id": "demo_engineering",
  "factor_id": "steel_hrc_price",
  "factor_type": "continuous",
  "impact_basis": "elasticity_pct_per_1pct",
  "change_classification": "new",
  "review_status": "draft",
  "rationale": "Steel is the main raw material. There is no price clause, so only part of a rise is recovered in the quarter.",
  "revenue_elasticity": 0.0,
  "revenue_elasticity_low": 0.0,
  "revenue_elasticity_high": 0.0,
  "ebitda_elasticity": -0.6,
  "ebitda_elasticity_low": -0.84,
  "ebitda_elasticity_high": -0.36,
  "below_ebitda_inr_cr_per_1pct": 0.0,
  "inputs": [
    {
      "name": "steel_cost_share_of_revenue",
      "value": 0.24,
      "status": "sourced",
      "document_id": "doc1",
      "locator": "p.7"
    },
    {
      "name": "pass_through_in_quarter",
      "value": 0.5,
      "low": 0.3,
      "high": 0.7,
      "status": "assumed",
      "reason": "Management says recovery is partial but gives no figure."
    },
    {
      "name": "ebitda_margin",
      "value": 0.2,
      "status": "sourced",
      "document_id": "doc1",
      "locator": "p.3"
    }
  ],
  "calculation": "Steel = 24% of revenue as RM cost; ~50% passed through within the quarter; EBITDA margin 20% -> -0.24 x 0.5 / 0.20 = -0.60. With 30-70% pass-through: -0.84 to -0.36. Revenue unaffected (no price clause).",
  "evidence_document_ids": [
    "doc1"
  ],
  "evidence_locator": "p.3, p.7; concall 14:20",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.5
}
```

## Sensitivity: continuous, lender

Lenders add `credit_cost_inr_cr_per_1pct` (higher loss = positive) and `gnpa_change_pp_per_1pct`. Other companies must not use them.

```json
{
  "node_type": "FactorSensitivitySnapshot",
  "id": "sens:demo_lender:demo_collection_efficiency:FY27Q3",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q3",
  "period_start_date": "2026-10-01",
  "period_end_date": "2026-12-31",
  "entity_id": "demo_lender",
  "factor_id": "demo_collection_efficiency",
  "factor_type": "continuous",
  "impact_basis": "elasticity_pct_per_1pct",
  "change_classification": "new",
  "review_status": "draft",
  "rationale": "Better collections reverse less interest and need fewer provisions.",
  "revenue_elasticity": 0.3,
  "ebitda_elasticity": 0.5,
  "below_ebitda_inr_cr_per_1pct": 0.0,
  "credit_cost_inr_cr_per_1pct": -8.0,
  "gnpa_change_pp_per_1pct": -0.25,
  "calculation": "PPOP base 600/4 = 150. 1% better collections: PPOP +0.75 cr, credit cost -8 cr, tax 25% -> PAT (0.75 + 0 + 8) x 0.75 = +6.56 cr.",
  "evidence_document_ids": [
    "doc1"
  ],
  "evidence_locator": "p.12",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.5
}
```

## Sensitivity: event

```json
{
  "node_type": "FactorSensitivitySnapshot",
  "id": "sens:demo_engineering:demo_customer_orders:FY27Q3",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q3",
  "period_start_date": "2026-10-01",
  "period_end_date": "2026-12-31",
  "entity_id": "demo_engineering",
  "factor_id": "demo_customer_orders",
  "factor_type": "event",
  "impact_basis": "pct_of_last_fy_revenue",
  "change_classification": "new",
  "review_status": "draft",
  "rationale": "test",
  "event_magnitude": 5.0,
  "event_ebitda_margin_pct": 25.0,
  "execution_profile": {
    "FY27Q3": 0.2,
    "FY27Q4": 0.3,
    "FY28Q1": 0.5
  },
  "calculation": "Order = 5% of FY26 revenue = INR 30 cr. FY27Q3 share 20% at probability 0.8 = INR 4.8 cr revenue = 3.2% of the quarterly base of 150. EBITDA 4.8 x 25% = INR 1.2 cr = 4.0% of the quarterly base of 30.",
  "evidence_document_ids": [
    "doc1"
  ],
  "evidence_locator": "p.9",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Sensitivity: event without revenue

For a refund, cost reversal or one-off cost. `event_magnitude` is INR crore of EBITDA (cost = negative). Leave out `event_ebitda_margin_pct`.

```json
{
  "node_type": "FactorSensitivitySnapshot",
  "id": "sens:demo_engineering:demo_duty_refund:FY27Q3",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q3",
  "period_start_date": "2026-10-01",
  "period_end_date": "2026-12-31",
  "entity_id": "demo_engineering",
  "factor_id": "demo_duty_refund",
  "factor_type": "event",
  "impact_basis": "inr_crore_ebitda_only",
  "change_classification": "new",
  "review_status": "draft",
  "rationale": "Refund of import duty that was booked in operating expenses. It lowers cost and adds no revenue.",
  "event_magnitude": 12.0,
  "execution_profile": {
    "FY27Q3": 0.5,
    "FY27Q4": 0.5
  },
  "calculation": "Refund claim INR 12 cr. FY27Q3 share 50% at probability 0.8 = INR 4.8 cr of EBITDA = 16.0% of the quarterly base of 30. Revenue 0.",
  "evidence_document_ids": [
    "doc1"
  ],
  "evidence_locator": "p.11",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.6
}
```

## Sensitivity: qualitative

Exposure only. `impact_direction` is `positive`, `negative` or `neutral` for a **rise** in the factor. For a two-sided factor, record the net direction and explain both sides in the rationale. `exposure_strength` is `low`, `medium` or `high`. Do not write `qualitative_impact`: the build derives it from this record and the outlook.

```json
{
  "node_type": "FactorSensitivitySnapshot",
  "id": "sens:demo_engineering:us_clean_energy_policy:FY27Q3",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q3",
  "period_start_date": "2026-10-01",
  "period_end_date": "2026-12-31",
  "entity_id": "demo_engineering",
  "factor_id": "us_clean_energy_policy",
  "factor_type": "qualitative",
  "impact_basis": "qualitative_scale",
  "change_classification": "new",
  "review_status": "draft",
  "rationale": "Stronger US support lifts orders from the main customer. The money effect is counted in demo_customer_orders.",
  "impact_direction": "positive",
  "exposure_strength": "high",
  "evidence_document_ids": [
    "doc1"
  ],
  "evidence_locator": "p.5",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Coverage: factor checked and ruled out (**new**) — `quarters/<FYxxQn>/coverage.jsonl`

Write one only for `not_applicable`. A factor with a sensitivity is linked. A factor with neither record is not studied.

```json
{
  "record_type": "factor_coverage",
  "id": "cov:demo_engineering:india_monsoon:FY27Q3",
  "fiscal_quarter_label": "FY27Q3",
  "entity_id": "demo_engineering",
  "factor_id": "india_monsoon",
  "coverage_status": "not_applicable",
  "reason": "No rural or farm-linked revenue.",
  "as_of_date": "2026-10-15"
}
```

## Company-specific outlook — `quarters/<FYxxQn>/factor_outlook.jsonl`

For a company-specific qualitative factor, use `expected_qualitative_move` in place of `probability`.

```json
{
  "node_type": "FactorOutlookSnapshot",
  "id": "out:demo_engineering:demo_customer_orders:FY27Q3",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q3",
  "period_start_date": "2026-10-01",
  "period_end_date": "2026-12-31",
  "factor_id": "demo_customer_orders",
  "entity_id": "demo_engineering",
  "outlook_source": "inferred",
  "rationale": "test",
  "probability": 0.8,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Actual: numeric (after results) — `quarters/<FYxxQn>/actuals.jsonl`

```json
{
  "node_type": "FactorActualSnapshot",
  "id": "act:demo_engineering:steel_hrc_price:FY27Q3",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q3",
  "period_start_date": "2026-10-01",
  "period_end_date": "2026-12-31",
  "entity_id": "demo_engineering",
  "factor_id": "steel_hrc_price",
  "actual_move_pct": 8.0,
  "predicted_ebitda_impact_pct": -3.0,
  "realised_ebitda_impact_pct": -4.8,
  "error_note": "The move was larger than expected; the sensitivity held. Realised impact uses the modelled elasticity (8% x -0.60), not an observed figure.",
  "recalibration_flag": false,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2027-02-10",
  "confidence_score": 0.7
}
```

## Actual: qualitative (after results) — `quarters/<FYxxQn>/actuals.jsonl`

The predicted label is copied from the build's output for that quarter. The realised label is exposure × actual move.

```json
{
  "node_type": "FactorActualSnapshot",
  "id": "act:demo_engineering:us_clean_energy_policy:FY27Q3",
  "snapshot_frequency": "quarterly",
  "fiscal_quarter_label": "FY27Q3",
  "period_start_date": "2026-10-01",
  "period_end_date": "2026-12-31",
  "entity_id": "demo_engineering",
  "factor_id": "us_clean_energy_policy",
  "actual_qualitative_move": "rise",
  "predicted_qualitative_impact": "positive",
  "realised_qualitative_impact": "positive",
  "error_note": "Played out as expected.",
  "recalibration_flag": false,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2027-02-10",
  "confidence_score": 0.7
}
```

## Aggregate impact

`quarters/<FYxxQn>/aggregate_impact.json` is generated by `tools/build.py`. Never write it by hand.

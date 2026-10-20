# Record templates

Illustrative records (synthetic company `demo_engineering`, synthetic numbers). Each record is one line in a `.jsonl` file; shown pretty-printed here. Required fields per type are listed in `ontology/ontology.json`.

## Factor — `registry/factors.jsonl`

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

Qualitative factors also need `rise_means`: one plain sentence saying what a *rise* in the factor is. Every company's `impact_direction` and every quarter's `expected_qualitative_move` is read against it.

```json
{
  "node_type": "Factor",
  "id": "us_clean_energy_policy",
  "factor_id": "us_clean_energy_policy",
  "factor_name": "US clean-energy policy",
  "factor_category": "policy_regulation",
  "factor_type": "qualitative",
  "unit": "scale",
  "status": "active",
  "first_seen_quarter": "FY27Q3",
  "rise_means": "US policy becomes more supportive of clean energy",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## External entity — `registry/entities.jsonl`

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

## Shared outlook — `registry/outlook/FY27Q3.jsonl`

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

## Financial base — `companies/<entity_id>/financials.jsonl`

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
  "fiscal_year": 2026,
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
  "rationale": "test",
  "revenue_elasticity": 0.0,
  "ebitda_elasticity": -0.6,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7,
  "calculation": "Steel = 24% of revenue as RM cost; ~50% passed through within the quarter; EBITDA margin 20% -> -0.24 x 0.5 / 0.20 = -0.60. Revenue unaffected (no price clause).",
  "evidence_document_ids": [
    "doc1"
  ],
  "evidence_locator": "p.7; concall 14:20"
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
  "review_status": "approved",
  "rationale": "test",
  "event_magnitude": 5.0,
  "event_ebitda_margin_pct": 25.0,
  "execution_profile": {
    "FY27Q3": 0.2,
    "FY27Q4": 0.3,
    "FY28Q1": 0.5
  },
  "evidence_document_ids": [
    "doc1"
  ],
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Sensitivity: qualitative

The sensitivity records **exposure only**, like an elasticity: `impact_direction` is the effect on the company when the factor rises (per the factor's `rise_means`): `positive`, `negative` or `neutral`. For a two-sided factor, record the net direction and explain both sides in the rationale. `exposure_strength` is `low`, `medium`, `high` or `critical`. Do **not** write `qualitative_impact` here. It is derived each quarter from the outlook (below).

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
  "review_status": "approved",
  "rationale": "Why the company gains when US clean-energy policy becomes more supportive, and how much it matters.",
  "impact_direction": "positive",
  "exposure_strength": "high",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Company-specific outlook — `quarters/<FYxxQn>/factor_outlook.jsonl`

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

### Qualitative outlook: how the factor plays out this quarter

`expected_qualitative_move` is one of `strong_fall`, `fall`, `flat`, `rise`, `strong_rise`, read against the factor's `rise_means`. Market-wide themes (FPI flows, a SEBI rule, a conflict) go in the shared `registry/outlook/FYxxQn.jsonl` so every exposed company uses the same reading; company-only themes go in the company folder.

The quarter's impact is derived by `tools/build.py`: direction (positive +1, neutral 0, negative −1) × move (−2 … +2), labelled `very_negative` … `very_positive`. Example: FPI flows, exposure positive (inflows help), outlook `fall` → `negative`.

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
  "rationale": "Why policy is expected to become more supportive in the quarter, with evidence.",
  "expected_qualitative_move": "rise",
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Actual (after results) — `quarters/<FYxxQn>/actuals.jsonl`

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
  "realised_ebitda_impact_pct": -4.1,
  "error_note": "Move larger than expected; pass-through as modelled.",
  "recalibration_flag": false,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

For a qualitative factor, record how it actually played out and the label it produced:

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
  "actual_qualitative_move": "fall",
  "predicted_qualitative_impact": "positive",
  "realised_qualitative_impact": "negative",
  "error_note": "Expected support to widen; instead credits were cut in November.",
  "recalibration_flag": false,
  "source_name": "synthetic test",
  "source_url": "test://",
  "as_of_date": "2026-10-15",
  "confidence_score": 0.7
}
```

## Aggregate impact

`quarters/<FYxxQn>/aggregate_impact.json` is generated by `tools/build.py`. Never write it by hand.

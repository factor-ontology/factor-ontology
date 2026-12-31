#!/usr/bin/env python3
"""Validate all instance data (registry, companies, sources) against the ontology catalog and factor-layer rules.

Usage: python3 tools/validate_instances.py      (exit 1 on errors; warnings never fail)
"""
from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (ENUM_FIELDS, NODE_ENUM_OVERRIDES, QUARTER_RE, load_catalog, node_types,  # noqa: E402
                    edge_types, parse_date, quarter_bounds, quarter_sort_key, record_types)
import impact  # noqa: E402
import repo_data  # noqa: E402

FACTOR_LAYER_TYPES = {"Factor", "FactorSensitivitySnapshot", "FactorOutlookSnapshot", "AggregateImpactSnapshot",
                      "FactorActualSnapshot", "SourceDocument", "InvestmentUniverse"}
COMPANY_OWNED_TYPES = {"OperationalFacility", "RevenueSegment"}
META = {"node_type", "edge_type", "from_id", "to_id", "from_type", "to_type", "id"}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_\-]*$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
NULLABLE = {"to_date", "entity_id"}
RANGE_FIELDS = [f"{m}_elasticity_{b}" for m in ("revenue", "ebitda") for b in ("low", "high")]


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, where, msg):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where, msg):
        self.warnings.append(f"{where}: {msg}")


def check_generic(rec, spec, enums, rep, where, node_type=None):
    d = rec
    for p in spec["required_properties"]:
        if p not in d or (d[p] is None and p not in NULLABLE):
            rep.err(where, f"missing required property '{p}'")
    allowed = set(spec["required_properties"]) | set(spec["optional_properties"]) | META
    extra = set(d) - allowed
    if extra:
        rep.warn(where, f"properties not in ontology: {sorted(extra)}")
    overrides = NODE_ENUM_OVERRIDES.get(node_type, {})
    for prop, val in d.items():
        enum_name = overrides.get(prop, ENUM_FIELDS.get(prop))
        if enum_name and val is not None and val not in enums.get(enum_name, []):
            rep.err(where, f"{prop}={val!r} not in enumeration {enum_name}")
        if (prop.endswith("_date") or prop == "as_of_date") and val is not None:
            try:
                parse_date(val)
            except (ValueError, TypeError):
                rep.err(where, f"{prop}={val!r} is not an ISO date")
    cs = d.get("confidence_score")
    if cs is not None and not (isinstance(cs, (int, float)) and 0 <= cs <= 1):
        rep.err(where, f"confidence_score {cs!r} must be 0.0-1.0")


def check_quarter(d, rep, where, folder_quarter=None):
    label = d.get("fiscal_quarter_label")
    if label is None:
        return
    if not QUARTER_RE.match(label):
        rep.err(where, f"fiscal_quarter_label {label!r} must look like FY27Q2")
        return
    start, end = quarter_bounds(label)
    if d.get("period_start_date") and d["period_start_date"] != str(start):
        rep.err(where, f"period_start_date should be {start} for {label}")
    if d.get("period_end_date") and d["period_end_date"] != str(end):
        rep.err(where, f"period_end_date should be {end} for {label}")
    if folder_quarter and folder_quarter != label:
        rep.err(where, f"record is {label} but sits in folder {folder_quarter}")


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_inputs(d, spec, statuses, doc_ids, rep, where):
    """Optional `inputs`: every input to a numeric sensitivity is sourced (document + page) or assumed (reason + range)."""
    if "inputs" not in d:
        return
    if not isinstance(d["inputs"], list) or not d["inputs"]:
        rep.err(where, "inputs must be a non-empty list")
        return
    allowed = set(spec["required_properties"]) | set(spec["optional_properties"])
    assumed = False
    for n, i in enumerate(d["inputs"], 1):
        if not isinstance(i, dict):
            rep.err(where, f"input {n} must be an object with name, value and status")
            continue
        label = f"input {i.get('name') or n!r}"
        if not i.get("name"):
            rep.err(where, f"{label} needs a name")
        if not is_num(i.get("value")):
            rep.err(where, f"{label} needs a numeric value")
        extra = set(i) - allowed
        if extra:
            rep.warn(where, f"{label} has properties not in ontology: {sorted(extra)}")
        status = i.get("status")
        if status not in statuses:
            rep.err(where, f"{label} status must be one of {statuses}")
        if status == "sourced":
            for k in ("document_id", "locator"):
                if not i.get(k):
                    rep.err(where, f"{label} is sourced and needs {k}")
        if status == "assumed":
            assumed = True
            if not i.get("reason"):
                rep.err(where, f"{label} is assumed and needs a reason")
            if not (is_num(i.get("low")) and is_num(i.get("high"))):
                rep.err(where, f"{label} is assumed and needs numeric low and high")
        if is_num(i.get("low")) and is_num(i.get("high")) and is_num(i.get("value")) \
                and not i["low"] <= i["value"] <= i["high"]:
            rep.err(where, f"{label} value must lie between low and high")
        if i.get("document_id") and i["document_id"] not in doc_ids:
            rep.err(where, f"{label} document {i['document_id']!r} not in sources/sources.jsonl")
    if assumed and d.get("factor_type") == "continuous" and not any(k in d for k in RANGE_FIELDS):
        rep.warn(where, "has assumed inputs but no low/high elasticities")


def check_elasticity_range(d, rep, where):
    """Optional low/high elasticities: a pair, continuous factors only, with the central value inside."""
    present = [k for k in RANGE_FIELDS if k in d]
    if not present:
        return
    if d.get("factor_type") != "continuous":
        rep.err(where, f"elasticity ranges are only for continuous factors: {present}")
        return
    for m in ("revenue_elasticity", "ebitda_elasticity"):
        lo, hi, mid = d.get(f"{m}_low"), d.get(f"{m}_high"), d.get(m)
        if f"{m}_low" not in d and f"{m}_high" not in d:
            continue
        if not (is_num(lo) and is_num(hi)):
            rep.err(where, f"{m}_low and {m}_high must both be numbers")
        elif is_num(mid) and not lo <= mid <= hi:
            rep.err(where, f"{m} {mid} must lie between {m}_low {lo} and {m}_high {hi} (low is the lower number)")
        elif lo < 0 < hi:
            rep.warn(where, f"{m} range {lo} to {hi} crosses zero: the direction is uncertain")


LENDER_ONLY = [impact.EARNINGS_FIELDS[t][k] for t in ("continuous", "event") for k in ("loss", "gnpa")]
EARNINGS_ALL = LENDER_ONLY + [impact.EARNINGS_FIELDS[t]["below"] for t in ("continuous", "event")]


def check_earnings(d, base, rep, where):
    """Optional earnings and asset-quality fields: right factor type, numeric, credit fields for lenders only."""
    present = [k for k in EARNINGS_ALL if k in d]
    if not present:
        return
    fields = impact.EARNINGS_FIELDS.get(d.get("factor_type"), {})
    wrong = [k for k in present if k not in fields.values()]
    if wrong:
        rep.err(where, f"{wrong} do not belong on a {d.get('factor_type')} factor (allowed: {sorted(fields.values())})")
        return
    for k in present:
        if not is_num(d[k]):
            rep.err(where, f"{k} must be a number (record 0 when there is no effect)")
    lender = [k for k in present if k in LENDER_ONLY]
    if lender and not base.is_lender:
        rep.err(where, f"{lender} are for lenders only: the financial base in effect needs profit_measure "
                       f"{impact.LENDER_MEASURE}")
    if base.is_lender:
        missing = [k for k in fields.values() if k not in d]
        if missing:
            rep.warn(where, f"lender factor records some earnings fields but not {missing}; the total stays blank")
    if fields.get("below") in d and base.tax_rate_pct is None:
        rep.warn(where, "earnings cannot be computed: the annual base has no effective_tax_rate_pct")


def ancestors(fid, parents):
    seen = []
    while fid in parents and parents[fid] and parents[fid] not in seen:
        fid = parents[fid]
        seen.append(fid)
    return seen


def validate(data: repo_data.RepoData) -> Report:
    rep = Report()
    for e in data.load_errors:
        rep.err("load", e)
    cat = load_catalog()
    nts, ets, enums = node_types(cat), edge_types(cat), cat["enumerations"]
    rts = record_types(cat)

    # ---- generic node checks + id index
    ids: dict[str, tuple[str, str]] = {}
    for r in data.nodes:
        d, w = r.data, r.where
        nt = d.get("node_type")
        if nt not in nts:
            rep.err(w, f"unknown node_type {nt!r}")
            continue
        check_generic(d, nts[nt], enums, rep, w, nt)
        rid = d.get("id")
        if rid in ids:
            rep.err(w, f"duplicate id {rid!r} (also at {ids[rid][1]})")
        elif rid:
            ids[rid] = (nt, w)
        check_quarter(d, rep, w, r.folder_quarter if nt != "SourceDocument" else None)
        if r.folder_entity and d.get("entity_id") not in (None, r.folder_entity) and nt != "CorporateEntity":
            rep.err(w, f"entity_id {d.get('entity_id')!r} does not match company folder {r.folder_entity!r}")

    # ---- file placement (where each kind of node lives)
    for r in data.nodes:
        nt, f = r.data.get("node_type"), r.file
        if nt not in nts:
            continue
        if f == "registry/entities.jsonl" and nt != "CorporateEntity":
            # a warning, not an error, so branches started before ecosystem.jsonl existed still build
            rep.warn(r.where, f"registry/entities.jsonl holds external companies only; put {nt} in "
                              "registry/ecosystem.jsonl (shared) or companies/<entity_id>/nodes.jsonl (company-owned)")
        if f == "registry/ecosystem.jsonl" or f.endswith("/nodes.jsonl"):
            if nt == "CorporateEntity":
                rep.err(r.where, "companies go in registry/entities.jsonl (external) or companies/<id>/entity.json")
            elif nt in FACTOR_LAYER_TYPES or nt == "CorporateFinancialProfileSnapshot":
                rep.err(r.where, f"{nt} does not belong in an ecosystem node file")
            elif f == "registry/ecosystem.jsonl" and nt in COMPANY_OWNED_TYPES:
                rep.warn(r.where, f"{nt} is usually owned by one company; consider companies/<owner>/nodes.jsonl")

    # ---- factors
    factors = {}
    alias_owner = {}
    for r in data.of("Factor"):
        d, w = r.data, r.where
        fid = d.get("factor_id")
        if not fid or not ID_RE.match(fid):
            rep.err(w, f"factor_id {fid!r} must be lowercase snake/kebab case")
            continue
        if d.get("id") != fid:
            rep.err(w, "Factor id must equal factor_id")
        factors[fid] = d
        names = [d.get("factor_name", "")] + list(d.get("aliases") or [])
        for n in names:
            key = re.sub(r"[^a-z0-9]", "", n.lower())
            if key in alias_owner and alias_owner[key] != fid:
                rep.err(w, f"name/alias {n!r} already used by factor {alias_owner[key]!r} (possible duplicate)")
            alias_owner.setdefault(key, fid)
        if d.get("first_seen_quarter") and not QUARTER_RE.match(d["first_seen_quarter"]):
            rep.err(w, "first_seen_quarter must look like FY27Q2")
        if d.get("factor_type") == "qualitative" and not (d.get("rise_means") or "").strip():
            rep.err(w, "qualitative factor needs rise_means (what a rise in this factor is, e.g. "
                       "'net FPI buying increases'); sensitivities and outlooks are read against it")
    parents = {f: d.get("parent_factor_id") for f, d in factors.items()}
    for f, p in parents.items():
        if p and p not in factors:
            rep.err(f"factor {f}", f"parent_factor_id {p!r} not in registry")
        if f in ancestors(f, parents):
            rep.err(f"factor {f}", "parent chain forms a cycle")

    # ---- entities
    for r in data.of("CorporateEntity"):
        d, w = r.data, r.where
        if d.get("id") != d.get("entity_id"):
            rep.err(w, "CorporateEntity id must equal entity_id")
        if r.folder_entity and d.get("entity_id") != r.folder_entity:
            rep.err(w, f"entity.json entity_id must equal folder name {r.folder_entity!r}")

    # ---- financial base: one annual record per year, plus restatements that start in different quarters
    bases = {}
    for r in data.of("CorporateFinancialProfileSnapshot"):
        d, w = r.data, r.where
        eff = d.get("effective_from_quarter")
        if d.get("snapshot_frequency") != "annual":
            if "effective_from_quarter" in d:
                rep.err(w, "effective_from_quarter is only for annual records")
            continue
        if "effective_from_quarter" in d and not (isinstance(eff, str) and QUARTER_RE.match(eff)):
            rep.err(w, f"effective_from_quarter {eff!r} must look like FY27Q4")
        key = (r.folder_entity, d.get("period_end_date"), eff)
        if key in bases:
            rep.err(w, f"second annual base for the same year (also at {bases[key]}): to restate it from a later "
                       "quarter, set effective_from_quarter on the new record")
        bases[key] = w
    for (eid, end, eff), w in bases.items():
        if eff and (eid, end, None) not in bases:
            rep.warn(w, "restated base has no original record for that year; earlier quarters fall back to an older year")

    fin_by_entity = defaultdict(list)
    for r in data.of("CorporateFinancialProfileSnapshot"):
        d, w = r.data, r.where
        fin_by_entity[r.folder_entity].append(d)
        tax = d.get("effective_tax_rate_pct")
        if "effective_tax_rate_pct" in d and not (is_num(tax) and 0 <= tax < 100):
            rep.err(w, "effective_tax_rate_pct must be a percentage from 0 to below 100, e.g. 25.2")
        npa = [k for k in ("gross_npa_pct", "net_npa_pct", "credit_cost") if k in d]
        if npa and d.get("profit_measure") != impact.LENDER_MEASURE:
            rep.err(w, f"{npa} are for lenders only (profit_measure {impact.LENDER_MEASURE})")
        for k in npa:
            if not is_num(d[k]):
                rep.err(w, f"{k} must be a number")

    # ---- sources
    shas = Counter(r.data.get("sha256") for r in data.of("SourceDocument"))
    doc_ids = {r.data.get("document_id") for r in data.of("SourceDocument")}
    for r in data.of("SourceDocument"):
        d, w = r.data, r.where
        if d.get("sha256") and not SHA_RE.match(d["sha256"]):
            rep.err(w, "sha256 must be 64 lowercase hex characters")
        if shas[d.get("sha256")] > 1:
            rep.err(w, "same document fingerprint logged more than once")
        if d.get("id") != d.get("document_id"):
            rep.err(w, "SourceDocument id must equal document_id")

    def check_factor_ref(d, w, quarter):
        fid = d.get("factor_id")
        f = factors.get(fid)
        if not f:
            rep.err(w, f"factor_id {fid!r} not in registry/factors.jsonl")
            return None
        st = f.get("status")
        if st == "rejected":
            rep.err(w, f"factor {fid!r} was rejected")
        elif st == "proposed":
            rep.warn(w, f"factor {fid!r} is still 'proposed' — approve it in the registry")
        elif st == "retired" and f.get("retired_quarter") and quarter and \
                quarter_sort_key(quarter) > quarter_sort_key(f["retired_quarter"]):
            rep.err(w, f"factor {fid!r} retired in {f['retired_quarter']}")
        for doc in d.get("evidence_document_ids") or []:
            if doc not in doc_ids:
                rep.err(w, f"evidence document {doc!r} not in sources/sources.jsonl")
        return f

    # ---- sensitivities
    seen = {}
    by_eq = defaultdict(list)
    for r in data.of("FactorSensitivitySnapshot"):
        d, w = r.data, r.where
        q = d.get("fiscal_quarter_label")
        f = check_factor_ref(d, w, q)
        key = (d.get("entity_id"), d.get("factor_id"), q)
        if key in seen:
            rep.err(w, f"duplicate sensitivity for {key} (also at {seen[key]})")
        seen[key] = w
        by_eq[(d.get("entity_id"), q)].append(d)
        if r.folder_entity is None:
            rep.err(w, "sensitivity records belong under companies/<entity_id>/quarters/<FYxxQn>/")
        ft = d.get("factor_type")
        if f and f.get("factor_type") != ft:
            rep.err(w, f"factor_type {ft!r} differs from registry ({f.get('factor_type')!r})")
        check_inputs(d, rts["sensitivity_input"], enums["input_status"], doc_ids, rep, w)
        check_elasticity_range(d, rep, w)
        if q and QUARTER_RE.match(q):
            check_earnings(d, impact.financial_base(fin_by_entity[d.get("entity_id")], q), rep, w)
        basis = d.get("impact_basis")
        num = lambda k: isinstance(d.get(k), (int, float))  # noqa: E731
        if ft == "continuous":
            if basis != "elasticity_pct_per_1pct":
                rep.err(w, "continuous factors use impact_basis elasticity_pct_per_1pct")
            for k in ("revenue_elasticity", "ebitda_elasticity"):
                if not num(k):
                    rep.err(w, f"continuous factor needs numeric {k}")
        elif ft == "event":
            ebitda_only = basis == "inr_crore_ebitda_only"
            if basis not in ("pct_of_last_fy_revenue", "inr_crore", "inr_crore_ebitda_only"):
                rep.err(w, "event factors use impact_basis pct_of_last_fy_revenue, inr_crore or inr_crore_ebitda_only")
            if ebitda_only and "event_ebitda_margin_pct" in d:
                rep.err(w, "inr_crore_ebitda_only events carry no event_ebitda_margin_pct: event_magnitude is the "
                           "EBITDA amount itself")
            for k in ("event_magnitude",) if ebitda_only else ("event_magnitude", "event_ebitda_margin_pct"):
                if not num(k):
                    rep.err(w, f"event factor needs numeric {k}")
            prof = d.get("execution_profile")
            if not isinstance(prof, dict) or not prof:
                rep.err(w, "event factor needs execution_profile like {\"FY27Q3\": 0.25, ...}")
            else:
                bad = [k for k in prof if not QUARTER_RE.match(k)]
                if bad:
                    rep.err(w, f"execution_profile keys must be quarter labels: {bad}")
                vals = list(prof.values())
                if any(not isinstance(v, (int, float)) or v < 0 or v > 1 for v in vals):
                    rep.err(w, "execution_profile fractions must be between 0 and 1")
                elif sum(vals) > 1.0001:
                    rep.err(w, f"execution_profile sums to {sum(vals):.3f} (> 1)")
                if q and q not in prof:
                    rep.warn(w, f"execution_profile has no share for {q}; impact this quarter is zero")
        elif ft == "qualitative":
            if basis != "qualitative_scale":
                rep.err(w, "qualitative factors use impact_basis qualitative_scale")
            if "qualitative_impact" in d:
                rep.err(w, "qualitative_impact is derived since v0.4.0: record exposure here as impact_direction "
                           "+ exposure_strength, and how the factor plays out this quarter in the outlook "
                           "(expected_qualitative_move)")
            if d.get("impact_direction") not in ("positive", "negative", "neutral"):
                rep.err(w, "qualitative factor needs impact_direction positive, negative or neutral (effect on the "
                           "company when the factor rises; for two-sided factors record the net direction)")
            if not d.get("exposure_strength"):
                rep.err(w, "qualitative factor needs exposure_strength (low, medium, high or critical)")
            numeric = [k for k in ("revenue_elasticity", "ebitda_elasticity", "event_magnitude", "inputs") if k in d]
            if numeric:
                rep.err(w, f"qualitative factor must not carry numeric fields {numeric}")

    # ---- coverage: factors checked and ruled out (a sensitivity = linked; neither record = not studied)
    cov_seen = {}
    for r in data.coverage:
        d, w = r.data, r.where
        if d.get("record_type") != "factor_coverage":
            rep.err(w, "coverage.jsonl holds record_type 'factor_coverage' only")
            continue
        check_generic({k: v for k, v in d.items() if k != "record_type"}, rts["factor_coverage"], enums, rep, w)
        if not str(d.get("reason") or "").strip():
            rep.err(w, "coverage record needs a reason")
        q = d.get("fiscal_quarter_label")
        check_quarter(d, rep, w, r.folder_quarter)
        if d.get("entity_id") != r.folder_entity:
            rep.err(w, f"entity_id {d.get('entity_id')!r} does not match company folder {r.folder_entity!r}")
        check_factor_ref(d, w, q)
        key = (d.get("entity_id"), d.get("factor_id"), q)
        if key in cov_seen:
            rep.err(w, f"duplicate coverage for {key} (also at {cov_seen[key]})")
        cov_seen[key] = w
        if d.get("id") in ids:
            rep.err(w, f"duplicate id {d.get('id')!r} (also at {ids[d['id']][1]})")
        elif d.get("id"):
            ids[d["id"]] = ("factor_coverage", w)
        if any(s.get("factor_id") == d.get("factor_id") and s.get("change_classification") != "retired"
               for s in by_eq.get((d.get("entity_id"), q), [])):
            rep.err(w, f"factor {d.get('factor_id')!r} is marked not_applicable but has a sensitivity this quarter")

    # overlap: a numeric factor and its numeric ancestor both included
    for (eid, q), recs in by_eq.items():
        inc = {d["factor_id"] for d in recs if d.get("factor_type") in ("continuous", "event")
               and d.get("include_in_aggregate") is not False and d.get("change_classification") != "retired"}
        for fid in inc:
            for a in ancestors(fid, parents):
                if a in inc:
                    rep.warn(f"{eid} {q}", f"{fid!r} and its parent {a!r} are both summed — likely double-count; "
                                           "set include_in_aggregate=false on one")

    # ---- outlooks
    oseen = {}
    for r in data.of("FactorOutlookSnapshot"):
        d, w = r.data, r.where
        f = check_factor_ref(d, w, d.get("fiscal_quarter_label"))
        if r.folder_entity and not d.get("entity_id"):
            rep.err(w, "company-folder outlooks must set entity_id; shared outlooks go in registry/outlook/")
        if not r.folder_entity and d.get("entity_id"):
            rep.err(w, "registry/outlook holds shared outlooks only (entity_id must be null)")
        key = (d.get("entity_id"), d.get("factor_id"), d.get("fiscal_quarter_label"), d.get("outlook_source") == "user_override")
        if key in oseen:
            rep.err(w, f"duplicate outlook (also at {oseen[key]})")
        oseen[key] = w
        if f:
            if f["factor_type"] == "continuous" and not isinstance(d.get("expected_move_pct"), (int, float)):
                rep.err(w, "continuous factor outlook needs numeric expected_move_pct")
            if f["factor_type"] == "qualitative" and not d.get("expected_qualitative_move"):
                rep.err(w, "qualitative factor outlook needs expected_qualitative_move "
                           "(strong_fall, fall, flat, rise, strong_rise — read against the factor's rise_means)")
            if f["factor_type"] != "qualitative" and d.get("expected_qualitative_move"):
                rep.err(w, "expected_qualitative_move is only for qualitative factors")
            if f["factor_type"] == "event":
                p = d.get("probability")
                if not isinstance(p, (int, float)) or not 0 <= p <= 1:
                    rep.err(w, "event factor outlook needs probability between 0 and 1")

    # missing outlooks / financial base
    oidx = impact.index_outlooks([r.data for r in data.of("FactorOutlookSnapshot")])
    fin = defaultdict(list)
    for r in data.of("CorporateFinancialProfileSnapshot"):
        fin[r.folder_entity].append(r.data)
    for (eid, q), recs in by_eq.items():
        if not q or not QUARTER_RE.match(q):
            continue
        base = impact.financial_base(fin[eid], q)
        for d in recs:
            if d.get("change_classification") != "retired":
                if not impact.pick_outlook(oidx, eid, d["factor_id"], q):
                    rep.warn(f"{eid} {q}", f"no outlook for {d['factor_id']!r}")
            if d.get("factor_type") == "event" and not base.fy_revenue:
                rep.warn(f"{eid} {q}", "no annual financial base before this quarter (financials.jsonl) — "
                                       "event EBITDA impact cannot be computed")

    # ---- actuals
    for r in data.of("FactorActualSnapshot"):
        f = check_factor_ref(r.data, r.where, r.data.get("fiscal_quarter_label"))
        qual_fields = [k for k in ("actual_qualitative_move", "predicted_qualitative_impact",
                                   "realised_qualitative_impact") if k in r.data]
        if f and qual_fields and f.get("factor_type") != "qualitative":
            rep.err(r.where, f"{qual_fields} are only for qualitative factors")

    # ---- edges
    for r in data.edges:
        d, w = r.data, r.where
        et = d.get("edge_type")
        if et not in ets:
            rep.err(w, f"unknown edge_type {et!r}")
            continue
        spec = ets[et]
        check_generic(d, spec, enums, rep, w)
        for end in ("from", "to"):
            t, i = d.get(f"{end}_type"), d.get(f"{end}_id")
            if t not in spec[end]:
                rep.err(w, f"{et} cannot have {end}_type {t!r} (allowed: {spec[end]})")
            if i not in ids:
                rep.err(w, f"{end}_id {i!r} not found among node ids")
            elif ids[i][0] != t:
                rep.err(w, f"{end}_id {i!r} is a {ids[i][0]}, not {t}")
        fd, td = parse_date(d.get("from_date")), parse_date(d.get("to_date"))
        if fd and td and td < fd:
            rep.err(w, "to_date is before from_date")
    return rep


def main() -> int:
    rep = validate(repo_data.load())
    for w in rep.warnings:
        print("WARN ", w)
    for e in rep.errors:
        print("ERROR", e)
    print(f"\n{len(rep.errors)} error(s), {len(rep.warnings)} warning(s)")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())

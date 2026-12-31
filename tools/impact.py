"""Impact engine: turns sensitivities + outlooks + financial base into per-factor and aggregate impact.

All numeric impacts are expressed as % of the company's quarterly base (last full FY revenue or EBITDA / 4).
Financial amounts are in INR crore.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from common import QUALITATIVE_SCORE, parse_date, qualitative_impact, quarter_bounds, quarter_sort_key

# Optional earnings and asset-quality fields (v0.6.0): sensitivity field per factor type
EARNINGS_FIELDS = {
    "continuous": {"below": "below_ebitda_inr_cr_per_1pct", "loss": "credit_cost_inr_cr_per_1pct",
                   "gnpa": "gnpa_change_pp_per_1pct"},
    "event": {"below": "below_ebitda_inr_cr", "loss": "credit_cost_inr_cr", "gnpa": "gnpa_change_pp"},
}
LENDER_MEASURE = "pre_provision_operating_profit"
MIN_PAT_MARGIN = 0.02   # below this a % change in earnings misleads; INR crore is shown instead

OUTLOOK_PRECEDENCE = ["company_override", "company", "shared_override", "shared"]


@dataclass
class FinancialBase:
    fy_revenue: float | None
    fy_ebitda: float | None
    source_id: str | None
    fy_pat: float | None = None
    tax_rate_pct: float | None = None
    profit_measure: str | None = None

    @property
    def is_lender(self):
        return self.profit_measure == LENDER_MEASURE

    @property
    def q_pat(self):
        """Quarterly earnings base for % changes; None when earnings are negative or too thin to compare with."""
        if self.fy_pat and self.fy_revenue and self.fy_pat / self.fy_revenue >= MIN_PAT_MARGIN:
            return self.fy_pat / 4
        return None

    @property
    def q_revenue(self):
        return self.fy_revenue / 4 if self.fy_revenue else None

    @property
    def q_ebitda(self):
        return self.fy_ebitda / 4 if self.fy_ebitda and self.fy_ebitda > 0 else None


@dataclass
class Contribution:
    factor_id: str
    factor_type: str
    revenue_impact_pct: float | None = None
    ebitda_impact_pct: float | None = None
    qualitative_impact: str | None = None
    impact_direction: str | None = None
    exposure_strength: str | None = None
    qualitative_move: str | None = None
    expected_move_pct: float | None = None
    probability: float | None = None
    execution_fraction: float | None = None
    outlook_id: str | None = None
    # earnings and asset quality (v0.6.0); left out of aggregate_impact.json when not recorded
    pat_impact_inr_cr: float | None = None
    pat_impact_pct: float | None = None
    credit_cost_inr_cr: float | None = None
    gnpa_change_pp: float | None = None
    included: bool = True
    notes: list[str] = field(default_factory=list)


def financial_base(financials: list[dict], quarter: str) -> FinancialBase:
    """Latest annual CorporateFinancialProfileSnapshot ending before the quarter starts and in effect for it.

    A record with effective_from_quarter is a restated base: it replaces the original for the same year from that
    quarter on, and is ignored for earlier quarters.
    """
    start, _ = quarter_bounds(quarter)
    annual = [f for f in financials
              if f.get("snapshot_frequency") == "annual" and parse_date(f.get("period_end_date"))
              and parse_date(f["period_end_date"]) < start
              and (not f.get("effective_from_quarter")
                   or quarter_sort_key(f["effective_from_quarter"]) <= quarter_sort_key(quarter))]
    if not annual:
        return FinancialBase(None, None, None)
    best = max(annual, key=lambda f: (f["period_end_date"], quarter_sort_key(f.get("effective_from_quarter") or "")))
    return FinancialBase(best.get("revenue"), best.get("ebitda"), best.get("id"), best.get("net_income"),
                         best.get("effective_tax_rate_pct"), best.get("profit_measure"))


def index_outlooks(outlooks: list[dict]) -> dict:
    """(entity_id|None, factor_id, quarter) -> {precedence_key: record}"""
    idx: dict = {}
    for o in outlooks:
        company = o.get("entity_id")
        override = o.get("outlook_source") == "user_override"
        key = ("company" if company else "shared") + ("_override" if override else "")
        idx.setdefault((company, o["factor_id"], o["fiscal_quarter_label"]), {})[key] = o
    return idx


def pick_outlook(idx: dict, entity_id: str, factor_id: str, quarter: str) -> dict | None:
    candidates = {}
    candidates.update(idx.get((None, factor_id, quarter), {}))
    candidates.update(idx.get((entity_id, factor_id, quarter), {}))
    for key in OUTLOOK_PRECEDENCE:
        if key in candidates:
            return candidates[key]
    return None


def add_earnings(c: Contribution, sens: dict, base: FinancialBase) -> None:
    """Earnings effect of one factor, in INR crore for the quarter.

    PAT = (change in operating profit + other pre-tax items below it - extra credit cost) x (1 - tax rate)
    Nothing is assumed: a factor without its below-EBITDA field (or, for lenders, its credit-cost field) gets no
    earnings figure. Zero has to be recorded as 0.
    """
    f = EARNINGS_FIELDS.get(c.factor_type)
    if not f:
        return
    scale = c.expected_move_pct if c.factor_type == "continuous" else (c.probability or 0) * (c.execution_fraction or 0)
    if scale is None:
        return
    below, loss, gnpa = (sens.get(f[k]) for k in ("below", "loss", "gnpa"))
    if loss is not None:
        c.credit_cost_inr_cr = loss * scale
    if gnpa is not None:
        c.gnpa_change_pp = gnpa * scale
    if below is None or (base.is_lender and loss is None) or base.tax_rate_pct is None \
            or c.ebitda_impact_pct is None or not base.q_ebitda:
        return
    pre_tax = c.ebitda_impact_pct / 100 * base.q_ebitda + below * scale - (c.credit_cost_inr_cr or 0)
    c.pat_impact_inr_cr = pre_tax * (1 - base.tax_rate_pct / 100)
    if base.q_pat:
        c.pat_impact_pct = c.pat_impact_inr_cr / base.q_pat * 100


def contribution(sens: dict, outlook: dict | None, base: FinancialBase) -> Contribution:
    c = _contribution(sens, outlook, base)
    add_earnings(c, sens, base)
    return c


def _contribution(sens: dict, outlook: dict | None, base: FinancialBase) -> Contribution:
    q = sens["fiscal_quarter_label"]
    c = Contribution(factor_id=sens["factor_id"], factor_type=sens["factor_type"],
                     outlook_id=outlook.get("id") if outlook else None)
    if sens.get("change_classification") == "retired" or sens.get("include_in_aggregate") is False:
        c.included = False
        c.notes.append("excluded from aggregate (retired or include_in_aggregate=false)")

    ftype = sens["factor_type"]
    if ftype == "qualitative":
        # exposure (sensitivity) x how the factor plays out this quarter (outlook) -> derived label
        c.impact_direction = sens.get("impact_direction")
        c.exposure_strength = sens.get("exposure_strength")
        c.qualitative_move = outlook.get("expected_qualitative_move") if outlook else None
        if c.qualitative_move is None:
            c.notes.append("no expected_qualitative_move outlook; impact not assessed")
            return c
        c.qualitative_impact = qualitative_impact(c.impact_direction, c.qualitative_move)
        return c

    if ftype == "continuous":
        move = outlook.get("expected_move_pct") if outlook else None
        c.expected_move_pct = move
        if move is None:
            c.notes.append("no expected_move_pct outlook; impact not computed")
            return c
        c.revenue_impact_pct = sens["revenue_elasticity"] * move
        c.ebitda_impact_pct = sens["ebitda_elasticity"] * move
        return c

    if ftype == "event":
        prob = outlook.get("probability") if outlook else None
        if prob is None:
            prob = 1.0
            c.notes.append("no probability outlook; assumed 1.0")
        frac = (sens.get("execution_profile") or {}).get(q, 0.0)
        c.probability, c.execution_fraction = prob, frac
        mag = sens["event_magnitude"]
        basis = sens["impact_basis"]
        if basis == "inr_crore_ebitda_only":  # cost reversal, refund or one-off cost: moves EBITDA, never revenue
            c.revenue_impact_pct = 0.0
            if base.q_ebitda:
                c.ebitda_impact_pct = mag * frac * prob / base.q_ebitda * 100
            else:
                c.notes.append("no positive FY EBITDA base; EBITDA impact % not computed")
            return c
        margin = sens["event_ebitda_margin_pct"]
        if basis == "pct_of_last_fy_revenue":
            c.revenue_impact_pct = mag * frac * prob * 4
            amount = (mag / 100 * base.fy_revenue * frac * prob) if base.fy_revenue else None
        else:  # inr_crore
            amount = mag * frac * prob
            if base.q_revenue:
                c.revenue_impact_pct = amount / base.q_revenue * 100
            else:
                c.notes.append("no financial base; revenue impact % not computed")
        if amount is not None and base.q_ebitda:
            c.ebitda_impact_pct = amount * margin / 100 / base.q_ebitda * 100
        else:
            c.notes.append("no positive FY EBITDA base; EBITDA impact % not computed")
        return c

    c.notes.append(f"unknown factor_type {ftype}")
    return c


EARNINGS_OUT = ("pat_impact_inr_cr", "pat_impact_pct", "credit_cost_inr_cr", "gnpa_change_pp")


def earnings_summary(numeric: list[Contribution], base: FinancialBase) -> dict:
    """Net earnings and asset quality. Empty when no factor records them, so older results stay byte-identical.

    A total is given only when every summed factor has the figure; otherwise it is null and the gaps are listed.
    """
    if not any(getattr(c, k) is not None for c in numeric for k in EARNINGS_OUT):
        return {}

    def total(attr):
        vals = [getattr(c, attr) for c in numeric]
        return round(sum(vals), 3) if vals and all(v is not None for v in vals) else None

    pat = total("pat_impact_inr_cr")
    out = {"net_pat_impact_inr_cr": pat,
           "net_pat_impact_pct": round(pat / base.q_pat * 100, 3) if pat is not None and base.q_pat else None,
           "base_quarterly_pat_inr_cr": round(base.fy_pat / 4, 2) if base.fy_pat is not None else None}
    missing = {c.factor_id for c in numeric if c.pat_impact_inr_cr is None}
    if base.is_lender:
        out["net_credit_cost_inr_cr"] = total("credit_cost_inr_cr")
        out["net_gnpa_change_pp"] = total("gnpa_change_pp")
        missing |= {c.factor_id for c in numeric if c.credit_cost_inr_cr is None or c.gnpa_change_pp is None}
    out["earnings_missing_factor_ids"] = sorted(missing)
    return out


def aggregate(entity_id: str, quarter: str, contributions: list[Contribution], base: FinancialBase,
              sens_records: list[dict]) -> dict:
    start, end = quarter_bounds(quarter)
    numeric = [c for c in contributions if c.included and c.factor_type in ("continuous", "event")]
    rev = sum(c.revenue_impact_pct for c in numeric if c.revenue_impact_pct is not None)
    ebitda = sum(c.ebitda_impact_pct for c in numeric if c.ebitda_impact_pct is not None)

    tally = {k: 0 for k in QUALITATIVE_SCORE}
    for c in contributions:
        if c.included and c.factor_type == "qualitative" and c.qualitative_impact in tally:
            tally[c.qualitative_impact] += 1
    score = sum(QUALITATIVE_SCORE[k] * n for k, n in tally.items())
    if not any(tally.values()):
        label = "none"
    else:
        label = "net_positive" if score > 0 else "net_negative" if score < 0 else "balanced"

    def rank_key(c):
        return c.ebitda_impact_pct if c.ebitda_impact_pct is not None else (c.revenue_impact_pct or 0)

    ranked = sorted((c for c in numeric if rank_key(c)), key=rank_key)
    warnings = sorted({f"{c.factor_id}: {n}" for c in contributions for n in c.notes})
    confidences = [s["confidence_score"] for s in sens_records if s.get("confidence_score") is not None]
    as_of = max((s["as_of_date"] for s in sens_records if s.get("as_of_date")), default=str(start))

    return {
        "node_type": "AggregateImpactSnapshot",
        "id": f"agg:{entity_id}:{quarter}",
        "snapshot_frequency": "quarterly",
        "fiscal_quarter_label": quarter,
        "period_start_date": str(start),
        "period_end_date": str(end),
        "entity_id": entity_id,
        "net_revenue_impact_pct": round(rev, 3),
        "net_ebitda_impact_pct": round(ebitda, 3),
        "qualitative_tally": tally,
        "qualitative_net_label": label,
        "numeric_factor_count": len(numeric),
        "top_positive_factor_id": ranked[-1].factor_id if ranked and rank_key(ranked[-1]) > 0 else None,
        "top_negative_factor_id": ranked[0].factor_id if ranked and rank_key(ranked[0]) < 0 else None,
        "base_quarterly_revenue_inr_cr": round(base.q_revenue, 2) if base.q_revenue else None,
        "base_quarterly_ebitda_inr_cr": round(base.q_ebitda, 2) if base.q_ebitda else None,
        **earnings_summary(numeric, base),
        "contributions": [
            {k: (round(v, 3) if isinstance(v, float) else v) for k, v in vars(c).items()
             if k != "notes" and not (k in EARNINGS_OUT and v is None)}
            for c in contributions
        ],
        "warnings": warnings,
        "reported_or_estimated": "derived",
        "source_name": "tools/build.py (derived from factor_sensitivities + outlooks)",
        "source_url": f"repo://companies/{entity_id}/quarters/{quarter}",
        "as_of_date": as_of,
        "confidence_score": round(sum(confidences) / len(confidences), 2) if confidences else 0.0,
    }

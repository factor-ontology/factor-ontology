#!/usr/bin/env python3
"""Generate bloom/perspective.json (Neo4j Bloom / Aura Explore perspective) from the ontology catalog.

Run after changing node types, colours or search phrases:  python3 tools/make_perspective.py
Output is deterministic (fixed ids and timestamps) so diffs stay readable.

Styling
  - one category per group of node types, each with a colour and a suggested icon (icons are picked
    by hand in Bloom; see docs/graph.md, because Bloom's icon ids are internal)
  - SENSITIVE_TO relationships: thickness by abs_ebitda_elasticity, colour by impact_score
    (-1 red, 0 grey, +1 green)
  - search phrases: see SEARCH_PHRASES below
"""
from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load_catalog, node_types  # noqa: E402

OUT = ROOT / "bloom" / "perspective.json"
TS = 1792800000000  # fixed timestamp (2026-10-25) so the file is reproducible
RED, GREY, GREEN = "#D64545", "#A0A4AB", "#2E9E5B"

# (category name, colour, suggested icon, size, caption property, node types)
CATEGORIES = [
    ("Company", "#2F6FDB", "building", 1.6, "display_name", ["CorporateEntity"]),
    ("Factor", "#E8A33D", "lightning bolt", 1.3, "factor_name", ["Factor"]),
    ("Input / commodity", "#9A6B3F", "barrel", 1.0, "display_name",
     ["InputCommodity", "InputRawMaterial", "InputTechnologyProduct", "NaturalResource"]),
    ("Output / product", "#169A8F", "box", 1.0, "display_name",
     ["OutputCommodity", "OutputProductSegment", "OutputTechnologyProduct", "ProductSegment", "RevenueSegment"]),
    ("Market / customer", "#7B4FD0", "people", 1.0, "display_name",
     ["Market", "CustomerSegment", "DistributionChannel", "Sector", "Industry", "SupplierCategory"]),
    ("Facility", "#5E6B7D", "factory", 0.9, "display_name",
     ["OperationalFacility", "ManufacturingLocation"]),
    ("Policy / shock / risk", "#C93C86", "warning", 1.0, "display_name",
     ["RegulatoryRegime", "ExogenousShock", "EcosystemEvent", "Catalyst", "RiskFactor", "MacroRegimeSnapshot",
      "MarketSentimentRegimeSnapshot", "TechnologyStandard"]),
    ("Geography", "#2A9FD6", "globe", 0.9, "display_name",
     ["GeographicRegion", "GeographicChokePoint", "Jurisdiction", "SalesLocation"]),
    ("Sensitivity (quarter)", "#F2CF63", "gauge", 0.6, "display_name", ["FactorSensitivitySnapshot"]),
    ("Outlook (quarter)", "#F6E3A1", "telescope", 0.6, "display_name", ["FactorOutlookSnapshot"]),
    ("Net impact (quarter)", "#1F3A7A", "sigma", 0.8, "display_name", ["AggregateImpactSnapshot"]),
    ("Actual (quarter)", "#8CC63F", "check", 0.6, "display_name", ["FactorActualSnapshot"]),
    ("Financial base", "#9DBDF2", "rupee", 0.6, "display_name", ["CorporateFinancialProfileSnapshot"]),
    ("Source document", "#A7ADB5", "document", 0.6, "display_name", ["SourceDocument"]),
    ("Universe", "#222831", "star", 1.2, "display_name", ["InvestmentUniverse"]),
]

REL_COLOURS = {
    "SENSITIVE_TO": GREY, "REPRESENTS": "#E8A33D", "IN_UNIVERSE": "#222831",
    "SUPPLIES_TO": "#2F6FDB", "CONSUMES": "#9A6B3F", "CONSUMES_RESOURCE": "#9A6B3F",
    "GENERATES_REVENUE_FROM": "#169A8F", "EVIDENCED_BY": "#C7CBD1", "MEASURES_FACTOR": "#D9C27A",
}

FUZZY = "toLower({prop}) CONTAINS toLower(${param})"
SEARCH_PHRASES = [
    ("companies exposed to $factor",
     "MATCH (c:CorporateEntity)-[r:SENSITIVE_TO]->(f:Factor) "
     "WHERE " + FUZZY.format(prop="f.factor_name", param="factor") + " RETURN c, r, f",
     [("$factor", "Factor", "factor_name")]),
    ("what drives $company",
     "MATCH (c:CorporateEntity)-[r:SENSITIVE_TO]->(f:Factor) "
     "WHERE " + FUZZY.format(prop="c.display_name", param="company") + " OR toLower(c.id) = toLower($company) "
     "OPTIONAL MATCH (f)-[rep:REPRESENTS]->(n) RETURN c, r, f, rep, n",
     [("$company", "CorporateEntity", "display_name")]),
    ("factors linked to $commodity",
     "MATCH (f:Factor)-[rep:REPRESENTS]->(n:Node) "
     "WHERE " + FUZZY.format(prop="n.display_name", param="commodity") + " "
     "OPTIONAL MATCH (c:CorporateEntity)-[r:SENSITIVE_TO]->(f) RETURN n, rep, f, r, c",
     [("$commodity", None, None)]),
    ("companies sharing drivers with $company",
     "MATCH (c:CorporateEntity)-[r1:SENSITIVE_TO]->(f:Factor)<-[r2:SENSITIVE_TO]-(peer:CorporateEntity) "
     "WHERE (" + FUZZY.format(prop="c.display_name", param="company") + " OR toLower(c.id) = toLower($company)) "
     "AND peer <> c RETURN c, r1, f, r2, peer",
     [("$company", "CorporateEntity", "display_name")]),
    ("evidence behind $company",
     "MATCH (c:CorporateEntity)-[h:HAS_FACTOR_SENSITIVITY]->(s:FactorSensitivitySnapshot)-[e:EVIDENCED_BY]->(d:SourceDocument) "
     "WHERE " + FUZZY.format(prop="c.display_name", param="company") + " OR toLower(c.id) = toLower($company) "
     "RETURN c, h, s, e, d",
     [("$company", "CorporateEntity", "display_name")]),
    ("negative drivers in the universe",
     "MATCH (c:CorporateEntity)-[r:SENSITIVE_TO]->(f:Factor) WHERE r.impact_sign = 'negative' RETURN c, r, f",
     []),
    ("ecosystem of $company",
     "MATCH (c:CorporateEntity)-[r]->(n) "
     "WHERE (" + FUZZY.format(prop="c.display_name", param="company") + " OR toLower(c.id) = toLower($company)) "
     "AND type(r) IN ['SENSITIVE_TO','CONSUMES','CONSUMES_RESOURCE','GENERATES_REVENUE_FROM','OWNS_FACILITY',"
     "'SUPPLIES_TO','SERVES_CUSTOMER_SEGMENT','SUBJECT_TO_REGIME','EXPOSED_TO_SHOCK'] "
     "OPTIONAL MATCH (n)-[rep:REPRESENTS]-(m) RETURN c, r, n, rep, m",
     [("$company", "CorporateEntity", "display_name")]),
]


def _id(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"factor-ontology/bloom/{name}"))


def build() -> dict:
    nts = node_types(load_catalog())
    covered = {t for c in CATEGORIES for t in c[5]}
    unknown = covered - set(nts)
    if unknown:
        raise SystemExit(f"perspective lists node types not in ontology: {sorted(unknown)}")
    categories = []
    for i, (name, colour, icon, size, caption, types) in enumerate(CATEGORIES, 1):
        props = sorted({p for t in types for p in nts[t].get("required_properties", [])
                        + nts[t].get("optional_properties", [])} | {"display_name", "id"})
        categories.append({
            "id": i, "name": name, "labels": types, "color": colour, "size": size,
            "icon": "no-icon", "suggestedIcon": icon,
            "properties": [{"name": p, "exclude": False, "isCaption": p == caption,
                            "dataType": "number" if p.endswith(("_pct", "_score", "elasticity", "magnitude"))
                            else "string"} for p in props],
            "captionKeys": [caption], "caption": [caption], "hiddenLabels": [],
            "styleRules": [], "createdAt": TS, "lastEditedAt": TS,
        })

    cat = load_catalog()
    rels = []
    for e in cat["edge_types"]:
        r = {"id": e["type"], "name": e["type"], "color": REL_COLOURS.get(e["type"], "#B9BDC4"), "size": 1,
             "properties": [], "captionKeys": ["0_REL_TYPE_CAPTION_KEY"], "styleRules": []}
        if e["type"] == "SENSITIVE_TO":
            r["styleRules"] = [
                {"type": "range", "basedOn": "abs_ebitda_elasticity_number", "applySize": True, "applyColor": False,
                 "minSize": 1, "maxSize": 8, "size": 1, "color": GREY,
                 "minColor": RED, "midColor": GREY, "maxColor": GREEN,
                 "minSizeValue": "0", "maxSizeValue": "3"},
                {"type": "range", "basedOn": "impact_score_number", "applySize": False, "applyColor": True,
                 "minSize": 1, "maxSize": 1, "size": 1, "color": GREY,
                 "minColor": RED, "midColor": GREY, "maxColor": GREEN,
                 "minSizeValue": "-1", "maxSizeValue": "1"},
            ]
            r["properties"] = [{"propertyKey": k, "type": "SENSITIVE_TO", "dataType": dt} for k, dt in (
                ("abs_ebitda_elasticity", "number"), ("ebitda_elasticity", "number"), ("impact_score", "number"),
                ("impact_sign", "string"), ("computed_ebitda_impact_pct", "number"), ("latest_quarter", "string"))]
        rels.append(r)

    templates = []
    for i, (text, cypher, params) in enumerate(SEARCH_PHRASES):
        templates.append({
            "name": text.replace("$", ""), "id": f"tmpl:{TS + i}", "createdAt": TS + i, "text": text,
            "cypher": cypher, "isUpdateQuery": None, "hasCypherErrors": False,
            "params": [{"name": n, "dataType": "String", "collapsed": False, "suggestionLabel": lab,
                        "suggestionProp": prop, "suggestionBoolean": False, "cypher": None}
                       for n, lab, prop in params],
        })

    return {
        "name": "Factor ontology", "id": _id("perspective"),
        "categories": categories, "relationshipTypes": rels,
        "palette": {"colors": [c[1] for c in CATEGORIES], "currentIndex": len(CATEGORIES) % 14},
        "createdAt": TS, "lastEditedAt": TS, "templates": templates, "sceneActions": [],
        "hiddenRelationshipTypes": [], "hiddenCategories": [],
        "hideUncategorisedData": False, "isAuto": False, "parentPerspectiveId": None, "version": "2.3.0",
    }


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), indent=2, ensure_ascii=False) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

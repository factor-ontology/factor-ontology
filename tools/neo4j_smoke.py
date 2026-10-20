#!/usr/bin/env python3
"""After export_neo4j.py: check the Neo4j copy matches build/graph.json and that every cheat-sheet query
and every Bloom search phrase runs. Used by CI against a throwaway Neo4j; safe to run against Aura too
(read-only).

  python3 tools/neo4j_smoke.py        (needs NEO4J_URI / NEO4J_USERNAME / NEO4J_PASSWORD)
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA_ROOT, ROOT, quarter_sort_key  # noqa: E402

MUST_RETURN_ROWS = {"1", "2", "3", "4", "5", "7", "12", "13"}


def cheat_sheet(path: Path) -> list[tuple[str, str, str]]:
    out, cur = [], None
    for line in path.read_text().splitlines():
        m = re.match(r"^// @(\d+)\s+(.*)$", line)
        if m:
            cur = [m.group(1), m.group(2), []]
            out.append(cur)
        elif cur is not None and not line.lstrip().startswith("//"):
            cur[2].append(line)
    return [(n, title, "\n".join(body).strip().rstrip(";")) for n, title, body in out]


def pick_params(g: dict) -> dict:
    sens = [n for n in g["nodes"] if n.get("node_type") == "FactorSensitivitySnapshot"]
    if not sens:
        raise SystemExit("graph has no sensitivities; nothing to smoke-test")
    eid = Counter(s["entity_id"] for s in sens).most_common(1)[0][0]
    quarter = max((s["fiscal_quarter_label"] for s in sens if s["entity_id"] == eid), key=quarter_sort_key)
    cont = [s for s in sens if s["entity_id"] == eid and s.get("factor_type") == "continuous"]
    factor = (cont or sens)[0]["factor_id"]
    rep = [e for e in g["edges"] if e["edge_type"] == "REPRESENTS"]
    node = rep[0]["to_id"] if rep else factor
    names = {n["id"]: n.get("display_name") for n in g["nodes"]}
    return {"entity_id": eid, "quarter": quarter, "factor_id": factor, "node_id": node,
            # Bloom search phrase parameters (free text, matched case-insensitively)
            "company": names.get(eid) or eid, "factor": names.get(factor) or factor,
            "commodity": (names.get(node) or node)[:8]}


def main() -> int:
    from neo4j import GraphDatabase

    g = json.loads((DATA_ROOT / "build" / "graph.json").read_text())
    params = pick_params(g)
    print("params:", params)
    fails = []
    want_labels = Counter(n["node_type"] for n in g["nodes"])
    n_companies = len({e["from_id"] for e in g["edges"] if e["edge_type"] == "SENSITIVE_TO"})
    want_rels = Counter(e["edge_type"] for e in g["edges"])

    with GraphDatabase.driver(os.environ["NEO4J_URI"],
                              auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"])) as drv:
        with drv.session(database=os.environ.get("NEO4J_DATABASE") or None) as s:
            got = {r["label"]: r["c"] for r in s.run(
                "MATCH (n:Node) UNWIND [l IN labels(n) WHERE l <> 'Node'] AS label RETURN label, count(*) AS c")}
            if got != dict(want_labels):
                fails.append(f"label counts differ: neo4j {got} vs graph.json {dict(want_labels)}")
            got = {r["t"]: r["c"] for r in s.run("MATCH ()-[r]->() RETURN type(r) AS t, count(*) AS c")}
            if got != dict(want_rels):
                fails.append(f"relationship counts differ: neo4j {got} vs graph.json {dict(want_rels)}")
            cons = [r["labelsOrTypes"] for r in s.run("SHOW CONSTRAINTS YIELD labelsOrTypes, properties "
                                                       "WHERE properties = ['id'] RETURN labelsOrTypes")]
            if ["Node"] not in cons:
                fails.append("missing unique constraint on (:Node).id")
            n = s.run("MATCH (s:FactorSensitivitySnapshot) WHERE s.factor_type <> 'qualitative' "
                      "AND s.computed_ebitda_impact_pct IS NULL AND s.computed_revenue_impact_pct IS NULL "
                      "RETURN count(s) AS c").single()["c"]
            expected_null = sum(1 for x in g["nodes"] if x.get("node_type") == "FactorSensitivitySnapshot"
                                and x.get("factor_type") != "qualitative"
                                and x.get("computed_ebitda_impact_pct") is None
                                and x.get("computed_revenue_impact_pct") is None)
            if n != expected_null:
                fails.append(f"{n} numeric sensitivities lack computed impacts (expected {expected_null})")
            n = s.run("MATCH ()-[r:SENSITIVE_TO]->() WHERE r.factor_type = 'continuous' "
                      "AND r.abs_ebitda_elasticity IS NULL RETURN count(r) AS c").single()["c"]
            if n:
                fails.append(f"{n} continuous SENSITIVE_TO edges lack abs_ebitda_elasticity")

            for num, title, q in cheat_sheet(ROOT / "bloom" / "demo_queries.cypher"):
                try:
                    rows = list(s.run(q, params))
                except Exception as exc:  # noqa: BLE001
                    fails.append(f"cheat-sheet @{num} ({title}) failed: {exc}")
                    continue
                print(f"  @{num:<3} {len(rows):>4} rows  {title}")
                if num in MUST_RETURN_ROWS and not rows:
                    fails.append(f"cheat-sheet @{num} ({title}) returned no rows")

            persp = json.loads((ROOT / "bloom" / "perspective.json").read_text())
            for t in persp["templates"]:
                p = {x["name"].lstrip("$"): params[x["name"].lstrip("$")] for x in t["params"]}
                try:
                    rows = list(s.run(t["cypher"], p))
                except Exception as exc:  # noqa: BLE001
                    fails.append(f"search phrase {t['text']!r} failed: {exc}")
                    continue
                print(f"  phrase {len(rows):>4} rows  {t['text']}  {p}")
                peer_query = "peer" in t["cypher"]
                if not rows and not (peer_query and n_companies < 2):
                    fails.append(f"search phrase {t['text']!r} returned no rows for {p}")

    if fails:
        print("\nFAILED:\n  " + "\n  ".join(fails))
        if os.environ.get("GITHUB_ACTIONS"):
            for f in fails:  # annotations show on the PR and through the checks API
                print("::error title=neo4j smoke::" + f.replace("\n", " ").replace("%", "%25")[:900])
        return 1
    print("\nNeo4j smoke test passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

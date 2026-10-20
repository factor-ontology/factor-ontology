#!/usr/bin/env python3
"""Load the built graph (build/graph.json from tools/build.py) into Neo4j as a read-only copy of `main`.

Usage:
  python3 tools/build.py && python3 tools/export_neo4j.py           full refresh (wipe and reload)
  python3 tools/export_neo4j.py --dry-run                           validate + print what would load; no connection

Connection comes from env vars NEO4J_URI, NEO4J_USERNAME, NEO4J_PASSWORD (GitHub secrets in CI).
Never pass the password on the command line or commit it.

What lands in Neo4j
  - every node: labels `Node` + its node_type (e.g. :Node:Factor), property `id` unique
  - every edge, authored and derived, as a relationship of its edge_type with all its properties
  - FactorSensitivitySnapshot nodes carry computed_revenue_impact_pct / computed_ebitda_impact_pct
  - SENSITIVE_TO relationships carry the latest quarter's elasticities, impacts and impact_sign
  - one (:ExportMeta) node with commit, time and counts
Properties Neo4j cannot store natively (maps, lists of maps) are stored as JSON strings.

The wipe and reload run in one transaction, so readers see either the old graph or the new one.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import DATA_ROOT  # noqa: E402

LABEL_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")
REL_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
ENV = ("NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD")
BATCH = 500


def neo_value(v):
    """Neo4j stores primitives and homogeneous lists of primitives. Everything else becomes JSON text."""
    if v is None or isinstance(v, (bool, int, float, str)):
        return v
    if isinstance(v, list):
        if not v:
            return None
        kinds = {type(x) for x in v}
        if len(kinds) == 1 and kinds <= {bool, int, float, str}:
            return v
        if kinds <= {int, float}:
            return [float(x) for x in v]
    return json.dumps(v, ensure_ascii=False, default=str)


def neo_props(d: dict, drop=()) -> dict:
    out = {}
    for k, v in d.items():
        if k in drop:
            continue
        nv = neo_value(v)
        if nv is not None:
            out[k] = nv
    return out


def prepare(g: dict):
    """Group nodes by label and edges by type; return (node_batches, edge_batches, problems)."""
    problems = []
    ids = {}
    nodes = defaultdict(list)
    for n in g["nodes"]:
        label, nid = n.get("node_type"), n.get("id")
        if not label or not LABEL_RE.match(label):
            problems.append(f"node {nid!r}: bad node_type {label!r}")
            continue
        if not nid:
            problems.append(f"{label} node without id")
            continue
        if nid in ids:
            problems.append(f"duplicate node id {nid!r} ({ids[nid]} and {label})")
            continue
        ids[nid] = label
        nodes[label].append(neo_props(n, drop=("node_type",)))
    edges = defaultdict(list)
    for e in g["edges"]:
        et = e.get("edge_type")
        if not et or not REL_RE.match(et):
            problems.append(f"bad edge_type {et!r}")
            continue
        f, t = e.get("from_id"), e.get("to_id")
        missing = [x for x in (f, t) if x not in ids]
        if missing:
            problems.append(f"{et} {f!r} -> {t!r}: endpoint(s) {missing} not among nodes")
            continue
        edges[et].append({"from": f, "to": t,
                          "props": neo_props(e, drop=("edge_type", "from_id", "to_id"))})
    return nodes, edges, problems


def chunks(rows, n=BATCH):
    for i in range(0, len(rows), n):
        yield rows[i:i + n]


def load(driver, nodes, edges, meta, database=None):
    with driver.session(database=database) as s:
        s.run("CREATE CONSTRAINT node_id_unique IF NOT EXISTS FOR (n:Node) REQUIRE n.id IS UNIQUE").consume()
        for label in sorted(nodes):
            s.run(f"CREATE CONSTRAINT {label.lower()}_id_unique IF NOT EXISTS "
                  f"FOR (n:`{label}`) REQUIRE n.id IS UNIQUE").consume()
        s.run("CREATE INDEX export_meta_id IF NOT EXISTS FOR (n:ExportMeta) ON (n.id)").consume()

        def work(tx):
            tx.run("MATCH (n) DETACH DELETE n").consume()
            for label, rows in nodes.items():
                for part in chunks(rows):
                    tx.run(f"UNWIND $rows AS row CREATE (n:Node:`{label}`) SET n = row", rows=part).consume()
            created = 0
            for et, rows in edges.items():
                for part in chunks(rows):
                    rec = tx.run(f"UNWIND $rows AS row "
                                 f"MATCH (a:Node {{id: row.from}}) MATCH (b:Node {{id: row.to}}) "
                                 f"CREATE (a)-[r:`{et}`]->(b) SET r = row.props RETURN count(r) AS c",
                                 rows=part).single()
                    created += rec["c"]
            tx.run("CREATE (m:ExportMeta) SET m = $meta", meta=meta).consume()
            return created

        created = s.execute_write(work)
        n_nodes = s.run("MATCH (n:Node) RETURN count(n) AS c").single()["c"]
        n_rels = s.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]
    return created, n_nodes, n_rels


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--graph", default=str(DATA_ROOT / "build" / "graph.json"))
    ap.add_argument("--dry-run", action="store_true", help="check and summarise; do not connect")
    ap.add_argument("--database", default=os.environ.get("NEO4J_DATABASE") or None)
    args = ap.parse_args()

    path = Path(args.graph)
    if not path.exists():
        print(f"{path} not found — run python3 tools/build.py first.")
        return 1
    g = json.loads(path.read_text())
    nodes, edges, problems = prepare(g)
    for p in problems:
        print("ERROR", p)
    if problems:
        print(f"\nExport stopped: {len(problems)} problem(s) in {path}.")
        return 1
    n_nodes = sum(map(len, nodes.values()))
    n_edges = sum(map(len, edges.values()))
    print(f"{n_nodes} nodes in {len(nodes)} labels, {n_edges} relationships in {len(edges)} types")
    for label in sorted(nodes):
        print(f"  :{label:<34} {len(nodes[label]):>5}")
    for et in sorted(edges):
        print(f"  [:{et}]{'':<{31 - len(et)}} {len(edges[et]):>5}")
    if args.dry_run:
        print("\nDry run: nothing sent to Neo4j.")
        return 0

    missing = [k for k in ENV if not os.environ.get(k)]
    if missing:
        print(f"Missing env vars {missing}; set them (GitHub secrets in CI). Nothing exported.")
        return 2
    from neo4j import GraphDatabase  # imported here so --dry-run works without the driver

    meta = {"id": "export_meta", "commit": os.environ.get("GITHUB_SHA") or g.get("commit") or "local",
            "exported_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "node_count": n_nodes, "relationship_count": n_edges}
    with GraphDatabase.driver(os.environ["NEO4J_URI"],
                              auth=(os.environ["NEO4J_USERNAME"], os.environ["NEO4J_PASSWORD"])) as driver:
        driver.verify_connectivity()
        created, got_nodes, got_rels = load(driver, nodes, edges, meta, args.database)
    print(f"\nNeo4j now holds {got_nodes} nodes and {got_rels} relationships (commit {meta['commit']}).")
    if got_nodes != n_nodes or got_rels != n_edges or created != n_edges:
        print(f"ERROR: expected {n_nodes} nodes / {n_edges} relationships.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Load every instance record in the data root, tagged with where it came from."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from common import DATA_ROOT, company_dirs, read_json, read_jsonl, rel


@dataclass
class Rec:
    data: dict
    where: str          # file:line
    folder_entity: str | None = None
    folder_quarter: str | None = None

    @property
    def file(self) -> str:
        return self.where.rsplit(":", 1)[0]


@dataclass
class RepoData:
    nodes: list[Rec] = field(default_factory=list)
    edges: list[Rec] = field(default_factory=list)
    coverage: list[Rec] = field(default_factory=list)  # factor_coverage records; not graph nodes
    load_errors: list[str] = field(default_factory=list)

    def of(self, node_type: str) -> list[Rec]:
        return [r for r in self.nodes if r.data.get("node_type") == node_type]


def _add_file(out: RepoData, path: Path, entity=None, quarter=None, single=False, into=None):
    try:
        rows = [(1, read_json(path))] if single else read_jsonl(path)
    except (ValueError, Exception) as exc:  # noqa: BLE001 - surface any parse failure with location
        out.load_errors.append(str(exc) if isinstance(exc, ValueError) else f"{rel(path)}: {exc}")
        return
    for line, rec in rows:
        if rec is None:
            continue
        r = Rec(rec, f"{rel(path)}:{line}", entity, quarter)
        target = into if into is not None else out.edges if "edge_type" in rec else out.nodes
        target.append(r)


def load(root: Path = DATA_ROOT) -> RepoData:
    out = RepoData()
    reg = root / "registry"
    # entities.jsonl: external CorporateEntity only; ecosystem.jsonl: shared non-company nodes
    for name in ("factors.jsonl", "entities.jsonl", "ecosystem.jsonl", "universe.jsonl"):
        _add_file(out, reg / name)
    for p in sorted((reg / "outlook").glob("*.jsonl")) if (reg / "outlook").exists() else []:
        _add_file(out, p, quarter=p.stem)
    _add_file(out, root / "sources" / "sources.jsonl")

    for cdir in company_dirs():
        eid = cdir.name
        if (cdir / "entity.json").exists():
            _add_file(out, cdir / "entity.json", entity=eid, single=True)
        _add_file(out, cdir / "nodes.jsonl", entity=eid)   # nodes owned by this company (plants, mines, segments)
        _add_file(out, cdir / "edges.jsonl", entity=eid)
        _add_file(out, cdir / "financials.jsonl", entity=eid)
        qroot = cdir / "quarters"
        if qroot.exists():
            for qdir in sorted(p for p in qroot.iterdir() if p.is_dir()):
                for name in ("factor_sensitivities.jsonl", "factor_outlook.jsonl", "actuals.jsonl"):
                    _add_file(out, qdir / name, entity=eid, quarter=qdir.name)
                _add_file(out, qdir / "coverage.jsonl", entity=eid, quarter=qdir.name, into=out.coverage)
    return out

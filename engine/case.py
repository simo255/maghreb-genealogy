"""A private case is a versioned SQLite snapshot journal. One coordinator writes."""

import contextlib
import datetime as dt
import hashlib
import json
import re
import sqlite3
from pathlib import Path

from .language import norm, region, variants
from .treekit import check, model
from .treekit.dates import parse_date


READING_STATUSES = ("scan-verified", "ocr", "inventory", "hypothesis", "failed")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def empty(code="ma"):
    region(code)
    return dict(
        region=code,
        people={},
        links={},
        documents={},
        log={},
        questions=[],
        reviews=[],
        findings=[],
        warnings=[],
        root="",
        pauses={},
        history=[],
    )


class Journal(dict):
    def checkpoint(self):
        self.flush()


@contextlib.contextmanager
def transaction(folder, action):
    folder = Path(folder).resolve()
    if Path(__file__).resolve().parents[1] in [folder, *folder.parents]:
        raise ValueError("Use a private case directory outside the code checkout")
    if any((p / ".git").exists() for p in [folder, *folder.parents]):
        raise ValueError("Case storage inside a git worktree refused")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "case.sqlite3", timeout=1)
    try:
        db.execute(
            "CREATE TABLE IF NOT EXISTS snapshots(id INTEGER PRIMARY KEY, stamp TEXT, action TEXT, data TEXT)"
        )
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            "SELECT data FROM snapshots ORDER BY id DESC LIMIT 1"
        ).fetchone()
        state = Journal(json.loads(row[0]) if row else empty())
        previous = row[0] if row else None

        def flush():
            nonlocal previous
            data = json.dumps(state, ensure_ascii=False)
            if data != previous:
                db.execute(
                    "INSERT INTO snapshots(stamp,action,data) VALUES (?,?,?)",
                    (dt.datetime.now(dt.timezone.utc).isoformat(), action, data),
                )
                db.commit()
                db.execute("BEGIN IMMEDIATE")
                if (
                    db.execute(
                        "SELECT data FROM snapshots ORDER BY id DESC LIMIT 1"
                    ).fetchone()[0]
                    != data
                ):
                    raise RuntimeError("Concurrent edit. Reload the case.")
                previous = data

        state.flush = flush
        yield state
        flush()
    finally:
        db.close()


def required(entry, *keys):
    for key in keys:
        if not isinstance(entry.get(key), str) or not entry[key].strip():
            raise ValueError(f"Missing text for {key}")


def add_person(s, p):
    required(p, "id", "name")
    key = p["id"]
    if (
        not norm(p["name"])
        or not re.fullmatch("[A-Za-z0-9_-]{1,60}", key)
        or key in s["people"]
    ):
        raise ValueError(f"Invalid or duplicate person {key}")
    p = dict(p, normalized=norm(p["name"]), events=list(p.get("events", [])))
    p.setdefault("events", [])
    for e in p["events"]:
        required(e, "kind")
    if p.get("birth") and not any(
        e["kind"] == "birth" and e.get("date") == p["birth"] for e in p["events"]
    ):
        p["events"].append(
            dict(kind="birth", date=p["birth"], place=p.get("place", ""))
        )
    first = next((e for e in p["events"] if e["kind"] == "birth"), {})
    p.setdefault("birth", first.get("date", ""))
    p.setdefault("place", first.get("place", ""))
    s["people"][key] = p
    s["root"] = s["root"] or key


def ingest(s, batch):
    if "region" in batch:
        region(batch["region"])
        s["region"] = batch["region"]
    for p in batch.get("people", []):
        add_person(s, p)
    for event in batch.get("events", []):
        required(event, "person", "kind")
        person = s["people"][event["person"]]
        person["events"].append(event)
        if event["kind"] == "birth":
            person["birth"] = person.get("birth") or event.get("date", "")
            person["place"] = person.get("place") or event.get("place", "")
    for alias in batch.get("aliases", []):
        required(alias, "person", "name", "source")
        person = s["people"][alias["person"]]
        person.setdefault("aliases", []).append(alias["name"])
        person.setdefault("alias_sources", []).append(alias)
    for d in batch.get("distinctions", []):
        required(d, "first", "second", "reviewer", "reason", "source", "locator")
        pair = [d["first"], d["second"]]
        if pair[0] == pair[1]:
            raise ValueError("Cannot distinguish a person from themselves")
        fingerprint = digest(
            json.dumps([s["people"][i] for i in sorted(pair)], sort_keys=True).encode()
        )
        s.setdefault("distinctions", []).append(dict(d, fingerprint=fingerprint))
    for link in batch.get("links", []):
        required(link, "child", "parent", "role")
        c, p, r = link["child"], link["parent"], link["role"]
        if (
            c not in s["people"]
            or p not in s["people"]
            or r not in ("mother", "father", "parent")
        ):
            raise ValueError("Unknown person or parent role")
        key = c + ">" + p
        if key in s["links"]:
            raise ValueError(f"Duplicate link {key}")
        s["links"][key] = dict(
            child=c,
            parent=p,
            role=r,
            kind=link.get("kind", "unknown"),
            basis=link.get("basis", "hypothesis"),
            evidence=[],
        )
    for e in batch.get("evidence", []):
        required(e, "link", "source", "locator", "quote", "origin", "kind", "position")
        if e["position"] not in ("supports", "opposes", "context"):
            raise ValueError("Invalid position")
        if (
            e.get("reading_status") is not None
            and e["reading_status"] not in READING_STATUSES
        ):
            raise ValueError(
                f"Invalid reading_status; expected one of {', '.join(READING_STATUSES)}"
            )
        if "document" in e:
            doc = s["documents"][e["document"]]
            if e["quote"] not in doc["text"]:
                raise ValueError("Quotation absent from stored transcript")
        s["links"][e["link"]]["evidence"].append(e)
    s["questions"].extend(batch.get("questions", []))
    assess(s)


def as_tree(s):
    people = {}
    for key, p in s["people"].items():
        events = [
            model.Event(e["kind"], parse_date(e.get("date", "")), e.get("place"))
            for e in p["events"]
        ]
        people[key] = model.Person(key, p["name"], events=events)
    for link in s["links"].values():
        people[link["child"]].parents.append(
            model.ParentLink(link["child"], link["parent"], link["role"], link["kind"])
        )
        people[link["parent"]].children.append(link["child"])
    return model.Tree(people, root=s["root"])


def groups(evidence):
    """Collapse connected chains, including a mirror that bridges two labels."""
    pools = []
    for e in evidence:
        keys = {"src:" + norm(e["source"]), "quote:" + norm(e["quote"])}
        for origin in [e["origin"], *e.get("derived_from", [])]:
            keys.add("root:" + norm(origin))
        if e.get("document"):
            keys.add("file:" + e["document"])
        for other in pools.copy():
            if keys & other:
                keys |= other
                pools.remove(other)
        pools.append(keys)
    return len(pools)


def named_statement(e, child, parent):
    """A supporting excerpt must name both parties and contain a relationship term."""
    q = " " + norm(e["quote"]) + " "

    def mentions(person):
        return {
            norm(a)
            for a in [person["name"], *person.get("aliases", [])]
            if norm(a) and " " + norm(a) + " " in q
        }

    if not any(a != b for a in mentions(child) for b in mentions(parent)):
        return False
    return bool(
        re.search(
            r"\b(?:ابن|بن|بنت|ولد|والد|والدة|ابوه|امه|ابنة|فروع|fils|fille|pere|mere|"
            r"hijo|hija|padre|madre|father|mother|son|daughter|בן|בת|ⵓ|ⵓⵍⵜ)\b",
            q,
        )
    )


def assess(s):
    tree = as_tree(s)
    problems = check.problems(tree)
    if any(x.code == "cycle" for x in problems):
        raise ValueError("Circular ancestry refused")
    issues = {k: set() for k in tree.people}
    pack = region(s["region"])
    names = {}
    for key, p in s["people"].items():
        for name in [p["name"], *p.get("aliases", [])]:
            for v in variants(name, pack):
                if norm(v):
                    names.setdefault(norm(v), set()).add(key)
        for kind in ("birth", "death"):
            spans = [
                e.date for e in tree.people[key].events if e.kind == kind and e.date
            ]
            if any(
                a.latest and b.earliest and a.latest < b.earliest
                for a in spans
                for b in spans
            ):
                issues[key].add("conflicting " + kind + " dates")
    for subset in names.values():
        if len(subset) > 1:
            for k in subset:
                for other in subset - {k}:
                    fingerprint = digest(
                        json.dumps(
                            [s["people"][i] for i in sorted([k, other])], sort_keys=True
                        ).encode()
                    )
                    if not any(
                        d["fingerprint"] == fingerprint
                        for d in s.get("distinctions", [])
                    ):
                        issues[k].add("namesake " + other)
    for x in problems:
        for k in x.people:
            issues[k].add(x.code)
    s["issues"] = {k: sorted(v) for k, v in issues.items() if v}
    for key, link in s["links"].items():
        c, p = link["child"], link["parent"]
        flags = issues[c] | issues[p]
        if any(
            o is not link
            and o["child"] == c
            and o["role"] == link["role"] != "parent"
            and (o["kind"] == link["kind"] or "unknown" in (o["kind"], link["kind"]))
            for o in s["links"].values()
        ):
            flags.add("competing parent")
        if any(e["position"] == "opposes" for e in link["evidence"]):
            flags.add("contrary record")
        if any(
            e["position"] == "supports"
            and e.get("explicit") is True
            and e.get("kind") in ("original", "certified", "register")
            and not named_statement(e, s["people"][c], s["people"][p])
            for e in link["evidence"]
        ):
            flags.add("check names and kinship wording")
        if any(
            e["position"] == "supports"
            and e.get("explicit") is True
            and e.get("inspected") is True
            and e.get("reading_status") not in (None, "scan-verified")
            for e in link["evidence"]
        ):
            flags.add("reading not scan-verified")
        direct = [
            e
            for e in link["evidence"]
            if e["position"] == "supports"
            and e["kind"] in ("original", "certified", "register")
            and e.get("explicit") is True
            and e.get("inspected") is True
            and e.get("reading_status") in (None, "scan-verified")
            and named_statement(e, s["people"][c], s["people"][p])
            and all(
                norm(e[x]) not in ("", "unknown", "unverified", "n a", "none", "?")
                for x in ("origin", "source", "locator", "quote")
            )
            and all(
                str(e.get(k, "")).strip()
                for k in ("informant", "identity", "provenance")
            )
        ]
        link["chains"] = groups(direct)
        link["flags"] = sorted(flags)
        link["status"] = (
            "disputed"
            if flags
            else "review"
            if link["chains"] >= 2
            else "single-source"
            if direct
            else "unverified"
        )
        basis = [
            s["people"][c],
            s["people"][p],
            link["evidence"],
            link["flags"],
            link["role"],
            link["kind"],
            [
                d
                for d in s.get("distinctions", [])
                if {d["first"], d["second"]} & {c, p}
            ],
        ]
        link["revision"] = digest(json.dumps(basis, sort_keys=True).encode())
        if link["status"] == "review" and any(
            r["link"] == key and r["revision"] == link["revision"] for r in s["reviews"]
        ):
            link["status"] = "accepted"


def approve(s, key, report):
    assess(s)
    link = s["links"][key]
    if link["status"] != "review":
        raise ValueError(
            "Requires two independent inspected chains and no open conflicts"
        )
    required(
        report,
        "reviewer",
        "scope",
        "correlation",
        "independence",
        "countercase",
        "conclusion",
    )
    s["reviews"].append(dict(report, link=key, revision=link["revision"]))
    assess(s)


def save_document(s, folder, path, text, method):
    path = Path(path)
    data = path.read_bytes()
    key = digest(data)
    target = Path(folder) / "documents" / key
    target.parent.mkdir(exist_ok=True)
    if not target.exists():
        target.write_bytes(data)
    if digest(target.read_bytes()) != key:
        raise ValueError("Corrupt document copy")
    if key in s["documents"] and text != s["documents"][key]["text"]:
        raise ValueError(
            "Transcript differs. Add a separate transcription and cite its origin."
        )
    s["documents"][key] = dict(name=path.name, text=text, method=method)
    return key

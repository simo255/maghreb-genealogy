"""Private exports. GEDCOM is an exchange view, never the proof journal."""

import json
import re
from html import escape
from pathlib import Path

from .case import assess, ingest, save_document
from .language import jurisdiction, place, region
from .research import brief
from .treekit import model
from .treekit.dates import parse_date


def import_ged(s, folder, path):
    tree = model.load(path)
    key = save_document(s, folder, path, "", "GEDCOM")
    batch = dict(people=[], links=[])
    for k, p in tree.people.items():
        events = [
            dict(
                kind=e.kind,
                date=e.date.raw if e.date else "",
                place=e.place or "",
                sources=e.sources,
            )
            for e in p.events
        ]
        first = next((e for e in events if e["kind"] == "birth"), {})
        batch["people"].append(
            dict(
                id=k,
                name=p.name,
                events=events,
                place=first.get("place", ""),
                aliases=p.aliases,
                imported=key,
            )
        )
        for link in p.parents:
            batch["links"].append(
                dict(
                    child=k,
                    parent=link.parent,
                    role=link.role,
                    kind=link.kind,
                    basis={"GEDCOM": key, "sources": link.sources},
                )
            )
    s["warnings"].extend(tree.warnings)
    if tree.rejected:
        s["warnings"].append("Disproven links excluded: " + str(tree.rejected))
    if not s["root"]:
        s["root"] = tree.root
    ingest(s, batch)


def ged(s, all_links=False):
    def clean(value):
        return " ".join(str(value).split()).replace("@", "@@")[:190]

    rows = [
        "0 HEAD",
        "1 SOUR MAGHREB",
        "1 SUBM @SUB@",
        "1 GEDC",
        "2 VERS 5.5.1",
        "2 FORM LINEAGE-LINKED",
        "1 CHAR UTF-8",
        "0 @SUB@ SUBM",
        "1 NAME Local Researcher",
    ]
    ids = {k: f"@I{i}@" for i, k in enumerate(s["people"], 1)}
    links = [
        link
        for link in s["links"].values()
        if (link["status"] == "accepted" or all_links)
        and link["role"] != "parent"
        and link["kind"] in ("unknown", "birth", "adopted", "foster")
    ]
    for k, p in s["people"].items():
        rows.extend([f"0 {ids[k]} INDI", "1 NAME " + clean(p["name"])])
        for e in p["events"]:
            tag = {
                "birth": "BIRT",
                "death": "DEAT",
                "burial": "BURI",
                "residence": "RESI",
            }.get(e["kind"])
            if not tag:
                continue
            rows.append("1 " + tag)
            if e.get("date"):
                value = clean(e["date"])
                span = parse_date(value)
                if re.fullmatch(r"\d{4}-\d\d-\d\d", value) and span.earliest:
                    value = span.display.upper()
                rows.append("2 DATE " + value)
            if e.get("place"):
                rows.append("2 PLAC " + clean(e["place"]))
        for i, link in enumerate(links, 1):
            if link["child"] == k:
                rows.append(f"1 FAMC @F{i}@")
                if link["kind"] != "unknown":
                    rows.append("2 PEDI " + link["kind"])
                if link["status"] != "accepted":
                    rows.append("2 STAT challenged")
            if link["parent"] == k:
                rows.append(f"1 FAMS @F{i}@")
    citations = []
    for i, link in enumerate(links, 1):
        tag = "HUSB" if link["role"] == "father" else "WIFE"
        rows.extend(
            [
                f"0 @F{i}@ FAM",
                f"1 {tag} " + ids[link["parent"]],
                "1 CHIL " + ids[link["child"]],
                "1 NOTE Research status " + link["status"],
            ]
        )
        for e in link["evidence"]:
            ref = f"@S{len(citations) + 1}@"
            rows.extend(
                [
                    "1 SOUR " + ref,
                    "2 PAGE " + clean(e["locator"]),
                    "2 NOTE " + clean(e["position"] + " / " + e["origin"]),
                ]
            )
            citations.append(["0 " + ref + " SOUR", "1 TITL " + clean(e["source"])])
    for source in citations:
        rows.extend(source)
    return "\n".join([*rows, "0 TRLR", ""])


def export(s, folder, all_links=False):
    assess(s)
    pack = region(s["region"])
    base = Path(folder) / "report"
    vault = base / "vault"
    vault.mkdir(parents=True, exist_ok=True)
    timeline = []
    index = ["# Private research", "", "An unverified step interrupts descent."]
    ids = {k: f"Person-{i:05}" for i, k in enumerate(s["people"], 1)}
    for k, p in s["people"].items():
        title = (
            escape(" ".join(p["name"].split()))
            .replace("[", "&#91;")
            .replace("]", "&#93;")
        )
        index.append(f"- [[{ids[k]}|{title}]]")
        profile = [f"# {title}", "", "[[Index]]", ""]
        for link in s["links"].values():
            if link["child"] == k:
                profile.append(
                    f"- {link['role']} [[{ids[link['parent']]}]] — {link['status']}"
                )
        for e in p["events"]:
            row = place(e.get("place", ""), pack)
            span = parse_date(e.get("date", ""))
            timeline.append(
                dict(
                    e,
                    person=k,
                    point=row[:3] if row else None,
                    year=span.earliest.year if span and span.earliest else None,
                    route=jurisdiction(e.get("place", ""), e.get("date", ""), pack),
                )
            )
        detail = json.dumps(brief(s, k), ensure_ascii=False, indent=2)
        profile.extend(["", "~~~json", detail.replace("~", r"\u007e"), "~~~"])
        (vault / (ids[k] + ".md")).write_text("\n".join(profile), "utf8")
    (vault / "Index.md").write_text("\n".join(index), "utf8")
    (base / "tree.ged").write_text(ged(s, all_links), "utf8")
    (base / "state.json").write_text(
        json.dumps(s, ensure_ascii=False, indent=2), "utf8"
    )
    data = dict(s, timeline=sorted(timeline, key=lambda x: x["year"] or 99999))
    del data["documents"]
    template = Path(__file__).with_name("viewer.html").read_text("utf8")
    if s["region"] == "ma":
        template = template.replace(
            "<!--COAST-->", Path(__file__).with_name("coast.svg").read_text("utf8")
        )
    (base / "index.html").write_text(
        template.replace("/*CASE*/", json.dumps(data).replace("<", r"\u003c")), "utf8"
    )
    return base

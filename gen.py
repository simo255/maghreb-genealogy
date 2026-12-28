"""Local-first Maghreb genealogy."""

import argparse
import json
import os
import sys
from pathlib import Path

from engine import access, calibrate, case, language, outputs, research


def read(path):
    return json.loads(Path(path).read_text("utf-8-sig"))


def _template(kind):
    if kind == "batch":
        return {
            "people": [
                {
                    "id": "P1",
                    "name": "Example Person",
                    "aliases": [],
                    "birth": "ABT 1930",
                    "place": "City",
                    "story": "",
                    "events": [{"kind": "birth", "date": "ABT 1930", "place": "City"}],
                }
            ],
            "links": [
                {
                    "child": "P1",
                    "parent": "F1",
                    "role": "father",
                    "kind": "unknown",
                    "basis": "oral",
                }
            ],
            "evidence": [
                {
                    "link": "P1>F1",
                    "source": "Repository, collection, call number",
                    "locator": "p. 1",
                    "quote": "Exact verbatim quote",
                    "origin": "original-declaration-id",
                    "kind": "register",
                    "reading_status": "scan-verified",
                    "position": "supports",
                }
            ],
            "questions": ["Which original record names both parents?"],
        }
    if kind == "register":
        return [
            {
                "child": "P1",
                "parent": "F1",
                "role": "father",
                "name": "Parent Name",
                "birth": "ABT 1900",
                "place": "City",
                "source": "Register title",
                "locator": "p. 1",
                "origin": "entry-id",
                "quote": "Child, son/daughter of Parent Name",
            }
        ]
    return {
        "reviewer": "Full name",
        "scope": "Exact sources, repositories and date ranges searched",
        "correlation": "How independent records agree on identity and lineage",
        "independence": "Why the evidence chains do not copy one another",
        "countercase": "Namesakes and competing hypotheses tested",
        "conclusion": "Reasoned conclusion and remaining gaps",
    }


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--case", type=Path, default=Path.home() / "MaghrebCases" / "default"
    )
    subs = p.add_subparsers(dest="action", required=True)
    init = subs.add_parser("init")
    init.add_argument("name")
    for field in ("birth", "place", "story", "father", "mother"):
        init.add_argument("--" + field, default="")
    init.add_argument("--region", default="ma")
    for cmd in ("add", "ged", "doc", "register"):
        sub = subs.add_parser(cmd)
        sub.add_argument("file", type=Path)
        if cmd == "doc":
            sub.add_argument("--ocr", action="store_true")
            sub.add_argument("--psm", type=int, choices=(3, 4, 6, 7, 11, 13), default=3)
            sub.add_argument("--langs", default="ara+fra+spa")
    review = subs.add_parser("approve")
    review.add_argument("link")
    review.add_argument("report")
    subs.add_parser("brief").add_argument("id", nargs="?")
    subs.add_parser("focus").add_argument("id")
    subs.add_parser("doctor")
    tmpl = subs.add_parser("template")
    tmpl.add_argument("kind", choices=["batch", "register", "review"], default="batch", nargs="?")
    subs.add_parser("retry").add_argument("archive", choices=[*sorted(access.PROVIDERS), "AI"])
    subs.add_parser("status")
    fan = subs.add_parser("network", help="Offline PDF evidence and association index")
    fan.add_argument("--rules", type=Path, help="Private JSON aliases and source metadata")
    fan.add_argument("--from-year", type=int, default=1)
    fan.add_argument("--to-year", type=int, default=9999)
    subs.add_parser("gramps-preview")
    subs.add_parser("export").add_argument("--include-unverified", action="store_true")
    subs.add_parser("hijri").add_argument("ymd", nargs=3, type=int)
    subs.add_parser("gregorian").add_argument("ymd", nargs=3, type=int)
    cal = subs.add_parser(
        "calibrate",
        help="Interpolate or extrapolate sequential register numbers/dates from dated anchors",
    )
    cal.add_argument("file", type=Path, help="JSON list of {date, number, note?} anchors")
    cal.add_argument("--date", help="Estimate entry number for YYYY-MM-DD")
    cal.add_argument("--number", type=float, help="Estimate date for entry number")
    nm = subs.add_parser("name")
    nm.add_argument("text")
    nm.add_argument("--region", default="ma")
    run = subs.add_parser("run")
    for key, default in [
        ("iterations", 12),
        ("parallel", 2),
        ("depth", 3),
        ("tokens", 0),
        ("seconds", 60),
        ("cost", 0),
    ]:
        run.add_argument("--" + key, type=type(default), default=default)
    run.add_argument("--local-ai", action="store_true")
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--archives", choices=sorted(access.PROVIDERS), nargs="+", default=[])
    run.add_argument(
        "--consent",
        nargs="+",
        default=[],
        help="IDs of deceased profiles approved for public name and place queries",
    )
    return p


def main(a):
    cmd = a.action
    if cmd == "doctor":
        return access.doctor()
    if cmd == "template":
        return _template(a.kind)
    if cmd == "hijri":
        return {"civil_window": language.hijri(*a.ymd)}
    if cmd == "gregorian":
        return {"tabular_hijri": language.gregorian(*a.ymd)}
    if cmd == "calibrate":
        anchors = read(a.file)
        if a.date:
            return calibrate.estimate_number(anchors, a.date)
        if a.number is not None:
            return calibrate.estimate_date(anchors, a.number)
        return calibrate.detect_jumps(anchors)
    if cmd == "name":
        return dict(
            original=a.text,
            region=a.region,
            variants=language.variants(a.text, language.region(a.region)),
            markers=language.structure(a.text),
            possible_nasab=language.nasab(a.text),
        )
    if cmd == "gramps-preview":
        return access.gramps()
    folder = a.case.expanduser().resolve()
    with case.transaction(folder, cmd) as s:
        if cmd == "network":
            from engine.network import export_network
            return export_network(s, folder, read(a.rules) if a.rules else {},
                                  a.from_year, a.to_year)
        if cmd == "init":
            if s["people"]:
                raise ValueError("Use a different case or add a batch")
            language.region(a.region)
            s["region"] = a.region
            case.add_person(
                s,
                dict(id="P1", name=a.name, birth=a.birth, place=a.place, story=a.story),
            )
            for role in ("father", "mother"):
                if getattr(a, role):
                    case.ingest(
                        s,
                        dict(
                            people=[dict(id=role, name=getattr(a, role))],
                            links=[
                                dict(child="P1", parent=role, role=role, basis="oral")
                            ],
                        ),
                    )
        elif cmd == "add":
            case.ingest(s, read(a.file))
        elif cmd == "ged":
            outputs.import_ged(s, folder, a.file)
        elif cmd == "register":
            rows = read(a.file)
            key = case.save_document(s, folder, a.file, "", "register")
            research.add_register(s, key, rows)
            return dict(register=key, rows=len(rows))
        elif cmd == "doc":
            text, method = access.extract(a.file, a.ocr, a.langs, a.psm)
            key = case.save_document(s, folder, a.file, text, method)
            return dict(
                document=key,
                method=method,
                characters=len(text),
                needs_ocr=not text.strip(),
            )
        elif cmd == "approve":
            case.approve(s, a.link, read(a.report))
        elif cmd == "focus":
            if a.id not in s["people"]:
                raise ValueError("Unknown ID")
            s["root"] = a.id
        elif cmd == "retry":
            s["pauses"].pop(a.archive, None)
            if a.archive == "AI":
                s["history"].extend(x for x in s["findings"] if x.get("error"))
                s["findings"] = [x for x in s["findings"] if not x.get("error")]
            for k, v in list(s["log"].items()):
                if v["provider"] == a.archive and v["outcome"] == "blocked":
                    s["history"].append(s["log"].pop(k))
        elif cmd == "run":
            if a.archives and not a.consent:
                raise ValueError("Specify --consent with authorized public search IDs")
            if not s["people"]:
                return research.intake(s, a.iterations)
            return research.run(
                s, **{k: v for k, v in vars(a).items() if k not in ("case", "action")}
            )
        elif cmd == "export":
            return str(outputs.export(s, folder, a.include_unverified))
        case.assess(s)
        if cmd == "brief":
            return research.brief(s, a.id or s["root"])
        return dict(
            case=str(folder),
            people=list(s["people"]),
            root=s["root"],
            documents=len(s["documents"]),
            links={
                k: [link["status"], link["chains"], link["flags"]]
                for k, link in s["links"].items()
            },
            searches=len(s["log"]),
            warnings=s["warnings"],
            issues=s["issues"],
            pauses=s["pauses"],
        )


def cli():
    if os.name == "posix":
        os.umask(0o077)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(main(parser().parse_args()), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, RuntimeError) as exc:
        sys.exit("Could not finish: " + str(exc))


if __name__ == "__main__":
    cli()

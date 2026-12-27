"""Offline, synthetic, deterministic checks. Run python -m tools.bench."""

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from engine import access, case, outputs, research
from engine.treekit import check, model


def bench():
    source = json.loads(Path("tests/synthetic.json").read_text("utf8"))

    def create():
        s = case.empty()
        case.ingest(s, json.loads(json.dumps(source)))
        return s

    def replay():
        s = create()
        s["documents"]["d"] = dict(
            method="text", text="Fatima Bennani, fille de Mohamed Bennani\nمحمد بناني"
        )
        with patch.object(access, "archive", side_effect=AssertionError):
            first = research.run(s)
            again = research.run(s)
        for t in s["log"].values():
            del t["stamp"]
        return s, first, again

    s, a, b = replay()
    print(
        "Replay equal without timestamps",
        s == replay()[0],
        "searches",
        a["searches"],
        "repeated",
        b["searches"],
    )
    print(
        "Citation fields complete",
        sum(
            all(e.get(k) for k in ["source", "locator", "origin", "quote"])
            for link in s["links"].values()
            for e in link["evidence"]
        ),
        "/ 2",
    )
    counts = []
    for field, value in [
        ("kind", "oral"),
        ("kind", "index"),
        ("kind", "AI"),
        ("kind", "surname"),
        ("explicit", False),
        ("inspected", False),
        ("origin", "declaration-A"),
        ("position", "opposes"),
        ("kind", "register"),
    ]:
        state = create()
        state["links"]["C>F"]["evidence"][1][field] = value
        case.assess(state)
        counts.append(state["links"]["C>F"]["status"] == "review")
    print(
        "Review eligibility accuracy",
        sum(x == y for x, y in zip(counts, [False] * 8 + [True])),
        "/ 9",
    )
    print("Unsupported stopped", counts[:8].count(False), "/ 8")
    with TemporaryDirectory() as d:
        path = Path(d) / "test.ged"
        path.write_text(outputs.ged(s, True), "utf8")
        tree = model.load(path)
        print(
            "Autoresearch reader profiles",
            len(tree.people),
            "links",
            sum(len(p.parents) for p in tree.people.values()),
        )
        print("Autoresearch problem codes", [x.code for x in check.problems(tree)])
        for left, right in [("1900", "1940"), ("1875", "1920")]:
            path.write_text(
                outputs.ged(s, True).replace("DATE " + left, "DATE " + right), "utf8"
            )
            issues = check.problems(model.load(path))
            imported = case.empty()
            outputs.import_ged(imported, d, path)
            print(
                "Chronology screen",
                left,
                "upstream",
                [x.code for x in issues],
                "framework",
                imported["issues"],
            )
        if importlib.util.find_spec("gedcom"):
            from gedcom.parser import Parser

            parser = Parser()
            parser.parse_file(str(path), strict=True)
            print(
                "Independent GEDCOM parse",
                len(parser.get_root_child_elements()),
                "root elements",
            )
    if importlib.util.find_spec("tiktoken"):
        import tiktoken

        enc = tiktoken.get_encoding("o200k_base")
        for pattern in [
            "auto*/.claude/skills/*/SKILL.md",
            "ex*/SKILL.md",
            "family-tree-research/SKILL.md",
            "Open*/skills/gra/SKILL.md",
            "treepilot/README.md",
            "genealogy-agent-skills/arab*/SKILL.md",
            "genealogy-agent-skills/seph*/SKILL.md",
            "genealogy-research/SKILL.md",
            "family-tree-skill/skills/*/SKILL.md",
        ]:
            for p in Path(".audit").glob(pattern):
                print(p, len(enc.encode(p.read_text("utf8"))))
        for p in [Path("AGENTS.md"), Path("CLAUDE.md")]:
            if p.exists():
                print(p, len(enc.encode(p.read_text("utf8"))))
        print(
            "Synthetic C brief",
            len(
                enc.encode(
                    json.dumps(research.brief(s, "C"), indent=2, ensure_ascii=False)
                )
            ),
        )


if __name__ == "__main__":
    bench()

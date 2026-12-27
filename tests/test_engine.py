import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from engine import access, case, outputs, research
from engine import language as lang


def fixture():
    s = case.empty()
    case.ingest(
        s, json.loads(Path(__file__).with_name("synthetic.json").read_text("utf8"))
    )
    return s


def review(s):
    case.approve(
        s,
        "C>F",
        dict(
            reviewer="Synthetic",
            scope="A and B surveyed",
            correlation="names and household match",
            independence="distinct witnesses",
            countercase="no alternate in synthetic census",
            conclusion="synthetic link",
        ),
    )


def row(c, p, name):
    return dict(
        child=c,
        parent=p,
        name=name,
        role="father",
        locator="p. 1",
        source="test",
        quote="child of",
        origin="A",
    )


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.s = fixture()
        self.l = self.s["links"]["C>F"]

    def test_names(self):
        pack = lang.region("ma")
        self.assertIn("محمد بناني", lang.variants("Mohamed Bennani", pack))
        self.assertIn("Mohamed Bennani", lang.variants("محمد بناني", pack))
        self.assertIn("Benani", lang.variants("بناني", pack))
        self.assertEqual(lang.transliterate("ⴰⴳⴰⴷⵉⵔ"), "agadir")
        self.assertEqual(lang.norm("مُحَمَّد"), "محمد")
        self.assertEqual(len(lang.structure("أبو علي بن أحمد الفاسي")), 3)

    def test_geography(self):
        b = research.brief(self.s, "C")
        self.assertIn("Essaouira", b["places"])
        self.assertIn(
            "Spanish northern zone",
            lang.jurisdiction("Tetuán", "1920", lang.region("ma")),
        )
        self.assertNotIn("he", b["queries"])

    def test_calendar(self):
        self.assertEqual(lang.hijri(1445, 1, 1)[1], "2023-07-19")
        self.assertEqual(lang.hijri(1, 1, 1)[1], "0622-07-19")
        with self.assertRaises(ValueError):
            lang.hijri(1445, 2, 30)

    def test_approval(self):
        self.assertEqual(self.l["status"], "review")
        review(self.s)
        self.assertEqual(self.l["status"], "accepted")
        case.ingest(
            self.s, dict(evidence=[dict(self.l["evidence"][0], position="opposes")])
        )
        self.assertEqual(self.l["status"], "disputed")

    def test_copies(self):
        for attr in ["origin", "quote", "source", "document"]:
            s = fixture()
            a, b = s["links"]["C>F"]["evidence"]
            b[attr] = a.get(attr, "same")
            a[attr] = b[attr]
            case.assess(s)
            self.assertEqual(s["links"]["C>F"]["chains"], 1)
        self.l["evidence"][1]["derived_from"] = ["declaration-A"]
        with self.assertRaises(ValueError):
            review(self.s)

    def test_unsupported(self):
        for kind in ["oral", "surname", "proximity", "AI", "index", "transcription"]:
            for e in self.l["evidence"]:
                e["kind"] = kind
            with self.assertRaises(ValueError):
                review(self.s)
            self.assertEqual(self.l["status"], "unverified")

    def test_bare_names_and_place(self):
        for e in self.l["evidence"]:
            e["quote"] = "Fatima Bennani, Mohamed Bennani, Mogador " + e["locator"]
        with self.assertRaises(ValueError):
            review(self.s)
        self.assertEqual(self.l["chains"], 0)

    def test_reverse_calendar(self):
        for year in range(1400, 1430):
            for month in range(1, 13):
                day = lang.hijri(year, month, 1)[1]
                self.assertEqual(
                    lang.gregorian(*map(int, day.split("-"))), (year, month, 1)
                )

    def test_nasab(self):
        self.assertEqual(lang.nasab("علي بن عبد الله بن يوسف")[1]["phrase"], "عبد الله")

    def test_homonym(self):
        case.ingest(self.s, dict(people=[dict(id="X", name="Mohamed Bennani")]))
        self.assertEqual(self.l["status"], "disputed")
        self.assertIn("namesake X", self.l["flags"])
        case.ingest(
            self.s,
            dict(
                distinctions=[
                    dict(
                        first="X",
                        second="F",
                        reviewer="Tester",
                        reason="Different households and parents",
                        source="Synthetic census",
                        locator="p 14",
                    )
                ]
            ),
        )
        self.assertEqual(self.l["status"], "review")
        case.ingest(self.s, dict(events=[dict(person="X", kind="death", date="1931")]))
        self.assertEqual(self.l["status"], "disputed")

    def test_date_conflict(self):
        case.ingest(self.s, dict(events=[dict(person="F", kind="birth", date="1940")]))
        self.assertIn("conflicting birth dates", self.l["flags"])

    def test_cycle(self):
        with self.assertRaisesRegex(ValueError, "Circular"):
            case.ingest(
                self.s, dict(links=[dict(child="G", parent="C", role="father")])
            )

    def test_gedcom(self):
        self.assertNotIn(" FAM\n", outputs.ged(self.s))
        review(self.s)
        text = outputs.ged(self.s)
        self.assertEqual(text.count(" FAM\n"), 1)
        path = self.folder / "test.ged"
        path.write_text(text, "utf8")
        target = case.empty()
        outputs.import_ged(target, self.folder, path)
        self.assertEqual(target["people"]["I1"]["name"], "فاطمة بناني")
        link = target["links"]["I1>I2"]
        self.assertEqual(link["status"], "unverified")
        self.assertEqual(len(link["basis"]["sources"]), 2)

    def test_exports(self):
        self.s["people"]["F"]["story"] = "</script><script>alert(1)</script>"
        out = outputs.export(self.s, self.folder)
        self.assertTrue((out / "vault/Index.md").exists())
        self.assertEqual((out / "index.html").read_text("utf8").count("</script>"), 1)
        self.assertEqual(json.loads((out / "state.json").read_text("utf8")), self.s)

    def test_resume(self):
        with case.transaction(self.folder, "seed") as s:
            s.update(self.s)
            s["documents"]["doc"] = dict(method="text", text="Fatima Bennani")
            research.run(s, iterations=1)
        with self.assertRaises(ValueError):
            with case.transaction(self.folder, "bad") as s:
                case.ingest(s, dict(links=[dict(child="C", parent="C", role="mother")]))
        with case.transaction(self.folder, "resume") as s:
            self.assertEqual(len(s["log"]), 1)
            self.assertEqual(research.run(s)["searches"], 3)
            self.assertEqual(research.run(s)["searches"], 0)
            self.assertEqual(sum(t["outcome"] == "leads" for t in s["log"].values()), 1)

    def test_checkpoint(self):
        with self.assertRaises(RuntimeError):
            with case.transaction(self.folder, "test") as s:
                s.update(self.s)
                s["documents"]["doc"] = dict(method="text", text="x")
                research.run(s, iterations=1)
                raise RuntimeError()
        with case.transaction(self.folder, "resume") as s:
            self.assertEqual(len(s["log"]), 1)

    def test_parallel(self):
        self.s["documents"]["doc"] = dict(method="text", text="Fatima Bennani")
        barrier = threading.Barrier(2, timeout=4)
        original = research.scan

        def worker(t, s, d):
            barrier.wait()
            return original(t, s, d)

        with patch.object(research, "scan", worker):
            research.run(self.s, iterations=2, parallel=2)
        self.assertEqual(len(self.s["log"]), 2)
        self.assertEqual(len({x["person"] for x in self.s["log"].values()}), 2)

    def test_register(self):
        s = case.empty()
        case.add_person(s, dict(id="a", name="Root"))
        research.add_register(
            s, "doc", [row("a", "b", "B"), row("b", "c", "C"), row("c", "a", "Root")]
        )
        research.run(s, depth=1)
        self.assertEqual(list(s["people"]), ["a", "b"])
        research.run(s, depth=4)
        self.assertEqual(list(s["links"]), ["a>b", "b>c"])
        self.assertIn("Circular", s["warnings"][0])
        self.assertEqual(s["links"]["b>c"]["status"], "unverified")

    def test_limits(self):
        s = self.s
        s["documents"]["doc"] = dict(method="text", text="x")
        self.assertEqual(research.run(s, seconds=0)["searches"], 0)
        self.assertEqual(research.run(s, depth=0)["searches"], 1)
        self.assertEqual(research.run(s, iterations=0)["searches"], 0)

    def test_network_pause(self):
        with patch.object(access, "archive", side_effect=TimeoutError) as api:
            research.run(self.s, archives=["ia"])
            api.assert_not_called()
            research.run(self.s, archives=["ia"], consent=["C"])
            self.assertEqual(api.call_count, 1)
            self.assertIn("ia", self.s["pauses"])
            self.assertEqual(next(iter(self.s["log"].values()))["outcome"], "blocked")

    def test_remote_formats(self):
        with patch.object(
            access,
            "fetch",
            return_value=b'{"response":{"docs":[{"identifier":"123"}]}}',
        ):
            self.assertIn("details/123", access.archive("ia", "q", 1)[0]["url"])
        with patch.object(
            access,
            "fetch",
            return_value=b"<s><numberOfRecords>1</numberOfRecords><recordData><title>A</title></recordData></s>",
        ):
            self.assertEqual(access.archive("gallica", "q", 1)[0]["title"], "A")
        with patch.object(access, "fetch", return_value=b"<error/>"):
            with self.assertRaises(ValueError):
                access.archive("gallica", "q", 1)

    def test_ai_budget(self):
        self.s["documents"]["doc"] = dict(method="text", text="Fatima Bennani")

        def llama(path, payload, deadline):
            if path == "tokenize":
                return dict(tokens=[1] * 40)
            return dict(content="unverified", tokens_predicted=8)

        with patch.object(research, "llama", llama):
            r = research.run(self.s, tokens=600, local_ai=True)
        self.assertEqual(
            {x["role"] for x in self.s["findings"]}, {"challenger", "investigator"}
        )
        self.assertLessEqual(r["tokens"], 600)
        self.assertEqual(self.l["status"], "review")

    def test_doc(self):
        f = self.folder / "text.txt"
        f.write_text("Tétouan", "utf8")
        key = case.save_document(self.s, self.folder, f, *access.extract(f))
        self.assertEqual((self.folder / "documents" / key).read_bytes(), f.read_bytes())
        with self.assertRaises(ValueError):
            case.ingest(
                self.s, dict(evidence=[dict(self.l["evidence"][0], document=key)])
            )

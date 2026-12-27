import copy
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from engine import case, network


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.state = case.empty()
        self.state["people"] = {"X": {"name": "Nora Testoun"}, "Y": {"name": "Nora Testoun"}}
        self.rules = {
            "names": {"Testoun": ["التجريبي"]},
            "places": {"Old Fort": ["Fort ancien"]},
            "towns": {"Old Fort": "Fès"},
            "associates": {"Model": []},
            "sources": {},
        }

    def document(self, key, text, origin="ledger", year=1900):
        self.state["documents"][key] = dict(name=key+".pdf", text=text, method="OCR")
        self.rules["sources"][key] = dict(origin=origin, year=year, category="test")

    def test_arabic_chain_and_place(self):
        self.document("a", "سليم بن عبد الله التجريبي Fort ancien")
        hit = network.analyze(self.state, self.rules)["hits"][0]
        self.assertEqual(hit["chain"][1]["marker"], "بن")
        self.assertIn("عبد الله", hit["chain"][1]["phrase"])
        self.assertIn("Local", hit["neighbors"][0]["route"][0])

    def test_no_cross_page_or_long_distance(self):
        self.document("a", "Testoun\fModel " + "other "*50 + "Testoun")
        self.assertFalse(network.analyze(self.state, self.rules)["edges"])

    def test_spellings_offsets_and_collision(self):
        self.document("a", "Test-\noun Nora, Testun et Testoun")
        hits = network.analyze(self.state, self.rules)["hits"]
        self.assertEqual(len(hits), 3)
        self.assertEqual(hits[0]["profiles"], ["X", "Y"])
        self.assertTrue(hits[1]["generated"])
        for h in hits:
            self.assertTrue(h["quote"][h["quote_offset"]:].startswith(h["literal"]))

    def test_same_origin_reprints_and_scope(self):
        self.document("outside", "Testoun Model", "later", 1990)
        self.document("first", "Testoun Model")
        self.document("copy", "Testoun  Model", "reprint")
        self.document("second", "Testoun associé Model")
        self.document("third", "Testoun Model journal", "paper")
        result = network.analyze(self.state, self.rules, 1850, 1975)
        edge = result["edges"][0]
        self.assertEqual(edge["origins"], 2)
        self.assertIn("association", edge["roles"])
        self.assertEqual(edge["hits"], [1, 3, 4])
        self.assertEqual(result["all_edges"][0]["hits"], [0, 3, 4])

    def test_address_and_limited_role_context(self):
        self.document("a", "avenue Nora Testoun, Model")
        data = network.analyze(self.state, self.rules)
        self.assertTrue(data["hits"][0]["address"])
        self.assertEqual(data["edges"], [])

    def test_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "example.pdf"
            p.write_bytes(b"fixture")
            k = case.save_document(self.state, tmp, p, "Testoun", "fixture")
            (Path(tmp)/"documents"/k).write_bytes(b"changed")
            with self.assertRaises(ValueError):
                network.export_network(self.state, tmp, {})

    def test_pages(self):
        self.document("a", "Testoun\f")
        self.rules["sources"]["a"]["pages"] = 1
        self.assertEqual(network.analyze(self.state, self.rules)["sources"][0]["pages"], 1)
        self.rules["sources"]["a"]["pages"] = 3
        with self.assertRaises(ValueError):
            network.analyze(self.state, self.rules)

    def test_observations_are_bound_to_original_text(self):
        self.document("a", "Testoun Model")
        note = dict(source="a", page=1, offset=0, label="Testoun", literal="Testoun",
                    reading="Checked", limit="Two possible namesakes", position="opposes")
        self.rules["observations"] = [note]
        hit = network.analyze(self.state, self.rules)["hits"][0]
        self.assertEqual(hit["observation"]["position"], "opposes")
        note["position"] = "accepted"
        with self.assertRaises(ValueError):
            network.analyze(self.state, self.rules)
        note.update(position="context", offset=1)
        with self.assertRaises(ValueError):
            network.analyze(self.state, self.rules)

    def test_separate_rows_are_not_full_names(self):
        self.document("a", "Nora\nTestoun")
        self.assertEqual(network.analyze(self.state, self.rules)["hits"][0]["profiles"], [])

    def test_unknown_year_and_place_focus(self):
        self.document("a", "Fort ancien Model", year=None)
        self.rules["focus_places"] = ["Old Fort"]
        data = network.analyze(self.state, self.rules, 1900, 1920)
        self.assertFalse(data["edges"])
        self.assertEqual(data["all_edges"][0]["a"], "Old Fort")

    def test_export_does_not_change_state_or_execute_archival_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "example.pdf"
            p.write_bytes(b"fixture")
            text = "Testoun Model </script><script>throw 1</script>"
            case.save_document(self.state, tmp, p, text, "fixture")
            before = copy.deepcopy(self.state)
            result = network.export_network(self.state, tmp, self.rules)
            self.assertEqual(before, self.state)
            report = Path(result["report"])
            self.assertEqual(json.loads(report.with_suffix(".json").read_text("utf8"))["hits"][0]["label"], "Testoun")
            page = report.read_text("utf8")
            self.assertEqual(page.count("</script>"), 1)
            if shutil.which("node"):
                script = page.split("<script>")[1].split("</script>")[0]
                stub = """
                class Element {
                  constructor(){this.value=''; this.checked=false;this.items=[]}
                  append(...items){this.items.push(...items)}
                  replaceChildren(){this.items=[]}
                  setAttribute(){}
                }
                const elements={};
                const document={getElementById:key=>elements[key]??=new Element(),
                  createElement:()=>new Element(),createElementNS:()=>new Element()};
                document.getElementById('focus').value='Testoun';
                """
                check = """
                if(el('results').items.length!==1)throw Error('missing card');
                el('pairs').items[0].onclick();
                el('filter').value='absent';el('filter').oninput();
                if(el('results').items.length)throw Error('filter');
                el('reset').onclick();
                if(!el('results').items.length)throw Error('reset');
                """
                subprocess.run(["node", "-"], input=(stub+script+check).encode(), check=True)


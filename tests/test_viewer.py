import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from engine import case, outputs


class Viewer(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "optional Node runtime")
    def test_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = case.empty()
            case.ingest(s, json.loads(Path("tests/synthetic.json").read_text("utf8")))
            html = (outputs.export(s, tmp) / "index.html").read_text("utf8")
            script = html.split("<script>")[1].split("</script>")[0]
            stub = """
            class Element {
                constructor(){this.children=[];this.style={};this.value='2100'}
                append(x){this.children.push(x)}
                replaceChildren(){this.children=[]}
            }
            const nodes={}, document={getElementById:id=>nodes[id]??=new Element(),createElement:()=>new Element()};
            const assert=require('node:assert');
            """
            test = """
            assert.equal(nodes.focus.children.length,4);
            assert.equal(nodes.time.children.length,4);
            assert.equal(nodes.map.children.length,3);
            nodes.tree.children[1].children[0].children[0].onclick();
            assert(nodes.detail.children[2].textContent.includes('declaration-A'));
            nodes.year.value=1899;nodes.year.oninput();
            assert.equal(nodes.time.children.length,1);
            nodes.focus.value='F';nodes.focus.onchange();assert.equal(nodes.root.textContent,s.people.F.name);
            """
            subprocess.run(
                ["node", "-"], input=stub + script + test, encoding="utf8", check=True
            )

    @unittest.skipUnless(shutil.which("node"), "optional Node runtime")
    def test_complex_layout_and_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = case.empty()
            # 45-person stress case: N14 has 15 children (12 leaves + 3 active), N2 is married-in father of N0
            people = [
                {"id": f"N{i}", "name": f"Personne Synthétique {i}", "events": []}
                for i in range(45)
            ]
            people[0]["events"].append({"kind": "marriage", "partner": "N1", "date": "1950"})
            people[1]["events"].append({"kind": "marriage", "partner": "N0", "date": "1950"})
            people[17]["events"].append({"kind": "marriage", "partner": "N18", "date": "1948"})
            people[18]["events"].append({"kind": "marriage", "partner": "N17", "date": "1948"})
            links = [
                {"child": "N0", "parent": "N2", "role": "father", "basis": "oral"},
                {"child": "N1", "parent": "N14", "role": "father", "basis": "oral"},
                {"child": "N14", "parent": "N15", "role": "father", "basis": "oral"},
                {"child": "N17", "parent": "N14", "role": "father", "basis": "oral"},
                {"child": "N19", "parent": "N14", "role": "father", "basis": "oral"},
                {"child": "N20", "parent": "N17", "role": "father", "basis": "oral"},
                {"child": "N21", "parent": "N19", "role": "father", "basis": "oral"},
            ]
            # 12 additional leaf children under N14 (total = 15 children for N14!)
            for i in range(22, 34):
                links.append({"child": f"N{i}", "parent": "N14", "role": "father", "basis": "oral"})
            # Second connected branch (N35..N40)
            for i in range(36, 41):
                links.append({"child": f"N{i}", "parent": "N35", "role": "father", "basis": "oral"})
            case.ingest(s, {"people": people, "links": links})
            s["root"] = "N14"
            html = (outputs.export(s, tmp) / "index.html").read_text("utf8")
            script = html.split("<script>")[1].split("</script>")[0]
            stub = """
            class Element {
                constructor(){this.children=[];this.style={};this.value='2100';this.className=''}
                append(x){this.children.push(x)}
                replaceChildren(){this.children=[]}
            }
            const nodes={}, document={getElementById:id=>nodes[id]??=new Element(),createElement:()=>new Element()};
            const assert=require('node:assert');
            """
            test = """
            // Generation alignment
            assert.equal(lastLevels.N0, lastLevels.N1, 'Spouses N0 and N1 share a generation');
            assert.equal(lastLevels.N2, lastLevels.N0 - 1, 'Married-in parent N2 must sit directly 1 row above N0');
            assert.equal(lastLevels.N14, lastLevels.N1 - 1, 'N14 must sit directly 1 row above N1');
            assert.equal(lastLevels.N15, lastLevels.N14 - 1, 'N15 must sit directly 1 row above N14');

            // In-law horizontal proximity (NOT stranded 1,900px away!)
            assert(Math.abs(lastLayoutPos.N2.cx - lastLayoutPos.N0.cx) < 350, 'Married-in N2 must sit near N0, got dx=' + (lastLayoutPos.N2.cx - lastLayoutPos.N0.cx));

            // Zero bounding-box overlaps across ALL positioned cards
            const entries = Object.entries(lastLayoutPos);
            for (let i = 0; i < entries.length; i++) {
              for (let j = i + 1; j < entries.length; j++) {
                const [idA, a] = entries[i], [idB, b] = entries[j];
                const ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
                const oy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
                assert(!(ox > 1 && oy > 1), `Overlap between ${idA} and ${idB}: ${ox}x${oy}`);
              }
            }

            // Compact width check for 15-child branch (Branch 1)
            const b1 = allComps.comps[0].filter(id => lastLayoutPos[id]);
            const minX = Math.min(...b1.map(id => lastLayoutPos[id].x));
            const maxX = Math.max(...b1.map(id => lastLayoutPos[id].x + lastLayoutPos[id].w));
            assert((maxX - minX) < 2400, 'Branch 1 too wide: ' + (maxX - minX));

            // Immutable branch & sibling order across collapse/expand
            const branchHeaders = () => nodes.atlas.children.map(b => b.children[0].children[0].textContent);
            const headersBefore = branchHeaders();
            const siblingOrder = () => ['N1', 'N17', 'N19'].filter(id => lastLayoutPos[id]).sort((a,b) => lastLayoutPos[a].cx - lastLayoutPos[b].cx);
            const sibBefore = siblingOrder();
            state.collapsed.add('N17');
            drawAtlas();
            assert.deepEqual(branchHeaders(), headersBefore, 'Branch order must not change on collapse');
            assert.deepEqual(siblingOrder(), sibBefore, 'Sibling order must not change on collapse');
            state.collapsed.clear();
            drawAtlas();
            assert.deepEqual(branchHeaders(), headersBefore, 'Branch order must not change on expand');
            assert.deepEqual(siblingOrder(), sibBefore, 'Sibling order must not change on expand');

            // Tab persistence on selectPerson
            setActiveView('map');
            assert.equal(state.activeView, 'map');
            selectPerson('N14', {center: true});
            assert.equal(state.activeView, 'map', 'selectPerson must not reset activeView');
            assert.equal(nodes.root.textContent, s.people.N14.name);
            """
            subprocess.run(
                ["node", "-"], input=stub + script + test, encoding="utf8", check=True
            )
            demo_html = Path("docs/demo.html")
            if demo_html.exists():
                content = demo_html.read_text("utf8")
                self.assertIn("Synthetic demonstration", content)
                demo_script = content.split("<script>")[1].split("</script>")[0]
                count_js = stub + demo_script + "assert(Object.keys(s.people).length >= 40, 'Demo must have >= 40 people');"
                subprocess.run(["node", "-"], input=count_js, encoding="utf8", check=True)

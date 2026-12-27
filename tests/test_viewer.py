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

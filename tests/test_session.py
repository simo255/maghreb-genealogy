import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gen
from engine import case, research


class Session(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:

            def cli(*args):
                return gen.main(gen.parser().parse_args(["--case", folder, *args]))

            document = Path(folder) / "example.txt"
            document.write_text("Fatima Bennani, fille de Mohamed Bennani", "utf8")
            cli("doc", str(document))
            self.assertEqual(len(cli("run")["review"]), 1)
            cli("init", "Fatima Bennani", "--birth", "1930", "--place", "Mogador")
            self.assertEqual(cli("status")["documents"], 1)
            self.assertEqual(cli("run")["searches"], 1)
            self.assertEqual(cli("run")["searches"], 0)
            self.assertTrue((Path(cli("export")) / "index.html").exists())

    def test_no_git(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / ".git").mkdir()
            with (
                self.assertRaises(ValueError),
                case.transaction(Path(folder) / "x", "test"),
            ):
                self.fail("Must never open a case in git")

    def test_interrupted_provider(self):
        with tempfile.TemporaryDirectory() as folder:
            with (
                self.assertRaises(KeyboardInterrupt),
                case.transaction(folder, "run") as s,
            ):
                case.add_person(s, dict(id="p", name="example"))
                with patch.object(research, "scan", side_effect=KeyboardInterrupt):
                    research.run(s, archives=["ia"], consent=["p"], iterations=1)
            with case.transaction(folder, "resume") as s:
                self.assertEqual(s["pauses"]["ia"], "interrupted")
                self.assertEqual(
                    research.run(s, archives=["ia"], consent=["p"])["searches"], 0
                )

    def test_identical_queries(self):
        s = case.empty()
        case.ingest(
            s,
            dict(
                people=[dict(id=k, name="Example") for k in ("a", "b", "c")],
                links=[dict(child="a", parent=k, role="parent") for k in ("b", "c")],
            ),
        )
        s["documents"]["x"] = dict(method="text", text="Example")
        self.assertEqual(research.run(s)["searches"], 1)
        self.assertEqual(next(iter(s["log"].values()))["branches"], ["a", "b", "c"])

    def test_gramps_preview(self):
        with (
            patch.dict("os.environ", GRAMPS_TOKEN="synthetic"),
            patch.object(
                gen.access, "fetch", return_value=json.dumps([{"id": "I1"}]).encode()
            ) as f,
        ):
            self.assertEqual(gen.access.gramps(), [{"id": "I1"}])
            self.assertTrue(
                f.call_args.args[0].startswith("http://127.0.0.1:5555/api/people/")
            )

    def test_live_data_never_auto_accepted(self):
        s = case.empty()
        case.add_person(s, dict(id="P", name="Example"))
        with patch.object(
            gen.access,
            "archive",
            return_value=[dict(title="Example son of Sample", url="test")],
        ):
            research.run(s, archives=["ia"], consent=["P"], iterations=1)
        self.assertEqual(s["links"], {})

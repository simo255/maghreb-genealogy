import json
import time
import unittest
from pathlib import Path

import gen
from engine import access, case, research


class OpenSourceReusabilityTests(unittest.TestCase):
    def setUp(self):
        self.s = case.empty()
        case.ingest(self.s, json.loads(Path("tests/synthetic.json").read_text("utf8")))

    def test_dry_run_plans_without_logging(self):
        self.s["documents"]["doc1"] = dict(
            method="text", text="Header\n(Fatima Bennani), Fès.\nFooter"
        )
        plan = research.run(
            self.s,
            archives=["ia"],
            consent=["C"],
            iterations=5,
            dry_run=True,
        )
        self.assertTrue(plan["dry_run"])
        self.assertEqual(plan["planned"], len(plan["tasks"]))
        self.assertEqual(self.s["log"], {})
        self.assertIn("estimated_public_seconds", plan)

    def test_local_scan_ignores_punctuation_and_adds_context(self):
        self.s["documents"]["doc1"] = dict(
            method="text", text="Ligne avant\nActe (Fatima Bennani), Fès.\nLigne après"
        )
        res = research.scan(
            dict(
                person="C",
                provider="local",
                document="doc1",
                query=["fatima bennani"],
                code="x",
                score=1.0,
                questions=[],
                branches=["C"],
                generation=0,
            ),
            self.s,
            time.monotonic() + 5,
        )
        self.assertEqual(res["outcome"], "leads")
        self.assertEqual(len(res["hits"]), 1)
        self.assertIn("Ligne avant", res["hits"][0]["context"])
        self.assertIn("Ligne après", res["hits"][0]["context"])

    def test_providers_registry_and_doctor(self):
        self.assertIn("ia", access.PROVIDERS)
        self.assertIn("gallica", access.PROVIDERS)
        with self.assertRaises(ValueError):
            access.archive("unknown_provider", "test", 1)
        doc = access.doctor()
        self.assertIn("python", doc)
        self.assertIn("tools", doc)
        self.assertEqual(doc["providers"], sorted(access.PROVIDERS))

    def test_cli_templates_doctor_and_name_region(self):
        for kind in ("batch", "register", "review"):
            out = gen.main(gen.parser().parse_args(["template", kind]))
            self.assertTrue(out)
        doc = gen.main(gen.parser().parse_args(["doctor"]))
        self.assertIn("python_ok", doc)
        nm = gen.main(gen.parser().parse_args(["name", "Fatima Bennani", "--region", "ma"]))
        self.assertEqual(nm["region"], "ma")
        self.assertTrue(nm["variants"])

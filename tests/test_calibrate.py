import unittest

import gen
from engine import calibrate, case


class CalibrateAndReadingStatusTests(unittest.TestCase):
    def test_interpolate_and_extrapolate_number(self):
        anchors = [
            {"date": "1940-01-01", "number": 100, "note": "start"},
            {"date": "1941-01-01", "number": 220, "note": "end"},
        ]
        mid = calibrate.estimate_number(anchors, "1940-07-02")
        self.assertEqual(mid["mode"], "interpolation")
        self.assertAlmostEqual(mid["estimated_number"], 160.0, delta=1.5)
        ext = calibrate.estimate_number(anchors, "1942-01-01")
        self.assertEqual(ext["mode"], "extrapolation")
        self.assertGreater(ext["estimated_number"], 300)

    def test_estimate_date_and_exact_match(self):
        anchors = [
            {"date": "1950-01-01", "number": 1000},
            {"date": "1950-12-31", "number": 1120},
        ]
        ex = calibrate.estimate_date(anchors, 1000)
        self.assertEqual(ex["mode"], "exact")
        self.assertEqual(ex["estimated_date"], "1950-01-01")
        mid = calibrate.estimate_date(anchors, 1060)
        self.assertEqual(mid["mode"], "interpolation")
        self.assertTrue(mid["estimated_date"].startswith("1950-07"))

    def test_detect_jumps_flags_reset_and_spike(self):
        anchors = [
            {"date": "1948-01-01", "number": 100},
            {"date": "1949-01-01", "number": 200},
            {"date": "1950-01-01", "number": 300},
            {"date": "1951-01-01", "number": 2000},
        ]
        out = calibrate.detect_jumps(anchors)
        self.assertEqual(len(out["jumps"]), 1)
        self.assertIn("rate shift", out["jumps"][0]["reason"])

        non_mono = [
            {"date": "1950-01-01", "number": 500},
            {"date": "1951-01-01", "number": 100},
        ]
        self.assertIn("non-monotonic", calibrate.detect_jumps(non_mono)["jumps"][0]["reason"])

    def test_reading_status_gates_direct_evidence(self):
        s = case.empty()
        case.ingest(
            s,
            {
                "people": [
                    {"id": "C", "name": "Nora Test"},
                    {"id": "F", "name": "Karim Test"},
                ],
                "links": [{"child": "C", "parent": "F", "role": "father"}],
                "evidence": [
                    {
                        "link": "C>F",
                        "source": "Gazette A",
                        "locator": "p. 10",
                        "quote": "Nora Test, fille de Karim Test",
                        "origin": "act-1",
                        "kind": "register",
                        "position": "supports",
                        "explicit": True,
                        "inspected": True,
                        "informant": "officer",
                        "identity": "same household",
                        "provenance": "original office",
                        "reading_status": "ocr",
                    }
                ],
            },
        )
        link = s["links"]["C>F"]
        self.assertEqual(link["chains"], 0)
        self.assertIn("reading not scan-verified", link["flags"])

        # Reject invalid reading_status
        with self.assertRaises(ValueError):
            case.ingest(
                s,
                {
                    "evidence": [
                        {
                            "link": "C>F",
                            "source": "Gazette B",
                            "locator": "p. 11",
                            "quote": "Nora Test, fille de Karim Test",
                            "origin": "act-2",
                            "kind": "register",
                            "position": "supports",
                            "reading_status": "guessed",
                        }
                    ]
                },
            )

    def test_template_includes_reading_status(self):
        tpl = gen.main(gen.parser().parse_args(["template", "batch"]))
        self.assertEqual(tpl["evidence"][0]["reading_status"], "scan-verified")

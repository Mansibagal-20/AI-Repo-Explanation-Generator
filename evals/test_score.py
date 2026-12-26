"""Tests the scorer with made-up detector results and known answers: python test_score.py"""
import unittest

import score


def label(tech, detector_label, declared_in):
    return {"repo": "fake", "technology": tech, "detector_label": detector_label, "declared_in": declared_in}


def result(frameworks, manifests, package_managers=()):
    return {"frameworks": {f: ["x"] for f in frameworks}, "package_managers": list(package_managers),
            "has_docker": False, "manifests_found": manifests}


class ScorerTest(unittest.TestCase):
    def test_every_outcome(self):
        # Fixed results, not a real detector run, so fixing the detector cannot break this test.
        app = result(["React", "Vue.js"], ["package.json"], ["npm/yarn (Node.js)"])
        alone = result(["React", "Vue.js", "Flask", "PostgreSQL client"],
                       ["package.json", "requirements.txt"], ["npm/yarn (Node.js)", "pip (Python)"])
        rows = [
            label("React", "React", "package.json"),
            label("Flask", "Flask", "requirements.txt"),
            label("JWT", "JWT auth", "api/app.csproj"),
            label("Redis", "Redis", "requirements.txt"),
            label("Groq", "", "requirements.txt"),
        ]
        totals, outcomes = score.report(rows, {"fake": (app, alone)})
        self.assertEqual(dict(outcomes), {
            "found": 1, "filtered out": 1, "manifest not recognised": 1,
            "keyword did not match": 1, "no signature": 1})
        self.assertEqual(dict(totals["app"]), {"tp": 1, "fp": 2, "fn": 3})
        self.assertEqual(dict(totals["detector"]), {"tp": 2, "fp": 4, "fn": 2})


if __name__ == "__main__":
    unittest.main()

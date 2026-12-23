"""Check that the published measurements can be reproduced from the fixtures."""
import csv
import json
from pathlib import Path
import statistics
import unittest

from scripts.summarize import summarize

ROOT = Path(__file__).resolve().parents[1] / "benchmarks"


class EvidenceTests(unittest.TestCase):
    def test_recompute_all_network_metrics(self):
        paths = sorted((ROOT / "performance").glob("*/summary.json"))
        self.assertEqual({p.parent.name.split("-")[0] for p in paths}, {"direct", "overlay", "encrypted"})
        for path in paths:
            with self.subTest(run=path.parent.name):
                self.assertEqual(summarize(path.parent), json.loads(path.read_text()))

    def test_incident_recovery(self):
        with (ROOT / "monitoring" / "requests.csv").open() as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 1419)
        self.assertTrue(all(row["status"] == "200" for row in rows))
        latency = [float(row["latency_ms"]) for row in rows]
        slow = [i for i, ms in enumerate(latency) if ms > 400]
        phases = latency[:slow[0]], latency[slow[0]:slow[-1]+1], latency[slow[-1]+1:]
        self.assertEqual([len(p) for p in phases], [597, 235, 587])
        self.assertEqual([round(statistics.quantiles(p, n=100, method="inclusive")[94], 1)
                          for p in phases], [14.3, 517.6, 13.7])

import unittest
from reference_metrics import pacing_metrics

class ReferenceMetricsTests(unittest.TestCase):
    def test_pacing(self):
        result = pacing_metrics(10, [8, 2, 2, 3])
        self.assertEqual(result["shot_lengths"], [2, 1, 5, 2])
        self.assertEqual(result["median_shot_seconds"], 2)
        self.assertEqual(result["cuts_per_minute"], 18)
        self.assertEqual(pacing_metrics(5, [])["shot_count"], 1)

    def test_invalid(self):
        for cuts in ([0], [10], [-1], [float("nan")], [True]):
            with self.assertRaises(ValueError):
                pacing_metrics(10, cuts)
        with self.assertRaises(ValueError):
            pacing_metrics(0, [])

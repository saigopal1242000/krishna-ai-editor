import unittest
from audio_metrics import pcm_levels, energy_onsets

class AudioMetricsTests(unittest.TestCase):
    def test_levels(self):
        self.assertIsNone(pcm_levels([0, 0])["rms_dbfs"])
        self.assertAlmostEqual(pcm_levels([0.5, -0.5])["rms_dbfs"], -6.0206, places=4)
        self.assertEqual(pcm_levels([1, -1, 0, 0])["near_full_scale_fraction"], 0.5)
    def test_invalid(self):
        for samples in ([], [2], [float("nan")], [True]):
            with self.assertRaises(ValueError):
                pcm_levels(samples)

    def test_onsets(self):
        samples = [0.0]*16000
        for start in (3200, 11200):
            samples[start:start+320] = [0.5]*320
        self.assertEqual(energy_onsets(samples), [0.2, 0.7])
        self.assertEqual(energy_onsets([0.0]*16000), [])

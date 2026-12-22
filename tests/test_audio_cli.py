import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "krishna.py"

@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
class AudioCLITests(unittest.TestCase):
    def test_audio_levels(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "tone.wav"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=1", str(source)], check=True, timeout=30)
            original = source.read_bytes()
            report = json.loads(subprocess.check_output([sys.executable, str(CLI), "audio-levels", str(source), "--seconds", "1"], timeout=60))
            self.assertEqual(report["sample_rate"], 16000)
            self.assertEqual(report["sample_count"], 16000)
            self.assertGreater(report["peak_dbfs"], -30)
            self.assertLess(report["peak_dbfs"], -10)
            self.assertEqual(report["near_full_scale_fraction"], 0)
            self.assertEqual(source.read_bytes(), original)
            silent = Path(folder) / "silent.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=160x90:d=1", "-c:v", "libx264", str(silent)], check=True, timeout=30)
            result = subprocess.run([sys.executable, str(CLI), "audio-levels", str(silent)], capture_output=True, timeout=60)
            self.assertNotEqual(result.returncode, 0)

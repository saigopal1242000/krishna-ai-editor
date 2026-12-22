import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "krishna.py"

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg and FFprobe required")
class RenderTests(unittest.TestCase):
    def test_render_and_merge(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = [root / "red.mp4", root / "blue.mp4"]
            for source, color in zip(sources, ("red", "blue")):
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s=320x240:r=30:d=0.2", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(source)], check=True)
            originals = [p.read_bytes() for p in sources]
            preview = root / "preview.mp4"
            subprocess.run([sys.executable, str(CLI), "preview", str(sources[0]), str(preview), "--duration", "0.1"], check=True)
            for quality, width, height in [("1080p", 1920, 1080), ("2k", 2560, 1440), ("4k", 3840, 2160)]:
                with self.subTest(quality=quality):
                    output = root / (quality + ".mp4")
                    subprocess.run([sys.executable, str(CLI), "merge", str(output), *map(str, sources), "--resolution", quality, "--orientation", "portrait", "--fps", "25"], check=True)
                    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(output)]))
                    video = info["streams"][0]
                    self.assertEqual((video["width"], video["height"]), (height, width))
                    self.assertEqual(video["avg_frame_rate"], "25/1")
                    self.assertAlmostEqual(float(info["format"]["duration"]), 0.4, delta=0.08)
            self.assertEqual([p.read_bytes() for p in sources], originals)

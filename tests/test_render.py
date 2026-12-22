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

    def test_audio_and_mute(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tone, silent = root / "tone.mp4", root / "silent.mp4"
            base = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=320x240:r=30:d=1"]
            subprocess.run(base + ["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(tone)], check=True)
            subprocess.run(base + ["-c:v", "libx264", str(silent)], check=True)
            for mute in (False, True):
                output = root / ("muted.mp4" if mute else "audio.mp4")
                subprocess.run([sys.executable, str(CLI), "merge", str(output), str(tone), str(silent)] + (["--mute"] if mute else []), check=True)
                info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(output)]))
                audio = [s for s in info["streams"] if s["codec_type"] == "audio"]
                self.assertEqual(len(audio), 0 if mute else 1)
                self.assertAlmostEqual(float(info["format"]["duration"]), 2, delta=0.15)
                if not mute:
                    self.assertEqual(audio[0]["sample_rate"], "48000")
                    self.assertEqual(audio[0]["channels"], 2)
                    import array
                    pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(output), "-map", "0:a:0", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"])
                    samples = array.array("h", pcm)
                    if sys.byteorder != "little":
                        samples.byteswap()
                    self.assertGreater(max(abs(v) for v in samples[2000:6000]), 100)
                    self.assertLess(max(abs(v) for v in samples[11000:15000]), 100)

    def test_inspect_media(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "sample.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=320x240:r=30:d=1", "-c:v", "libx264", str(source)], check=True)
            original = source.read_bytes()
            report = json.loads(subprocess.check_output([sys.executable, str(CLI), "inspect", str(source)]))[0]
            self.assertEqual(report["video"]["width"], 320)
            self.assertEqual(report["video"]["height"], 240)
            self.assertEqual(report["video"]["avg_frame_rate"], "30/1")
            self.assertIsNone(report["audio"])
            self.assertAlmostEqual(float(report["duration"]), 1, delta=0.1)
            self.assertEqual(source.read_bytes(), original)

    def test_timeline_planning(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = [root / "a.mp4", root / "b.mp4"]
            for source in sources:
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=320x240:r=30:d=1", "-c:v", "libx264", str(source)], check=True)
            originals = [p.read_bytes() for p in sources]
            command = [sys.executable, str(CLI), "plan", *map(str, sources), "--shot-length", "0.75"]
            plan = json.loads(subprocess.check_output(command + ["--duration", "1.25"]))
            self.assertTrue(plan["complete"])
            self.assertAlmostEqual(plan["planned_duration"], 1.25)
            self.assertEqual([c["duration"] for c in plan["clips"]], [0.75, 0.5])
            self.assertEqual([c["timeline_start"] for c in plan["clips"]], [0, 0.75])
            incomplete = json.loads(subprocess.check_output(command + ["--duration", "3"]))
            self.assertFalse(incomplete["complete"])
            self.assertAlmostEqual(incomplete["planned_duration"], 1.5)
            self.assertEqual([p.read_bytes() for p in sources], originals)

    def test_scene_detection(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "scenes.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=320x240:r=25:d=1", "-f", "lavfi", "-i", "color=c=white:s=320x240:r=25:d=1", "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-c:v", "libx264", str(source)], check=True)
            original = source.read_bytes()
            report = json.loads(subprocess.check_output([sys.executable, str(CLI), "scenes", str(source)]))
            self.assertTrue(any(abs(t - 1) <= 0.08 for t in report["candidate_cuts_seconds"]))
            self.assertEqual(source.read_bytes(), original)
            invalid = subprocess.run([sys.executable, str(CLI), "scenes", str(source), "--threshold", "nan"], capture_output=True)
            self.assertNotEqual(invalid.returncode, 0)

    def test_technical_ranking(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            portrait, landscape = root / "portrait.mp4", root / "landscape.mp4"
            for source, size in [(portrait, "180x320"), (landscape, "320x180")]:
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c=blue:s={size}:r=25:d=1", "-c:v", "libx264", str(source)], check=True)
            originals = [p.read_bytes() for p in (portrait, landscape)]
            for orientation, expected in [("portrait", portrait), ("landscape", landscape)]:
                report = json.loads(subprocess.check_output([sys.executable, str(CLI), "rank", str(portrait), str(landscape), "--orientation", orientation]))
                self.assertEqual(Path(report["clips"][0]["source"]), expected.resolve())
                self.assertGreater(report["clips"][0]["score"], report["clips"][1]["score"])
                self.assertTrue(all(0 <= clip["score"] <= 100 for clip in report["clips"]))
            self.assertEqual([p.read_bytes() for p in (portrait, landscape)], originals)

    def test_automatic_preview(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = [root / "a.mp4", root / "b.mp4"]
            for source, color in zip(sources, ("red", "blue")):
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s=180x320:r=30:d=1", "-c:v", "libx264", str(source)], check=True)
            originals = [p.read_bytes() for p in sources]
            output = root / "V1.mp4"
            command = [sys.executable, str(CLI)]
            subprocess.run(command + ["auto-preview", str(output), *map(str, sources), "--duration", "1", "--shot-length", "0.5"], check=True)
            info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(output)]))
            video = next(s for s in info["streams"] if s["codec_type"] == "video")
            self.assertEqual((video["width"], video["height"]), (1080, 1920))
            self.assertAlmostEqual(float(info["format"]["duration"]), 1, delta=0.12)
            final = root / "final.mp4"
            rejected = subprocess.run(command + ["export", str(output), str(final)], capture_output=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertFalse(final.exists())
            self.assertEqual([p.read_bytes() for p in sources], originals)
            single = root / "single.mp4"
            subprocess.run(command + ["auto-preview", str(single), str(sources[0]), "--duration", "0.5"], check=True)
            self.assertTrue(single.is_file())
            insufficient = root / "insufficient.mp4"
            rejected = subprocess.run(command + ["auto-preview", str(insufficient), str(sources[0]), "--duration", "10"], capture_output=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertFalse(insufficient.exists())

    def test_quality_exposure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for color, key in [("black", "dark_fraction"), ("white", "bright_fraction")]:
                source = root / (color + ".mp4")
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s=320x180:r=25:d=2", "-c:v", "libx264", str(source)], check=True)
                original = source.read_bytes()
                report = json.loads(subprocess.check_output([sys.executable, str(CLI), "quality", str(source)]))
                self.assertTrue(report["samples"])
                for sample in report["samples"]:
                    self.assertGreater(sample[key], 0.95)
                    self.assertLess(sample["edge_variance"], 1)
                self.assertEqual(source.read_bytes(), original)

    def test_exposure_correction(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "dark.mp4"
            output = root / "graded.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=0x303030:s=320x180:r=25:d=2", "-c:v", "libx264", str(source)], check=True)
            original = source.read_bytes()
            cli = [sys.executable, str(CLI)]
            before = json.loads(subprocess.check_output(cli + ["quality", str(source)]))
            result = json.loads(subprocess.check_output(cli + ["grade", str(source), str(output)]))
            after = json.loads(subprocess.check_output(cli + ["quality", str(output)]))
            self.assertGreater(result["brightness"], 0)
            self.assertLessEqual(result["brightness"], 0.08)
            self.assertGreater(after["samples"][0]["mean_luma"], before["samples"][0]["mean_luma"])
            self.assertEqual(source.read_bytes(), original)
            self.assertNotEqual(subprocess.run(cli + ["export", str(output), str(root / "final.mp4")], capture_output=True).returncode, 0)
            self.assertNotEqual(subprocess.run(cli + ["grade", str(source), str(output)], capture_output=True).returncode, 0)

    def test_exposure_aware_ranking(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = [root / "black.mp4", root / "balanced.mp4"]
            for source, color in zip(sources, ("black", "0x808080")):
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s=320x180:r=25:d=2", "-c:v", "libx264", str(source)], check=True)
            originals = [p.read_bytes() for p in sources]
            report = json.loads(subprocess.check_output([sys.executable, str(CLI), "rank", *map(str, sources), "--orientation", "landscape", "--quality-aware"]))
            self.assertEqual(report["method"], "metadata-and-exposure-heuristic")
            self.assertEqual(Path(report["clips"][0]["source"]), sources[1].resolve())
            self.assertGreater(report["clips"][0]["exposure_score"], report["clips"][1]["exposure_score"])
            self.assertEqual([p.read_bytes() for p in sources], originals)

    def test_quality_aware_auto_preview(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sources = [root / "dark.mp4", root / "balanced.mp4"]
            for source, color in zip(sources, ("black", "0x808080")):
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s=320x180:r=25:d=2", "-c:v", "libx264", str(source)], check=True)
            originals = [p.read_bytes() for p in sources]
            cli = [sys.executable, str(CLI)]
            output = root / "preview.mp4"
            subprocess.run(cli + ["auto-preview", str(output), *map(str, sources), "--duration", "1", "--orientation", "landscape", "--quality-aware"], check=True)
            report = json.loads(subprocess.check_output(cli + ["quality", str(output)]))
            self.assertGreater(report["samples"][0]["mean_luma"], 80)
            final = root / "final.mp4"
            self.assertNotEqual(subprocess.run(cli + ["export", str(output), str(final)], capture_output=True).returncode, 0)
            subprocess.run(cli + ["approve", str(output), "--confirm", "APPROVE"], check=True)
            subprocess.run(cli + ["export", str(output), str(final)], check=True)
            self.assertEqual(output.read_bytes(), final.read_bytes())
            self.assertEqual([p.read_bytes() for p in sources], originals)

    def test_reference_analysis(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "reference.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=320x180:r=25:d=1", "-f", "lavfi", "-i", "color=white:s=320x180:r=25:d=1", "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0", "-c:v", "libx264", str(source)], check=True)
            original = source.read_bytes()
            report = json.loads(subprocess.check_output([sys.executable, str(CLI), "reference", str(source)]))
            self.assertAlmostEqual(report["duration"], 2, delta=0.08)
            self.assertTrue(any(abs(v-1)<0.08 for v in report["candidate_cuts_seconds"]))
            self.assertAlmostEqual(sum(report["shot_lengths_seconds"]), report["duration"])
            self.assertAlmostEqual(report["mean_shot_length"], 1, delta=0.08)
            self.assertEqual(source.read_bytes(), original)

    def test_preview_beyond_end(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.mp4"
            output = root / "empty.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=320x180:r=25:d=1", "-c:v", "libx264", str(source)], check=True)
            original = source.read_bytes()
            result = subprocess.run([sys.executable, str(CLI), "preview", str(source), str(output), "--start", "10", "--duration", "1"], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(output.exists())
            self.assertEqual(source.read_bytes(), original)

    def test_frame_sampling(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "frames.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=320x180:r=25:d=1", "-f", "lavfi", "-i", "color=white:s=320x180:r=25:d=1", "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0", "-c:v", "libx264", str(source)], check=True)
            original = source.read_bytes()
            report = json.loads(subprocess.check_output([sys.executable, str(CLI), "frames", str(source), "--fps", "5", "--seconds", "2"]))
            samples = report["samples"]
            self.assertEqual(len(samples), 10)
            self.assertIsNone(samples[0]["frame_change"])
            self.assertAlmostEqual(samples[-1]["sample_time_seconds"], 1.8)
            self.assertGreater(max(s["frame_change"] for s in samples[1:]), 0.8)
            self.assertEqual(source.read_bytes(), original)

    def test_cinematic_fade(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, output = root / "white.mp4", root / "fade.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=white:s=320x180:r=25:d=2", "-c:v", "libx264", str(source)], check=True)
            original = source.read_bytes()
            cli = [sys.executable, str(CLI)]
            subprocess.run(cli + ["fade", str(source), str(output), "--seconds", "0.5"], check=True)
            samples = json.loads(subprocess.check_output(cli + ["frames", str(output), "--fps", "10", "--seconds", "2"]))["samples"]
            self.assertLess(samples[0]["mean_luma"], 60)
            self.assertGreater(samples[10]["mean_luma"], 200)
            self.assertLess(samples[-1]["mean_luma"], 100)
            self.assertEqual(source.read_bytes(), original)
            invalid = root / "invalid.mp4"
            self.assertNotEqual(subprocess.run(cli + ["fade", str(source), str(invalid), "--seconds", "2"], capture_output=True).returncode, 0)
            self.assertFalse(invalid.exists())
            self.assertNotEqual(subprocess.run(cli + ["export", str(output), str(root / "final.mp4")], capture_output=True).returncode, 0)

    def test_cross_dissolve(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first, second, output = root / "black.mp4", root / "white.mp4", root / "dissolve.mp4"
            for source, color in ((first,"black"),(second,"white")):
                subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i",f"color={color}:s=180x320:r=30:d=1","-c:v","libx264",str(source)],check=True)
            originals = [q.read_bytes() for q in (first,second)]
            cli = [sys.executable,str(CLI)]
            subprocess.run(cli+["dissolve",str(first),str(second),str(output),"--seconds","0.5"],check=True)
            probe = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(output)]))
            self.assertEqual((probe["streams"][0]["width"],probe["streams"][0]["height"]),(1080,1920))
            self.assertAlmostEqual(float(probe["format"]["duration"]),1.5,delta=0.1)
            samples = json.loads(subprocess.check_output(cli+["frames",str(output),"--fps","10","--seconds","2"]))["samples"]
            self.assertLess(samples[0]["mean_luma"],30)
            self.assertGreater(samples[-1]["mean_luma"],200)
            self.assertTrue(any(60<s["mean_luma"]<190 for s in samples))
            self.assertEqual([q.read_bytes() for q in (first,second)],originals)
            self.assertNotEqual(subprocess.run(cli+["export",str(output),str(root/"final.mp4")],capture_output=True).returncode,0)

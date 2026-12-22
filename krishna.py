"""Local preview and approval prototype."""
import argparse, hashlib, json, math, os, platform, re, shutil, subprocess, sys, tempfile
from pathlib import Path

def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
        return h.hexdigest()

def main():
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("audio-levels", help="Analyze up to 60 seconds of local audio")
    a.add_argument("source", type=Path)
    a.add_argument("--seconds", type=int, choices=range(1,61), default=30)
    a = s.add_parser("dissolve", help="Cross-dissolve two clips into a silent preview")
    a.add_argument("first", type=Path)
    a.add_argument("second", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("--seconds", type=float, default=0.5)
    a = s.add_parser("fade", help="Render a preview with cinematic fade in and out")
    a.add_argument("source", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("--seconds", type=float, default=0.5)
    a = s.add_parser("frames", help="Analyze bounded timestamped frame samples")
    a.add_argument("source", type=Path)
    a.add_argument("--fps", type=int, choices=[1, 2, 5, 10], default=5)
    a.add_argument("--seconds", type=int, choices=range(1, 61), default=30)
    a = s.add_parser("reference", help="Summarize reference video pacing and exposure")
    a.add_argument("source", type=Path)
    a = s.add_parser("grade", help="Render a conservative automatic exposure correction preview")
    a.add_argument("source", type=Path)
    a.add_argument("output", type=Path)
    a = s.add_parser("quality", help="Sample exposure and edge detail")
    a.add_argument("source", type=Path)
    a = s.add_parser("auto-preview", help="Build a draft preview from technically ranked footage")
    a.add_argument("output", type=Path)
    a.add_argument("sources", type=Path, nargs="+")
    a.add_argument("--duration", type=float, default=30)
    a.add_argument("--shot-length", type=float, default=3)
    a.add_argument("--orientation", choices=["portrait", "landscape"], default="portrait")
    a.add_argument("--resolution", choices=["1080p", "2k", "4k"], default="1080p")
    a.add_argument("--quality-aware", action="store_true", help="Use exposure-aware shot ranking")
    a.add_argument("--reference", type=Path, help="Adapt average shot pacing from a reference video")
    a = s.add_parser("rank", help="Rank clips by basic technical metadata")
    a.add_argument("sources", type=Path, nargs="+")
    a.add_argument("--orientation", choices=["portrait", "landscape"], default="portrait")
    a.add_argument("--quality-aware", action="store_true", help="Include sampled exposure in ranking")
    a = s.add_parser("scenes", help="Detect candidate scene cuts using FFmpeg")
    a.add_argument("source", type=Path)
    a.add_argument("--threshold", type=float, default=0.35)
    s.add_parser("doctor", help="Check local editing dependencies")
    a = s.add_parser("plan", help="Generate a deterministic draft timeline")
    a.add_argument("sources", type=Path, nargs="+")
    a.add_argument("--duration", type=float, default=30)
    a.add_argument("--shot-length", type=float, default=3)
    a = s.add_parser("inspect", help="Inspect local media for editing decisions")
    a.add_argument("sources", type=Path, nargs="+")
    a = s.add_parser("preview")
    a.add_argument("source", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("--start", type=float, default=0)
    a.add_argument("--duration", type=float, required=True)
    a = s.add_parser("merge")
    a.add_argument("output", type=Path)
    a.add_argument("sources", type=Path, nargs="+")
    a.add_argument("--resolution", choices=["1080p", "2k", "4k"], default="1080p")
    a.add_argument("--orientation", choices=["landscape", "portrait"], default="landscape")
    a.add_argument("--fps", type=int, choices=[24, 25, 30, 50, 60], default=30)
    a.add_argument("--crf", type=int, choices=range(16, 29), default=18)
    a.add_argument("--mute", action="store_true", help="Remove audio from merged preview")
    a = s.add_parser("approve")
    a.add_argument("preview", type=Path)
    a.add_argument("--confirm", required=True)
    a = s.add_parser("export")
    a.add_argument("preview", type=Path)
    a.add_argument("output", type=Path)
    x = p.parse_args()
    if x.cmd == "audio-levels":
        import struct
        from audio_metrics import pcm_levels
        if not x.source.is_file():
            p.error("Expected existing local media")
        raw = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(x.source.resolve()),"-map","0:a:0","-t",str(x.seconds),"-ac","1","-ar","16000","-f","s16le","-"],timeout=120)
        if not raw:
            p.error("No audio samples decoded")
        samples = [v[0]/32768.0 for v in struct.iter_unpack("<h",raw)]
        print(json.dumps({"method":"mono-resampled-pcm","sample_rate":16000,**pcm_levels(samples)},indent=2))
    elif x.cmd == "dissolve":
        if not all(q.is_file() for q in (x.first,x.second)) or x.output.exists() or x.output.suffix.lower() != ".mp4" or not math.isfinite(x.seconds) or x.seconds <= 0:
            p.error("Provide two local clips, new MP4 output and positive finite dissolve duration")
        durations = []
        for source in (x.first,x.second):
            probe = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=duration:format=duration","-of","json",str(source.resolve())],text=True,timeout=60))
            try:
                d = float(probe["streams"][0].get("duration") or probe.get("format",{}).get("duration"))
            except (KeyError,IndexError,ValueError,TypeError):
                p.error("Both clips require known video durations")
            if not math.isfinite(d) or d <= x.seconds:
                p.error("Dissolve must be shorter than both clips")
            durations.append(d)
        norm = "fps=30,scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv444p,settb=AVTB,setpts=PTS-STARTPTS"
        vf = f"[0:v]{norm}[a];[1:v]{norm}[b];[a][b]xfade=transition=fade:duration={x.seconds}:offset={durations[0]-x.seconds},format=yuv420p[v]"
        with tempfile.TemporaryDirectory(dir=x.output.parent) as directory:
            staged = Path(directory)/"dissolve.mp4"
            subprocess.run(["ffmpeg","-nostdin","-n","-filter_complex_threads","1","-i",str(x.first.resolve()),"-i",str(x.second.resolve()),"-filter_complex",vf,"-map","[v]","-an","-c:v","libx264","-crf","18",str(staged)],check=True,timeout=1800)
            os.link(staged,x.output)
        print("Silent portrait dissolve preview; explicit approval required:",x.output)
    elif x.cmd == "fade":
        if not x.source.is_file() or x.output.exists() or x.output.suffix.lower() != ".mp4" or not math.isfinite(x.seconds) or x.seconds <= 0:
            p.error("Provide local footage, new MP4 output and positive finite fade duration")
        probe = json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=duration:format=duration","-of","json",str(x.source.resolve())],text=True,timeout=60))
        streams = probe.get("streams", [])
        if not streams:
            p.error("Source must contain video")
        try:
            duration = float(streams[0].get("duration") or probe.get("format",{}).get("duration"))
        except (ValueError,TypeError):
            p.error("Unknown video duration")
        if not math.isfinite(duration) or duration <= 0 or 2*x.seconds > duration:
            p.error("Combined fades must fit within video duration")
        vf = f"fade=t=in:st=0:d={x.seconds},fade=t=out:st={duration-x.seconds}:d={x.seconds}"
        with tempfile.TemporaryDirectory(dir=x.output.parent) as directory:
            staged = Path(directory)/"fade.mp4"
            subprocess.run(["ffmpeg","-nostdin","-n","-i",str(x.source.resolve()),"-map","0:v:0","-map","0:a:0?","-vf",vf,"-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-t",str(duration),str(staged)],check=True,timeout=1800)
            os.link(staged,x.output)
        print("Review fade preview; explicit approval required:",x.output)
    elif x.cmd == "frames":
        if not x.source.is_file():
            p.error("Provide existing local footage")
        size = 160 * 90
        result = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(x.source.resolve()), "-map", "0:v:0", "-an", "-vf", f"fps={x.fps},scale=160:90,format=gray", "-frames:v", str(x.fps*x.seconds), "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=120)
        samples = []
        previous = None
        for offset in range(0, len(result.stdout)-size+1, size):
            frame = result.stdout[offset:offset+size]
            change = None if previous is None else round(sum(abs(a-b) for a,b in zip(frame,previous))/(255*size), 5)
            samples.append({"sample_time_seconds":len(samples)/x.fps,"mean_luma":round(sum(frame)/size,2),"frame_change":change})
            previous = frame
        if not samples:
            p.error("No sampled video frames")
        print(json.dumps({"schema_version":1,"method":"uniform-grayscale-frame-sampling","sample_fps":x.fps,"samples":samples,"limitations":"Approximate sample timestamps; frame change is not camera motion or semantic recognition"},indent=2))
    elif x.cmd == "reference":
        cli = [sys.executable, str(Path(__file__).resolve())]
        source = str(x.source.resolve())
        metadata = json.loads(subprocess.check_output(cli + ["inspect", source], text=True, timeout=60))[0]
        duration = float(metadata["duration"])
        if not math.isfinite(duration) or duration <= 0 or not metadata["video"]:
            p.error("Reference must contain video with a valid duration")
        scenes = json.loads(subprocess.check_output(cli + ["scenes", source], text=True, timeout=650))
        quality = json.loads(subprocess.check_output(cli + ["quality", source], text=True, timeout=150))
        cuts = [v for v in scenes["candidate_cuts_seconds"] if 0 < v < duration]
        from reference_metrics import pacing_metrics
        cuts = sorted(set(cuts))
        pacing = pacing_metrics(duration, cuts)
        lengths = pacing["shot_lengths"]
        samples = quality["samples"]
        print(json.dumps({"method":"reference-technical-heuristics","duration":duration,"video":metadata["video"],"candidate_cuts_seconds":cuts,"shot_lengths_seconds":lengths,"mean_shot_length":pacing["mean_shot_seconds"],"pacing":pacing,"mean_luma":sum(v["mean_luma"] for v in samples)/len(samples),"limitations":"Candidate cuts and sampled exposure only; no semantic or typography recognition"}, indent=2))
    elif x.cmd == "grade":
        if not x.source.is_file() or x.output.exists() or x.output.suffix.lower() != ".mp4":
            p.error("Provide existing footage and a new MP4 preview")
        cli = [sys.executable, str(Path(__file__).resolve())]
        report = json.loads(subprocess.check_output(cli + ["quality", str(x.source)], text=True, timeout=150))
        samples = report["samples"]
        mean = sum(v["mean_luma"] for v in samples) / len(samples)
        # Conservative correction; do not attempt to recover clipped highlights.
        brightness = max(-0.08, min(0.08, (110 - mean) / 255 * 0.25))
        with tempfile.TemporaryDirectory(dir=x.output.parent) as directory:
            staged = Path(directory) / "graded.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-n", "-i", str(x.source.resolve()), "-map", "0:v:0", "-map", "0:a:0?", "-vf", f"eq=brightness={brightness:.6f}", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", str(staged)], check=True, timeout=1800)
            os.link(staged, x.output)
        print(json.dumps({"method":"conservative-exposure-correction","brightness":brightness,"preview":str(x.output),"approval_required":True}))
    elif x.cmd == "quality":
        if not x.source.is_file():
            p.error("Provide existing local footage")
        result = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(x.source.resolve()), "-map", "0:v:0", "-an", "-vf", "fps=1,scale=160:90,format=gray", "-frames:v", "60", "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=120)
        size = 160 * 90
        samples = []
        for offset in range(0, len(result.stdout) - size + 1, size):
            frame = result.stdout[offset:offset+size]
            mean = sum(frame) / size
            dark = sum(v < 32 for v in frame) / size
            bright = sum(v > 223 for v in frame) / size
            edges = [4*frame[i]-frame[i-1]-frame[i+1]-frame[i-160]-frame[i+160] for i in range(161,size-160) if 0 < i % 160 < 159]
            avg = sum(edges)/len(edges)
            variance = sum((v-avg)**2 for v in edges)/len(edges)
            samples.append({"mean_luma": round(mean,2), "dark_fraction": round(dark,4), "bright_fraction": round(bright,4), "edge_variance": round(variance,2)})
        if not samples:
            p.error("No sampled frames")
        print(json.dumps({"method":"sampled-grayscale-heuristics","source":str(x.source),"samples":samples}, indent=2))
    elif x.cmd == "auto-preview":
        if not all(map(math.isfinite, (x.duration, x.shot_length))) or min(x.duration, x.shot_length) <= 0 or x.output.suffix.lower() != ".mp4" or x.output.exists():
            p.error("Provide positive finite durations and a new MP4 output")
        cli = [sys.executable, str(Path(__file__).resolve())]
        if x.reference:
            reference = json.loads(subprocess.check_output(cli + ["reference", str(x.reference)], text=True, timeout=900))
            x.shot_length = max(0.5, min(10.0, float(reference["mean_shot_length"])))
            print("Reference-derived target shot length:", x.shot_length, file=sys.stderr)
        ranked = json.loads(subprocess.check_output(cli + ["rank", *map(str, x.sources), "--orientation", x.orientation] + (["--quality-aware"] if x.quality_aware else []), text=True))
        plan = json.loads(subprocess.check_output(cli + ["plan", *[v["source"] for v in ranked["clips"]], "--duration", str(x.duration), "--shot-length", str(x.shot_length)], text=True))
        if not plan["complete"]:
            p.error("Insufficient footage for requested duration")
        with tempfile.TemporaryDirectory(dir=x.output.parent) as directory:
            clips = []
            for i, shot in enumerate(plan["clips"]):
                clip = Path(directory) / f"shot{i}.mp4"
                subprocess.run(cli + ["preview", shot["source"], str(clip), "--start", str(shot["start"]), "--duration", str(shot["duration"])], check=True)
                clips.append(clip)
            # Merge normalizes orientation and resolution, including single-shot plans.
            subprocess.run(cli + ["merge", str(x.output), *map(str, clips), "--orientation", x.orientation, "--resolution", x.resolution], check=True)
        print("Review automatic draft preview; explicit approval required:", x.output)
    elif x.cmd == "rank":
        ranked = []
        for source in x.sources:
            if not source.is_file():
                p.error("Rank requires existing local files")
            probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,duration:format=duration", "-of", "json", str(source.resolve())], check=True, capture_output=True, text=True, timeout=60)
            info = json.loads(probe.stdout)
            if not info.get("streams"):
                continue
            video = info["streams"][0]
            width, height = video.get("width", 0), video.get("height", 0)
            if width <= 0 or height <= 0:
                continue
            try:
                duration = float(video.get("duration") or info.get("format", {}).get("duration"))
            except (ValueError, TypeError):
                continue
            if not math.isfinite(duration) or duration <= 0:
                continue
            target = 9 / 16 if x.orientation == "portrait" else 16 / 9
            aspect = width / height
            fit = min(aspect / target, target / aspect)
            resolution = min(1, width * height / (1920 * 1080))
            length = min(1, duration / 3)
            score = round(100 * (0.5 * fit + 0.3 * resolution + 0.2 * length), 2)
            entry = {"source": str(source.resolve()), "score": score, "width": width, "height": height, "duration": duration, "aspect_fit": round(fit, 4)}
            if x.quality_aware:
                cli = [sys.executable, str(Path(__file__).resolve())]
                report = json.loads(subprocess.check_output(cli + ["quality", str(source)], text=True, timeout=150))
                samples = report["samples"]
                clipping = sum(v["dark_fraction"] + v["bright_fraction"] for v in samples) / len(samples)
                exposure_score = max(0, 1 - clipping)
                entry["exposure_score"] = round(exposure_score * 100, 2)
                entry["score"] = round(0.7 * score + 30 * exposure_score, 2)
            ranked.append(entry)
        if not ranked:
            p.error("No usable video clips found")
        ranked.sort(key=lambda item: -item["score"])
        print(json.dumps({"method": "metadata-and-exposure-heuristic" if x.quality_aware else "technical-metadata-heuristic", "orientation": x.orientation, "clips": ranked}, indent=2))
    elif x.cmd == "scenes":
        if not x.source.is_file() or not math.isfinite(x.threshold) or not 0 < x.threshold <= 1:
            p.error("Provide a local video and a threshold in (0, 1]")
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-v", "info", "-i", str(x.source.resolve()), "-map", "0:v:0", "-an", "-vf", f"scale=320:-2,select='gt(scene,{x.threshold})',showinfo", "-f", "null", "-"], cwd=directory, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=600, check=True)
        cuts = []
        for line in result.stderr.splitlines():
            if "Parsed_showinfo" in line:
                match = re.search(r"pts_time:([0-9.eE+-]+)", line)
                if match:
                    value = float(match.group(1))
                    if math.isfinite(value) and value > 0:
                        cuts.append(value)
        print(json.dumps({"source": str(x.source), "method": "ffmpeg-scene-change", "threshold": x.threshold, "candidate_cuts_seconds": sorted(set(cuts))}, indent=2))
    elif x.cmd == "doctor":
        tools = {}
        for name in ("ffmpeg", "ffprobe"):
            executable = shutil.which(name)
            entry = {"available": False, "path": executable}
            if executable:
                try:
                    result = subprocess.run([executable, "-version"], capture_output=True, text=True, timeout=10)
                    entry["available"] = result.returncode == 0
                    entry["version"] = result.stdout.splitlines()[0] if result.stdout else None
                except (OSError, subprocess.TimeoutExpired):
                    pass
            tools[name] = entry
        ready = sys.version_info >= (3, 10) and all(v["available"] for v in tools.values())
        print(json.dumps({"os": platform.system(), "architecture": platform.machine(), "python": platform.python_version(), "tools": tools, "dependencies_ready": ready}, indent=2))
        if not ready:
            raise SystemExit(1)
    elif x.cmd == "plan":
        if not all(map(math.isfinite, (x.duration, x.shot_length))) or min(x.duration, x.shot_length) <= 0:
            p.error("Duration and shot length must be positive and finite")
        timeline = []
        remaining = x.duration
        for source in x.sources:
            if not source.is_file():
                p.error("Plan requires existing local media files")
            if remaining <= 0:
                break
            probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration:format=duration", "-of", "json", str(source.resolve())], check=True, capture_output=True, text=True)
            info = json.loads(probe.stdout)
            streams = info.get("streams", [])
            if not streams:
                continue
            try:
                duration = float(streams[0].get("duration") or info.get("format", {}).get("duration"))
            except (ValueError, TypeError):
                continue
            if not math.isfinite(duration) or duration <= 0:
                continue
            length = min(duration, remaining, x.shot_length)
            timeline.append({"source": str(source.resolve()), "start": 0, "duration": length, "timeline_start": x.duration - remaining})
            remaining -= length
        if not timeline:
            p.error("No usable video clips found")
        print(json.dumps({"method": "rule-based-input-order", "target_duration": x.duration, "planned_duration": x.duration - remaining, "complete": remaining <= 1e-6, "clips": timeline}, indent=2))
    elif x.cmd == "inspect":
        reports = []
        for source in x.sources:
            if not source.is_file():
                p.error("Inspect requires existing local media files")
            result = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(source.resolve())], check=True, capture_output=True, text=True)
            info = json.loads(result.stdout)
            video = next((v for v in info.get("streams", []) if v.get("codec_type") == "video"), None)
            audio = next((v for v in info.get("streams", []) if v.get("codec_type") == "audio"), None)
            reports.append({"source": str(source), "duration": info.get("format", {}).get("duration"), "video": {k: video.get(k) for k in ("width", "height", "avg_frame_rate", "codec_name") } if video else None, "audio": {k: audio.get(k) for k in ("codec_name", "sample_rate", "channels")} if audio else None})
        print(json.dumps(reports, indent=2))
    elif x.cmd == "preview":
        if not all(map(math.isfinite, (x.start, x.duration))) or x.start < 0 or x.duration <= 0 or x.output.exists():
            p.error("Invalid range or output already exists")
        if not x.source.is_file() or x.output.suffix.lower() != ".mp4":
            p.error("Provide an existing local video and new MP4 output")
        with tempfile.TemporaryDirectory(dir=x.output.parent) as directory:
            staged = Path(directory) / "preview.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-n", "-ss", str(x.start), "-i", str(x.source.resolve()), "-t", str(x.duration), "-map", "0:v:0", "-map", "0:a:0?", "-c:v", "libx264", "-c:a", "aac", str(staged)], check=True)
            probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets", "-of", "json", str(staged)], check=True, capture_output=True, text=True, timeout=60)
            streams = json.loads(probe.stdout).get("streams", [])
            if not streams or not str(streams[0].get("nb_read_packets", "")).isdigit() or int(streams[0]["nb_read_packets"]) <= 0:
                p.error("Preview contains no video frames; check the requested time range")
            os.link(staged, x.output)
        print("Review preview:", x.output)
    elif x.cmd == "merge":
        if len(x.sources) < 1 or x.output.suffix.lower() != ".mp4" or x.output.exists() or not all(pth.is_file() for pth in x.sources):
            p.error("Provide existing local clips and a new MP4 output")
        width, height = {"1080p": (1920, 1080), "2k": (2560, 1440), "4k": (3840, 2160)}[x.resolution]
        if x.orientation == "portrait":
            width, height = height, width
        video_filter = f"scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={x.fps}"
        with tempfile.TemporaryDirectory(dir=x.output.parent) as directory:
            root = Path(directory)
            for i, source in enumerate(x.sources):
                timing = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration:format=duration", "-of", "json", str(source.resolve())], check=True, capture_output=True, text=True)
                metadata = json.loads(timing.stdout)
                streams = metadata.get("streams", [])
                if not streams:
                    p.error("Each merge input must contain video")
                duration = float(streams[0].get("duration") or metadata.get("format", {}).get("duration"))
                if not math.isfinite(duration) or duration <= 0:
                    p.error("Invalid video duration")
                duration = max(1, round(duration * x.fps)) / x.fps
                command = ["ffmpeg", "-nostdin", "-n", "-i", str(source.resolve())]
                if x.mute:
                    audio = ["-map", "0:v:0", "-an"]
                else:
                    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=index", "-of", "csv=p=0", str(source.resolve())], check=True, capture_output=True, text=True)
                    if probe.stdout.strip():
                        audio = ["-map", "0:v:0", "-map", "0:a:0", "-af", "apad"]
                    else:
                        command += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
                        audio = ["-map", "0:v:0", "-map", "1:a:0"]
                    audio += ["-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k", "-t", str(duration)]
                subprocess.run(command + audio + ["-vf", video_filter, "-c:v", "libx264", "-crf", str(x.crf), "-pix_fmt", "yuv420p", str(root / f"clip{i}.mp4")], check=True)
            manifest = root / "clips.txt"
            manifest.write_text("".join(f"file clip{i}.mp4\n" for i in range(len(x.sources))), encoding="utf-8")
            staged = root / "merged.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-n", "-f", "concat", "-safe", "1", "-i", str(manifest), "-c:v", "copy", "-c:a", "aac", str(staged)], check=True)
            os.link(staged, x.output)
        print("Review merged preview:", x.output)
    else:
        token = x.preview.with_name(x.preview.name + ".approval")
        if x.cmd == "approve":
            if x.confirm != "APPROVE":
                p.error("Explicit APPROVE required")
            if not x.preview.is_file():
                p.error("Preview must be an existing file")
            with tempfile.TemporaryDirectory(dir=token.parent) as directory:
                staged = Path(directory) / "approval"
                staged.write_text(digest(x.preview), encoding="utf-8")
                os.replace(staged, token)
        else:
            if not token.is_file() or token.is_symlink() or not x.preview.is_file():
                p.error("Exact preview must be approved")
            expected = token.read_text(encoding="utf-8")
            if expected != digest(x.preview):
                p.error("Exact preview must be approved")
            fd, name = tempfile.mkstemp(dir=x.output.parent)
            try:
                with os.fdopen(fd, "wb") as dst, x.preview.open("rb") as src:
                    for chunk in iter(lambda: src.read(1048576), b""):
                        dst.write(chunk)
                if digest(Path(name)) != expected:
                    p.error("Preview changed during export")
                os.link(name, x.output)
            finally:
                Path(name).unlink(missing_ok=True)
            print("Approved copy:", x.output)

if __name__ == "__main__":
    main()

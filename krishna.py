"""Local preview and approval prototype."""
import argparse, hashlib, math, os, subprocess, tempfile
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
    a = s.add_parser("preview")
    a.add_argument("source", type=Path)
    a.add_argument("output", type=Path)
    a.add_argument("--start", type=float, default=0)
    a.add_argument("--duration", type=float, required=True)
    a = s.add_parser("approve")
    a.add_argument("preview", type=Path)
    a.add_argument("--confirm", required=True)
    a = s.add_parser("export")
    a.add_argument("preview", type=Path)
    a.add_argument("output", type=Path)
    x = p.parse_args()
    if x.cmd == "preview":
        if not all(map(math.isfinite, (x.start, x.duration))) or x.start < 0 or x.duration <= 0 or x.output.exists():
            p.error("Invalid range or output already exists")
        subprocess.run(["ffmpeg", "-nostdin", "-n", "-ss", str(x.start), "-i", str(x.source.resolve()), "-t", str(x.duration), "-c:v", "libx264", "-c:a", "aac", str(x.output.resolve())], check=True)
        print("Review preview:", x.output)
    else:
        token = x.preview.with_name(x.preview.name + ".approval")
        if x.cmd == "approve":
            if x.confirm != "APPROVE":
                p.error("Explicit APPROVE required")
            token.write_text(digest(x.preview), encoding="utf-8")
        else:
            if not token.exists() or token.read_text(encoding="utf-8") != digest(x.preview):
                p.error("Exact preview must be approved")
            expected = token.read_text(encoding="utf-8")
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

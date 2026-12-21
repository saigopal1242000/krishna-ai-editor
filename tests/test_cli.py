import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "krishna.py"

class ApprovalTests(unittest.TestCase):
    def test_approval_and_export(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "preview.mp4"
            out = Path(d) / "final.mp4"
            p.write_bytes(b"preview fixture")
            def run(*args):
                return subprocess.run([sys.executable, str(CLI), *map(str,args)], capture_output=True)
            self.assertNotEqual(run("export", p, out).returncode, 0)
            self.assertNotEqual(run("approve", p, "--confirm", "NO").returncode, 0)
            self.assertEqual(run("approve", p, "--confirm", "APPROVE").returncode, 0)
            self.assertEqual(run("export", p, out).returncode, 0)
            self.assertEqual(out.read_bytes(), p.read_bytes())
            self.assertNotEqual(run("export", p, out).returncode, 0)
            p.write_bytes(b"changed")
            self.assertNotEqual(run("export", p, Path(d)/"other.mp4").returncode, 0)

if __name__ == "__main__":
    unittest.main()

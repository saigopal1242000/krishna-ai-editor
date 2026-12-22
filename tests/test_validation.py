import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / 'krishna.py'


class PreviewValidationTests(unittest.TestCase):
    def test_invalid_ranges_do_not_create_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.mp4'
            source.write_bytes(b'original')
            output = Path(directory) / 'preview.mp4'
            for start, duration in [('0', '0'), ('-1', '1'), ('nan', '1'), ('0', 'inf')]:
                with self.subTest(start=start, duration=duration):
                    result = subprocess.run([sys.executable, str(CLI), 'preview', str(source), str(output), '--start=' + start, '--duration=' + duration], capture_output=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertFalse(output.exists())
                    self.assertEqual(source.read_bytes(), b'original')

    def test_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'source.mp4'
            output = Path(directory) / 'preview.mp4'
            source.write_bytes(b'original')
            output.write_bytes(b'existing')
            result = subprocess.run([sys.executable, str(CLI), 'preview', str(source), str(output), '--duration', '1'], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(output.read_bytes(), b'existing')
            self.assertEqual(source.read_bytes(), b'original')

    def test_missing_source_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = subprocess.run([sys.executable, str(CLI), "preview", str(root / "missing.mp4"), str(root / "out.mp4"), "--duration", "1"], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse((root / "out.mp4").exists())

    def test_approval_symlink_does_not_overwrite_target(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            preview = root / "preview.mp4"
            preview.write_bytes(b"preview")
            original = root / "original.txt"
            original.write_bytes(b"preserve")
            token = root / "preview.mp4.approval"
            try:
                token.symlink_to(original)
            except (OSError, NotImplementedError):
                self.skipTest("Symlinks unavailable")
            result = subprocess.run([sys.executable, str(CLI), "export", str(preview), str(root / "out.mp4")], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            result = subprocess.run([sys.executable, str(CLI), "approve", str(preview), "--confirm", "APPROVE"], capture_output=True)
            self.assertEqual(result.returncode, 0)
            self.assertFalse(token.is_symlink())
            self.assertEqual(original.read_bytes(), b"preserve")

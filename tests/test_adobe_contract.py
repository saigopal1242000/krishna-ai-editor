import tempfile
import unittest
from pathlib import Path
from adobe_contract import validate_timeline

class AdobeContractTests(unittest.TestCase):
    def test_valid_and_invalid_timeline(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "sample.mp4"
            source.write_bytes(b"fixture")
            clip = {"source": str(source), "start": 0, "duration": 2, "position": 0}
            def validate(*clips):
                return validate_timeline({"version": 1, "clips": list(clips)})
            self.assertEqual(validate(clip)["clips"][0]["duration"], 2.0)
            for invalid in ({**clip, "duration": 0}, {**clip, "start": float("nan")}, {**clip, "script": "unsupported"}, {**clip, "source": "missing.mp4"}, {**clip, "position": -1}):
                with self.assertRaises(ValueError):
                    validate(invalid)
            with self.assertRaises(ValueError):
                validate(clip, {**clip, "position": 1})
            self.assertEqual(validate({**clip, "position": 2}, clip)["clips"][0]["position"], 0)
            self.assertEqual(source.read_bytes(), b"fixture")

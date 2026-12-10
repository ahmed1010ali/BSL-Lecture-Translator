"""Run only in the isolated NumPy converter container; all fixtures are synthetic."""

import contextlib
import io
import json
import pickle
import tempfile
import unittest
from pathlib import Path

import numpy as np
from convert_bsldict import RestrictedUnpickler, convert


class Malicious:
    def __reduce__(self):
        return eval, ("1 + 1",)


class ConverterTests(unittest.TestCase):
    def test_arbitrary_globals_are_refused(self):
        payload = pickle.dumps(Malicious())
        with self.assertRaises(pickle.UnpicklingError):
            RestrictedUnpickler(io.BytesIO(payload)).load()

    def test_columnar_numpy_is_converted_and_feature_data_is_removed(self):
        fixture = {
            "words": ["fixture"],
            "words_to_id": {"fixture": 0},
            "words_normalised": ["fixture"],
            "videos": {
                "name": ["fixture.mp4"],
                "word": ["fixture"],
                "word_id": np.array([0]),
                "features": {"i3d": [np.zeros(1024)]},
                "videos_original": {"duration_sec": [1.0]},
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.pkl"
            output = Path(directory) / "output.json"
            source.write_bytes(pickle.dumps(fixture, protocol=4))
            with contextlib.redirect_stdout(io.StringIO()):
                convert(source, output)
            converted = json.loads(output.read_text())
        self.assertEqual(converted["records"][0]["word_id"], 0)
        self.assertNotIn("features", converted["records"][0])
        self.assertNotIn("signer", converted["records"][0])
        self.assertEqual(converted["feature_shapes"]["i3d"]["count"], 1)


if __name__ == "__main__":
    unittest.main()

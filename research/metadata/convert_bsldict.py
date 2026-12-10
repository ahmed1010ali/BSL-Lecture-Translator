"""Convert the official legacy BSLDict pickle to inert JSON in a no-network container.

Only NumPy reconstruction globals are permitted; no arbitrary imports or persistent IDs.
The converter is an audit tool, never a web endpoint or Django dependency.
"""

import argparse
import hashlib
import json
import math
import pickle
from pathlib import Path

import numpy as np


class RestrictedUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        allowed = {
            ("numpy", "ndarray"): np.ndarray,
            ("numpy", "dtype"): np.dtype,
            ("numpy.core.multiarray", "_reconstruct"): np._core.multiarray._reconstruct,
            ("numpy._core.multiarray", "_reconstruct"): np._core.multiarray._reconstruct,
            ("numpy.core.multiarray", "scalar"): np._core.multiarray.scalar,
            ("numpy._core.multiarray", "scalar"): np._core.multiarray.scalar,
        }
        if (module, name) not in allowed:
            raise pickle.UnpicklingError(f"Disallowed pickle global: {module}.{name}")
        return allowed[(module, name)]

    def persistent_load(self, pid):
        raise pickle.UnpicklingError("Persistent pickle IDs are forbidden")


def inert(value):
    if isinstance(value, np.ndarray):
        return inert(value.tolist())
    if isinstance(value, np.generic):
        return inert(value.item())
    if isinstance(value, dict):
        return {str(k): inert(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [inert(v) for v in value]
    if isinstance(value, bytes):
        return value.decode("utf-8")
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    raise ValueError(f"Unsupported metadata value type: {type(value).__name__}")


def column_at(value, index, count):
    if isinstance(value, dict):
        return {str(k): column_at(v, index, count) for k, v in value.items()}
    if len(value) != count:
        raise ValueError(f"Misaligned column: {len(value)} values for {count} records")
    return inert(value[index])


def convert(source, output):
    if source.stat().st_size > 250 * 1024 * 1024:
        raise ValueError("Metadata exceeds the audit size limit")
    with source.open("rb") as stream:
        data = RestrictedUnpickler(stream, encoding="latin1").load()
        if stream.read(1):
            raise ValueError("Trailing data after pickle")
    required = {"words", "words_to_id", "words_normalised", "videos"}
    if not isinstance(data, dict) or not required <= data.keys():
        raise ValueError("Unexpected BSLDict top-level schema")
    videos = data["videos"]
    count = len(videos["name"])
    if not 0 < count <= 30000 or len(data["words"]) > 30000:
        raise ValueError("Unexpected metadata cardinality")
    with source.open("rb") as stream:
        source_sha = hashlib.file_digest(stream, "sha256").hexdigest()
    manifest = {
        "schema_version": 1,
        "dataset": "BSLDict",
        "version": "v1",
        "signed_language": "bfi",
        "source_url": "https://www.robots.ox.ac.uk/~vgg/research/bsldict/data/bsldict_v1.pkl",
        "source_sha256": source_sha,
        "source_bytes": source.stat().st_size,
        "repository_revision": "8629693ae210062a7cdb41373123ba2ca4e5d856",
        "top_level_keys": list(data),
        "video_keys": list(videos),
        "words": inert(data["words"]),
        "words_to_id": inert(data["words_to_id"]),
        "words_normalised": inert(data["words_normalised"]),
        "feature_shapes": {
            k: {
                "container": type(v).__name__,
                "count": len(v),
                "first_item_shape": list(np.shape(v[0])) if len(v) else [],
            }
            for k, v in videos.get("features", {}).items()
        },
        "changes": (
            "Removed feature arrays; converted columnar NumPy metadata to JSON records; "
            "non-finite values become null. No video content acquired."
        ),
        "records": [
            {str(k): column_at(v, i, count) for k, v in videos.items() if k != "features"}
            for i in range(count)
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    summary = {
        k: v
        for k, v in manifest.items()
        if k not in {"records", "words", "words_to_id", "words_normalised"}
    }
    summary["word_count"] = len(data["words"])
    summary["record_count"] = count
    summary["sample_records"] = manifest["records"][:2]
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    convert(args.source, args.output)

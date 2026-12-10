"""Evidence acquisition must not fabricate changed licence evidence or overwrite its history."""

import hashlib
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import pytest

spec = importlib.util.spec_from_file_location(
    "phase40_reference", Path(__file__).parents[1] / "scripts/fetch_phase40_reference.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_current_reference_receipt_preserves_actual_bytes_and_never_overwrites(tmp_path):
    source = b"Synthetic unit HTML: opli-2025-0063 creativecommons.org/licenses/by/4.0"
    licence = b"Synthetic unit deed: creativecommons.org/licenses/by/4.0"
    root = tmp_path / "new-evidence"
    with patch.object(
        module, "fetch", side_effect=[(source, module.SOURCE), (licence, module.LICENCE)]
    ):
        receipt = module.acquire(root)
    assert receipt["source"]["sha256"] == hashlib.sha256(source).hexdigest()
    assert (root / "source.html").read_bytes() == source
    assert json.loads((root / "evidence.json").read_text()) == receipt
    with pytest.raises(ValueError, match="Preserve existing"):
        module.acquire(root)


def test_removed_licence_is_blocked_before_creating_an_importable_receipt(tmp_path):
    root = tmp_path / "blocked"
    with patch.object(
        module,
        "fetch",
        side_effect=[
            (b"Changed synthetic article", module.SOURCE),
            (b"Changed unit licence", module.LICENCE),
        ],
    ):
        with pytest.raises(ValueError, match="not established"):
            module.acquire(root)
    assert not root.exists()

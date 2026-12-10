"""Bounded explicit provisioning must reject corrupt/unreviewed model bytes."""

import hashlib
import importlib.util
import io
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/fetch_phase32_models.py"


def setup(tmp_path, monkeypatch, licence="apache-2.0"):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "provenance").mkdir()
    data = b"synthetic-model-test-not-real-weights"
    item = {
        "file": "synthetic.task",
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "repo": "example/unit-fixture",
        "revision": "0" * 40,
        "licence": licence,
    }
    (tmp_path / "provenance/phase32-models.json").write_text(json.dumps({"models": {"test": item}}))
    spec = importlib.util.spec_from_file_location("phase32_model_fetch_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    calls = []

    def fetch(url, timeout):
        calls.append(url)
        return io.BytesIO(b"test licence evidence" if url.endswith("README.md") else data)

    monkeypatch.setattr(module.urllib.request, "urlopen", fetch)
    return module, data, calls


def test_explicit_model_provisioning_checks_bytes_and_saves_evidence(tmp_path, monkeypatch):
    module, data, calls = setup(tmp_path, monkeypatch)
    module.main()
    root = tmp_path / "datasets/capture-models/phase32"
    assert (root / "synthetic.task").read_bytes() == data
    assert json.loads((root / "manifest.json").read_text())["models"]["test"]["evidence_sha256"]
    assert len(calls) == 2


def test_model_provisioning_rejects_corrupt_existing_file(tmp_path, monkeypatch):
    module, _, calls = setup(tmp_path, monkeypatch)
    root = tmp_path / "datasets/capture-models/phase32"
    root.mkdir(parents=True)
    (root / "synthetic.task").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="checksum"):
        module.main()
    assert not calls


def test_unknown_model_licence_is_blocked_before_any_download(tmp_path, monkeypatch):
    module, _, calls = setup(tmp_path, monkeypatch, "unknown")
    with pytest.raises(ValueError, match="licence"):
        module.main()
    assert not calls

"""Pinned checkpoint transfer boundaries; no network or real checkpoint in these tests."""

import hashlib
import importlib.util
from pathlib import Path
from unittest.mock import patch

import pytest

spec = importlib.util.spec_from_file_location(
    "phase40_download", Path(__file__).parents[1] / "scripts/fetch_phase40_model.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class Response:
    status = 206

    def __init__(self, data, content_range):
        self.data, self.headers = data, {"Content-Range": content_range}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, size):
        return self.data[:size]


def test_pinned_download_resumes_and_promotes_only_verified_bytes(tmp_path):
    target = tmp_path / "checkpoint.gguf"
    target.with_suffix(".part").write_bytes(b"ab")
    calls = []

    def receive(request, timeout):
        calls.append(request.get_header("Range"))
        return Response(b"cd", "bytes 2-3/4")

    with patch.object(module.urllib.request, "urlopen", receive):
        module.download(
            "https://example.invalid/pin", target, 4, hashlib.sha256(b"abcd").hexdigest()
        )
    assert calls == ["bytes=2-3"]
    assert target.read_bytes() == b"abcd"
    assert not target.with_suffix(".part").exists()


def test_ignored_range_is_not_appended(tmp_path):
    target = tmp_path / "checkpoint.gguf"
    target.with_suffix(".part").write_bytes(b"ab")
    with patch.object(
        module.urllib.request, "urlopen", return_value=Response(b"abcd", "bytes 0-3/4")
    ):
        with pytest.raises(ValueError, match="exact bounded range"):
            module.download("https://example.invalid/pin", target, 4, "0" * 64)
    assert target.with_suffix(".part").read_bytes() == b"ab"
    assert not target.exists()


def test_bad_complete_checkpoint_is_never_promoted_or_reused(tmp_path):
    target = tmp_path / "checkpoint.gguf"
    target.with_suffix(".part").write_bytes(b"abcd")
    with pytest.raises(ValueError, match="checksum mismatch"):
        module.download("https://example.invalid/pin", target, 4, "0" * 64)
    assert not target.exists()
    target.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="Existing checkpoint"):
        module.download("https://example.invalid/pin", target, 4, "0" * 64)

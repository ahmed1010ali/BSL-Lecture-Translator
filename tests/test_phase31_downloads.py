"""Download boundaries are tested offline; no third-party asset/network request in pytest."""

import importlib.util
import io
import zipfile
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "phase31_downloads", Path(__file__).resolve().parents[1] / "scripts/fetch_phase31_assets.py"
)
downloads = importlib.util.module_from_spec(spec)
spec.loader.exec_module(downloads)


@pytest.mark.parametrize("name,symlink", [("../escape", False), ("asset/link", True)])
def test_untrusted_zip_paths_and_symlinks_cannot_escape_asset_quarantine(tmp_path, name, symlink):
    path = tmp_path / "archive.zip"
    with zipfile.ZipFile(path, "w") as bundle:
        item = zipfile.ZipInfo(name)
        if symlink:
            item.external_attr = 0o120777 << 16
        bundle.writestr(item, "unsafe")
    with pytest.raises(ValueError):
        downloads.safe_unpack(path, tmp_path / "destination")
    assert not (tmp_path / "escape").exists()


def test_valid_zip_preserves_actual_asset_bytes(tmp_path):
    path = tmp_path / "archive.zip"
    with zipfile.ZipFile(path, "w") as bundle:
        bundle.writestr("asset/licence.txt", b"CC0 fixture")
    downloads.safe_unpack(path, tmp_path / "destination")
    assert (tmp_path / "destination/asset/licence.txt").read_bytes() == b"CC0 fixture"


def test_invalid_resume_range_cannot_append_to_retained_partial_file(tmp_path, monkeypatch):
    monkeypatch.setattr(downloads, "ROOT", tmp_path)
    part = tmp_path / "asset.zip.part"
    part.write_bytes(b"retained")

    class Response(io.BytesIO):
        status = 206
        headers = {"Content-Length": "2", "Content-Range": "bytes 0-1/10"}

    monkeypatch.setattr(
        downloads.urllib.request, "urlopen", lambda *args, **kwargs: Response(b"xx")
    )
    with pytest.raises(ValueError, match="resume response"):
        downloads.fetch("https://example.org/fixture", "asset.zip", 100)
    assert part.read_bytes() == b"retained"

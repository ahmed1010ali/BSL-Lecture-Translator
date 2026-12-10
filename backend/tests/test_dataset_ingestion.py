"""Synthetic fixtures test the adapter only; no fixture is imported into the real catalogue."""

import copy
import hashlib
import json
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from catalogue import bsldict
from catalogue.bsldict import MetadataError, audit_document, import_bsldict, select_pilot
from catalogue.media import database_audit, download_asset, verify_video
from catalogue.models import (
    Dataset,
    Decision,
    LicencePermission,
    MediaAsset,
    SignEntry,
    SignVariant,
    Usage,
)
from catalogue.rights import require_media_use, require_permission
from catalogue.tasks import import_metadata
from django.core.exceptions import PermissionDenied
from django.core.management import call_command

pytestmark = pytest.mark.django_db


@pytest.fixture
def document():
    rows = []
    for index, word_id in enumerate([0, 0, 1, 2]):
        rows.append(
            {
                "name": f"fixture-{index}.mp4",
                "word_id": word_id,
                "word": ["fixture-one", "fixture-two", "fixture-three"][word_id],
                "version_cnt_db": 0,
                "video_cnt_in_version_db": index,
                "video_cnt_in_sign_db": index,
                "sign_link_db": "/sign/fixture",
                "video_link_db": "https://example.org/one.mp4"
                if index < 2
                else ("//example.org/embed/two" if index == 2 else None),
                "source_site_db": "- Named provider",
                "sign_text_orig_db": None,
                "videos_original": {"duration_sec": 1.5, "fps": 25, "W": 320, "H": 240, "T": 40},
            }
        )
    return {
        "schema_version": 1,
        "signed_language": "bfi",
        "source_url": bsldict.METADATA_URL,
        "source_sha256": bsldict.SOURCE_SHA256,
        "repository_revision": "fixture-only",
        "words": ["fixture-one", "fixture-two", "fixture-three"],
        "words_to_id": {"fixture-one": 0, "fixture-two": 1, "fixture-three": 2},
        "words_normalised": ["fixture one", "fixture two", "fixture three"],
        "records": rows,
    }


@pytest.fixture
def source(tmp_path, monkeypatch, document):
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    # Test-only pin: production accepts the measured real conversion checksum exclusively.
    monkeypatch.setattr(bsldict, "NORMALIZED_SHA256", hashlib.sha256(path.read_bytes()).hexdigest())
    return path


def test_import_resumes_without_duplicates_and_preserves_real_field_semantics(source):
    dataset = import_bsldict(source, batch_size=2, max_batches=1)
    assert dataset.import_cursor == 2
    assert not dataset.import_complete
    with pytest.raises(MetadataError):
        select_pilot(dataset)
    dataset = import_bsldict(source, batch_size=2)
    assert dataset.import_cursor == 4 and dataset.import_complete
    assert SignEntry.objects.count() == 3
    assert SignVariant.objects.count() == MediaAsset.objects.count() == 4
    import_bsldict(source)
    assert MediaAsset.objects.count() == 4
    variant = SignVariant.objects.get(upstream_key="fixture-2.mp4")
    assert variant.raw_metadata["video_link_db"].startswith("//")
    assert variant.media.source_url == "https://example.org/embed/two"
    assert variant.signer is None and variant.region is None
    assert variant.source_version_marker == 0


@pytest.mark.parametrize(
    "change", ["language", "duplicate_name", "bad_word_id", "bad_duration", "misaligned_vocabulary"]
)
def test_invalid_metadata_is_rejected_before_database_writes(document, change):
    broken = copy.deepcopy(document)
    if change == "language":
        broken["signed_language"] = "ase"
    elif change == "duplicate_name":
        broken["records"][1]["name"] = broken["records"][0]["name"]
    elif change == "bad_word_id":
        broken["records"][0]["word_id"] = 99
    elif change == "bad_duration":
        broken["records"][0]["videos_original"]["duration_sec"] = -1
    else:
        broken["words_normalised"] = []
    with pytest.raises(MetadataError):
        bsldict.validate_document(broken)
    assert Dataset.objects.count() == 0


def test_audit_counts_duplicates_and_missing_values_without_inventing_signers(document):
    measured = audit_document(bsldict.validate_document(document))
    assert measured["media_records"] == 4
    assert measured["duplicate_url_records"] == 1
    assert measured["labels_with_multiple_exemplars"] == 1
    assert measured["missing_fields"]["source_site_db"] == 0
    assert measured["missing_fields"]["signer"] == 4
    assert measured["link_audit"]["accessible"] is None


def test_import_pins_normalized_bytes_and_rejects_pickle(source):
    with source.open("a") as stream:
        stream.write(" ")
    with pytest.raises(MetadataError, match="checksum"):
        import_bsldict(source)
    pickle_path = source.with_suffix(".pkl")
    pickle_path.write_bytes(b"not a pickle loader")
    with pytest.raises(MetadataError, match="never pickle"):
        import_bsldict(pickle_path)


def test_metadata_licence_cannot_authorise_media_and_unknowns_block_network(source):
    dataset = import_bsldict(source)
    select_pilot(dataset, 2)
    require_permission(dataset.metadata_licence, Usage.RESEARCH, scope="metadata")
    asset = MediaAsset.objects.filter(is_pilot=True).first()
    with patch("catalogue.media.download") as network:
        with pytest.raises(PermissionDenied):
            download_asset(asset, object())
        network.assert_not_called()
    asset.licence = dataset.metadata_licence
    with pytest.raises(PermissionDenied):
        require_media_use(asset, Usage.RESEARCH)
    assert database_audit(dataset)["pilot_media_permitted_for_research"] == 0
    assert dataset.media_licence.permissions.count() == len(Usage.values)


def test_prohibited_permission_and_missing_review_evidence_deny_use(source):
    dataset = import_bsldict(source)
    LicencePermission.objects.filter(licence=dataset.metadata_licence, usage=Usage.RESEARCH).update(
        decision=Decision.PROHIBITED
    )
    with pytest.raises(PermissionDenied):
        require_permission(dataset.metadata_licence, Usage.RESEARCH, scope="metadata")
    LicencePermission.objects.filter(licence=dataset.metadata_licence, usage=Usage.RESEARCH).update(
        decision=Decision.ALLOWED
    )
    dataset.metadata_licence.evidence = []
    with pytest.raises(PermissionDenied):
        require_permission(dataset.metadata_licence, Usage.RESEARCH, scope="metadata")


def test_pilot_caps_and_real_statistics_api(source, client):
    dataset = import_bsldict(source)
    with pytest.raises(MetadataError):
        select_pilot(dataset, 101)
    assert select_pilot(dataset, 2) == 2
    response = client.get("/api/catalogue/datasets/")
    assert response.status_code == 200
    payload = response.json()["datasets"][0]
    assert payload["statistics"]["pilot_entries"] == 2
    assert payload["statistics"]["verified_media_files"] == 0
    assert payload["statistics"]["link_audit"]["accessible"] is None
    assert "local_path" not in response.content.decode()
    assert client.post("/api/catalogue/datasets/", {}).status_code == 405


def test_metadata_api_blocks_an_unknown_licence_before_exposing_labels(source, client):
    dataset = import_bsldict(source)
    select_pilot(dataset, 2)
    LicencePermission.objects.filter(licence=dataset.metadata_licence, usage=Usage.RESEARCH).update(
        decision=Decision.UNKNOWN
    )
    response = client.get("/api/catalogue/datasets/")
    assert response.status_code == 403
    assert b"fixture-one" not in response.content


def test_commands_and_task_use_private_json_only(source, settings):
    output = StringIO()
    call_command("import_bsldict", str(source), pilot_limit=2, stdout=output)
    assert json.loads(output.getvalue())["pilot_labels"] == 2
    settings.DATASET_STORAGE_ROOT = source.parent
    assert import_metadata(source.name)["records"] == 4
    with pytest.raises(ValueError):
        import_metadata("../outside.json")
    with pytest.raises(ValueError):
        import_metadata("payload.pkl")
    output = StringIO()
    call_command("download_pilot", limit=2, stdout=output)
    assert json.loads(output.getvalue()) == {"verified": 0, "blocked": 2, "failed": 0}


def test_positive_media_cache_and_duplicate_detection_need_explicit_media_permission(
    source, settings, tmp_path
):
    dataset = import_bsldict(source)
    select_pilot(dataset, 2)
    # Synthetic test grant only. Production DB permissions remain unknown.
    LicencePermission.objects.filter(
        licence=dataset.media_licence, usage__in=[Usage.RESEARCH, Usage.DOWNLOAD, Usage.STORAGE]
    ).update(decision=Decision.ALLOWED)
    settings.MEDIA_ASSET_ROOT = tmp_path / "private-media"
    content = b"\0\0\0\x20ftyp" + b"\0" * 32
    digest = hashlib.sha256(content).hexdigest()

    def fake_download(client, url, path, **kwargs):
        path.write_bytes(content)
        return {"bytes": len(content)}

    assets = list(MediaAsset.objects.filter(is_pilot=True).order_by("id"))
    from django.utils import timezone

    for item in assets:
        item.access_level = "open"
        item.terms_status = Decision.ALLOWED
        item.terms_evidence, item.terms_reviewer = "Synthetic test consent", "Test reviewer"
        item.terms_verified_at = timezone.now()
    with (
        patch("catalogue.media.shutil.which", return_value="ffprobe"),
        patch("catalogue.media.download", side_effect=fake_download),
        patch(
            "catalogue.media.verify_video",
            return_value={"sha256": digest, "bytes": len(content), "duration_seconds": 1},
        ),
    ):
        first = download_asset(assets[0], object())
        second = download_asset(assets[1], object())
    assert first.verification == "verified"
    assert second.duplicate_of_id == first.id
    with pytest.raises(PermissionDenied):
        require_media_use(second, Usage.MOTION)


def test_video_verification_rejects_html_and_requires_real_tool_output(tmp_path):
    path = tmp_path / "fixture.mp4"
    path.write_bytes(b"<html>not a video</html>")
    with pytest.raises(ValueError, match="MP4"):
        verify_video(path)
    path.write_bytes(b"\0\0\0\x20ftyp" + b"\0" * 32)
    with patch("catalogue.media.shutil.which", return_value=None):
        with pytest.raises(ValueError, match="FFprobe"):
            verify_video(path)
    process = SimpleNamespace(
        returncode=0,
        stdout=json.dumps(
            {
                "format": {"duration": "1.25"},
                "streams": [{"codec_type": "video", "width": 2, "height": 2}],
            }
        ),
    )
    with (
        patch("catalogue.media.shutil.which", return_value="ffprobe"),
        patch("catalogue.media.subprocess.run", return_value=process),
    ):
        assert verify_video(path)["duration_seconds"] == 1.25
    process.stdout = json.dumps({"format": {"duration": "1"}, "streams": [{"codec_type": "audio"}]})
    with (
        patch("catalogue.media.shutil.which", return_value="ffprobe"),
        patch("catalogue.media.subprocess.run", return_value=process),
    ):
        with pytest.raises(ValueError, match="video"):
            verify_video(path)

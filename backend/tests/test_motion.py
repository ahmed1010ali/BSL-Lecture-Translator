"""Synthetic unit fixtures only. No source motion, licence or linguistic approval is real."""

import copy
import hashlib
import json
from unittest.mock import patch

import pytest
from catalogue.models import Dataset, Decision, MotionAsset, Usage
from catalogue.motion_provider import PrecomputedMotionProvider, require_motion_use
from catalogue.signverse import seed_signverse_licences
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.utils import timezone
from processing.dwpose import adapt_flat_dwpose
from processing.motion import FORMATS, motion_quality, validate_motion_document
from processing.synthetic_motion import fixture_motion

pytestmark = pytest.mark.django_db


@pytest.fixture
def source(tmp_path):
    doc = fixture_motion()
    doc["kind"], doc["signed_language"] = "landmarks", "bfi"
    doc["provenance"]["source_id"] = "synthetic-unit-only"
    doc["provenance"]["unit_fixture"] = True
    payload = tmp_path / "numeric.json"
    payload.write_text(json.dumps(doc))
    data = {
        "provider": "precomputed",
        "signed_language": "bfi",
        "slug": "synthetic-unit-test",
        "name": "Synthetic unit fixture",
        "revision": "unit-only",
        "source_url": "https://example.org/unit",
        "records": [
            {
                "video_id": "synthetic-unit-only",
                "sign_language": "bfi",
                "format": "dwpose",
                "payload_sha256": hashlib.sha256(payload.read_bytes()).hexdigest(),
            }
        ],
    }
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(data))
    return manifest, payload, data


def imported(source):
    licences = seed_signverse_licences()
    dataset = PrecomputedMotionProvider().import_metadata(
        source[0],
        metadata_licence=licences["metadata"],
        media_licence=licences["media"],
        motion_licence=licences["motion"],
    )
    return dataset, dataset.motions.get()


def synthetic_grant(asset):
    # In-memory test database only; this never changes the real permission registry.
    for licence in (asset.licence, asset.dataset.media_licence):
        licence.permissions.update(decision=Decision.ALLOWED)
    asset.terms_status, asset.terms_evidence = Decision.ALLOWED, "SYNTHETIC UNIT EVIDENCE ONLY"
    asset.terms_reviewer, asset.terms_verified_at = "Unit reviewer", timezone.now()
    asset.save()


def test_motion_metadata_preserves_reference_identity_and_is_idempotent(source):
    dataset, asset = imported(source)
    imported(source)
    assert MotionAsset.objects.count() == 1 and not dataset.entries.exists()
    assert asset.verification == "metadata_only" and asset.document is None
    assert dataset.audit["vocabulary_labels"] is None
    assert PrecomputedMotionProvider().asset_provenance(asset)["source_id"] == "synthetic-unit-only"


@pytest.mark.parametrize("language", ["ase", "asf", "gsg", "unknown"])
def test_language_filter_never_substitutes_non_bsl(source, language):
    path, _, data = source
    data["records"][0]["sign_language"] = language
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="bfi"):
        imported(source)
    assert Dataset.objects.count() == 0


def test_unknown_inherited_and_participant_rights_block_before_network(source):
    _, asset = imported(source)
    with patch("catalogue.motion_provider.download") as network:
        with pytest.raises(PermissionDenied):
            PrecomputedMotionProvider().download_media(asset, object())
        network.assert_not_called()
    with pytest.raises(PermissionDenied):
        require_motion_use(asset, Usage.COMMERCIAL)
    asset.dataset.media_licence.permissions.update(decision=Decision.ALLOWED)
    with pytest.raises(PermissionDenied):
        require_motion_use(asset, Usage.VISUALISATION)
    asset.licence.permissions.filter(usage=Usage.PRIVACY).update(decision=Decision.ALLOWED)
    with pytest.raises(PermissionDenied, match="acceptance"):
        require_motion_use(asset, Usage.VISUALISATION)


def test_numeric_motion_import_checks_hash_lineage_and_live_revocation(source, settings):
    _, asset = imported(source)
    synthetic_grant(asset)
    settings.MEDIA_ASSET_ROOT = source[1].parent / "private"
    provider = PrecomputedMotionProvider()
    provider.ingest_local(asset, source[1], authorized_root=source[1].parent)
    assert asset.verification == "decoded_json"
    assert provider.preview(asset)["quality"]["missing"] == 6
    asset.licence.permissions.filter(usage=Usage.STORAGE).update(decision=Decision.UNKNOWN)
    with pytest.raises(PermissionDenied):
        provider.preview(asset)
    asset.licence.permissions.filter(usage=Usage.STORAGE).update(decision=Decision.ALLOWED)
    source[1].write_text("changed bytes")
    with pytest.raises(ValueError, match="checksum"):
        provider.ingest_local(asset, source[1], authorized_root=source[1].parent)
    with pytest.raises(ValueError, match="root"):
        provider.ingest_local(asset, source[1], authorized_root=source[1].parent / "other")


def test_pose_copy_rights_do_not_grant_or_require_original_video_download(source):
    _, asset = imported(source)
    synthetic_grant(asset)
    origin = asset.dataset.media_licence
    origin.permissions.filter(usage=Usage.DOWNLOAD).update(decision=Decision.PROHIBITED)
    origin.permissions.filter(usage=Usage.STORAGE).update(decision=Decision.UNKNOWN)
    require_motion_use(asset, Usage.DOWNLOAD)
    require_motion_use(asset, Usage.STORAGE)
    assert origin.permissions.get(usage=Usage.DOWNLOAD).decision == Decision.PROHIBITED
    origin.permissions.filter(usage=Usage.DERIVATIVES).update(decision=Decision.UNKNOWN)
    with pytest.raises(PermissionDenied):
        require_motion_use(asset, Usage.DOWNLOAD)


@pytest.mark.parametrize("format", ["dwpose", "bvh", "fbx", "gltf", "smplx", "hamnosys", "sigml"])
def test_native_formats_preserved_as_bytes_never_claimed_decoded(source, settings, format):
    _, asset = imported(source)
    synthetic_grant(asset)
    path = source[1].with_suffix(FORMATS[format][0])
    path.write_bytes(b"Synthetic opaque unit bytes; not a real motion file")
    asset.source_format = format
    asset.metadata["payload_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    settings.MEDIA_ASSET_ROOT = path.parent / "private"
    provider = PrecomputedMotionProvider()
    provider.ingest_local(asset, path, authorized_root=path.parent)
    assert asset.verification == "verified_bytes" and asset.document["frames"] == []
    with pytest.raises(ValueError, match="decoder"):
        provider.preview(asset)


@pytest.mark.parametrize("format", ["mediapipe", "openpose"])
def test_converted_numeric_formats_require_explicit_layout_not_native_decoder_claim(
    source, settings, format
):
    _, asset = imported(source)
    synthetic_grant(asset)
    doc = json.loads(source[1].read_text())
    doc["source_format"] = format
    source[1].write_text(json.dumps(doc))
    asset.source_format = format
    asset.metadata["payload_sha256"] = hashlib.sha256(source[1].read_bytes()).hexdigest()
    asset.save()
    settings.MEDIA_ASSET_ROOT = source[1].parent / "private"
    call_command("ingest_motion_asset", asset.pk, str(source[1]), input_root=str(source[1].parent))
    asset.refresh_from_db()
    assert asset.verification == "decoded_json" and asset.document["source_format"] == format


def test_motion_terms_acceptance_does_not_clear_source_or_participant_rights(source):
    _, asset = imported(source)
    evidence = source[0].parent / "synthetic-unit-evidence.txt"
    evidence.write_text("Synthetic written test evidence only; not a real grant")
    data = {
        "asset_ids": [asset.pk],
        "decision": "allowed",
        "reference": "SYNTHETIC-ONLY",
        "reviewer": "Unit fixture",
        "verified_at": "2026-12-06T12:00:00+02:00",
        "evidence_file": evidence.name,
        "evidence_sha256": hashlib.sha256(evidence.read_bytes()).hexdigest(),
    }
    path = evidence.with_suffix(".json")
    path.write_text(json.dumps(data))
    call_command(
        "review_asset_terms", str(path), asset_kind="motion", attest_authorised_review=True
    )
    asset.refresh_from_db()
    assert data["evidence_sha256"] in asset.terms_evidence
    with pytest.raises(PermissionDenied):
        require_motion_use(asset, Usage.STORAGE)


@pytest.mark.parametrize(
    "change", ["nan", "confidence", "timing", "hand_count", "language", "claim", "track"]
)
def test_common_schema_rejects_bad_coordinates_timing_and_false_claims(change):
    doc = fixture_motion()
    person = doc["frames"][0]["people"][0]
    if change == "nan":
        person["landmarks"]["body"][0]["position"][0] = float("nan")
    elif change == "confidence":
        person["landmarks"]["face"][0]["confidence"] = 1.2
    elif change == "timing":
        doc["frames"][1]["ticks"] = 0
    elif change == "hand_count":
        person["landmarks"]["left_hand"].pop()
    elif change == "language":
        doc["signed_language"] = "ase"
    elif change == "claim":
        doc["is_bsl_translation"] = True
    else:
        doc["tracking"] = "frame_local"
    with pytest.raises(ValueError):
        validate_motion_document(doc)


def test_dwpose_numeric_bridge_preserves_values_fps_and_frame_local_identity():
    raw = {"num_persons": 1, "frame_width": 1280, "frame_height": 720}
    for key, n in [("body", 18), ("left_hand", 21), ("right_hand", 21), ("face", 68)]:
        raw[f"person_000_{key}_keypoints"] = [[0.0, 0.4]] * n
        raw[f"person_000_{key}_scores"] = [1.0] * n
    del raw["person_000_right_hand_keypoints"]
    raw["person_000_left_hand_scores"][0] = 0.0
    data = {"fps": 24, "frame_indices": [4, 5], "frame_payloads": [raw, copy.deepcopy(raw)]}
    doc = adapt_flat_dwpose(
        data,
        source_id="unit-only",
        coordinates=fixture_motion()["coordinates"],
        provenance={"test": True},
    )
    assert doc["fps"] == {"num": 24, "den": 1} and doc["frames"][0]["ticks"] == 4
    person = doc["frames"][0]["people"][0]
    assert person["landmarks"]["body"][0]["position"] == [0.0, 0.4]
    assert person["track_id"] is None
    assert motion_quality(doc)["missing"] == 42
    assert motion_quality(doc)["low_confidence"] == 2
    with pytest.raises(ValueError):
        adapt_flat_dwpose({"frames": []}, source_id="x", coordinates={}, provenance={})


def test_motion_api_authentication_and_synthetic_boundary(source, settings, client):
    response = client.get("/api/motion/synthetic/")
    assert response.status_code == 200
    assert response.json()["document"]["signed_language"] == "und"
    assert response.json()["document"]["is_bsl_translation"] is False
    assert client.post("/api/motion/synthetic/", {}).status_code == 405
    _, asset = imported(source)
    assert client.get(f"/api/motion/assets/{asset.pk}/").status_code == 403
    assert client.get("/api/motion/assets/").status_code == 403
    user = get_user_model().objects.create_user(username="motion-test-reviewer")
    client.force_login(user)
    assert client.get(f"/api/motion/assets/{asset.pk}/").status_code == 403
    synthetic_grant(asset)
    settings.MEDIA_ASSET_ROOT = source[1].parent / "private"
    PrecomputedMotionProvider().ingest_local(asset, source[1], authorized_root=source[1].parent)
    assert client.get(f"/api/motion/assets/{asset.pk}/").status_code == 200
    assert len(client.get("/api/motion/assets/").json()["assets"]) == 1
    asset.licence.permissions.filter(usage=Usage.VISUALISATION).update(decision=Decision.UNKNOWN)
    assert client.get("/api/motion/assets/").json()["assets"] == []
    assert client.get(f"/api/motion/assets/{asset.pk}/").status_code == 403
    asset.licence.permissions.filter(usage=Usage.VISUALISATION).update(decision=Decision.ALLOWED)
    asset.verification = "verified_bytes"
    asset.save()
    assert client.get(f"/api/motion/assets/{asset.pk}/").status_code == 409

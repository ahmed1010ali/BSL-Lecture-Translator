"""Synthetic contract/permission tests, distinct from actual media integration measurements."""

import copy
import json
from unittest.mock import patch

import pytest
from catalogue.models import Decision, Usage
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.test import Client
from django.utils import timezone
from processing.jobs import input_digest
from studio.models import LectureAuthorisation, SigningTrack, SigningVideoAuthorisation
from studio.pipeline import validated_config
from studio.signing.alignment import binding, issues
from studio.signing.media import geometry, metadata
from studio.signing.rights import require_grant, require_review, require_track
from studio.signing.service import enqueue, review_alignment, save_alignment
from studio.signing.tasks import preflight
from studio.storage import digest
from test_studio import grant, studio  # noqa: F401 - reuse existing isolated fixtures

pytestmark = pytest.mark.django_db


@pytest.fixture
def track(request, tmp_path):
    _, lecture = request.getfixturevalue("studio")
    user = get_user_model().objects.create_user(username="track-owner", is_staff=True)
    authorisation = LectureAuthorisation.objects.create(
        owner=user,
        video_sha256=lecture.source_sha256,
        licence=grant("media"),
        evidence="Own original technical unit fixture only",
        reviewer="Test",
        reviewed_at=timezone.now(),
        terms_accepted=True,
    )
    lecture.owner, lecture.authorisation, lecture.origin = user, authorisation, "authorised_upload"
    transcript = tmp_path / "original.vtt"
    transcript.write_text("Original unit fixture bytes", encoding="utf-8")
    lecture.transcript_path, lecture.transcript_sha256 = "original.vtt", digest(transcript)
    lecture.transcript_revision = 1
    lecture.cues = [
        {
            "id": "c1",
            "start_ms": 0,
            "end_ms": 30000,
            "speaker": None,
            "text": "Original unit fixture",
        }
    ]
    lecture.duration_ms = 30000
    lecture.save()
    source = tmp_path / "secondary.mp4"
    source.write_bytes(b"0000ftyp-isolated-non-media-unit-fixture")
    receipt = {
        "no_human_participants": True,
        "files": [{"role": "secondary_video", "sha256": digest(source), "path": "secondary.mp4"}],
    }
    manifest = tmp_path / "phase44/fixtures/manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps(receipt))
    licence = authorisation.licence
    licence.evidence = [{"technical_fixture_only": True}]
    licence.save()
    consent = SigningVideoAuthorisation.objects.create(
        owner=user,
        video_sha256=digest(source),
        source_type="technical_fixture",
        declared_language="und",
        licence=licence,
        provenance={"fixture_manifest_sha256": digest(manifest)},
        evidence="Exact own fixture only",
        reviewer="Fixture operator",
        reviewed_at=timezone.now(),
        terms_accepted=True,
    )
    return SigningTrack.objects.create(
        owner=user,
        lecture=lecture,
        authorisation=consent,
        source_type="technical_fixture",
        declared_language="und",
        source_sha256=digest(source),
        source_path="secondary.mp4",
        duration_ms=30000,
        frame_rate="24",
        timebase="1/12288",
        width=360,
        height=640,
        technical_status="verified",
        linguistic_status="not_applicable",
        distribution_status="prohibited",
        provenance=consent.provenance,
    )


def manifest(track, **changes):
    segment = {
        "kind": "signing",
        "timeline_start_ms": 0,
        "timeline_end_ms": 30000,
        "source_in_ms": 0,
        "source_out_ms": 30000,
        "meaning_start_ms": 0,
        "meaning_end_ms": 30000,
        "natural_duration_ms": 30000,
        "interpretation_offset_ms": 0,
        "cue_ids": ["c1"],
    }
    segment.update(changes)
    return binding(track, track.alignment_revision + 1, [segment])


def approved(track):
    saved, conflicts = save_alignment(track, manifest(track), track.alignment_revision)
    assert not conflicts
    track.refresh_from_db()
    review_alignment(track, track.owner, notes="Mathematical test alignment only; NOT BSL")
    saved.refresh_from_db()
    return saved


@pytest.mark.parametrize(
    "changes",
    [
        {"timeline_start_ms": -1},
        {"source_in_ms": -1},
        {"source_out_ms": 30001},
        {"interpretation_offset_ms": -1},
        {"natural_duration_ms": 29999},
        {"cue_ids": ["missing"]},
        {"timeline_end_ms": 30001},
        {"source_in_ms": True},
        {"source_in_ms": float("nan")},
        {"meaning_end_ms": 29000},
        {"cue_ids": []},
        {"rate": 2},
    ],
)
def test_invalid_alignment_never_fits_or_speeds_motion(track, changes):
    assert issues(manifest(track, **changes), track)


def test_coverage_gaps_and_order_are_explicit(track):
    value = manifest(track)
    value["segments"][0]["timeline_start_ms"] = 1000
    assert any(e["code"] == "overlap_or_unreviewed_gap" for e in issues(value, track))
    value = manifest(track)
    value["segments"].append(copy.deepcopy(value["segments"][0]))
    assert any(
        e["code"] == "source_intervals_out_of_order_or_repeated" for e in issues(value, track)
    )
    value = manifest(track, timeline_end_ms=28000, source_out_ms=28000, natural_duration_ms=28000)
    value["segments"].append(
        {
            "kind": "non_signing",
            "timeline_start_ms": 28000,
            "timeline_end_ms": 30000,
            "cue_ids": [],
            "reason": "Explicitly reviewed technical pause, no linguistic claim",
        }
    )
    assert not issues(value, track)
    value["segments"][1]["reason"] = ""
    assert issues(value, track)


def test_non_signing_does_not_replace_covered_spoken_meaning(track):
    value = binding(
        track,
        1,
        [
            {
                "kind": "non_signing",
                "timeline_start_ms": 0,
                "timeline_end_ms": 30000,
                "cue_ids": ["c1"],
                "reason": "Cannot stand for a translation",
            }
        ],
    )
    assert any(row["code"] == "missing_cue_coverage" for row in issues(value, track))


def test_known_fixture_cannot_use_another_licence_to_claim_bsl(track):
    consent = track.authorisation
    consent.source_type, consent.declared_language = "human_interpreter", "bfi"
    consent.licence.evidence = [{"unrelated_grant": True}]
    consent.licence.save()
    with pytest.raises(PermissionDenied, match="Known technical"):
        require_grant(consent)


def test_technical_track_and_grant_cannot_be_relabelled_bsl(track):
    require_track(track, composing=True, verify_file=True)
    with transaction.atomic(), pytest.raises(IntegrityError):
        SigningTrack.objects.filter(pk=track.pk).update(declared_language="bfi")
    track.authorisation.source_type = "human_interpreter"
    track.authorisation.declared_language = "bfi"
    with pytest.raises(PermissionDenied, match="fixture permission"):
        require_grant(track.authorisation)
    with pytest.raises(PermissionDenied):
        review_alignment(track, track.owner, notes="Bad approval", linguistic_approved=True)


def test_review_revisions_are_immutable_and_stale_jobs_fail(track):
    alignment = approved(track)
    require_review(alignment, track)
    render = enqueue(track, {})
    with pytest.raises(ValueError, match="immutable"):
        review_alignment(track, track.owner, notes="Overwrite review")
    render.job.status = "failed"
    render.job.save()
    value = manifest(track)
    save_alignment(track, value, track.alignment_revision)
    with pytest.raises(ValueError, match="revision"):
        preflight(render)


@pytest.mark.parametrize("field", ["source_sha256", "transcript_revision", "transcript_sha256"])
def test_binding_detects_changed_lecture_or_transcript(track, field):
    alignment = approved(track)
    if field == "source_sha256":
        track.lecture.source_sha256 = "f" * 64
    elif field == "transcript_revision":
        track.lecture.transcript_revision += 1
    else:
        track.lecture.transcript_sha256 = "f" * 64
    assert issues(alignment.document, track)


def test_changed_media_and_revoked_permissions_reject_cached_render(track, tmp_path):
    approved(track)
    render = enqueue(track, {})
    preflight(render, verify_file=True)
    track.authorisation.licence.permissions.filter(usage=Usage.DERIVATIVES).update(
        decision=Decision.UNKNOWN
    )
    with pytest.raises(PermissionDenied):
        preflight(render)
    track.authorisation.licence.permissions.filter(usage=Usage.DERIVATIVES).update(
        decision=Decision.ALLOWED
    )
    (tmp_path / "secondary.mp4").write_bytes(b"tampered")
    with pytest.raises(PermissionDenied):
        preflight(render, verify_file=True)


def test_owner_csrf_upload_and_protected_ranges(track):
    client = Client(enforce_csrf_checks=True)
    base = f"/api/studio/signing-tracks/{track.pk}/"
    assert client.get(base).status_code == 403
    client.force_login(track.owner)
    assert client.get(base).status_code == 200
    assert client.get(base + "video/", HTTP_RANGE="bytes=0-7").status_code == 206
    assert client.put(base + "alignment/", "{}", content_type="application/json").status_code == 403
    other = get_user_model().objects.create_user(username="wrong-owner")
    client.force_login(other)
    assert client.get(base).status_code == 404
    assert client.get(base + "video/").status_code == 404


def test_upload_uses_operator_metadata_and_actual_sha(track, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    client = Client()
    client.force_login(track.owner)
    base = f"/api/studio/lectures/{track.lecture_id}/signing-tracks/"
    payload = (tmp_path / "secondary.mp4").read_bytes()
    with patch("studio.signing.tasks.inspect_track.delay") as dispatched:
        response = client.post(
            base,
            {"video": SimpleUploadedFile("../../name.mp4", payload)},
            HTTP_X_SIGNING_SHA256=track.source_sha256,
        )
    assert response.status_code == 202
    assert response.json()["declared_language"] == "und"
    dispatched.assert_called_once()
    assert (
        client.post(
            base,
            {"video": SimpleUploadedFile("x.mp4", b"wrong")},
            HTTP_X_SIGNING_SHA256=track.source_sha256,
        ).status_code
        == 400
    )
    assert (
        client.post(
            base,
            {"video": SimpleUploadedFile("x.mp4", payload), "source_type": "human_interpreter"},
            HTTP_X_SIGNING_SHA256=track.source_sha256,
        ).status_code
        == 400
    )


@pytest.mark.parametrize("shape", [(360, 640), (640, 360)])
def test_full_frame_geometry_and_letterbox_are_independent_of_avatar(shape):
    result = geometry(validated_config({"avatar_size": 0.3}), 1280, 720, *shape)
    assert result["full_frame"] and not result["crop"]
    assert result["x"] + result["width"] <= 1280 and result["y"] + result["height"] <= 720


def test_custom_direct_position_uses_actual_source_geometry_and_protected_regions():
    config = validated_config(
        {
            "avatar_size": 0.3,
            "signing_position": [0.05, 0.05],
            "protected_regions": [[0.75, 0.8, 0.1, 0.1]],
        },
        independent=True,
    )
    result = geometry(config, 1280, 720, 360, 640)
    assert result["x"] == 64 and result["y"] == 36
    with pytest.raises(ValueError):
        validated_config({"avatar_crop": [0.1, 0.1, 0.5, 0.5]}, independent=True)
    with pytest.raises(ValueError, match="caption-safe"):
        validated_config({"burn_captions": True, "caption_safe": False}, independent=True)


def test_skipped_source_interval_requires_explicit_review_reason(track):
    track.lecture.cues = [
        {"id": "a", "start_ms": 0, "end_ms": 10000},
        {"id": "b", "start_ms": 10000, "end_ms": 30000},
    ]
    a = manifest(track)["segments"][0]
    a.update(
        timeline_end_ms=10000,
        source_out_ms=10000,
        natural_duration_ms=10000,
        meaning_end_ms=10000,
        cue_ids=["a"],
    )
    b = {
        **a,
        "timeline_start_ms": 10000,
        "timeline_end_ms": 29000,
        "source_in_ms": 11000,
        "source_out_ms": 30000,
        "natural_duration_ms": 19000,
        "meaning_start_ms": 10000,
        "meaning_end_ms": 30000,
        "cue_ids": ["b"],
    }
    value = binding(
        track,
        1,
        [
            a,
            b,
            {
                "kind": "non_signing",
                "timeline_start_ms": 29000,
                "timeline_end_ms": 30000,
                "cue_ids": [],
                "reason": "Reviewed end pause",
            },
        ],
    )
    assert any(row["code"] == "unexplained_source_gap" for row in issues(value, track))
    b["source_gap_reason"] = "Explicitly reviewed source pause"
    assert not issues(value, track)


def test_media_codec_timebase_and_framerate_contract():
    data = {
        "format": {"duration": "30"},
        "streams": [
            {
                "codec_type": "video",
                "codec_name": "h264",
                "avg_frame_rate": "24000/1001",
                "time_base": "1/24000",
                "width": 360,
                "height": 640,
            }
        ],
    }
    assert metadata(data)["frame_rate"] == "24000/1001"
    data["streams"][0]["codec_name"] = "unknown"
    with pytest.raises(ValueError):
        metadata(data)


def test_mutated_alignment_content_and_unauthorised_distribution_fields(track):
    alignment = approved(track)
    alignment.document["segments"][0]["cue_ids"] = []
    alignment.save()
    assert input_digest(alignment.document) != alignment.document_sha256
    with pytest.raises(ValueError):
        require_review(alignment, track)
    client = Client()
    client.force_login(track.owner)
    response = client.patch(
        f"/api/studio/signing-tracks/{track.pk}/",
        json.dumps({"distribution_status": "allowed"}),
        content_type="application/json",
    )
    assert response.status_code == 400

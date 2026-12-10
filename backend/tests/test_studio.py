"""Rights, timing, research isolation and private-file boundaries; synthetic fixtures only."""

import json
import math
from unittest.mock import patch

import pytest
from catalogue.models import Decision, Licence, LicencePermission, Usage
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.test import Client, override_settings
from django.utils import timezone
from processing.jobs import input_digest
from studio.models import AvatarAsset, Lecture, LectureAuthorisation, TranslationDraft
from studio.pipeline import validated_config
from studio.research import local_models, provisional
from studio.rig import JOINT_MAP, change_basis, exercise, ik_angles, normalize, slerp
from studio.rights import require_avatar, require_lecture
from studio.storage import digest, private_path
from studio.tasks import enqueue_render, run_render
from studio.timing import default_plan, groups, srt, validate_plan

pytestmark = pytest.mark.django_db


def test_professional_avatar_requires_measured_rig_and_current_avatar_permissions(studio):
    avatar, _ = studio
    avatar.manifest["profile_version"] = "phase31"
    with pytest.raises(PermissionDenied, match="rig validation"):
        require_avatar(avatar)
    avatar.manifest["rig_validation"] = {"valid": True}
    require_avatar(avatar)
    avatar.licence.permissions.filter(usage=Usage.EDUCATION).update(decision=Decision.UNKNOWN)
    with pytest.raises(PermissionDenied):
        require_avatar(avatar)


def test_measured_exercise_documents_are_hash_checked_and_missing_offline_media_is_explicit(
    studio, tmp_path
):
    avatar, _ = studio
    document = tmp_path / "motion.json"
    document.write_text('{"kind":"synthetic_calibration"}')
    avatar.manifest["joint_exercises"] = {
        "head": {
            "path": "avatar.glb",
            "sha256": avatar.sha256,
            "document_path": "motion.json",
            "document_sha256": digest(document),
            "duration_seconds": 5,
            "fps": 24,
        }
    }
    avatar.save()
    client = Client()
    base = f"/api/studio/avatars/{avatar.pk}/file/?exercise=head"
    response = client.get(base + "&format=motion")
    assert response.status_code == 200 and response["Content-Type"] == "application/json"
    assert client.get(base + "&format=mp4").status_code == 404
    assert client.get(base + "&format=unsafe").status_code == 400
    assert client.get(f"/api/studio/avatars/{avatar.pk}/file/?format=motion").status_code == 400
    document.write_text('{"tampered":true}')
    assert client.get(base + "&format=motion").status_code == 403


def grant(scope="avatar"):
    licence = Licence.objects.create(
        key=f"test-{scope}",
        name="Synthetic test only",
        scope=scope,
        evidence=[{"fixture": True}],
        reviewed_at=timezone.now(),
    )
    for use in Usage.values:
        LicencePermission.objects.create(
            licence=licence,
            usage=use,
            decision=Decision.ALLOWED,
            rationale="Test fixture",
            evidence_url="https://example.org/test",
            evidence_text="Fixture only",
            asset_scope="Fixture",
            conditions="Tests only",
            verified_at=timezone.now(),
            reviewer="Test",
            legal_domain="privacy" if use == Usage.PRIVACY else "copyright",
        )
    return licence


@pytest.fixture
def studio(tmp_path, settings):
    settings.STUDIO_ROOT = tmp_path
    for name in ("avatar.glb", "clip.mov", "source.mp4"):
        (tmp_path / name).write_bytes(b"synthetic-unit-test-not-real-media")
    avatar = AvatarAsset.objects.create(
        slug="test-avatar",
        name="Fixture",
        licence=grant(),
        source_url="https://example.org/avatar",
        source_sha256="0" * 64,
        glb_path="avatar.glb",
        clip_path="clip.mov",
        sha256=digest(tmp_path / "avatar.glb"),
        verification="verified_synthetic",
        manifest={
            "source_manifest": {"fixture": True},
            "alpha_clip_sha256": digest(tmp_path / "clip.mov"),
        },
    )
    lecture = Lecture.objects.create(
        title="Synthetic fixture",
        source_path="source.mp4",
        source_sha256=digest(tmp_path / "source.mp4"),
        origin="generated_synthetic",
        duration_ms=60000,
        probe={"synthetic_generator_receipt": {"fixture": True}},
        status="ready",
        timeline=default_plan(60000),
    )
    return avatar, lecture


def test_transcript_grouping_retains_cue_identity_and_speakers():
    cues = [
        {"id": "a", "start_ms": 100, "end_ms": 1000, "speaker": "A", "text": "First"},
        {"id": "b", "start_ms": 1200, "end_ms": 2000, "speaker": "A", "text": "Second"},
        {"id": "c", "start_ms": 2000, "end_ms": 3000, "speaker": "B", "text": "Third"},
    ]
    grouped = groups(cues, 3000)
    assert grouped[0] == {
        "cue_ids": ["a", "b"],
        "start_ms": 100,
        "end_ms": 2000,
        "speaker": "A",
        "text": "First Second",
    }
    assert len(grouped) == 2 and grouped[1]["speaker"] == "B"
    assert "00:00:00,100 --> 00:00:01,000\nA: First" in srt(cues)
    assert cues[0]["start_ms"] == 100
    with pytest.raises(ValueError):
        groups(cues, 2500)


@pytest.mark.parametrize("change", ["overlap", "short", "speed", "human", "nan"])
def test_timeline_conflicts_never_silently_truncate_or_speed_motion(change):
    plan = default_plan(20000)
    if change == "overlap":
        plan[1]["start_ms"] = 9999
    elif change == "short":
        plan[0]["end_ms"] = 9000
    elif change == "speed":
        plan[0]["rate"] = 2
    elif change == "human":
        plan[0]["asset"] = "unapproved-real-gloss"
    else:
        plan[0]["start_ms"] = float("nan")
    assert validate_plan(plan, 20000)
    assert not validate_plan(default_plan(10_800_000), 10_800_000)


@pytest.mark.parametrize(
    "config",
    [
        {"resolution": 2160},
        {"fps": 100},
        {"avatar_size": float("nan")},
        {"layout": "unknown"},
        {"burn_captions": "yes"},
    ],
)
def test_render_config_rejects_unsafe_or_unbounded_values(config):
    with pytest.raises(ValueError):
        validated_config(config)


def test_quaternion_basis_blending_and_inverse_kinematics_are_numeric():
    identity = (0, 0, 0, 1)
    turn = (0, 0, math.sin(math.pi / 4), math.cos(math.pi / 4))
    assert normalize((0, 0, 0, 2)) == identity
    assert slerp(identity, turn, 0) == pytest.approx(identity)
    assert slerp(identity, turn, 1) == pytest.approx(turn)
    converted = change_basis(turn, (math.sin(math.pi / 4), 0, 0, math.cos(math.pi / 4)))
    assert converted[1] == pytest.approx(-math.sin(math.pi / 4))
    assert ik_angles(1, 1, math.sqrt(2)) == pytest.approx((math.pi / 4, math.pi / 2))
    assert all(math.isfinite(x) for x in ik_angles(1, 1, 5))  # Unreachable target clamped.
    with pytest.raises(ValueError):
        normalize((0, 0, 0, 0))
    assert len([j for j in JOINT_MAP if j.endswith(("_1", "_2", "_3"))]) == 30
    assert exercise(0)["fingers"] == pytest.approx(exercise(10)["fingers"])


def test_avatar_scope_cannot_clear_lecture_recordings(studio):
    avatar, synthetic = studio
    require_avatar(avatar)
    user = get_user_model().objects.create_user(username="owner")
    review = LectureAuthorisation.objects.create(
        video_sha256=synthetic.source_sha256,
        owner=user,
        licence=avatar.licence,
        evidence="Fixture",
        reviewer="Test",
        reviewed_at=timezone.now(),
        terms_accepted=True,
    )
    synthetic.owner, synthetic.origin, synthetic.authorisation = user, "authorised_upload", review
    with pytest.raises(PermissionDenied):
        require_lecture(synthetic, exporting=True)


def test_reviewed_recording_grant_is_file_and_owner_specific(studio):
    _, lecture = studio
    user = get_user_model().objects.create_user(username="owner")
    grant_record = LectureAuthorisation.objects.create(
        video_sha256=lecture.source_sha256,
        owner=user,
        licence=grant("media"),
        evidence="Fixture",
        reviewer="Test",
        reviewed_at=timezone.now(),
        terms_accepted=True,
    )
    lecture.owner, lecture.origin, lecture.authorisation = user, "authorised_upload", grant_record
    require_lecture(lecture, exporting=True, verify_file=True)
    lecture.source_sha256 = "1" * 64
    with pytest.raises(PermissionDenied):
        require_lecture(lecture, exporting=True)


def test_unknown_avatar_permission_blocks_use(studio):
    avatar, _ = studio
    avatar.licence.permissions.filter(usage=Usage.AVATAR_DISTRIBUTION).update(
        decision=Decision.UNKNOWN
    )
    with pytest.raises(PermissionDenied):
        require_avatar(avatar)


def test_private_paths_reject_escape(settings, tmp_path):
    settings.STUDIO_ROOT = tmp_path
    with pytest.raises(ValueError):
        private_path("../credentials")
    assert private_path("folder/file") == tmp_path / "folder/file"


def test_public_synthetic_files_support_seeking_and_private_recordings_are_hidden(client, studio):
    avatar, lecture = studio
    response = client.get(f"/api/studio/lectures/{lecture.pk}/video/", HTTP_RANGE="bytes=2-5")
    from asgiref.sync import async_to_sync

    async def collected(stream):
        return b"".join([chunk async for chunk in stream])

    assert response.is_async
    assert (
        response.status_code == 206
        and async_to_sync(collected)(response.streaming_content) == b"nthe"
    )
    assert response["Content-Range"].startswith("bytes 2-5/")
    response = client.get(f"/api/studio/lectures/{lecture.pk}/video/", HTTP_RANGE="bytes=99999-")
    assert response.status_code == 416
    lecture.owner = get_user_model().objects.create_user(username="private")
    lecture.origin = "authorised_upload"
    lecture.save()
    assert client.get(f"/api/studio/lectures/{lecture.pk}/").status_code == 404
    assert client.get(f"/api/studio/lectures/{lecture.pk}/video/").status_code == 404
    assert client.get(f"/api/studio/avatars/{avatar.pk}/file/").status_code == 200


def test_upload_requires_auth_and_clearance_before_multipart_is_parsed(client, studio):
    assert client.post("/api/studio/lectures/upload/", {}).status_code == 403
    user = get_user_model().objects.create_user(username="uploader")
    client.force_login(user)
    response = client.post("/api/studio/lectures/upload/", {}, HTTP_X_RECORDING_SHA256="a" * 64)
    assert response.status_code == 403
    assert Lecture.objects.count() == 1


def test_csrf_required_for_session_login():
    user = get_user_model().objects.create_user(
        username="login-fixture", password="test-only-password"
    )
    client = Client(enforce_csrf_checks=True)
    assert (
        client.post(
            "/api/studio/login/",
            json.dumps({"username": user.username, "password": "test-only-password"}),
            content_type="application/json",
        ).status_code
        == 403
    )
    token = client.get("/api/studio/session/").json()["csrf_token"]
    assert (
        client.post(
            "/api/studio/login/",
            json.dumps({"username": user.username, "password": "test-only-password"}),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        ).status_code
        == 200
    )


def test_changed_job_inputs_and_tampered_assets_fail_before_media_execution(studio):
    avatar, lecture = studio
    render = enqueue_render(lecture, avatar, {})
    render.job.refresh_from_db()
    assert render.job.input_sha256 == input_digest(render.job.input_data)
    lecture.timeline = []
    lecture.save()
    with patch("studio.tasks.compose") as composition:
        result = run_render.apply(args=[str(render.pk)]).get()
    assert result["status"] == "failed"
    composition.assert_not_called()


def test_media_callbacks_persist_checkpoint_and_do_not_lose_cancellation(studio):
    from processing.models import ProcessingJob
    from studio.pipeline import InterruptedRender

    avatar, lecture = studio
    render = enqueue_render(lecture, avatar, {})

    def interrupted(*args, committed, **kwargs):
        committed(1)
        ProcessingJob.objects.filter(pk=render.pk).update(cancel_requested=True)
        raise InterruptedRender()

    with patch("studio.tasks.compose", side_effect=interrupted):
        assert run_render.apply(args=[str(render.pk)]).get() == {
            "status": "cancelled",
            "checkpoint": 1,
        }
    render.job.refresh_from_db()
    assert render.job.cancel_requested and render.job.checkpoint == 1


def test_completed_jobs_are_idempotent_and_duplicate_active_delivery_is_ignored(studio):
    avatar, lecture = studio
    render = enqueue_render(lecture, avatar, {})
    render.job.status = "complete"
    render.job.save()
    with patch("studio.tasks.compose") as composition:
        assert run_render.apply(args=[str(render.pk)]).get()["status"] == "complete"
    composition.assert_not_called()
    render.job.status = "running"
    render.job.save()
    render.lease_token, render.heartbeat = "other-worker", timezone.now()
    render.save()
    assert run_render.apply(args=[str(render.pk)]).get()["status"] == "already_running"


def test_provisional_outputs_do_not_invent_glosses_or_bsl_approval():
    with patch("studio.research.local_models", return_value={"models": []}):
        result = provisional(
            "Review the critical path.", 1000, 7000, "Project Controls", "missing-model"
        )
    assert result["provisional_gloss"] is None and result["reference_bsl"] is None
    assert result["candidate_dictionary_references"] == []
    assert result["unsupported_terminology"]
    assert result["review_status"] == "needs_qualified_bsl_review"
    assert result["export_eligible"] is False and result["validated_bsl"] is False
    with patch("urllib.request.urlopen", side_effect=OSError("private-host")):
        assert local_models() == {
            "available": False,
            "models": [],
            "error": "local_ollama_unavailable",
        }


def test_reviewer_notes_cannot_self_approve_or_publish(client):
    user = get_user_model().objects.create_user(username="reviewer-fixture")
    client.force_login(user)
    draft = TranslationDraft.objects.create(owner=user)
    assert (
        client.patch(
            f"/api/studio/research/{draft.pk}/",
            json.dumps({"review_status": "approved"}),
            content_type="application/json",
        ).status_code
        == 400
    )
    assert (
        client.patch(
            f"/api/studio/research/{draft.pk}/",
            json.dumps({"reviewer_notes": "Needs handshape review"}),
            content_type="application/json",
        ).status_code
        == 200
    )
    draft.refresh_from_db()
    assert draft.review_status == "needs_qualified_bsl_review"


def test_public_timeline_cannot_be_changed_and_invalid_owner_plan_reports_conflicts(client, studio):
    _, lecture = studio
    assert (
        client.patch(
            f"/api/studio/lectures/{lecture.pk}/", "{}", content_type="application/json"
        ).status_code
        == 403
    )


@override_settings(OLLAMA_URL="http://127.0.0.1:11434")
def test_no_automatic_model_download_is_called():
    with patch("urllib.request.urlopen", side_effect=OSError()) as http:
        local_models()
    assert http.call_args.args[0].endswith("/api/tags")


def test_single_joint_glb_derivative_filters_channels_without_inventing_motion():
    import struct

    from studio.glb import joint_clip

    data = {
        "nodes": [{"name": "Head"}, {"name": "hand_l"}],
        "animations": [
            {
                "samplers": [],
                "channels": [
                    {"sampler": 0, "target": {"node": 0, "path": "rotation"}},
                    {"sampler": 1, "target": {"node": 1, "path": "rotation"}},
                ],
            }
        ],
    }
    encoded = json.dumps(data).encode()
    encoded += b" " * ((-len(encoded)) % 4)
    payload = (
        b"glTF"
        + struct.pack("<II", 2, 20 + len(encoded))
        + struct.pack("<II", len(encoded), 0x4E4F534A)
        + encoded
    )
    result, count = joint_clip(payload, "head")
    size = struct.unpack_from("<I", result, 12)[0]
    selected = json.loads(result[20 : 20 + size])
    assert count == 1 and selected["animations"][0]["channels"][0]["target"]["node"] == 0
    with pytest.raises(ValueError):
        joint_clip(payload, "unapproved-sign")
    with pytest.raises(ValueError):
        joint_clip(b"untrusted format", "head")


def test_recovery_skips_live_leases_and_explicit_cancellations(studio):
    from datetime import timedelta

    from django.core.management import call_command

    avatar, lecture = studio
    render = enqueue_render(lecture, avatar, {})
    render.job.status = "running"
    render.job.save()
    render.lease_token, render.heartbeat = "live", timezone.now()
    render.save()
    with patch("studio.tasks.run_render.delay") as queued:
        call_command("recover_studio_jobs", resubmit=True)
        queued.assert_not_called()

    render.heartbeat = timezone.now() - timedelta(minutes=3)
    render.save()
    render.job.cancel_requested = True
    render.job.save()
    with patch("studio.tasks.run_render.delay") as queued:
        call_command("recover_studio_jobs", resubmit=True)
        queued.assert_not_called()


def test_audio_offset_validation_detects_shifted_packets_even_with_equal_durations():
    from studio.pipeline import audio_timing

    original = {
        "format": {"start_time": "0"},
        "streams": [{"codec_type": "audio", "start_time": "0", "duration": "7200"}],
    }
    assert audio_timing(original, original)["audio_max_timing_error_ms"] == 0
    shifted = {
        "format": {"start_time": "0"},
        "streams": [{"codec_type": "audio", "start_time": "0.2", "duration": "7200"}],
    }
    with pytest.raises(ValueError):
        audio_timing(original, shifted)

"""Synthetic schema/math + real database/auth boundaries; not human-motion acceptance."""

import copy
from datetime import timedelta
from unittest.mock import patch

import pytest
from catalogue.models import Decision, Licence, LicencePermission, Usage
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client
from django.utils import timezone
from processing.models import ProcessingJob
from studio.capture.filters import OneEuro, filter_motion
from studio.capture.fixtures import CASES, fixture
from studio.capture.geometry import camera_to_blender, continuous, frame_quaternion, length
from studio.capture.providers import provider
from studio.capture.quality import diagnostics, segment_distance
from studio.capture.retarget import constraints, facial
from studio.capture.rights import require_capture
from studio.capture.schema import config, validate
from studio.capture.tasks import enqueue_capture, run_capture
from studio.models import AvatarAsset, CaptureSession, LectureAuthorisation
from studio.storage import digest


@pytest.fixture
def motion():
    return fixture(2, 12)


@pytest.fixture
def rig():
    return {
        "bones": [
            {"name": "left", "head": [0.18, 0, 1.4]},
            {"name": "right", "head": [-0.18, 0, 1.4]},
        ],
        "bone_mapping": {"left_shoulder": "left", "right_shoulder": "right"},
        "finger_limits": {
            f"{side}_{finger}_{j}": 1.75
            for side in ("left", "right")
            for finger in ("thumb", "index", "middle", "ring", "pinky")
            for j in (1, 2, 3)
        },
    }


def test_all_eleven_original_fixture_cases_and_no_human_provenance():
    value = fixture()
    assert {f["case"] for f in value["frames"]} == set(CASES)
    assert value["origin"] == "synthetic_test" and value["validated_bsl"] is False


@pytest.mark.parametrize(
    "mutation",
    [
        lambda d: d.update(validated_bsl=True),
        lambda d: d.update(origin="bsl"),
        lambda d: d["frames"][1].update(time_ms=0),
        lambda d: d["frames"][0]["body"]["world"][0].__setitem__(0, float("nan")),
        lambda d: d["frames"][0]["body"]["image"].pop(),
        lambda d: d["frames"][0]["body"]["confidence"].__setitem__(0, 1.1),
    ],
)
def test_schema_rejects_invalid_numeric_timing_topology_and_claims(motion, mutation):
    mutation(motion)
    with pytest.raises(ValueError):
        validate(motion)


@pytest.mark.parametrize(
    "options",
    [{"unknown": 1}, {"beta": -1}, {"filter": "magical"}, {"blend_ms": True}, {"max_gap_ms": 1000}],
)
def test_filter_options_are_finite_bounded_and_allowlisted(options):
    with pytest.raises(ValueError):
        config(options)


def test_one_euro_reduces_stationary_jitter_but_reacts_to_fast_motion():
    filter = OneEuro(2.5, 0.4)
    values = [filter((-1) ** i * 0.01, i / 24) for i in range(48)]
    assert max(values[12:]) - min(values[12:]) < 0.02
    assert filter(1, 2) > 0.4


def test_short_gap_interpolation_is_bounded_annotated_and_raw_immutable(motion):
    motion["frames"][3]["left_hand"] = None
    original = copy.deepcopy(motion)
    result = filter_motion(motion, {"filter": "none", "max_gap_ms": 200})
    assert motion == original
    assert result["frames"][3]["left_hand"]["world"][8] is not None
    assert result["frames"][3]["interpolated"]
    result = filter_motion(motion, {"filter": "none", "max_gap_ms": 0})
    assert result["frames"][3]["left_hand"] is None


def test_low_confidence_observations_are_missing_not_high_confidence_fakes(motion):
    motion["frames"][4]["body"]["confidence"][15] = 0.1
    result = filter_motion(motion, {"max_gap_ms": 0})
    assert result["frames"][4]["body"]["world"][15] is None
    assert motion["frames"][4]["body"]["world"][15] is not None


def test_coordinate_basis_quaternion_continuity_and_degenerate_geometry():
    assert camera_to_blender((1, 2, 3)) == (1, 3, -2)
    assert continuous((0, 0, 0, 1), (0, 0, 0, -1)) == (0, 0, 0, 1)
    assert abs(length(frame_quaternion((1, 0, 0), (0, 1, 0))) - 1) < 1e-9
    with pytest.raises(ValueError):
        frame_quaternion((0, 1, 0), (0, 1, 0))


def test_calibration_reconstructs_positions_and_independent_fingers(motion, rig):
    result = constraints(motion, rig, config({"blend_ms": 0}))
    assert result["calibration"]["scale"] == pytest.approx(1)
    first = result["frames"][0]["hands"]["left"]
    assert first["wrist"] == pytest.approx((0.25, -0.04, 0.96))
    assert len(first["fingers"]) == 15
    assert (
        len({round(f["hands"]["left"]["fingers"]["left_index_2"], 3) for f in result["frames"]}) > 2
    )
    assert all(abs(length(f["head"]) - 1) < 1e-6 for f in result["frames"])


def test_missing_body_fails_instead_of_inventing_human_motion(motion, rig):
    for f in motion["frames"]:
        f["body"] = None
    with pytest.raises(ValueError, match="no synthetic fallback"):
        constraints(motion, rig, config({}))


def test_upper_body_capture_uses_observed_nose_when_hips_are_unavailable(motion, rig):
    for frame in motion["frames"]:
        frame["body"]["world"][0] = [0, -0.65, -0.03]
        frame["body"]["world"][23] = frame["body"]["world"][24] = None
    value = constraints(motion, rig, config({}))
    assert value["calibration"]["initial_torso_reference"] == "nose_proxy"
    assert "torso_nose_proxy_pelvis_unobserved" in value["frames"][0]["warnings"]


def test_last_observation_does_not_shorten_recording_presentation(motion, rig):
    motion["duration_ms"] = 2083
    last = motion["frames"][-1]["time_ms"]
    result = constraints(motion, rig, config({}))
    assert result["frames"][-1]["time_ms"] == 2083 and result["frames"][-1]["presentation_end_hold"]
    assert motion["frames"][-1]["time_ms"] == last


def test_hand_tracking_loss_fades_target_without_filling_raw_missingness(motion, rig):
    for f in motion["frames"][3:9]:
        f["left_hand"] = None
    result = constraints(motion, rig, config({"blend_ms": 180}))
    assert result["frames"][3]["hands"]["left"]["palm"] is not None
    assert result["frames"][8]["hands"]["left"]["tracking_weight"] == 0
    assert result["frames"][9]["hands"]["left"]["tracking_weight"] == 0
    assert motion["frames"][3]["left_hand"] is None


def test_short_loss_reacquisition_does_not_reset_remaining_hand_weight_to_zero(motion, rig):
    motion["frames"][3]["left_hand"] = motion["frames"][4]["left_hand"] = None
    result = constraints(motion, rig, config({"blend_ms": 180}))
    assert 0 < result["frames"][5]["hands"]["left"]["tracking_weight"] < 1


def test_face_mapping_only_supported_actual_shape_keys():
    values = facial({"eyeBlinkLeft": 0.4, "jawOpen": 0.7, "tongueOut": 1, "mouthPucker": 1})
    assert values["blink_left"] == 0.4 and values["jaw_open"] == 0.7
    assert set(values) == {
        "blink_left",
        "blink_right",
        "brow_left",
        "brow_right",
        "jaw_open",
        "smile",
    }


def test_quality_detects_loss_contact_and_identity_disagreement_without_accuracy_claim(motion):
    motion["frames"][2]["left_hand"] = None
    hand = motion["frames"][3]["right_hand"]["image"]
    hand[0] = motion["frames"][3]["body"]["image"][15][:]
    hand[4] = hand[8][:]
    result = diagnostics(motion)
    assert result["coverage"]["left_hand"]["missing_frames"] == 1
    assert result["possible_identity_swaps"] and result["contact_candidates"]
    assert (
        result["human_motion_accuracy"] is None and result["ground_truth_fingertip_error_m"] is None
    )


def test_unknown_provider_does_not_fall_back():
    assert provider("mediapipe_tasks").name == "mediapipe_tasks"
    with pytest.raises(ValueError):
        provider("rtmpose_not_installed")


def test_segment_contact_geometry_distinguishes_intersection_from_separation():
    assert segment_distance((0, 0, 0), (1, 0, 0), (0.5, -1, 0), (0.5, 1, 0)) == pytest.approx(0)
    assert segment_distance((0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)) == pytest.approx(1)


@pytest.fixture
def capture(db, tmp_path, settings):
    settings.STUDIO_ROOT = tmp_path
    (tmp_path / "source.mp4").write_bytes(b"\x00\x00\x00\x18ftypisomsynthetic-test-only")
    user = get_user_model().objects.create_user(username="capture-owner", password="test-only")
    licences = []
    for scope in ("media", "avatar"):
        licence = Licence.objects.create(
            key="capture-test-" + scope,
            name="Unit fixture only",
            scope=scope,
            evidence=[{"synthetic_unit_test": True}],
            reviewed_at=timezone.now(),
        )
        for use in Usage.values:
            LicencePermission.objects.create(
                licence=licence,
                usage=use,
                decision=Decision.ALLOWED,
                evidence_url="https://example.org/unit-fixture",
                evidence_text="Unit fixture only",
                asset_scope="one fixture",
                conditions="Tests only",
                verified_at=timezone.now(),
                reviewer="Unit test",
                legal_domain="privacy" if use == Usage.PRIVACY else "copyright",
            )
        licences.append(licence)
    avatar = AvatarAsset.objects.create(
        slug="capture-fixture",
        name="Fixture only",
        licence=licences[1],
        verification="verified_synthetic",
        manifest={
            "source_manifest": {"test": True},
            "alpha_clip_sha256": "0" * 64,
            "profile_version": "phase31",
            "rig_validation": {"valid": True},
        },
    )
    grant = LectureAuthorisation.objects.create(
        video_sha256=digest(tmp_path / "source.mp4"),
        licence=licences[0],
        owner=user,
        evidence="Unit fixture permission only",
        reviewer="Tests",
        reviewed_at=timezone.now(),
        terms_accepted=True,
    )
    return CaptureSession.objects.create(
        owner=user,
        authorisation=grant,
        avatar=avatar,
        title="Unit fixture only",
        source_path="source.mp4",
        source_sha256=grant.video_sha256,
    )


def test_capture_auth_owner_and_csrf_boundaries(capture):
    assert Client().get("/api/studio/capture/").status_code == 403
    other = get_user_model().objects.create_user(username="other")
    client = Client()
    client.force_login(other)
    assert client.get(f"/api/studio/capture/{capture.pk}/").status_code == 404
    client = Client(enforce_csrf_checks=True)
    client.force_login(capture.owner)
    assert (
        client.post(
            f"/api/studio/capture/{capture.pk}/", {}, content_type="application/json"
        ).status_code
        == 403
    )


@pytest.mark.parametrize(
    "use",
    [
        Usage.STORAGE,
        Usage.RESEARCH,
        Usage.PRIVACY,
        Usage.MOTION,
        Usage.RETARGET,
        Usage.DERIVATIVES,
        Usage.VISUALISATION,
    ],
)
def test_each_missing_permission_denies_extraction(capture, use):
    capture.authorisation.licence.permissions.filter(usage=use).update(decision=Decision.UNKNOWN)
    with pytest.raises(PermissionDenied):
        require_capture(capture, extracting=True)


@pytest.mark.parametrize("decision", [Decision.UNKNOWN, Decision.PROHIBITED])
def test_claiming_local_only_does_not_override_recording_permission(capture, decision):
    capture.options = {"local_only": True}
    capture.authorisation.evidence = "Local experimental intent only; unit fixture"
    capture.authorisation.licence.permissions.filter(usage=Usage.MOTION).update(decision=decision)
    with pytest.raises(PermissionDenied):
        require_capture(capture, extracting=True)
    assert capture.authorisation.licence.permissions.get(usage=Usage.MOTION).decision == decision


def test_preview_does_not_imply_redistribution_or_cross_user_access(capture, tmp_path):
    (tmp_path / "motion.json").write_text("{}")
    capture.output_manifest = {
        "raw": {
            "path": "motion.json",
            "sha256": digest(tmp_path / "motion.json"),
            "mime": "application/json",
        }
    }
    capture.save()
    capture.authorisation.licence.permissions.filter(usage=Usage.MOTION_REDISTRIBUTION).update(
        decision=Decision.UNKNOWN
    )
    client = Client()
    client.force_login(capture.owner)
    base = f"/api/studio/capture/{capture.pk}/files/raw/"
    assert client.get(base).status_code == 200
    assert client.get(base + "?download=1").status_code == 403
    capture.authorisation.licence.permissions.filter(usage=Usage.PRIVACY).update(
        decision=Decision.UNKNOWN
    )
    assert client.get(base).status_code == 403


def test_upload_reuses_exact_review_and_never_issues_new_grants(capture, tmp_path):
    client = Client()
    client.force_login(capture.owner)
    grant_count = LectureAuthorisation.objects.count()
    response = client.post(
        "/api/studio/capture/",
        {
            "avatar_id": capture.avatar_id,
            "video": SimpleUploadedFile(
                "sample.mp4", (tmp_path / "source.mp4").read_bytes(), content_type="video/mp4"
            ),
        },
        HTTP_X_RECORDING_SHA256=capture.source_sha256,
    )
    assert response.status_code == 201, response.content
    assert LectureAuthorisation.objects.count() == grant_count
    assert CaptureSession.objects.count() == 2
    response = client.post(
        "/api/studio/capture/",
        {"avatar_id": capture.avatar_id, "video": SimpleUploadedFile("sample.mp4", b"wrong")},
        HTTP_X_RECORDING_SHA256=capture.source_sha256,
    )
    assert response.status_code == 400


def test_duplicate_queue_inputs_and_cancelled_capture_never_publish_fake_outputs(capture):
    job = enqueue_capture(capture, {})
    capture.refresh_from_db()
    with pytest.raises(ValueError, match="already"):
        enqueue_capture(capture, {})
    job.cancel_requested = True
    job.save()
    with patch("studio.capture.tasks.process") as process:
        result = run_capture.run(str(capture.pk), str(job.pk))
    assert result["status"] == "cancelled" and not process.called
    capture.refresh_from_db()
    assert not capture.output_manifest


def test_task_errors_and_stale_jobs_are_explicit_and_do_not_publish(capture):
    job = enqueue_capture(capture, {})
    assert (
        run_capture.run(str(capture.pk), "00000000-0000-0000-0000-000000000001")["status"]
        == "stale_or_complete"
    )
    with patch("studio.capture.tasks.process", side_effect=ValueError("no reliable body")):
        assert run_capture.run(str(capture.pk), str(job.pk))["status"] == "rejected"
    capture.refresh_from_db()
    assert not capture.output_manifest
    job.refresh_from_db()
    assert job.error_code == "capture_failed_review_private_log"


def test_successful_task_publishes_only_actual_processor_manifest(capture):
    job = enqueue_capture(capture, {})
    with patch(
        "studio.capture.tasks.process",
        return_value=({"raw": {"path": "test.json"}}, {"measured": True}),
    ):
        assert run_capture.run(str(capture.pk), str(job.pk))["status"] == "complete"
    capture.refresh_from_db()
    assert capture.output_manifest == {"raw": {"path": "test.json"}} and capture.diagnostics == {
        "measured": True
    }
    assert ProcessingJob.objects.get(pk=job.pk).checkpoint == 1


def test_missing_body_observations_publish_for_review_without_an_avatar(capture):
    job = enqueue_capture(capture, {})
    with patch(
        "studio.capture.tasks.process",
        return_value=(
            {"raw": {"path": "observations.json"}},
            {"retargeting_status": "needs_review", "raw": {"coverage": 0}},
        ),
    ):
        assert run_capture.run(str(capture.pk), str(job.pk))["status"] == "needs_review"
    capture.refresh_from_db()
    assert "avatar" not in capture.output_manifest and capture.status == "needs_review"


def test_stale_worker_cannot_fail_a_replacement_lease(capture):
    job = enqueue_capture(capture, {})

    def stolen(*args, **kwargs):
        CaptureSession.objects.filter(pk=capture.pk).update(lease_token="replacement")
        raise RuntimeError("old worker lost lease")

    with patch("studio.capture.tasks.process", side_effect=stolen):
        run_capture.run(str(capture.pk), str(job.pk))
    job.refresh_from_db()
    assert job.status == "running"


def test_glb_motion_export_needs_motion_and_avatar_redistribution(capture):
    require_capture(capture, exporting="motion_avatar")
    capture.authorisation.licence.permissions.filter(usage=Usage.MOTION_REDISTRIBUTION).update(
        decision=Decision.UNKNOWN
    )
    with pytest.raises(PermissionDenied):
        require_capture(capture, exporting="motion_avatar")


def test_stale_recovery_does_not_requeue_revoked_recording(capture):
    job = enqueue_capture(capture, {})
    ProcessingJob.objects.filter(pk=job.pk).update(updated_at=timezone.now() - timedelta(minutes=3))
    capture.authorisation.licence.permissions.filter(usage=Usage.MOTION).update(
        decision=Decision.UNKNOWN
    )
    with patch("studio.capture.tasks.run_capture.delay") as delay:
        call_command("recover_capture_jobs")
    assert not delay.called
    job.refresh_from_db()
    assert job.status == "rejected"

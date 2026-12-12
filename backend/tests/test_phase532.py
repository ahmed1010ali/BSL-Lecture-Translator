"""Isolated technical fixtures only; no processing or approval of acquired human recordings."""

import copy
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from catalogue.models import Decision, Licence, LicencePermission, Usage
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.utils import timezone
from studio.capture.batch import CaptureContext, output_path, run_batch, validate_batch
from studio.capture.fixtures import fixture
from studio.capture.observations import observation_report
from studio.capture.pipeline import process
from studio.capture.rights import require_capture
from studio.capture.source import probe_capture
from studio.models import LectureAuthorisation
from studio.storage import atomic_json, digest, private_path


@pytest.fixture
def context(db, tmp_path, settings):
    settings.STUDIO_ROOT = tmp_path
    source = tmp_path / "technical.webm"
    source.write_bytes(b"\x1aE\xdf\xa3Unit test bytes; not a real video or BSL sample")
    owner = get_user_model().objects.create_user(username="phase532-unit-owner")
    licence = Licence.objects.create(
        key="phase532-unit-media",
        scope="media",
        name="Test only",
        evidence=[{"test": True}],
        reviewed_at=timezone.now(),
    )
    for usage in Usage.values:
        LicencePermission.objects.create(
            licence=licence,
            usage=usage,
            decision=Decision.ALLOWED
            if usage
            in {Usage.STORAGE, Usage.RESEARCH, Usage.PRIVACY, Usage.MOTION, Usage.DERIVATIVES}
            else Decision.UNKNOWN,
            rationale="Synthetic unit fixture only",
            evidence_url="https://example.invalid/test",
            evidence_text="Not a real recording approval",
            asset_scope=digest(source),
            conditions="Tests only",
            reviewer="Automated unit fixture",
            verified_at=timezone.now(),
            legal_domain="privacy" if usage == Usage.PRIVACY else "copyright",
        )
    grant = LectureAuthorisation.objects.create(
        owner=owner,
        licence=licence,
        video_sha256=digest(source),
        evidence="Isolated unit fixture, no real person",
        reviewer="Automated unit fixture",
        reviewed_at=timezone.now(),
        terms_accepted=True,
    )
    value = CaptureContext(owner.pk, grant.pk, "technical.webm", digest(source))
    value.refresh()
    return value


def decision(context, usage, value):
    context.authorisation.licence.permissions.filter(usage=usage).update(decision=value)


def test_extraction_needs_no_avatar_visual_training_or_production_grant(context):
    require_capture(context, extracting=True, mode="extract", verify_file=True)
    assert context.avatar is None
    for usage in [
        Usage.RETARGET,
        Usage.VISUALISATION,
        Usage.TRAINING,
        Usage.COMMERCIAL,
        Usage.PRODUCTION,
        Usage.AVATAR_DISTRIBUTION,
    ]:
        assert (
            context.authorisation.licence.permissions.get(usage=usage).decision == Decision.UNKNOWN
        )
    with pytest.raises(PermissionDenied):
        require_capture(context, extracting=True, mode="avatar")


def test_avatar_reproduction_keeps_independent_avatar_permissions(context):
    avatar_licence = Licence.objects.create(
        key="unit-avatar-only",
        scope="avatar",
        reviewed_at=timezone.now(),
        evidence=[{"test": True}],
    )
    for usage in [Usage.RESEARCH, Usage.EDUCATION, Usage.DERIVATIVES, Usage.AVATAR_DISTRIBUTION]:
        LicencePermission.objects.create(
            licence=avatar_licence,
            usage=usage,
            decision=Decision.UNKNOWN,
            rationale="Unit fixture",
            evidence_url="https://example.invalid/test",
            evidence_text="Unit fixture only",
            asset_scope="unit avatar",
            conditions="Test only",
            reviewer="Unit fixture",
            verified_at=timezone.now(),
            legal_domain="copyright",
        )
    context.avatar = SimpleNamespace(
        licence=avatar_licence,
        verification="verified_synthetic",
        manifest={
            "source_manifest": {"test": True},
            "alpha_clip_sha256": "0" * 64,
            "profile_version": "phase31",
            "rig_validation": {"valid": True},
        },
    )
    decision(context, Usage.RETARGET, Decision.ALLOWED)
    decision(context, Usage.VISUALISATION, Decision.ALLOWED)
    with pytest.raises(PermissionDenied):
        require_capture(context, extracting=True, mode="avatar")
    avatar_licence.permissions.update(decision=Decision.ALLOWED)
    require_capture(context, extracting=True, mode="avatar")


@pytest.mark.parametrize(
    "usage", [Usage.STORAGE, Usage.RESEARCH, Usage.PRIVACY, Usage.MOTION, Usage.DERIVATIVES]
)
def test_each_missing_independent_permission_blocks_before_processing(context, usage):
    decision(context, usage, Decision.UNKNOWN)
    with patch("studio.capture.independent.MediaRunner") as runner:
        with pytest.raises(PermissionDenied):
            process(
                private_path(context.source_path),
                private_path("blocked"),
                {},
                mode="extract",
                context=context,
                raw_fixture=fixture(1, 12),
            )
        runner.assert_not_called()
    assert not private_path("blocked").exists()


def test_independent_mode_never_calls_avatar_or_external_programs(context):
    motion = fixture(1, 12)
    motion["frames"][1]["time_ms"] = 33.125
    motion["frames"][2]["time_ms"] = 100.25
    motion["frames"][4]["left_hand"] = None
    original = copy.deepcopy(motion)
    with (
        patch("studio.capture.independent.MediaRunner.run", side_effect=AssertionError("external")),
        patch("studio.capture.retarget.constraints", side_effect=AssertionError("retarget")),
        patch("studio.phase31_cli.verify_sources", side_effect=AssertionError("avatar load")),
    ):
        outputs, report = process(
            private_path(context.source_path),
            private_path("extract-test"),
            {},
            mode="extract",
            context=context,
            raw_fixture=motion,
        )
    assert motion == original
    assert set(outputs) == {"raw", "processed", "diagnostics", "benchmark"}
    assert not list(private_path("extract-test").rglob("*.glb"))
    raw = json.loads(private_path(outputs["raw"]["path"]).read_text())
    processed = json.loads(private_path(outputs["processed"]["path"]).read_text())
    assert [f["time_ms"] for f in raw["frames"]] == [f["time_ms"] for f in motion["frames"]]
    assert [f["time_ms"] for f in raw["frames"]] == [f["time_ms"] for f in processed["frames"]]
    assert all(raw["frames"][4]["missing_masks"]["left_hand"])
    assert processed["frames"][4]["left_hand"] is None
    assert not report["avatar_generated"] and report["raw"]["anatomical_accuracy"] is None
    assert json.loads(private_path(outputs["benchmark"]["path"]).read_text())["inference"] is None


def test_visualisation_and_exports_are_independently_guarded(context):
    with pytest.raises(PermissionDenied):
        require_capture(context, extracting=True, mode="visualise")
    decision(context, Usage.VISUALISATION, Decision.ALLOWED)
    require_capture(context, extracting=True, mode="visualise")
    for kind in ["overlay", "skeleton"]:
        with pytest.raises(PermissionDenied):
            require_capture(context, mode="visualise", exporting=kind)
    decision(context, Usage.MOTION_REDISTRIBUTION, Decision.ALLOWED)
    require_capture(context, mode="visualise", exporting="skeleton")
    with pytest.raises(PermissionDenied):
        require_capture(context, mode="visualise", exporting="overlay")
    decision(context, Usage.REDISTRIBUTION, Decision.ALLOWED)
    require_capture(context, mode="visualise", exporting="overlay")
    for mode, kind in [("extract", "skeleton"), ("visualise", "avatar")]:
        with pytest.raises(PermissionDenied):
            require_capture(context, mode=mode, exporting=kind)


def test_privacy_domain_terms_and_source_hash_remain_required(context):
    context.authorisation.licence.permissions.filter(usage=Usage.PRIVACY).update(
        legal_domain="copyright"
    )
    with pytest.raises(PermissionDenied):
        require_capture(context, mode="extract", extracting=True)
    context.authorisation.licence.permissions.filter(usage=Usage.PRIVACY).update(
        legal_domain="privacy"
    )
    context.authorisation.terms_accepted = False
    with pytest.raises(PermissionDenied):
        require_capture(context, mode="extract")
    context.refresh()
    private_path(context.source_path).write_bytes(b"changed unit bytes")
    with pytest.raises(PermissionDenied):
        require_capture(context, mode="extract", extracting=True, verify_file=True)


def batch_input(context):
    return {
        "batch_id": "unit-batch",
        "items": [
            {
                "sample_id": "one",
                "source_path": context.source_path,
                "source_sha256": context.source_sha256,
            }
        ],
    }


def fake_processor(source, directory, options, **kwargs):
    raw = directory / "raw.json"
    atomic_json(raw, fixture(1, 12))
    return {
        "raw": {
            "path": str(raw.relative_to(private_path("phase32").parent)),
            "sha256": digest(raw),
            "mime": "application/json",
        }
    }, {"validated_bsl": False}


def test_batch_duplicate_resume_corruption_revocation_and_failure_isolation(context):
    data = batch_input(context)
    data["items"] += [
        {**data["items"][0], "sample_id": "duplicate"},
        {**data["items"][0], "sample_id": "unapproved", "source_sha256": "1" * 64},
    ]
    owner = get_user_model().objects.get(pk=context.owner_id)
    progress = []
    with patch("studio.capture.batch.process", side_effect=fake_processor) as processor:
        first = run_batch(data, owner=owner, progress=progress.append)
        assert processor.call_count == 1
        assert [r["status"] for r in first["entries"]] == ["complete", "complete", "failed"]
        assert first["entries"][1]["duplicate_of"] == "one"
        assert progress[-1]["completed_items"] == 3
        second = run_batch(data, owner=owner)
        assert processor.call_count == 1 and all(r["reused"] for r in second["entries"][:2])
        private_path(second["entries"][0]["outputs"]["raw"]["path"]).write_text(
            "corrupt unit cache"
        )
        run_batch(data, owner=owner)
        assert processor.call_count == 2
        decision(context, Usage.MOTION, Decision.PROHIBITED)
        revoked = run_batch(data, owner=owner)
        assert all(r["status"] == "failed" and "outputs" not in r for r in revoked["entries"])
        assert processor.call_count == 2


def test_batch_cannot_self_authorise_escape_root_or_load_an_avatar(context):
    data = batch_input(context)
    with pytest.raises(ValueError):
        validate_batch({**data, "permissions": "allowed"})
    data["items"][0]["source_path"] = "../outside.webm"
    with patch("studio.capture.batch.process") as processor:
        result = run_batch(data, owner=get_user_model().objects.get(pk=context.owner_id))
        assert result["entries"][0]["status"] == "failed"
        processor.assert_not_called()
    with pytest.raises(ValueError):
        run_batch(
            batch_input(context),
            owner=get_user_model().objects.get(pk=context.owner_id),
            avatar=object(),
        )


def test_resume_cannot_change_owner_or_use_deactivated_owner(context):
    owner = get_user_model().objects.get(pk=context.owner_id)
    with patch("studio.capture.batch.process", side_effect=fake_processor) as processor:
        run_batch(batch_input(context), owner=owner)
        other = get_user_model().objects.create_user(username="different-unit-owner")
        with pytest.raises(ValueError, match="another owner"):
            run_batch(batch_input(context), owner=other)
        owner.is_active = False
        owner.save(update_fields=["is_active"])
        denied = run_batch(batch_input(context), owner=owner)
        assert denied["entries"][0]["status"] == "failed"
        assert processor.call_count == 1


def test_output_read_rechecks_live_grants_and_export_decisions(context):
    with patch("studio.capture.batch.process", side_effect=fake_processor):
        result = run_batch(
            batch_input(context), owner=get_user_model().objects.get(pk=context.owner_id)
        )
    outputs = result["entries"][0]["outputs"]
    assert output_path(context, "extract", outputs, "raw").exists()
    with pytest.raises(PermissionDenied):
        output_path(context, "extract", outputs, "raw", download=True)
    decision(context, Usage.PRIVACY, Decision.UNKNOWN)
    with pytest.raises(PermissionDenied):
        output_path(context, "extract", outputs, "raw")


def test_native_webm_probe_protocol_and_duration_bounds(context):
    good = {
        "streams": [{"codec_type": "video", "width": 640, "height": 360}],
        "format": {"duration": "1", "format_name": "matroska,webm"},
    }
    with patch(
        "studio.capture.source.subprocess.run",
        return_value=SimpleNamespace(stdout=json.dumps(good)),
    ) as run:
        assert probe_capture(private_path(context.source_path)) == good
        assert "file,pipe" in run.call_args.args[0]
    good["format"]["duration"] = "nan"
    with patch(
        "studio.capture.source.subprocess.run",
        return_value=SimpleNamespace(stdout=json.dumps(good)),
    ):
        with pytest.raises(ValueError):
            probe_capture(private_path(context.source_path))


def test_quality_reports_missingness_not_anatomical_accuracy():
    motion = fixture(1, 12)
    motion["frames"][1]["face"] = None
    report = observation_report(motion)
    assert report["anatomical_accuracy"] is None and not report["validated_bsl"]
    assert report["channels"]["face"]["missing_frames"] >= 1


def test_cli_uses_guarded_batch_and_existing_owner(context, tmp_path):
    path = tmp_path / "batch.json"
    path.write_text(json.dumps(batch_input(context)), encoding="utf-8")
    with patch("studio.capture.batch.process", side_effect=fake_processor):
        call_command("extract_motion", str(path), owner="phase532-unit-owner", mode="extract")
    assert private_path("phase532/batches/unit-batch/state.json").is_file()


def test_independent_entry_cannot_run_without_an_authorisation_context(tmp_path):
    with pytest.raises(ValueError, match="authorisation context"):
        process(None, tmp_path / "unguarded", {}, mode="extract")
    assert not (tmp_path / "unguarded").exists()


def test_processing_failure_is_isolated_and_can_resume(context):
    data = batch_input(context)
    data["items"].append({**data["items"][0], "sample_id": "second"})
    owner = get_user_model().objects.get(pk=context.owner_id)
    attempts = []

    def fails_once(*args, **kwargs):
        attempts.append(1)
        if len(attempts) == 1:
            raise RuntimeError("Isolated unit processor failure")
        return fake_processor(*args, **kwargs)

    with patch("studio.capture.batch.process", side_effect=fails_once):
        first = run_batch(data, owner=owner)
        assert [r["status"] for r in first["entries"]] == ["failed", "complete"]
        second = run_batch(data, owner=owner)
        assert all(r["status"] == "complete" and r["reused"] for r in second["entries"])
        assert len(attempts) == 2

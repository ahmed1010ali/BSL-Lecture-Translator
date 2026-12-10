"""Actual local HTTP/PostgreSQL/Celery tests using only exact project-authored counters.

Run in backend container after /tools/phase44_fixtures.py generated the original fixtures.
Accounts use unusable passwords; session secrets exist only in memory, never in receipts.
"""

import copy
import http.cookiejar
import json
import os
import shutil
import time
import urllib.error
import urllib.request
import uuid

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from catalogue.models import Decision, Licence, LicencePermission, Usage  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402
from django.utils import timezone  # noqa: E402
from studio.models import (  # noqa: E402
    AvatarAsset,
    Lecture,
    LectureAuthorisation,
    SigningTrack,
    SigningVideoAuthorisation,
    StudioRender,
)  # noqa: E402
from studio.signing.alignment import binding  # noqa: E402
from studio.storage import atomic_json, digest, private_path  # noqa: E402

BASE = "http://127.0.0.1:8000"
ROOT = private_path("phase44")


class HTTP:
    def __init__(self, user):
        session = Client()
        session.force_login(user)
        jar = http.cookiejar.CookieJar()
        jar.set_cookie(
            http.cookiejar.Cookie(
                0,
                "sessionid",
                session.cookies["sessionid"].value,
                None,
                False,
                "127.0.0.1",
                False,
                False,
                "/",
                True,
                False,
                None,
                True,
                None,
                None,
                {},
                False,
            )
        )
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        self.csrf = ""
        self.csrf = self.call("/api/studio/session/")["csrf_token"]

    def call(self, path, data=None, method="GET", *, headers=None, expected=200, binary=False):
        values = {"X-CSRFToken": self.csrf, **(headers or {})}
        if isinstance(data, dict):
            values["Content-Type"] = "application/json"
            data = json.dumps(data).encode()
        request = urllib.request.Request(BASE + path, data=data, method=method, headers=values)
        try:
            response = self.opener.open(request, timeout=60)
        except urllib.error.HTTPError as error:
            assert error.code == expected, (
                f"{method} {path}: HTTP {error.code}, expected {expected}: {error.read(1000)!r}"
            )
            return json.load(error) if not binary else error.read()
        assert response.status == expected, (path, response.status)
        return response.read() if binary else json.load(response)

    def upload(self, path, items, hash_header, sha, **fields):
        boundary = "phase44-" + uuid.uuid4().hex
        chunks = []
        for key, value in fields.items():
            chunks.append(
                (
                    f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"'
                    f"\r\n\r\n{value}\r\n"
                ).encode()
            )
        for key, filename, data in items:
            chunks.append(
                (
                    f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"; '
                    f'filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n'
                ).encode()
                + data
                + b"\r\n"
            )
        chunks.append(f"--{boundary}--\r\n".encode())
        return self.call(
            path,
            b"".join(chunks),
            "POST",
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}", hash_header: sha},
            expected=202,
        )


def wait(work, done, timeout=240):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = work()
        if done(result):
            return result
        time.sleep(0.1)
    raise TimeoutError("Actual worker step did not complete")


def allow_original_fixture(user, receipt, sha, role):
    licence, _ = Licence.objects.get_or_create(
        key="phase44-original-technical-fixtures",
        defaults={
            "scope": "media",
            "name": "Exact original phase44 counter fixtures only - NOT BSL",
            "evidence": [
                {
                    "technical_fixture_only": True,
                    "manifest_sha256": digest(ROOT / "fixtures/manifest.json"),
                }
            ],
            "reviewed_at": timezone.now(),
            "source_url": "file:///data/studio/phase44/fixtures/manifest.json",
        },
    )
    for use in (
        Usage.STORAGE,
        Usage.RESEARCH,
        Usage.DERIVATIVES,
        Usage.REDISTRIBUTION,
        Usage.PRIVACY,
    ):
        LicencePermission.objects.get_or_create(
            licence=licence,
            usage=use,
            defaults={
                "decision": Decision.ALLOWED,
                "rationale": "Only project-generated visual counters, no human/BSL content",
                "evidence_url": "file:///data/studio/phase44/fixtures/manifest.json",
                "evidence_text": json.dumps(receipt),
                "asset_scope": "Only exact files in the phase44 generator manifest",
                "conditions": (
                    "Private technical tests only; never a grant for real footage or learners"
                ),
                "verified_at": timezone.now(),
                "reviewer": "Original fixture generation audit",
                "legal_domain": "privacy" if use == Usage.PRIVACY else "copyright",
            },
        )
    common = {
        "owner": user,
        "licence": licence,
        "evidence": "Original generator receipt, exact file " + sha,
        "reviewer": "Original counter fixture audit",
        "reviewed_at": timezone.now(),
        "terms_accepted": True,
    }
    if role == "lecture_video":
        LectureAuthorisation.objects.update_or_create(video_sha256=sha, defaults=common)
    else:
        SigningVideoAuthorisation.objects.update_or_create(
            owner=user,
            video_sha256=sha,
            defaults={
                **common,
                "source_type": "technical_fixture",
                "declared_language": "und",
                "provenance": {
                    "fixture_manifest_sha256": digest(ROOT / "fixtures/manifest.json"),
                    "generator_sha256": receipt["generator_sha256"],
                    "no_human_participants": True,
                },
            },
        )


def signing(start, end, source_in, meaning_start, meaning_end, ids):
    return {
        "kind": "signing",
        "timeline_start_ms": start,
        "timeline_end_ms": end,
        "source_in_ms": source_in,
        "source_out_ms": source_in + end - start,
        "natural_duration_ms": end - start,
        "meaning_start_ms": meaning_start,
        "meaning_end_ms": meaning_end,
        "interpretation_offset_ms": start - meaning_start,
        "cue_ids": ids,
    }


def pause(start, end, reason):
    return {
        "kind": "non_signing",
        "timeline_start_ms": start,
        "timeline_end_ms": end,
        "cue_ids": [],
        "reason": reason,
    }


def main():
    receipt = json.loads((ROOT / "fixtures/manifest.json").read_text(encoding="utf-8"))
    assert receipt["no_human_participants"] and receipt["declared_language"] == "und"
    files = {row["path"].rsplit("/", 1)[-1]: row for row in receipt["files"]}
    for row in files.values():
        assert digest(private_path(row["path"])) == row["sha256"]
    user, _ = get_user_model().objects.get_or_create(username="phase44-technical-owner")
    other, _ = get_user_model().objects.get_or_create(username="phase44-other-owner")
    for account in (user, other):
        account.is_active = True
        account.is_staff = account == user
        account.set_unusable_password()
        account.save()
    output = {
        "technical_only": True,
        "declared_language": "und",
        "validated_bsl": False,
        "experiments": [],
        "negative_checks": [],
        "run_started_at": timezone.now().isoformat(),
    }
    try:
        for row in files.values():
            allow_original_fixture(user, receipt, row["sha256"], row["role"])
        http, wrong = HTTP(user), HTTP(other)
        source = private_path(files["lecture.mp4"]["path"])
        uploaded = http.upload(
            "/api/studio/lectures/upload/",
            [
                ("video", "original-lecture.mp4", source.read_bytes()),
                ("transcript", "original.vtt", (ROOT / "fixtures/lecture.vtt").read_bytes()),
            ],
            "X-Recording-SHA256",
            files["lecture.mp4"]["sha256"],
            title="Phase 4.4 original technical lecture - NOT BSL",
        )
        lecture_id = uploaded["id"]
        lecture = wait(
            lambda: Lecture.objects.get(pk=lecture_id), lambda x: x.status in ("ready", "rejected")
        )
        assert lecture.status == "ready" and lecture.duration_ms == 30000
        assert (
            lecture.transcript_sha256 == receipt["vtt_sha256"] and lecture.transcript_revision == 1
        )
        output["lecture_id"] = lecture_id
        output["transcript_sha256"] = lecture.transcript_sha256
        configurations = [
            (
                "A-continuous-pip",
                "portrait.mp4",
                "bottom-right",
                24,
                [signing(0, 30000, 0, 0, 30000, ["1", "2", "3", "4", "5"])],
                False,
            ),
            (
                "B-continuous-side",
                "portrait.mp4",
                "side-by-side",
                24,
                [signing(0, 30000, 0, 0, 30000, ["1", "2", "3", "4", "5"])],
                False,
            ),
            (
                "C-variable",
                "portrait.mp4",
                "bottom-right",
                24,
                [
                    signing(0, 7000, 2000, 0, 6000, ["1"]),
                    signing(7000, 17000, 9000, 6000, 12000, ["2"]),
                    signing(17000, 28000, 19000, 12000, 30000, ["3", "4", "5"]),
                    pause(28000, 30000, "Explicit technical end pause"),
                ],
                False,
            ),
            (
                "D-offset",
                "portrait.mp4",
                "bottom-right",
                24,
                [
                    pause(0, 2000, "Explicit interpreter lead-in timing fixture"),
                    signing(2000, 30000, 0, 0, 30000, ["1", "2", "3", "4", "5"]),
                ],
                False,
            ),
            (
                "F-cancel-resume",
                "portrait.mp4",
                "bottom-right",
                24,
                [signing(0, 30000, 0, 0, 30000, ["1", "2", "3", "4", "5"])],
                True,
            ),
            (
                "H-landscape",
                "landscape.mp4",
                "bottom-left",
                30,
                [signing(0, 30000, 0, 0, 30000, ["1", "2", "3", "4", "5"])],
                False,
            ),
        ]
        first_track = None
        for name, filename, layout, fps, segments, cancellation in configurations:
            row = files[filename]
            attached = http.upload(
                f"/api/studio/lectures/{lecture_id}/signing-tracks/",
                [("video", "../../ignored-user-name.mp4", private_path(row["path"]).read_bytes())],
                "X-Signing-SHA256",
                row["sha256"],
            )
            track = wait(
                lambda identifier=attached["id"]: SigningTrack.objects.get(pk=identifier),
                lambda x: x.technical_status in ("verified", "rejected"),
            )
            assert track.technical_status == "verified", (name, track.technical_status)
            track.lecture = lecture
            first_track = first_track or track
            base = f"/api/studio/signing-tracks/{track.pk}/"
            alignment = binding(track, 1, segments)
            http.call(base + "alignment/", {"expected_revision": 0, "document": alignment}, "PUT")
            http.call(
                base + "review/",
                {
                    "notes": (
                        "Reviewed deterministic technical markers and explicit pauses; "
                        "no linguistic or learner approval"
                    ),
                    "linguistic_approved": False,
                },
                "POST",
            )
            config = {
                "resolution": 1080 if cancellation else 720,
                "fps": fps,
                "layout": layout,
                "avatar_size": 0.3,
                "segment_seconds": 10,
                "video_quality": "review",
                "burn_captions": name == "B-continuous-side",
                "caption_safe": name == "B-continuous-side",
            }
            queued = http.call(base + "render/", {"config": config}, "POST", expected=202)
            render_id = queued["id"]
            cancelled_checkpoint = None
            if cancellation:
                started = wait(
                    lambda identifier=render_id: StudioRender.objects.select_related("job").get(
                        pk=identifier
                    ),
                    lambda r: r.job.checkpoint >= 1 or r.job.status in ("failed", "complete"),
                )
                assert started.job.status == "running", started.job.status
                http.call(f"/api/studio/renders/{render_id}/control/", {"action": "cancel"}, "POST")
                stopped = wait(
                    lambda identifier=render_id: StudioRender.objects.select_related("job").get(
                        pk=identifier
                    ),
                    lambda r: r.job.status in ("cancelled", "failed", "complete"),
                )
                assert stopped.job.status == "cancelled" and stopped.job.checkpoint >= 1
                cp = private_path(f"renders/{render_id}/checkpoint.json")
                cancelled_checkpoint = json.loads(cp.read_text())
                http.call(f"/api/studio/renders/{render_id}/control/", {"action": "resume"}, "POST")
            finished = wait(
                lambda identifier=render_id: StudioRender.objects.select_related("job").get(
                    pk=identifier
                ),
                lambda r: r.job.status in ("complete", "failed", "cancelled"),
            )
            assert finished.job.status == "complete", (
                name,
                finished.job.status,
                finished.job.error_code,
            )
            assert (
                http.call(
                    f"/api/studio/renders/{render_id}/video/",
                    headers={"Range": "bytes=0-31"},
                    expected=206,
                    binary=True,
                )[4:8]
                == b"ftyp"
            )
            directory = ROOT / "outputs" / name
            directory.mkdir(parents=True, exist_ok=True)
            for source_name, dest in (
                (finished.output_path, "combined.mp4"),
                (finished.subtitle_path, "captions.srt"),
            ):
                shutil.copyfile(private_path(source_name), directory / dest)
            atomic_json(directory / "alignment.json", alignment)
            atomic_json(directory / "metrics.json", finished.metrics)
            cp = json.loads(private_path(f"renders/{render_id}/checkpoint.json").read_text())
            if cancellation:
                assert finished.metrics["reused_segments"] >= 1
                assert (
                    cp["segments"][: len(cancelled_checkpoint["segments"])]
                    == cancelled_checkpoint["segments"]
                )
                atomic_json(directory / "cancelled-checkpoint.json", cancelled_checkpoint)
            result = {
                "name": name,
                "track_id": str(track.pk),
                "render_id": render_id,
                "source": row["path"],
                "alignment": alignment,
                "config": config,
                "output": f"phase44/outputs/{name}/combined.mp4",
                "metrics": finished.metrics,
                "checkpoint_reuse_verified": bool(cancellation),
                "job_attempts": finished.job.attempts,
            }
            output["experiments"].append(result)
            atomic_json(ROOT / "integration-progress.json", output)
            print(
                json.dumps(
                    {
                        "completed": name,
                        "render_id": render_id,
                        "reused": finished.metrics["reused_segments"],
                    }
                ),
                flush=True,
            )

        track = first_track
        base = f"/api/studio/signing-tracks/{track.pk}/"
        wrong.call(base, expected=404)
        wrong.call(base + "video/", expected=404)
        http.call(
            base + "review/",
            {"notes": "Try false BSL approval", "linguistic_approved": True},
            "POST",
            expected=403,
        )
        http.call(base, {"distribution_status": "allowed"}, "PATCH", expected=400)
        http.call(
            f"/api/studio/lectures/{lecture_id}/signing-tracks/",
            b"",
            "POST",
            headers={"X-Signing-SHA256": "f" * 64},
            expected=404,
        )
        old_csrf = http.csrf
        http.csrf = ""
        http.call(base + "render/", {"config": {}}, "POST", expected=403)
        http.csrf = old_csrf
        output["negative_checks"] += [
            "wrong_owner_detail_and_video_404",
            "fixture_bsl_approval_403",
            "distribution_self_approval_400",
            "missing_exact_file_grant_404",
            "missing_csrf_403",
        ]
        permission = track.authorisation.licence.permissions.get(usage=Usage.DERIVATIVES)
        original_decision = permission.decision
        try:
            permission.decision = Decision.UNKNOWN
            permission.save()
            http.call(base + "render/", {"config": {}}, "POST", expected=403)
            http.call(
                f"/api/studio/renders/{output['experiments'][0]['render_id']}/video/",
                expected=403,
                binary=True,
            )
        finally:
            permission.decision = original_decision
            permission.save()
        output["negative_checks"].append("revoked_permission_dispatch_and_existing_output_403")
        path = private_path(track.source_path)
        original_bytes = path.read_bytes()
        try:
            path.write_bytes(original_bytes + b"changed-file-test")
            http.call(base + "video/", expected=403, binary=True)
            http.call(base + "render/", {"config": {}}, "POST", expected=403)
        finally:
            path.write_bytes(original_bytes)
        output["negative_checks"].append("changed_file_sha_403")
        Lecture.objects.filter(pk=lecture.pk).update(transcript_revision=2)
        try:
            http.call(base + "render/", {"config": {}}, "POST", expected=409)
        finally:
            Lecture.objects.filter(pk=lecture.pk).update(transcript_revision=1)
        output["negative_checks"].append("changed_transcript_revision_409")
        value = copy.deepcopy(output["experiments"][0]["alignment"])
        value["revision"] = 2
        http.call(base + "alignment/", {"expected_revision": 1, "document": value}, "PUT")
        http.call(
            f"/api/studio/renders/{output['experiments'][0]['render_id']}/video/",
            expected=409,
            binary=True,
        )
        http.call(base + "render/", {"config": {}}, "POST", expected=403)
        output["negative_checks"] += [
            "changed_alignment_old_output_409",
            "new_unreviewed_alignment_dispatch_403",
        ]
        source_type = track.authorisation.source_type
        try:
            SigningVideoAuthorisation.objects.filter(pk=track.authorisation_id).update(
                source_type="unsupported_remote_engine"
            )
            http.call(base, expected=403)
        finally:
            SigningVideoAuthorisation.objects.filter(pk=track.authorisation_id).update(
                source_type=source_type
            )
        output["negative_checks"].append("unsupported_source_type_403")
        avatar = AvatarAsset.objects.filter(
            verification="verified_synthetic", manifest__profile_version="phase31"
        ).latest("pk")
        queued = http.call(
            "/api/studio/renders/",
            {
                "lecture_id": lecture_id,
                "avatar_id": avatar.pk,
                "config": {"resolution": 720, "fps": 24, "video_quality": "review"},
            },
            "POST",
            expected=202,
        )
        avatar_render = wait(
            lambda: StudioRender.objects.select_related("job").get(pk=queued["id"]),
            lambda r: r.job.status in ("complete", "failed"),
        )
        assert avatar_render.job.status == "complete", avatar_render.job.error_code
        output["existing_avatar_regression"] = {
            "render_id": queued["id"],
            "status": "complete",
            "metrics": avatar_render.metrics,
        }
        output["database_counts"] = {
            "tracks_this_lecture": SigningTrack.objects.filter(lecture=lecture).count(),
            "renders_this_lecture": StudioRender.objects.filter(lecture=lecture).count(),
        }
        output["all_http_worker_checks_passed"] = True
        output["genuine_bsl_demo"] = False
        atomic_json(ROOT / "integration-results.json", output)
    finally:
        for account in (user, other):
            account.is_active = False
            account.save(update_fields=["is_active"])


if __name__ == "__main__":
    main()

"""Actual HTTP + PostgreSQL + Celery: authorised OWN synthetic lecture, cancel/resume.

Run inside the backend container. No model, signing data, participant or external service.
The test account has an unusable password and is deactivated at completion.
"""

import http.cookiejar
import json
import os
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
from studio.models import LectureAuthorisation, StudioRender  # noqa: E402
from studio.storage import atomic_json, digest, private_path  # noqa: E402

BASE = "http://127.0.0.1:8000"
source = private_path("benchmarks/5m/source.mp4")
receipt = json.loads(private_path("benchmarks/5m/generation.json").read_text())
assert receipt["sha256"] == digest(source)
assert receipt["generator"]["no_human_participants"] is True
user = get_user_model().objects.create_user(username=f"phase3-smoke-{uuid.uuid4().hex[:12]}")
user.set_unusable_password()
user.save()
licence, _ = Licence.objects.get_or_create(
    key="phase3-own-synthetic-lecture",
    defaults={
        "name": "Original synthetic colour/counter/sine benchmark only — no human recording",
        "scope": "media",
        "evidence": [
            {"generator_receipt_sha256": digest(private_path("benchmarks/5m/generation.json"))}
        ],
        "reviewed_at": timezone.now(),
        "source_url": "file:///data/studio/benchmarks/5m/generation.json",
    },
)
for usage in (
    Usage.STORAGE,
    Usage.RESEARCH,
    Usage.DERIVATIVES,
    Usage.REDISTRIBUTION,
    Usage.PRIVACY,
):
    LicencePermission.objects.update_or_create(
        licence=licence,
        usage=usage,
        defaults={
            "decision": Decision.ALLOWED,
            "rationale": "Only exact original synthetic generator output; no human participants",
            "evidence_url": "file:///data/studio/benchmarks/5m/generation.json",
            "evidence_text": json.dumps(receipt),
            "asset_scope": f"Only source SHA256 {receipt['sha256']}",
            "conditions": (
                "Own synthetic fixture; not transferable to any human recording "
                "or other source hash"
            ),
            "legal_domain": "privacy" if usage == Usage.PRIVACY else "copyright",
            "verified_at": timezone.now(),
            "reviewer": "Phase 3 automated audit of own synthetic generator receipt",
        },
    )
grant, _ = LectureAuthorisation.objects.update_or_create(
    video_sha256=receipt["sha256"],
    defaults={
        "owner": user,
        "licence": licence,
        "evidence": json.dumps(receipt),
        "reviewer": "Own synthetic fixture audit",
        "reviewed_at": timezone.now(),
        "terms_accepted": True,
    },
)
session_client = Client()
session_client.force_login(user)
cookie_value = session_client.cookies["sessionid"].value
cookies = http.cookiejar.CookieJar()
cookies.set_cookie(
    http.cookiejar.Cookie(
        0,
        "sessionid",
        cookie_value,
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
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))
csrf_token = ""


def request(path, data=None, method="GET", headers=None, expected=200):
    values = {"X-CSRFToken": csrf_token, **(headers or {})}
    if isinstance(data, dict):
        data = json.dumps(data).encode()
        values["Content-Type"] = "application/json"
    query = urllib.request.Request(BASE + path, data=data, method=method, headers=values)
    try:
        response = opener.open(query, timeout=30)
    except urllib.error.HTTPError as error:
        assert error.code == expected, f"Unexpected HTTP {error.code}"
        return json.load(error)
    assert response.status == expected
    return json.load(response)


def wait_for(work, predicate, timeout=1800):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = work()
        if predicate(result):
            return result
        time.sleep(1)
    raise TimeoutError("Actual asynchronous integration step did not complete")


try:
    csrf_token = request("/api/studio/session/")["csrf_token"]
    boundary = f"phase3-{uuid.uuid4().hex}"
    body = bytearray()
    for field, filename, value, mime in (
        ("video", "own-synthetic.mp4", source.read_bytes(), "video/mp4"),
        (
            "transcript",
            "own-synthetic.srt",
            private_path("benchmarks/5m/transcript.srt").read_bytes(),
            "text/plain",
        ),
    ):
        body.extend(
            (
                f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; '
                f'filename="{filename}"\r\nContent-Type: {mime}\r\n\r\n'
            ).encode()
        )
        body.extend(value)
        body.extend(b"\r\n")
    body.extend(f"--{boundary}--\r\n".encode())
    uploaded = request(
        "/api/studio/lectures/upload/",
        bytes(body),
        "POST",
        {
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "X-Recording-SHA256": receipt["sha256"],
        },
        expected=202,
    )
    del body
    lecture_path = f"/api/studio/lectures/{uploaded['id']}/"
    lecture = wait_for(
        lambda: request(lecture_path), lambda x: x["status"] in ("ready", "rejected")
    )
    assert lecture["status"] == "ready" and lecture["duration_ms"] == 300000
    assert (
        len(lecture["cues"]) == 30 and lecture["cues"][0]["speaker"] is None
    )  # SRT has speaker text, not VTT tags.
    assert lecture["timeline"][0]["cue_ids"]
    try:
        urllib.request.urlopen(BASE + lecture_path, timeout=5)
        raise AssertionError("Private lecture leaked")
    except urllib.error.HTTPError as error:
        assert error.code == 404
    partial = opener.open(
        urllib.request.Request(BASE + lecture["video_url"], headers={"Range": "bytes=0-31"}),
        timeout=5,
    )
    assert partial.status == 206 and len(partial.read()) == 32
    avatar_id = request("/api/studio/overview/")["avatars"][0]["id"]
    original_plan = lecture["timeline"]
    bad_plan = [{**original_plan[0], "end_ms": 9000}, *original_plan[1:]]
    assert request(lecture_path, {"timeline": bad_plan}, "PATCH")["conflicts"]
    request(
        "/api/studio/renders/",
        {"lecture_id": uploaded["id"], "avatar_id": avatar_id},
        "POST",
        expected=400,
    )
    assert not request(lecture_path, {"timeline": original_plan}, "PATCH")["conflicts"]
    render = request(
        "/api/studio/renders/",
        {
            "lecture_id": uploaded["id"],
            "avatar_id": avatar_id,
            "config": {"layout": "bottom-left", "burn_captions": True},
        },
        "POST",
        expected=202,
    )
    identifier = render["id"]

    def status():
        return next(r for r in request("/api/studio/overview/")["renders"] if r["id"] == identifier)

    first = wait_for(
        status, lambda r: r["checkpoint"] >= 1 or r["status"] in ("complete", "failed")
    )
    assert first["status"] == "running", "Cancellation benchmark missed its actual running window"
    request(f"/api/studio/renders/{identifier}/control/", {"action": "cancel"}, "POST")
    cancelled = wait_for(status, lambda r: r["status"] in ("cancelled", "failed", "complete"))
    assert cancelled["status"] == "cancelled" and cancelled["checkpoint"] >= 1
    request(f"/api/studio/renders/{identifier}/control/", {"action": "resume"}, "POST")
    complete = wait_for(status, lambda r: r["status"] in ("complete", "failed"))
    assert complete["status"] == "complete" and complete["checkpoint"] == 5
    assert complete["attempts"] == 2 and complete["metrics"]["reused_segments"] >= 1
    assert complete["metrics"]["audio_packet_copy_verified"] is True
    stored = StudioRender.objects.get(pk=identifier)
    assert digest(private_path(stored.output_path)) == complete["metrics"]["output_sha256"]
    evidence = {
        "checks": [
            "real_private_http_upload",
            "file_specific_rights",
            "celery_probe",
            "cue_mapping",
            "anonymous_private_404",
            "range_206",
            "timeline_conflict_export_denied",
            "real_running_task_cancel",
            "same_job_retry_two_attempts",
            "verified_checkpoint_reuse",
            "original_audio_packet_hash",
        ],
        "render": complete,
        "cancelled_checkpoint": cancelled["checkpoint"],
        "technical_only": True,
    }
    atomic_json(private_path("benchmarks/http-integration.json"), evidence)
    print(json.dumps(evidence, indent=2))
finally:
    user.is_active = False
    user.save(update_fields=["is_active"])
    session_client.logout()

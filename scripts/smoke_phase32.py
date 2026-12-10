"""Real PostgreSQL/HTTP/Celery/models, using only an original blank fixture with no person."""

import http.cookiejar
import json
import os
import time
import urllib.error
import urllib.request

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from catalogue.models import Decision, Licence, LicencePermission, Usage  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402
from django.utils import timezone  # noqa: E402
from studio.models import AvatarAsset, LectureAuthorisation  # noqa: E402
from studio.storage import atomic_json, digest, private_path  # noqa: E402

BASE = "http://127.0.0.1:8000"


def main():
    source = private_path("phase32/runtime-probe/blank.mp4")
    fingerprint = digest(source)
    user, _ = get_user_model().objects.get_or_create(
        username="phase32-original-blank-integration-fixture"
    )
    user.is_active=True
    user.set_unusable_password()
    user.save()
    licence, _ = Licence.objects.get_or_create(
        key="phase32-original-blank-smoke-only",
        defaults={
            "name": "Original blank video fixture ONLY; no people or third-party recording",
            "scope": "media",
            "evidence": [
                {
                    "generator": "research/phase32/runtime_probe.py",
                    "sha256": fingerprint,
                    "no_human_subject": True,
                }
            ],
            "reviewed_at": timezone.now(),
        },
    )
    uses = (
        Usage.STORAGE,
        Usage.RESEARCH,
        Usage.PRIVACY,
        Usage.MOTION,
        Usage.RETARGET,
        Usage.DERIVATIVES,
        Usage.VISUALISATION,
    )
    for use in uses:
        LicencePermission.objects.update_or_create(
            licence=licence,
            usage=use,
            defaults={
                "decision": Decision.ALLOWED,
                "rationale": "Exact original empty test clip only; no human-media clearance",
                "evidence_url": "https://example.invalid/project-original-blank-fixture",
                "evidence_text": "Local generator contains only constant pixels and no person",
                "asset_scope": fingerprint,
                "conditions": "Only this generated fixture; no third-party video or identity",
                "verified_at": timezone.now(),
                "reviewer": "Automated original-fixture integration check",
                "legal_domain": "privacy" if use == Usage.PRIVACY else "copyright",
            },
        )
    grant, _ = LectureAuthorisation.objects.update_or_create(
        video_sha256=fingerprint,
        defaults={
            "owner": user,
            "licence": licence,
            "evidence": "Local constant-pixel generator, no person. Integration fixture only.",
            "reviewer": "Automated original-fixture check",
            "reviewed_at": timezone.now(),
            "terms_accepted": True,
        },
    )
    client = Client()
    client.force_login(user)
    jar = http.cookiejar.CookieJar()
    jar.set_cookie(
        http.cookiejar.Cookie(
            0,
            "sessionid",
            client.cookies["sessionid"].value,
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
        )
    )
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def get(path):
        with opener.open(BASE + path, timeout=30) as response:
            return response.status, json.load(response)

    _, session = get("/api/studio/session/")
    token = session["csrf_token"]

    def post(path, body, content="application/json", extra=None):
        request = urllib.request.Request(
            BASE + path,
            data=body,
            method="POST",
            headers={"Content-Type": content, "X-CSRFToken": token, **(extra or {})},
        )
        with opener.open(request, timeout=30) as response:
            return response.status, json.load(response)

    avatar = AvatarAsset.objects.filter(manifest__profile_version="phase31").latest("pk")
    boundary = "phase32-local-fixture-boundary"
    body = (
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="avatar_id"\r\n'
            f'\r\n{avatar.pk}\r\n--{boundary}\r\nContent-Disposition: form-data; name="title"\r\n'
            '\r\nOriginal blank integration fixture - NO HUMAN\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="video"; '
            'filename="blank.mp4"\r\nContent-Type: video/mp4\r\n\r\n'
        ).encode()
        + source.read_bytes()
        + f"\r\n--{boundary}--\r\n".encode()
    )
    try:
        status, created = post(
            "/api/studio/capture/",
            body,
            "multipart/form-data; boundary=" + boundary,
            {"X-Recording-SHA256": fingerprint},
        )
        assert status == 201
        base = f"/api/studio/capture/{created['id']}/"
        status, _ = post(base, json.dumps({"options": {"filter": "one_euro"}}).encode())
        assert status == 202
        deadline = time.monotonic() + 150
        while time.monotonic() < deadline:
            _, value = get(base)
            if value["status"] not in ("queued", "running"):
                break
            time.sleep(1)
        assert value["status"] == "needs_review", value
        assert "avatar" not in value["outputs"] and set(value["outputs"]) == {
            "raw",
            "filtered",
            "diagnostics",
        }
        assert value["diagnostics"]["raw"]["coverage"]["body"]["coverage"] == 0
        status, raw = get(value["outputs"]["raw"])
        assert (
            status == 200
            and raw["provider"]["version"] == "1.3.0"
            and raw["validated_bsl"] is False
        )
        try:
            get(value["outputs"]["raw"] + "?download=1")
        except urllib.error.HTTPError as error:
            assert error.code == 403
        else:
            raise AssertionError("Export without redistribution permission succeeded")
        licence.permissions.filter(usage=Usage.MOTION).update(decision=Decision.UNKNOWN)
        try:
            get(value["outputs"]["raw"])
        except urllib.error.HTTPError as error:
            assert error.code == 403
        else:
            raise AssertionError("Revoked motion permission did not block the next request")
        try:
            urllib.request.urlopen(BASE + base, timeout=10)
        except urllib.error.HTTPError as error:
            assert error.code == 403
        else:
            raise AssertionError("Anonymous capture access succeeded")
        receipt = {
            "fixture": "original blank clip, no human subject",
            "source_sha256": fingerprint,
            "capture_id": created["id"],
            "actual_http_upload": 201,
            "actual_http_queue": 202,
            "actual_celery_and_models": "passed",
            "terminal_status": "needs_review",
            "observed_body_landmarks": 0,
            "avatar_fabricated": False,
            "export_without_rights": 403,
            "revocation": 403,
            "anonymous_access": 403,
            "human_motion_acceptance": "pending_authorised_recording",
            "validated_bsl": False,
        }
        atomic_json(private_path("phase32/http-integration.json"), receipt)
        print(json.dumps(receipt, indent=2))
    finally:
        licence.permissions.update(decision=Decision.UNKNOWN)
        user.is_active = False
        user.save(update_fields=["is_active"])


if __name__ == "__main__":
    main()

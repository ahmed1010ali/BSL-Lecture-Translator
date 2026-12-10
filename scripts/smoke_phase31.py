"""Real HTTP/DB/files checks; no WebGL, external-player or linguistic validation claim."""

import json
import os
import urllib.error
import urllib.request

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from catalogue.models import Decision, Usage  # noqa: E402
from studio.calibration import SEQUENCES  # noqa: E402
from studio.models import AvatarAsset  # noqa: E402
from studio.rights import require_avatar  # noqa: E402
from studio.storage import atomic_json, private_path  # noqa: E402

BASE = "http://127.0.0.1:8000"


def get(path, *, ranged=False):
    request = urllib.request.Request(BASE + path, headers={"Range": "bytes=0-63"} if ranged else {})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.status, response.read(20_000_000)


def main():
    avatar = AvatarAsset.objects.filter(manifest__profile_version="phase31").latest("pk")
    require_avatar(avatar)
    assert avatar.licence.scope == "avatar"
    allowed = set(
        avatar.licence.permissions.filter(decision=Decision.ALLOWED).values_list("usage", flat=True)
    )
    assert allowed == {
        Usage.RESEARCH,
        Usage.EDUCATION,
        Usage.COMMERCIAL,
        Usage.DERIVATIVES,
        Usage.AVATAR_DISTRIBUTION,
    }
    status, payload = get("/api/studio/overview/")
    document = next(item for item in json.loads(payload)["avatars"] if item["id"] == avatar.pk)
    assert status == 200 and document["validated_bsl"] is False
    assert {e["key"] for e in document["exercises"]} == set(SEQUENCES)
    status, glb = get(document["glb_url"], ranged=True)
    assert status == 206 and glb.startswith(b"glTF")
    status, mp4 = get(document["preview_url"], ranged=True)
    assert status == 206 and mp4[4:8] == b"ftyp"
    status, payload = get(document["motion_url"])
    motion = json.loads(payload)
    assert status == 200 and len(motion["frames"]) == motion["fps"] * 10 + 1
    assert all(f["source"]["signed_language"] == "und" for f in motion["frames"])
    assert motion["hands_outside_safe_frame_count"] == 0
    for path, expected in (
        (document["glb_url"] + "?exercise=head&format=mp4", 404),
        (document["glb_url"] + "?format=unsafe", 400),
    ):
        try:
            get(path)
        except urllib.error.HTTPError as error:
            assert error.code == expected
        else:
            raise AssertionError("Expected an explicit missing/invalid output error")
    try:
        urllib.request.urlopen(
            urllib.request.Request(
                BASE + "/api/studio/renders/",
                data=b"{}",
                headers={"Content-Type": "application/json"},
            ),
            timeout=10,
        )
    except urllib.error.HTTPError as error:
        assert error.code == 403
    else:
        raise AssertionError("Anonymous render mutation was accepted")
    request = urllib.request.Request(
        "http://frontend:5173/studio", headers={"Host": "localhost:5173"}
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        assert response.status == 200 and b"root" in response.read()
    receipt = {
        "avatar_id": avatar.pk,
        "exercises": len(document["exercises"]),
        "glb_range": 206,
        "mp4_range": 206,
        "measured_motion_json": "passed",
        "missing_offline_preview": 404,
        "invalid_format": 400,
        "anonymous_mutation": 403,
        "avatar_permissions": "five audited copyright uses; remaining uses unknown",
        "react_http": "passed",
        "browser_webgl": "not evaluated",
        "validated_bsl": False,
    }
    atomic_json(private_path("phase31/http-verification.json"), receipt)
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()

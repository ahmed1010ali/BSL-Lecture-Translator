"""Creator's ordinary free CC0 download flow. Never pays or bypasses a quarantine gate."""

import hashlib
import http.cookiejar
import json
import re
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    folder = ROOT / "datasets/avatar-audit"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "universal-base-standard.zip"
    source = "https://quaternius.itch.io/universal-base-characters"
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
    )
    if not target.exists():
        page = opener.open(source + "/purchase", timeout=30).read().decode()
        token = re.search(r'name="csrf_token" value="([^"]+)"', page)[1]

        def post(url):
            request = urllib.request.Request(
                url,
                data=urllib.parse.urlencode({"csrf_token": token}).encode(),
                headers={"Referer": source + "/purchase", "X-Requested-With": "XMLHttpRequest"},
            )
            return json.load(opener.open(request, timeout=30))

        free = post(source + "/download_url")
        page = opener.open(free["url"], timeout=30).read().decode()
        (folder / "free-download.html").write_text(page, encoding="utf-8")
        upload = re.search(r'data-upload_id="(\d+)"', page)[1]
        token = re.search(r'name="csrf_token" value="([^"]+)"', page)[1]
        response = post(f"{source}/file/{upload}?source=game_download")
        if response.get("errors") or response.get("lightbox") or not response.get("url"):
            raise RuntimeError("Creator download requires manual review; no gate bypass attempted")
        with (
            opener.open(response["url"], timeout=60) as body,
            target.with_suffix(".part").open("wb") as out,
        ):
            size = 0
            while chunk := body.read(1024 * 1024):
                size += len(chunk)
                if size > 150 * 1024 * 1024:
                    raise ValueError("Free avatar archive exceeds 150 MiB cap")
                out.write(chunk)
        target.with_suffix(".part").replace(target)
    with target.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    receipt = {
        "source": source,
        "author": "Quaternius",
        "licence": "CC0-1.0",
        "licence_evidence": "https://quaternius.com/packs/universalbasecharacters.html",
        "sha256": digest,
        "bytes": target.stat().st_size,
    }
    (folder / "source-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    with zipfile.ZipFile(target) as archive:
        names = archive.namelist()
    print(json.dumps(receipt))
    print(
        json.dumps(
            [n for n in names if n.lower().endswith((".gltf", ".glb", "license.txt", ".bin"))]
        )
    )


if __name__ == "__main__":
    main()

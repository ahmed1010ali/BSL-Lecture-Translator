"""Original counters/bit markers only. Run in the existing isolated FFmpeg worker."""

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path("/data/studio/phase44/fixtures")
FPS = 24
LABEL = "TECHNICAL SYNCHRONISATION TEST \u2014 NOT BSL"
TEXTS = [
    "Risk can affect project cost.",
    "A schedule records planned dates.",
    "Review assumptions before estimating.",
    "Monitor changes against the baseline.",
    "Record decisions and their reasons.",
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(args):
    subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, check=True)


def generate():
    ROOT.mkdir(parents=True, exist_ok=True)
    manifest = ROOT / "manifest.json"
    if manifest.exists():
        receipt = json.loads(manifest.read_text())
        assert all(
            sha(Path("/data/studio") / row["path"]) == row["sha256"] for row in receipt["files"]
        )
        print(json.dumps({"reused_verified_original_fixtures": True}))
        return
    (ROOT / "label.txt").write_text(LABEL, encoding="utf-8")
    files = []
    for name, width, height, role, frequency in (
        ("lecture", 1280, 720, "lecture_video", 440),
        ("portrait", 360, 640, "secondary_video", 880),
        ("landscape", 640, 360, "secondary_video", 880),
    ):
        path = ROOT / f"{name}.mp4"
        filters = [
            "drawbox=x=0:y=0:w=iw:h=ih:color=magenta:t=4",
            f"drawbox=x=20:y={height // 2 - 4}:w=320:h=28:color=black:t=fill",
        ]
        for bit in range(16):
            filters.append(
                f"drawbox=x={20 + bit * 20}:y={height // 2}:w=16:h=20:color=white:t=fill:"
                f"enable='mod(floor((n+40960)/{2**bit}),2)'"
            )
        filters += [
            f"drawbox=x=20:y={height - 110}:w=60:h=30:color=red:t=fill:enable='lt(mod(n,48),24)'",
            f"drawbox=x=20:y={height - 110}:w=60:h=30:color=blue:t=fill:enable='gte(mod(n,48),24)'",
            "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
            f"textfile={ROOT / 'label.txt'}:fontsize={11 if width == 360 else 18}:"
            "fontcolor=white:x=12:y=35",
            "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
            f"text='Frame %{{n}}  Time %{{pts\\:hms}}':fontsize={16 if width == 360 else 22}:"
            "fontcolor=white:x=12:y=80",
        ]
        if role == "lecture_video":
            filters += [
                "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
                "text='Project Controls - original technical academic sample':"
                "fontsize=28:fontcolor=white:x=20:y=140"
            ]
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                f"color=c=0x203a55:s={width}x{height}:r={FPS}:d=30",
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency={frequency}:sample_rate=48000:duration=30",
                "-vf",
                ",".join(filters),
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-preset",
                "ultrafast",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "96k",
                "-t",
                "30",
                "-movflags",
                "+faststart",
                str(path),
            ]
        )
        files.append(
            {
                "path": f"phase44/fixtures/{path.name}",
                "sha256": sha(path),
                "role": role,
                "width": width,
                "height": height,
                "fps": FPS,
                "duration_ms": 30000,
                "counter": {
                    "x": 20,
                    "y": height // 2,
                    "cell_width": 20,
                    "cell_height": 20,
                    "bits": 16,
                    "signature": "0xA000",
                    "frame_bits": 12,
                },
            }
        )
    vtt = (
        "WEBVTT\n\n"
        + "\n\n".join(
            f"{i + 1}\n00:{i * 6:02}.000 --> 00:{(i + 1) * 6:02}.000\n<v Lecturer>{text}"
            for i, text in enumerate(TEXTS)
        )
        + "\n"
    )
    (ROOT / "lecture.vtt").write_text(vtt, encoding="utf-8")
    receipt = {
        "generator": "project-authored FFmpeg counters and colour markers",
        "generator_sha256": sha(Path(__file__)),
        "no_human_participants": True,
        "technical_fixture_only": True,
        "declared_language": "und",
        "label": LABEL,
        "vtt_sha256": sha(ROOT / "lecture.vtt"),
        "files": files,
    }
    manifest.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"generated_files": len(files), "no_bsl_content": True}))


if __name__ == "__main__":
    generate()

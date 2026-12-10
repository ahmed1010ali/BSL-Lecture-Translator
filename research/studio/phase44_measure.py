"""Decode actual pixels from every output frame; never infer observed counters from DB values."""

import argparse
import csv
import html
import json
import math
import subprocess
from pathlib import Path

ROOT = Path("/data/studio/phase44")


def rgb(frame, width, x, y):
    pos = (round(y) * width + round(x)) * 3
    return frame[pos : pos + 3]


def border(frame, width, rect):
    x, y, w, h = rect
    xs, ys = [], []
    for row in range(y, y + h):
        for col in range(x, x + w):
            r, g, b = rgb(frame, width, col, row)
            if r > 135 and b > 125 and g < 100:
                xs.append(col)
                ys.append(row)
    if not xs:
        raise ValueError("No independently visible magenta source border")
    return [min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1]


def counter(frame, width, rect, source_width, source_height):
    x, y, w, h = rect
    value = 0
    for bit in range(16):
        # Sample the middle of the actual source bit, mapped through the observed border box.
        px = x + (20 + bit * 20 + 8) * w / source_width
        py = y + (source_height / 2 + 10) * h / source_height
        channels = rgb(frame, width, px, py)
        if sum(channels) / 3 > 140:
            value |= 1 << bit
    return value & 4095 if value & 61440 == 40960 else None


def measure(experiment):
    path = Path("/data/studio") / experiment["output"]
    metrics = experiment["metrics"]
    width, height = metrics["resolution"]
    fps = experiment["config"]["fps"]
    secondary = json.loads((ROOT / "fixtures/manifest.json").read_text())["files"]
    source = next(row for row in secondary if row["path"] == experiment["source"])
    sw, sh = source["width"], source["height"]
    window = metrics["placement"]
    rect = [window[k] for k in ("x", "y", "width", "height")]
    process = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "2",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-pix_fmt",
            "rgb24",
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=subprocess.PIPE,
    )
    frame_size = width * height * 3
    samples, seen, lecture_seen, boundary = [], [], [], []
    lecture_box = None
    signing_box = None
    invalid_lecture = invalid_secondary = unexpected_secondary = 0
    index = 0
    while True:
        frame = process.stdout.read(frame_size)
        if not frame:
            break
        if len(frame) != frame_size:
            raise ValueError("Partial decoded RGB frame")
        if lecture_box is None:
            lecture_rect = [
                0,
                0,
                width // 2 if experiment["config"]["layout"] == "side-by-side" else width,
                height,
            ]
            lecture_box = border(frame, width, lecture_rect)
        lecture_n = counter(frame, width, lecture_box, 1280, 720)
        if lecture_n is None:
            invalid_lecture += 1
        else:
            lecture_seen.append(lecture_n)
        output_ms = index * 1000 / fps
        active = next(
            (
                item
                for item in experiment["alignment"]["segments"]
                if item["kind"] == "signing"
                and item["timeline_start_ms"] <= output_ms < item["timeline_end_ms"]
            ),
            None,
        )
        observed = expected = error = None
        if active:
            if signing_box is None:
                signing_box = border(frame, width, rect)
            observed_n = counter(frame, width, signing_box, sw, sh)
            expected = active["source_in_ms"] + output_ms - active["timeline_start_ms"]
            if observed_n is None:
                invalid_secondary += 1
            else:
                seen.append(observed_n)
                observed = observed_n * 1000 / source["fps"]
                error = abs(observed - expected)
        else:
            factor = min(rect[2] / sw, rect[3] / sh)
            fitted_w, fitted_h = int(sw * factor) // 2 * 2, int(sh * factor) // 2 * 2
            fitted = [
                rect[0] + (rect[2] - fitted_w) // 2,
                rect[1] + (rect[3] - fitted_h) // 2,
                fitted_w,
                fitted_h,
            ]
            if counter(frame, width, signing_box or fitted, sw, sh) is not None:
                unexpected_secondary += 1
        item = {
            "output_frame": index,
            "output_timestamp_ms": round(output_ms, 6),
            "source_lecture_timestamp_ms": round(lecture_n * 1000 / 24, 6)
            if lecture_n is not None
            else None,
            "expected_secondary_timestamp_ms": round(expected, 6) if expected is not None else None,
            "observed_secondary_timestamp_ms": round(observed, 6) if observed is not None else None,
            "absolute_alignment_error_ms": round(error, 6) if error is not None else None,
            "secondary_expected_visible": bool(active),
        }
        samples.append(item)
        if any(abs(index - fps * second) <= 1 for second in (10, 20)):
            boundary.append(item)
        index += 1
    process.stdout.close()
    assert process.wait() == 0
    directory = path.parent
    with (directory / "frame-measurements.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(samples[0]))
        writer.writeheader()
        writer.writerows(samples)
    expected_frames = set()
    for item in experiment["alignment"]["segments"]:
        if item["kind"] == "signing":
            expected_frames.update(
                range(
                    math.ceil(item["source_in_ms"] * 24 / 1000),
                    math.ceil(item["source_out_ms"] * 24 / 1000),
                )
            )
    errors = [
        row["absolute_alignment_error_ms"]
        for row in samples
        if row["absolute_alignment_error_ms"] is not None
    ]
    tolerance = 1000 / source["fps"] + 1000 / fps
    aspect_error = abs(signing_box[2] / signing_box[3] - sw / sh)
    result = {
        "name": experiment["name"],
        "frames_decoded": index,
        "source_fps": source["fps"],
        "output_fps": fps,
        "output_duration_ms": index * 1000 / fps,
        "measurement": "actual decoded RGB binary counters with 0xA signature",
        "max_alignment_error_ms": max(errors),
        "frame_aware_tolerance_ms": tolerance,
        "chunk_boundary_samples": boundary,
        "max_chunk_boundary_error_ms": max(
            (row["absolute_alignment_error_ms"] or 0) for row in boundary
        ),
        "invalid_lecture_counter_frames": invalid_lecture,
        "missing_secondary_counter_frames": invalid_secondary,
        "unexpected_visible_secondary_frames": unexpected_secondary,
        "selected_source_frames_not_observed": len(expected_frames - set(seen)),
        "secondary_duplicate_observations": sum(
            a == b for a, b in zip(seen, seen[1:], strict=False)
        ),
        "lecture_duplicate_observations": sum(
            a == b for a, b in zip(lecture_seen, lecture_seen[1:], strict=False)
        ),
        "observed_secondary_border": signing_box,
        "observed_lecture_border": lecture_box,
        "observed_content_aspect_ratio": signing_box[2] / signing_box[3],
        "source_aspect_ratio": sw / sh,
        "aspect_ratio_absolute_error": aspect_error,
        "aspect_ratio_tolerance": 3 / signing_box[3],
        "audio_packet_copy_verified": metrics["audio_packet_copy_verified"],
        "audio_max_timing_error_ms": metrics["audio_max_timing_error_ms"],
        "checkpoint_reuse_verified": experiment["checkpoint_reuse_verified"],
        "sample_first_middle_last": [samples[0], samples[len(samples) // 2], samples[-1]],
    }
    result["passed"] = (
        index == round(30 * fps)
        and max(errors) <= tolerance + 1e-5
        and not invalid_lecture
        and not invalid_secondary
        and not unexpected_secondary
        and not (expected_frames - set(seen))
        and aspect_error <= result["aspect_ratio_tolerance"]
        and result["audio_packet_copy_verified"]
    )
    (directory / "measurement-summary.json").write_text(json.dumps(result, indent=2) + "\n")
    # Original decoded screenshots, plus a separately labelled layout/contact sheet.
    frames = directory / "frames"
    frames.mkdir(exist_ok=True)
    chosen = [0, 10 * fps - 1, 10 * fps, 15 * fps, 20 * fps, 30 * fps - 1]
    selection = "+".join(f"eq(n,{n})" for n in chosen)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(path),
            "-vf",
            f"select='{selection}'",
            "-vsync",
            "0",
            "-frames:v",
            "6",
            str(frames / "frame-%02d.png"),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(frames / "frame-%02d.png"),
            "-vf",
            "scale=640:360,tile=3x2",
            "-frames:v",
            "1",
            str(directory / "contact.png"),
        ],
        check=True,
    )
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--names", nargs="*", default=[])
    options = parser.parse_args()
    integration = json.loads((ROOT / "integration-results.json").read_text())
    results = []
    for experiment in integration["experiments"]:
        if options.names and experiment["name"] not in options.names:
            result = json.loads(
                (ROOT / "outputs" / experiment["name"] / "measurement-summary.json").read_text()
            )
        else:
            result = measure(experiment)
        results.append(result)
        print(
            json.dumps(
                {
                    k: result[k]
                    for k in ("name", "passed", "max_alignment_error_ms", "frames_decoded")
                }
            ),
            flush=True,
        )
    (ROOT / "measurements.json").write_text(json.dumps(results, indent=2) + "\n")
    cards = []
    for result in results:
        name = result["name"]
        cards.append(
            f'<article><h2>{html.escape(name)}</h2><video controls preload="metadata" '
            f'src="outputs/{name}/combined.mp4"></video>'
            f"<p>Decoded frames: {result['frames_decoded']}; "
            f"measured max error {result['max_alignment_error_ms']:.3f} ms; "
            f"tolerance {result['frame_aware_tolerance_ms']:.3f} ms.</p>"
            f'<p><a href="outputs/{name}/frame-measurements.csv">All measured frames</a> | '
            f'<a href="outputs/{name}/measurement-summary.json">Summary</a> | '
            f'<a href="outputs/{name}/alignment.json">Alignment</a></p>'
            f'<a href="outputs/{name}/frames/frame-06.png">'
            f'<img src="outputs/{name}/contact.png" '
            'alt="Actual decoded start, boundary, middle and final frames"></a></article>'
        )
    page = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        "<title>Phase 4.4 technical synchronisation review</title>"
        "<style>body{font:16px system-ui;max-width:1200px;margin:2rem auto;"
        "background:#152235;color:#edf3ff}article{margin:3rem 0}"
        "video,img{width:100%;max-width:1100px}a{color:#85dcca}</style>"
        "<h1>TECHNICAL SYNCHRONISATION TEST — NOT BSL</h1>"
        "<p>Original counter/colour fixtures only. No signing performance, translation or "
        "linguistic acceptance. Private local review. Burned-in windows cannot be toggled "
        "independently. Frame data were decoded from actual output pixels.</p>"
        + "".join(cards)
        + "</html>"
    )
    (ROOT / "review.html").write_text(page, encoding="utf-8")
    assert all(result["passed"] for result in results), (
        "Measured media did not meet technical tolerance"
    )


if __name__ == "__main__":
    main()

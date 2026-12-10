"""CPU-only streaming media work. Segments commit atomically with content hashes."""

import json
import math
import os
import subprocess
import time
from pathlib import Path

from .calibration import WARNING
from .placement import placement
from .storage import atomic_json, digest
from .timing import srt, validate_plan

LABEL = WARNING
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


class InterruptedRender(Exception):
    pass


class MediaRunner:
    def __init__(self, directory, cancelled=lambda: False, heartbeat=lambda: None):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.cancelled, self.heartbeat = cancelled, heartbeat
        self.metrics = {
            "wall_seconds": 0.0,
            "cpu_seconds": 0.0,
            "peak_rss_bytes": 0,
            "peak_directory_bytes": 0,
            "gpu_utilisation_percent": None,
            "gpu_reason": "CPU-only; no GPU device exposed",
            "commands": 0,
        }

    def run(self, command):
        import psutil  # Isolated media image, never required by the web image.

        if command[0] == "ffmpeg":
            command = [command[0], "-xerror", *command[1:]]
            # No uploaded or referenced local container can make network requests.
            command = [
                part
                for value in command
                for part in (
                    ["-protocol_whitelist", "file,pipe", value] if value == "-i" else [value]
                )
            ]
        started = time.monotonic()
        cpu_peak = 0.0
        self.metrics["commands"] += 1
        log = self.directory / "process.log"
        with log.open("wb") as handle:
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=handle,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            root = psutil.Process(process.pid)
            try:
                while process.poll() is None:
                    if self.cancelled():
                        raise InterruptedRender("cancelled")
                    self.heartbeat()
                    rss, cpu = 0, 0.0
                    try:
                        children = [root, *root.children(recursive=True)]
                        for child in children:
                            try:
                                rss += child.memory_info().rss
                                ticks = child.cpu_times()
                                cpu += ticks.user + ticks.system
                            except psutil.Error:
                                pass
                        cpu_peak = max(cpu_peak, cpu)
                        self.metrics["peak_rss_bytes"] = max(self.metrics["peak_rss_bytes"], rss)
                    except psutil.Error:
                        pass
                    time.sleep(0.2)
                if process.returncode:
                    # Detailed process logs are private files, not returned to public API clients.
                    raise RuntimeError(f"media_process_failed_{process.returncode}")
            finally:
                if process.poll() is None:
                    import signal

                    os.killpg(process.pid, signal.SIGTERM)
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait(timeout=5)
                self.metrics["wall_seconds"] += time.monotonic() - started
                self.metrics["cpu_seconds"] += cpu_peak
                self.metrics["peak_directory_bytes"] = max(
                    self.metrics["peak_directory_bytes"],
                    sum(p.stat().st_size for p in self.directory.rglob("*") if p.is_file()),
                )


def probe(path):
    with Path(path).open("rb") as handle:
        if handle.read(12)[4:8] != b"ftyp":
            raise ValueError("Input is not an ISO MP4 file")
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file,pipe",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        timeout=30,
        check=True,
    )
    data = json.loads(result.stdout)
    video = next(s for s in data["streams"] if s["codec_type"] == "video")
    duration = float(data["format"]["duration"])
    if not math.isfinite(duration) or not 0 < duration <= 10800.05:
        raise ValueError("Lecture duration must be at most 180 minutes")
    if video["width"] > 7680 or video["height"] > 4320:
        raise ValueError("Input exceeds supported dimensions")
    if any(s["codec_type"] == "audio" and s["codec_name"] != "aac" for s in data["streams"]):
        raise ValueError("MP4 audio must be AAC for verified lossless packet copying")
    return data


def audio_hash(path):
    result = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path),
            "-map",
            "0:a",
            "-c:a",
            "copy",
            "-f",
            "hash",
            "-hash",
            "sha256",
            "-",
        ],
        capture_output=True,
        timeout=180,
        check=True,
    )
    return result.stdout.decode().strip()


def audio_timing(source, output):
    original = [s for s in source["streams"] if s["codec_type"] == "audio"]
    rendered = [s for s in output["streams"] if s["codec_type"] == "audio"]
    if len(original) != len(rendered):
        raise ValueError("Audio stream count changed")
    errors = []
    for before, after in zip(original, rendered, strict=True):
        first = float(before.get("start_time", 0)) - float(source["format"].get("start_time", 0))
        second = float(after.get("start_time", 0)) - float(output["format"].get("start_time", 0))
        error_ms = (
            max(abs(first - second), abs(float(before["duration"]) - float(after["duration"])))
            * 1000
        )
        if error_ms > 25:
            raise ValueError("Audio timeline shifted by more than 25ms")
        errors.append(error_ms)
    return {
        "audio_stream_count": len(original),
        "audio_max_timing_error_ms": max(errors, default=0),
        "audio_timing_verified": True if original else None,
    }


def validated_config(value, *, independent=False):
    if not isinstance(value, dict):
        raise ValueError("Render configuration must be an object")
    result = {
        "resolution": value.get("resolution", 720),
        "fps": value.get("fps", 12),
        "layout": value.get("layout", "bottom-right"),
        "avatar_size": value.get("avatar_size", 0.38),
        "burn_captions": value.get("burn_captions", False),
        "segment_seconds": value.get("segment_seconds", 60),
        "avatar_scale": value.get("avatar_scale", 1),
        "caption_safe": value.get("caption_safe", False),
        "protected_regions": value.get("protected_regions", []),
        "avatar_crop": value.get("avatar_crop", [0, 0, 1, 1]),
        "video_quality": value.get("video_quality", "draft"),
    }
    if (
        result["resolution"] not in (720, 1080)
        or isinstance(result["resolution"], bool)
        or not isinstance(result["fps"], int)
        or not 6 <= result["fps"] <= 30
        or result["layout"] not in ("bottom-right", "bottom-left", "side-by-side")
        or isinstance(result["avatar_size"], bool)
        or not isinstance(result["avatar_size"], (int, float))
        or not 0.2 <= result["avatar_size"] <= 0.6
        or not isinstance(result["burn_captions"], bool)
        or result["segment_seconds"] not in (10, 30, 60)
        or not isinstance(result["caption_safe"], bool)
        or isinstance(result["avatar_scale"], bool)
        or not isinstance(result["avatar_scale"], (int, float))
        or not 0.75 <= result["avatar_scale"] <= 1
        or result["video_quality"] not in ("draft", "review")
    ):
        raise ValueError("Unsupported render configuration")
    if not independent:
        placement(result, result["resolution"] * 16 // 9, result["resolution"])
    else:
        from .placement import protected_regions

        protected_regions(result["protected_regions"])
        if result["burn_captions"] and not result["caption_safe"]:
            raise ValueError("Independent video captions require a reserved caption-safe band")
        if result["avatar_crop"] != [0, 0, 1, 1] or result["avatar_scale"] != 1:
            raise ValueError("Independent video preserves the full frame; cropping is unavailable")
    if "signing_position" in value:
        position = value["signing_position"]
        if (
            not isinstance(position, list)
            or len(position) != 2
            or any(
                type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1
                for v in position
            )
        ):
            raise ValueError("Signing position is a normalised x,y pair")
        result["signing_position"] = position
    return result


def render_avatar(studio_root, resolution=720, fps=12, solid=False, size=1):
    validated_config({"resolution": resolution, "fps": fps})
    if not isinstance(solid, bool) or not isinstance(size, (int, float)) or not 0.5 <= size <= 1.5:
        raise ValueError("Unsupported avatar render configuration")
    profile = Path(studio_root) / "avatar" / f"{resolution}-{fps}"
    source = Path(studio_root) / "avatar/source-manifest.json"
    # Versioned full source hash, renderer script and configuration determine the cache.
    specification = {
        "source": digest(source),
        "renderer": digest("/tools/render_avatar.py"),
        "kernel": digest(Path(__file__).with_name("rig.py")),
        "resolution": resolution,
        "fps": fps,
        "solid": solid,
        "size": size,
    }
    key = digest_json(specification)
    directory = profile / key
    directory.mkdir(parents=True, exist_ok=True)
    relative = str(directory.relative_to(Path(studio_root)))
    cache = directory / "cache.json"
    if cache.exists():
        saved = json.loads(cache.read_text())
        if saved["key"] == key and all(
            (directory / n).exists() and digest(directory / n) == v
            for n, v in saved["files"].items()
        ):
            atomic_json(profile / "current.json", {"relative_directory": relative})
            return {**saved, "cache_hit": True}
    runner = MediaRunner(directory)
    args = [
        "blender",
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--threads",
        "4",
        "--python",
        "/tools/render_avatar.py",
        "--",
        "--root",
        str(studio_root),
        "--output",
        str(directory),
        "--resolution",
        str(resolution),
        "--fps",
        str(fps),
        "--size",
        str(size),
    ]
    if solid:
        args += ["--solid"]
    runner.run(args)
    pngs = sorted((directory / "frames").glob("frame-*.png"))
    if len(pngs) != fps * 10:
        raise ValueError("Incomplete avatar frame sequence")
    # Intermediate preserves alpha; final MP4 deliberately uses a solid background.
    runner.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-threads",
            "4",
            "-framerate",
            str(fps),
            "-i",
            str(directory / "frames/frame-%04d.png"),
            "-c:v",
            "qtrle",
            "-pix_fmt",
            "argb",
            str(directory / "alpha.mov"),
        ]
    )
    label = directory / "label.txt"
    label.write_text(LABEL, encoding="utf-8")
    runner.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(directory / "alpha.mov"),
            "-filter_complex_threads",
            "2",
            "-filter_complex",
            f"color=c=0x1a2635:s={resolution * 16 // 9}x{resolution}:r={fps}:d=10[bg];"
            f"[bg][0:v]overlay=shortest=1,drawtext=fontfile={FONT}:textfile={label}:fontcolor=white:"
            "fontsize=24:box=1:boxcolor=black@0.7:x=20:y=20[v]",
            "-map",
            "[v]",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-preset",
            "ultrafast",
            "-crf",
            "25",
            "-pix_fmt",
            "yuv420p",
            "-t",
            "10",
            "-movflags",
            "+faststart",
            str(directory / "avatar.mp4"),
        ]
    )
    runner.run(["ffmpeg", "-v", "error", "-i", str(directory / "avatar.mp4"), "-f", "null", "-"])
    verified = probe(directory / "avatar.mp4")
    result = {
        "relative_directory": relative,
        "key": key,
        "configuration": specification,
        "metrics": runner.metrics,
        "probe": verified,
        "files": {
            n: digest(directory / n)
            for n in ("alpha.mov", "avatar.mp4", "exercise.glb", "rig-manifest.json")
        },
        "cache_hit": False,
    }
    atomic_json(cache, result)
    atomic_json(profile / "current.json", {"relative_directory": relative})
    return result


def digest_json(value):
    import hashlib

    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def compose(
    source,
    avatar,
    directory,
    cues,
    plan,
    config,
    *,
    cancelled=lambda: False,
    committed=lambda count: None,
    heartbeat=lambda: None,
    interrupt_after=None,
    independent=None,
):
    config = validated_config(config, independent=bool(independent))
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    info = probe(source)
    duration_ms = round(float(info["format"]["duration"]) * 1000)
    conflicts = [] if independent else validate_plan(plan, duration_ms)
    if conflicts:
        raise ValueError("Timeline has unresolved conflicts")
    specification = {
        "source": digest(source),
        "avatar": digest(avatar),
        "plan": plan,
        "cues": cues,
        "config": config,
        "pipeline": digest(Path(__file__)),
    }
    if independent:
        specification["independent"] = independent
        specification["independent_kernel"] = digest(Path(__file__).parent / "signing/media.py")
    key = digest_json(specification)
    runner = MediaRunner(directory, cancelled, heartbeat)
    height, fps = config["resolution"], config["fps"]
    width = height * 16 // 9
    window = None if independent else placement(config, width, height)
    if independent:
        from .signing.media import geometry

        window = geometry(config, width, height, independent["width"], independent["height"])
    subtitle = directory / "captions.srt"
    subtitle.write_text(srt(cues), encoding="utf-8")
    output_label = independent["label"] if independent else LABEL
    (directory / "label.txt").write_text(output_label, encoding="utf-8")
    checkpoint = directory / "checkpoint.json"
    previous = (
        json.loads(checkpoint.read_text()) if checkpoint.exists() else {"key": key, "segments": []}
    )
    if previous.get("key") != key:
        raise ValueError("Checkpoint inputs changed; create a new render")
    prior_metrics = dict(previous.get("metrics", {}))

    def accumulated_metrics():
        value = dict(runner.metrics)
        for name in ("wall_seconds", "cpu_seconds", "commands"):
            value[name] += prior_metrics.get(name, 0)
        for name in ("peak_rss_bytes", "peak_directory_bytes"):
            value[name] = max(value[name], prior_metrics.get(name, 0))
        return value

    outputs, reused = [], 0
    for index, start_ms in enumerate(range(0, duration_ms, config["segment_seconds"] * 1000)):
        if cancelled():
            raise InterruptedRender("cancelled")
        end_ms = min(duration_ms, start_ms + config["segment_seconds"] * 1000)
        seconds = (end_ms - start_ms) / 1000
        path = directory / f"segment-{index:04d}.mp4"
        if (
            index < len(previous["segments"])
            and path.exists()
            and digest(path) == previous["segments"][index]["sha256"]
        ):
            outputs.append(path)
            reused += 1
            committed(index + 1)
            continue
        if index < len(previous["segments"]):
            previous["segments"] = previous["segments"][:index]
        args = [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-threads",
            "2",
            "-ss",
            str(start_ms / 1000),
            "-t",
            str(seconds),
            "-i",
            str(source),
        ]
        active = [item for item in plan if item["start_ms"] < end_ms and item["end_ms"] > start_ms]
        if config["layout"] == "side-by-side":
            video_width = width // 2 // 2 * 2
            filters = [
                f"[0:v]scale={video_width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:0:(oh-ih)/2:color=0x182535,fps={fps},setsar=1,setpts=PTS-STARTPTS[v0]"
            ]
        else:
            filters = [
                f"[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps={fps},setsar=1,setpts=PTS-STARTPTS[v0]"
            ]
        avatar_width, avatar_height = window["width"], window["height"]
        last = "v0"
        for number, item in enumerate(active, 1):
            offset = (item.get("source_in_ms", 0) + max(start_ms - item["start_ms"], 0)) / 1000
            delay = max(item["start_ms"] - start_ms, 0) / 1000
            length = (min(item["end_ms"], end_ms) - max(item["start_ms"], start_ms)) / 1000
            args += ["-threads", "1", "-ss", str(offset), "-t", str(length), "-i", str(avatar)]
            scaled_width = int(avatar_width * config["avatar_scale"]) // 2 * 2
            scaled_height = int(avatar_height * config["avatar_scale"]) // 2 * 2
            filters += [
                f"[{number}:v]crop=iw*{config['avatar_crop'][2]}:ih*{config['avatar_crop'][3]}:"
                f"iw*{config['avatar_crop'][0]}:ih*{config['avatar_crop'][1]},"
                f"scale={scaled_width}:{scaled_height},format=rgba,"
                f"pad={avatar_width}:{avatar_height}:(ow-iw)/2:(oh-ih)/2:color=black@0,"
                f"setpts=PTS-STARTPTS+{delay}/TB[a{number}]"
            ]
            if independent:
                # Full source frame: scale within a box and letterbox. Never crop hands/face.
                filters[-1] = (
                    f"[{number}:v]fps={fps},scale={avatar_width}:{avatar_height}:"
                    "force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1,"
                    f"pad={avatar_width}:{avatar_height}:(ow-iw)/2:(oh-ih)/2:color=black,"
                    f"format=rgba,setpts=PTS-STARTPTS+{delay}/TB[a{number}]"
                )
            x, y = str(window["x"]), str(window["y"])
            filters += [
                f"[{last}][a{number}]overlay=x={x}:y={y}:eof_action=pass:repeatlast=0:"
                f"enable='gte(t,{delay})*lt(t,{delay + length})'[v{number}]"
            ]
            last = f"v{number}"
        caption_filter = ""
        if config["burn_captions"]:
            local_cues = [
                {
                    **c,
                    "start_ms": max(0, c["start_ms"] - start_ms),
                    "end_ms": min(end_ms, c["end_ms"]) - start_ms,
                }
                for c in cues
                if c["start_ms"] < end_ms and c["end_ms"] > start_ms
            ]
            local_srt = directory / f"caption-{index:04d}.srt"
            local_srt.write_text(srt(local_cues), encoding="utf-8")
            style = (
                ":force_style='FontSize=14,MarginV=8,Outline=1'" if config["caption_safe"] else ""
            )
            caption_filter = f"subtitles=filename='{local_srt}'{style},"
        filters += [
            f"[{last}]{caption_filter}drawtext=fontfile={FONT}:textfile={directory / 'label.txt'}:"
            "fontsize=24:fontcolor=white:box=1:boxcolor=black@0.75:x=20:y=20[out]"
        ]
        temporary = directory / f"segment-{index:04d}.partial.mp4"
        runner.run(
            args
            + [
                "-filter_complex_threads",
                "2",
                "-filter_complex",
                ";".join(filters),
                "-map",
                "[out]",
                "-an",
                "-t",
                str(seconds),
                "-c:v",
                "libx264",
                "-threads",
                "4",
                "-preset",
                "fast" if config["video_quality"] == "review" else "ultrafast",
                "-crf",
                "20" if config["video_quality"] == "review" else "28",
                "-pix_fmt",
                "yuv420p",
                "-r",
                str(fps),
                "-video_track_timescale",
                "120000",
                str(temporary),
            ]
        )
        os.replace(temporary, path)
        previous["segments"].append(
            {"name": path.name, "sha256": digest(path), "start_ms": start_ms, "end_ms": end_ms}
        )
        previous["metrics"] = accumulated_metrics()
        atomic_json(checkpoint, previous)
        outputs.append(path)
        committed(index + 1)
        if interrupt_after is not None and index + 1 >= interrupt_after:
            raise InterruptedRender("controlled recovery benchmark")
    concat = directory / "segments.txt"
    concat.write_text("\n".join(f"file '{p.name}'" for p in outputs), encoding="utf-8")
    final = directory / "combined.mp4"
    temporary = directory / "combined.partial.mp4"
    runner.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            str(concat),
            "-i",
            str(source),
            "-map",
            "0:v:0",
            "-map",
            "1:a?",
            "-c:v",
            "copy",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            str(temporary),
        ]
    )
    os.replace(temporary, final)
    runner.run(["ffmpeg", "-v", "error", "-threads", "4", "-i", str(final), "-f", "null", "-"])
    final_probe = probe(final)
    audio_present = any(s["codec_type"] == "audio" for s in info["streams"])
    source_audio = audio_hash(source) if audio_present else None
    output_audio = audio_hash(final) if audio_present else None
    if source_audio != output_audio:
        raise ValueError("Audio packet payload changed")
    video = next(s for s in final_probe["streams"] if s["codec_type"] == "video")
    timing_error_ms = abs(float(video["duration"]) * 1000 - duration_ms)
    if timing_error_ms > 1000 / fps + 2:
        raise ValueError("Video timeline drift exceeds one output frame")
    metrics = {
        **audio_timing(info, final_probe),
        **accumulated_metrics(),
        "end_to_end_seconds": time.monotonic() - started,
        "duration_ms": duration_ms,
        "segments": len(outputs),
        "reused_segments": reused,
        "output_bytes": final.stat().st_size,
        "output_sha256": digest(final),
        "audio_payload_sha256": source_audio,
        "audio_packet_copy_verified": source_audio == output_audio if audio_present else None,
        "timeline_error_ms": timing_error_ms,
        "video_frames": int(video.get("nb_frames", 0)),
        "fps": fps,
        "resolution": [width, height],
        "full_decode": "passed",
        "label": output_label,
        "placement": window,
        "cpu_average_percent_one_core": accumulated_metrics()["cpu_seconds"]
        / max(accumulated_metrics()["wall_seconds"], 0.01)
        * 100,
    }
    atomic_json(directory / "metrics.json", metrics)
    return metrics

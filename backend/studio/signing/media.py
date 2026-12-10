"""Full-frame direct video geometry and bounded MP4 metadata validation."""

from fractions import Fraction


def metadata(data):
    streams = [s for s in data["streams"] if s["codec_type"] == "video"]
    if len(streams) != 1:
        raise ValueError("One video stream required")
    video = streams[0]
    fps = Fraction(video["avg_frame_rate"])
    timebase = Fraction(video["time_base"])
    if (
        video["codec_name"] != "h264"
        or not 0 < fps <= 60
        or timebase <= 0
        or video.get("sample_aspect_ratio", "1:1") not in ("1:1", "N/A")
        or any(int(side.get("rotation", 0)) != 0 for side in video.get("side_data_list", []))
        or abs(float(video.get("start_time", 0))) > 0.001
    ):
        raise ValueError("H.264 MP4, square pixels and normalised zero-start orientation required")
    duration = round(float(video.get("duration", data["format"]["duration"])) * 1000)
    if (
        not 0 < duration <= 10800000
        or not 16 <= video["width"] <= 4096
        or not 16 <= video["height"] <= 4096
    ):
        raise ValueError("Unsupported video dimensions or duration")
    return {
        "duration_ms": duration,
        "frame_rate": str(fps),
        "timebase": str(timebase),
        "width": video["width"],
        "height": video["height"],
    }


def geometry(config, width, height, source_width, source_height):
    caption_band = round(height * 0.18) if config["caption_safe"] else 0
    box_width = int(width * config["avatar_size"]) // 2 * 2
    if config["layout"] == "side-by-side" and box_width > width / 2 - 24:
        raise ValueError("Independent video exceeds side panel")
    available = height - caption_band - 60
    box_height = min(int(box_width * source_height / source_width) // 2 * 2, available // 2 * 2)
    if min(box_width, box_height) < 16:
        raise ValueError("Signing window is too small")
    x = 20 if config["layout"] == "bottom-left" else width - box_width - 20
    y = height - caption_band - box_height - 30
    if config["layout"] == "side-by-side":
        x = round(width / 2 + (width / 2 - box_width) / 2)
        y = round((height - caption_band - box_height) / 2)
    if "signing_position" in config:
        x, y = (
            round(config["signing_position"][0] * width),
            round(config["signing_position"][1] * height),
        )
    if not (0 <= x <= width - box_width and 0 <= y <= height - caption_band - box_height):
        raise ValueError("Independent video does not fit inside output")
    from studio.placement import intersects, protected_regions

    if config["layout"] == "side-by-side" and x < width / 2:
        raise ValueError("Side-by-side signing must remain inside its own panel")
    for r in protected_regions(config["protected_regions"]):
        if intersects(
            [x, y, box_width, box_height],
            [r[0] * width, r[1] * height, r[2] * width, r[3] * height],
        ):
            raise ValueError("Signing video overlaps a protected region")
    return {
        "x": x,
        "y": y,
        "width": box_width,
        "height": box_height,
        "caption_band": caption_band,
        "source_width": source_width,
        "source_height": source_height,
        "full_frame": True,
        "crop": False,
    }

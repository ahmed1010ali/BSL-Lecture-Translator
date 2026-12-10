"""Conservative window/caption/explicit slide-region geometry; no content detection claims."""

import math


def intersects(a, b):
    return a[0] < b[0] + b[2] and a[0] + a[2] > b[0] and a[1] < b[1] + b[3] and a[1] + a[3] > b[1]


def protected_regions(regions):
    if not isinstance(regions, list) or len(regions) > 10:
        raise ValueError("Expected at most ten explicit protected slide regions")
    for region in regions:
        if (
            not isinstance(region, list)
            or len(region) != 4
            or any(type(x) not in (int, float) or not math.isfinite(x) for x in region)
            or min(region) < 0
            or min(region[2:]) <= 0
            or region[0] + region[2] > 1
            or region[1] + region[3] > 1
        ):
            raise ValueError("Protected regions use normalised x,y,width,height in [0,1]")
    return regions


def placement(config, width, height):
    avatar_width = int(width * config["avatar_size"]) // 2 * 2
    crop = config.get("avatar_crop", [0, 0, 1, 1])
    if (
        not isinstance(crop, list)
        or len(crop) != 4
        or any(
            isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)
            for x in crop
        )
        or min(crop) < 0
        or min(crop[2:]) <= 0
        or crop[0] + crop[2] > 1
        or crop[1] + crop[3] > 1
    ):
        raise ValueError("Invalid normalised avatar content crop")
    avatar_height = int(avatar_width * 9 * crop[3] / (16 * crop[2])) // 2 * 2
    caption_band = round(height * 0.18) if config.get("caption_safe", False) else 0
    if config["layout"] == "side-by-side":
        if avatar_width > width / 2 - 24:
            raise ValueError("Avatar window exceeds the side panel; reduce width or choose PiP")
        x = round(width * 0.5 + (width * 0.5 - avatar_width) / 2)
        y = round((height - caption_band - avatar_height) / 2)
    else:
        x = 20 if config["layout"] == "bottom-left" else width - avatar_width - 20
        y = height - avatar_height - 30 - caption_band
    rectangle = [x, y, avatar_width, avatar_height]
    if x < 0 or y < 0 or x + avatar_width > width or y + avatar_height > height - caption_band:
        raise ValueError("Avatar does not fit inside the safe output frame")
    regions = protected_regions(config.get("protected_regions", []))
    if not isinstance(regions, list) or len(regions) > 10:
        raise ValueError("Expected at most ten explicit protected slide regions")
    for region in regions:
        if (
            not isinstance(region, list)
            or len(region) != 4
            or any(
                isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)
                for x in region
            )
            or min(region) < 0
            or min(region[2:]) <= 0
            or region[0] + region[2] > 1
            or region[1] + region[3] > 1
        ):
            raise ValueError("Protected regions use normalised x,y,width,height in [0,1]")
        pixels = [region[0] * width, region[1] * height, region[2] * width, region[3] * height]
        if intersects(rectangle, pixels):
            raise ValueError("Avatar overlaps an explicitly protected slide region")
    return {
        "x": x,
        "y": y,
        "width": avatar_width,
        "height": avatar_height,
        "caption_band": caption_band,
        "protected_regions": regions,
    }

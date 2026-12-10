"""Composite transparent real PNGs onto the review matte without changing the avatar."""

from .schema import LABEL


def preview_command(directory, *, synthetic=False):
    text = LABEL + (" | SYNTHETIC INPUT" if synthetic else "")
    graph = (
        "[1:v][0:v]overlay=shortest=1:format=auto,format=yuv420p,"
        "drawbox=x=0:y=0:w=iw:h=58:color=black:t=fill,"
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
        f"text='{text}':fontsize=28:fontcolor=white:x=24:y=16"
    )
    return [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-threads",
        "4",
        "-framerate",
        "24",
        "-i",
        str(directory / "frames/frame-%04d.png"),
        "-f",
        "lavfi",
        "-i",
        "color=c=0x303845:s=1920x1080:r=24",
        "-filter_complex",
        graph,
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(directory / "avatar.mp4"),
    ]

"""Pluggable provider boundary. Imports no ML packages in the web process."""

from typing import Protocol


class CaptureProvider(Protocol):
    name: str

    def extract(self, source, output): ...


class MediaPipeTasks:
    name = "mediapipe_tasks"

    def extract(self, source, output):
        # Executed by MediaRunner in the isolated capture image, not inside Django.
        return [
            "python",
            "/capture-tools/extract.py",
            "--source",
            str(source),
            "--output",
            str(output),
        ]


def provider(name):
    if name != MediaPipeTasks.name:
        raise ValueError("Capture provider is not installed or audited")
    return MediaPipeTasks()

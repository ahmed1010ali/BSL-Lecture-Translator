import json
import os
import shutil

from django.core.management import call_command
from django.core.management.base import BaseCommand

from studio.models import AvatarAsset, Lecture, StudioRender
from studio.pipeline import MediaRunner, probe
from studio.storage import atomic_json, digest, private_path
from studio.tasks import enqueue_render, run_render


class Command(BaseCommand):
    help = "Queue only the existing one-minute own synthetic lecture; never a two-hour run"

    def add_arguments(self, parser):
        parser.add_argument("--collect", help="Completed render UUID to verify and copy for review")

    def handle(self, *args, **options):
        if options["collect"]:
            render = StudioRender.objects.select_related("job", "lecture").get(
                pk=options["collect"]
            )
            if render.job.status != "complete" or render.lecture.duration_ms != 60000:
                raise ValueError("One-minute render has not completed")
            destination = private_path("phase31/lecture")
            destination.mkdir(parents=True, exist_ok=True)
            temporary = destination / "combined.partial.mp4"
            shutil.copyfile(private_path(render.output_path), temporary)
            os.replace(temporary, destination / "combined.mp4")
            shutil.copyfile(private_path(render.subtitle_path), destination / "captions.srt")
            atomic_json(
                destination / "result.json",
                {
                    "render_id": str(render.pk),
                    "config": render.config,
                    "metrics": render.metrics,
                    "sha256": digest(destination / "combined.mp4"),
                    "probe": probe(destination / "combined.mp4"),
                    "validated_bsl": False,
                },
            )
            MediaRunner(destination).run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-ss",
                    "6",
                    "-i",
                    str(destination / "combined.mp4"),
                    "-frames:v",
                    "1",
                    "-y",
                    str(destination / "combined.png"),
                ]
            )
            self.stdout.write(
                json.dumps({"collected": True, "path": "phase31/lecture/combined.mp4"})
            )
            return
        source = private_path("benchmarks/1m/source.mp4")
        if not source.exists():
            call_command("studio_benchmark", minutes=1, source_only=True)
        lecture = Lecture.objects.get(source_sha256=digest(source), origin="generated_synthetic")
        if lecture.duration_ms != 60000:
            raise ValueError("Expected exactly the existing one-minute fixture")
        avatar = AvatarAsset.objects.filter(manifest__profile_version="phase31").latest("pk")
        render = enqueue_render(
            lecture,
            avatar,
            {
                "resolution": 1080,
                "fps": 24,
                "layout": "side-by-side",
                "avatar_size": 0.42,
                "avatar_scale": 1,
                "caption_safe": True,
                "protected_regions": [[0, 0, 0.5, 0.8]],
                "burn_captions": True,
                "segment_seconds": 30,
                "video_quality": "review",
            },
        )
        result = run_render.delay(str(render.pk))
        atomic_json(
            private_path("phase31/lecture-task.json"),
            {"render_id": str(render.pk), "task_id": result.id},
        )
        self.stdout.write(json.dumps({"render_id": str(render.pk), "task_id": result.id}))

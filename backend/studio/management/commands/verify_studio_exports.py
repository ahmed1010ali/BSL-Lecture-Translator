import json

from django.core.management.base import BaseCommand

from studio.models import StudioRender
from studio.pipeline import audio_timing, probe
from studio.storage import atomic_json, digest, private_path


class Command(BaseCommand):
    help = "Measure actual audio stream start/duration offsets for completed technical exports"

    def handle(self, *args, **options):
        for render in StudioRender.objects.filter(job__status="complete").select_related(
            "lecture", "job"
        ):
            timing = audio_timing(
                probe(private_path(render.lecture.source_path)),
                probe(private_path(render.output_path)),
            )
            render.metrics.update(timing)
            render.save(update_fields=["metrics"])
            result = render.job.result
            result["metrics"] = render.metrics
            render.job.result = result
            folder = private_path(render.output_path).parent
            checkpoint = json.loads((folder / "checkpoint.json").read_text())
            segments = checkpoint["segments"]
            if len(segments) != render.metrics["segments"]:
                raise ValueError("Stored segment count differs from verified render")
            for segment in segments:
                path = (folder / segment["name"]).resolve()
                if not path.is_relative_to(folder.resolve()) or digest(path) != segment["sha256"]:
                    raise ValueError("Completed checkpoint integrity failed")
            render.job.checkpoint = len(segments)
            render.job.save(update_fields=["result", "checkpoint"])
            atomic_json(private_path(render.output_path).parent / "metrics.json", render.metrics)
            self.stdout.write(json.dumps({"render_id": str(render.pk), **timing}))

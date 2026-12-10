import json
import time

from django.core.management.base import BaseCommand
from processing.models import ProcessingJob

from studio.models import AvatarAsset, Lecture
from studio.pipeline import FONT, InterruptedRender, MediaRunner, compose, probe
from studio.storage import atomic_json, digest, private_path
from studio.tasks import enqueue_render, run_render
from studio.timing import default_plan, groups, srt


class Command(BaseCommand):
    help = "Generate and process genuine-duration synthetic lectures. Never BSL translation."

    def add_arguments(self, parser):
        parser.add_argument("--minutes", type=int, choices=(1, 5, 120), required=True)
        parser.add_argument("--resolution", type=int, choices=(720, 1080), default=720)
        parser.add_argument(
            "--layout",
            choices=("bottom-right", "bottom-left", "side-by-side"),
            default="bottom-right",
        )
        parser.add_argument("--burn-captions", action="store_true")
        parser.add_argument("--recovery", action="store_true")
        parser.add_argument("--queue", action="store_true")
        parser.add_argument(
            "--source-only",
            action="store_true",
            help="Only prepare the original own synthetic source and transcript",
        )

    def handle(self, *args, **options):
        seconds = options["minutes"] * 60
        folder = private_path(f"benchmarks/{options['minutes']}m")
        folder.mkdir(parents=True, exist_ok=True)
        source = folder / "source.mp4"
        runner = MediaRunner(folder)
        generator = {
            "version": digest(__file__),
            "duration_seconds": seconds,
            "source_resolution": [1280, 720],
            "source_fps": 12,
            "audio": "original generated sine; AAC 64k",
            "no_human_participants": True,
        }
        receipt = folder / "generation.json"
        if (
            not source.exists()
            or not receipt.exists()
            or json.loads(receipt.read_text()).get("sha256") != digest(source)
        ):
            runner.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=0x17263a:s=1280x720:r=12",
                    "-f",
                    "lavfi",
                    "-i",
                    "sine=frequency=220:sample_rate=48000",
                    "-t",
                    str(seconds),
                    "-vf",
                    f"drawtext=fontfile={FONT}:text='Synthetic academic lecture - technical test':"
                    "fontsize=32:fontcolor=white:x=80:y=180,"
                    f"drawtext=fontfile={FONT}:text='%{{pts\\:hms}}':fontsize=28:fontcolor=white:x=80:y=240",
                    "-c:v",
                    "libx264",
                    "-threads",
                    "4",
                    "-preset",
                    "ultrafast",
                    "-crf",
                    "30",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "64k",
                    "-movflags",
                    "+faststart",
                    str(source),
                ]
            )
            atomic_json(
                receipt,
                {"generator": generator, "sha256": digest(source), "metrics": runner.metrics},
            )
        data = probe(source)
        duration_ms = round(float(data["format"]["duration"]) * 1000)
        if abs(duration_ms - seconds * 1000) > 84:
            raise ValueError("Synthetic source duration was not actually generated")
        topics = [
            "Project Controls: compare actual cost with the approved baseline.",
            "Project Management: review dependencies before changing the schedule.",
            "Marketing: distinguish customer research from an advertising claim.",
        ]
        cues = [
            {
                "id": str(i),
                "start_ms": start,
                "end_ms": start + 10000,
                "speaker": "Synthetic lecturer",
                "text": topics[i % len(topics)],
                "raw": topics[i % len(topics)],
            }
            for i, start in enumerate(range(0, seconds * 1000, 10000))
        ]
        (folder / "transcript.srt").write_text(srt(cues), encoding="utf-8")
        data["synthetic_generator_receipt"] = json.loads(receipt.read_text())
        lecture, _ = Lecture.objects.get_or_create(
            source_sha256=digest(source),
            origin="generated_synthetic",
            defaults={
                "title": f"{options['minutes']}-minute synthetic lecture — NOT BSL",
                "source_path": str(source.relative_to(private_path("benchmarks").parent)),
                "duration_ms": duration_ms,
                "probe": data,
                "cues": cues,
                "groups": groups(cues, duration_ms),
                "timeline": default_plan(duration_ms, cues),
                "status": "ready",
            },
        )
        if options["source_only"]:
            self.stdout.write(
                json.dumps(
                    {
                        "lecture_id": str(lecture.pk),
                        "source_path": lecture.source_path,
                        "sha256": lecture.source_sha256,
                        "duration_ms": duration_ms,
                    }
                )
            )
            return
        avatar = (
            AvatarAsset.objects.filter(
                verification="verified_synthetic",
                manifest__rig__resolution=[1280, 720],
                manifest__rig__fps=12,
            )
            .order_by("-pk")
            .first()
        )
        if not avatar:
            raise ValueError("Register a verified 720p/12fps technical avatar first")
        config = {
            "resolution": options["resolution"],
            "fps": 12,
            "layout": options["layout"],
            "burn_captions": options["burn_captions"],
            "avatar_size": 0.42,
            "segment_seconds": 60,
        }
        render = enqueue_render(lecture, avatar, config)
        directory = private_path(f"renders/{render.pk}")
        interrupted = None
        if options["recovery"]:
            started = time.monotonic()
            try:
                compose(
                    source,
                    private_path(avatar.clip_path),
                    directory,
                    cues,
                    lecture.timeline,
                    config,
                    committed=lambda count: ProcessingJob.objects.filter(pk=render.pk).update(
                        checkpoint=count
                    ),
                    interrupt_after=1,
                )
            except InterruptedRender:
                interrupted = {
                    "type": "controlled interruption after one committed segment",
                    "seconds": time.monotonic() - started,
                    "checkpoint": json.loads((directory / "checkpoint.json").read_text()),
                }
                ProcessingJob.objects.filter(pk=render.pk).update(
                    status="failed", error_code="controlled_interruption"
                )
        if options["queue"]:
            result = run_render.delay(str(render.pk))
            self.stdout.write(
                json.dumps({"render_id": str(render.pk), "task_id": result.id, "submitted": True})
            )
            return
        result = run_render.apply(args=[str(render.pk)]).get()
        render.refresh_from_db()
        evidence = {
            "render_id": str(render.pk),
            "lecture_id": str(lecture.pk),
            "result": result,
            "metrics": render.metrics,
            "generation": json.loads(receipt.read_text()),
            "interruption": interrupted,
            "source_seconds": float(data["format"]["duration"]),
            "technical_only": True,
            "validated_bsl": False,
        }
        atomic_json(folder / f"result-{options['resolution']}-{options['layout']}.json", evidence)
        self.stdout.write(json.dumps(evidence, indent=2))
        if result["status"] != "complete":
            raise RuntimeError(
                "Actual benchmark render did not complete; inspect private process.log"
            )

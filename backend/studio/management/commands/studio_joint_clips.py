import json

from django.core.management.base import BaseCommand

from studio.glb import JOINT_EXERCISES, joint_clip
from studio.models import AvatarAsset
from studio.rights import require_avatar
from studio.storage import digest, private_path, root


class Command(BaseCommand):
    help = "Create original single-joint GLB exercises from the verified combined technical clip"

    def handle(self, *args, **options):
        for avatar in AvatarAsset.objects.all():
            require_avatar(avatar)
            source = private_path(avatar.glb_path)
            if digest(source) != avatar.sha256:
                raise ValueError("Avatar verification failed")
            exercises = {}
            for exercise in JOINT_EXERCISES:
                payload, count = joint_clip(source.read_bytes(), exercise)
                path = source.with_name(f"exercise-{exercise}.glb")
                path.write_bytes(payload)
                exercises[exercise] = {
                    "path": str(path.relative_to(root())),
                    "sha256": digest(path),
                    "animated_channel_count": count,
                    "technical_only": True,
                }
            avatar.manifest["joint_exercises"] = exercises
            avatar.save(update_fields=["manifest"])
            self.stdout.write(json.dumps({"avatar_id": avatar.pk, "exercises": exercises}))

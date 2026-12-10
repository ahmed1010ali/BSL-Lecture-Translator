"""Record a handling request for original English terminology; never approve a BSL sign."""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from studio.models import TerminologyEntry


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("key")
        parser.add_argument(
            "--strategy",
            required=True,
            choices=[key for key, _ in TerminologyEntry._meta.get_field("strategy").choices],
        )
        parser.add_argument("--actor", required=True)
        parser.add_argument("--notes", required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        actor = get_user_model().objects.get(
            username=options["actor"], is_active=True, is_staff=True
        )
        if not options["notes"].strip() or len(options["notes"]) > 4000:
            raise ValueError("A bounded reason for this handling request is required")
        term = TerminologyEntry.objects.select_for_update().get(key=options["key"])
        term.strategy = options["strategy"]
        history = term.provenance.setdefault("handling_requests", [])
        history.append(
            {
                "strategy": term.strategy,
                "actor_id": actor.pk,
                "notes": options["notes"],
                "created_at": timezone.now().isoformat(),
            }
        )
        term.review_status = "needs_qualified_bsl_review"
        term.approved_sign_ids = []
        term.save(update_fields=["strategy", "provenance", "review_status", "approved_sign_ids"])
        self.stdout.write("Handling request saved; BSL review remains pending.")

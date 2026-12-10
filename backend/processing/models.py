import uuid

from django.db import models


class ProcessingJob(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    input_sha256 = models.CharField(max_length=64)
    kind = models.CharField(max_length=40, default="synthetic_transcript_validation")
    status = models.CharField(max_length=24, default="queued")
    checkpoint = models.PositiveIntegerField(default=0)
    input_data = models.JSONField(default=list)
    result = models.JSONField(default=list)
    attempts = models.PositiveIntegerField(default=0)
    cancel_requested = models.BooleanField(default=False)
    error_code = models.CharField(max_length=80, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

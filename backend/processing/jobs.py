"""Immutable input identity for bounded technical jobs."""

import hashlib
import json

from .models import ProcessingJob


def input_digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def create_synthetic_job(data):
    if not isinstance(data, list) or len(data) > 10000:
        raise ValueError("Expected at most 10000 synthetic transcript items")
    if len(json.dumps(data)) > 10 * 1024 * 1024:
        raise ValueError("Synthetic job input exceeds 10 MiB")
    return ProcessingJob.objects.create(input_data=data, input_sha256=input_digest(data))

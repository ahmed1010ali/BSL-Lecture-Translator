import hashlib
import json
import os
from pathlib import Path

from django.conf import settings


def root():
    return Path(settings.STUDIO_ROOT).resolve()


def private_path(relative):
    path = (root() / relative).resolve()
    if not path.is_relative_to(root()) or path == root():
        raise ValueError("Invalid studio path")
    return path


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2), encoding="utf-8")
    os.replace(temporary, path)

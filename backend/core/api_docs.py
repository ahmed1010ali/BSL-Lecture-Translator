"""Local API reference and OpenAPI 3.1 schema; no CDN or external docs service."""

import json
from functools import lru_cache
from pathlib import Path

from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_GET


@lru_cache(maxsize=1)
def schema():
    return json.loads(Path(__file__).with_name("openapi.json").read_text(encoding="utf-8"))


@require_GET
def openapi_schema(request):
    return JsonResponse(schema())


@require_GET
def api_docs(request):
    document = Path(__file__).with_name("api_docs.html").read_text(encoding="utf-8")
    return HttpResponse(document, content_type="text/html; charset=utf-8")

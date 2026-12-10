"""Provisional research output. No function here schedules animation or exports."""

import json
import re
import urllib.error
import urllib.request

from catalogue.models import SignEntry
from django.conf import settings


def local_models():
    try:
        with urllib.request.urlopen(settings.OLLAMA_URL + "/api/tags", timeout=2) as response:
            data = json.load(response)
        models = [x["name"] for x in data["models"] if isinstance(x.get("name"), str)]
        return {"available": True, "models": models, "error": None}
    except (OSError, ValueError, KeyError, urllib.error.URLError):
        return {"available": False, "models": [], "error": "local_ollama_unavailable"}


def provisional(source, start_ms, end_ms, context="", model=None):
    if (
        not isinstance(source, str)
        or not source.strip()
        or len(source) > 4000
        or not isinstance(context, str)
        or len(context) > 8000
        or isinstance(start_ms, bool)
        or isinstance(end_ms, bool)
        or not isinstance(start_ms, int)
        or not isinstance(end_ms, int)
        or not 0 <= start_ms < end_ms <= 10800000
    ):
        raise ValueError("Provide bounded English text and original timestamps")
    tokens = sorted(set(re.findall(r"[a-z]+(?:'[a-z]+)?", source.lower())))
    references, known = [], set()
    for entry in SignEntry.objects.filter(normalized_label__in=tokens).select_related("dataset")[
        :100
    ]:
        references.append(
            {
                "dataset": entry.dataset.slug,
                "entry_id": entry.pk,
                "upstream_id": entry.upstream_id,
                "english_label": entry.english_label,
                "linguistic_match": "unverified_english_label_candidate",
                "motion_authorised": False,
            }
        )
        known.add(entry.normalized_label)
    output = {
        "source_sentence": source,
        "start_ms": start_ms,
        "end_ms": end_ms,
        "context": context,
        "provisional_gloss": None,
        "candidate_dictionary_references": references,
        "ambiguous_terms": tokens,
        "unsupported_terminology": [t for t in tokens if t not in known],
        "non_manual_marker_requirements": {
            "status": "needs_qualified_bsl_review",
            "proposal": None,
        },
        "spatial_reference_requirements": {
            "status": "needs_qualified_bsl_review",
            "proposal": None,
        },
        "review_status": "needs_qualified_bsl_review",
        "validated_bsl": False,
        "export_eligible": False,
        "reference_bsl": None,
        "provider": "manual-research",
        "provider_error": None,
    }
    if model:
        models = local_models()
        if model not in models["models"]:
            output["provider_error"] = "requested_local_model_unavailable"
            return output
        # A model can propose text only. Dictionary identifiers always originate in our DB.
        body = {
            "model": model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0},
            "prompt": "Research only: propose an UNVERIFIED English-to-BSL gloss. "
            "Do not invent sign IDs. Return JSON "
            "{provisional_gloss: string, ambiguity_notes: string}. This is not validated BSL. "
            + json.dumps({"source": source, "context": context}),
        }
        request = urllib.request.Request(
            settings.OLLAMA_URL + "/api/generate",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                value = json.loads(json.loads(response.read(1024 * 1024))["response"])
            gloss = value["provisional_gloss"]
            notes = value.get("ambiguity_notes", "")
            if (
                not isinstance(gloss, str)
                or len(gloss) > 8000
                or not isinstance(notes, str)
                or len(notes) > 8000
            ):
                raise ValueError("Invalid provisional response")
            output.update(
                provisional_gloss=gloss, provider=f"ollama:{model}", ambiguity_notes=notes
            )
        except (OSError, ValueError, KeyError, TypeError):
            output["provider_error"] = "local_model_invalid_or_unavailable"
    return output

"""Server-owned provenance/review state; model suggestions are untrusted bounded JSON."""

import json

LABEL = "EXPERIMENTAL TRANSLATION — NOT VALIDATED BSL"
SCHEMA = "bsl-research/1"
PROMPT_VERSION = "phase40.1"
FIELDS = {
    "intended_meaning",
    "provisional_gloss_sequence",
    "candidate_sign_ids",
    "spatial_references",
    "non_manual_markers",
    "facial_expression_requirements",
    "fingerspelling_candidates",
    "ambiguous_concepts",
    "alternative_interpretations",
}
STRUCTURED = {
    "spatial_references": ("referent_id", "description", "locus", "scope"),
    "non_manual_markers": ("marker", "linguistic_function", "scope"),
    "facial_expression_requirements": ("description", "scope"),
}
PAYLOAD_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "intended_meaning": {"type": "string", "maxLength": 2000},
        **{
            key: {"type": "array", "maxItems": 30, "items": {"type": "string", "maxLength": 240}}
            for key in FIELDS - {"intended_meaning", "candidate_sign_ids"}
        },
        "candidate_sign_ids": {"type": "array", "maxItems": 30, "items": {"type": "integer"}},
    },
    "required": sorted(FIELDS),
}
for field, keys in STRUCTURED.items():
    PAYLOAD_SCHEMA["properties"][field] = {
        "type": "array",
        "maxItems": 30,
        "items": {
            "type": "object",
            "additionalProperties": False,
            "required": list(keys),
            "properties": {key: {"type": ["string", "null"], "maxLength": 240} for key in keys},
        },
    }
PAYLOAD_SCHEMA["properties"]["spatial_references"]["items"]["properties"]["referent_id"] = {
    "type": "string",
    "minLength": 1,
    "maxLength": 64,
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def parse_payload(raw, allowed_ids):
    from jsonschema import Draft202012Validator, ValidationError

    value = json.loads(raw, object_pairs_hook=unique_object) if isinstance(raw, str) else raw
    try:
        Draft202012Validator(PAYLOAD_SCHEMA).validate(value)
    except ValidationError as error:
        raise ValueError(
            "Provider JSON Schema validation failed: " + error.message[:200]
        ) from error
    if not isinstance(value, dict) or set(value) != FIELDS:
        raise ValueError("Provider payload has missing or unexpected fields")
    if not isinstance(value["intended_meaning"], str) or len(value["intended_meaning"]) > 2000:
        raise ValueError("Invalid meaning")
    for key in FIELDS - {"intended_meaning"}:
        items = value[key]
        if not isinstance(items, list) or len(items) > 30:
            raise ValueError("Invalid proposal list")
        if key == "candidate_sign_ids":
            if any(type(x) is not int or x not in allowed_ids for x in items):
                raise ValueError("Invented, unavailable or unauthorised sign identifier")
            if len(set(items)) != len(items):
                raise ValueError("Duplicate sign selection")
        elif key in STRUCTURED:
            for item in items:
                if not isinstance(item, dict) or set(item) != set(STRUCTURED[key]):
                    raise ValueError("Invalid spatial/non-manual requirement structure")
                if any(
                    v is not None and (not isinstance(v, str) or len(v) > 240)
                    for v in item.values()
                ):
                    raise ValueError("Invalid bounded requirement value")
            if key == "spatial_references":
                ids = [item["referent_id"] for item in items]
                if any(not isinstance(v, str) or not 1 <= len(v) <= 64 for v in ids) or len(
                    set(ids)
                ) != len(ids):
                    raise ValueError("Referent identifiers must be bounded and unique")
        elif any(not isinstance(x, str) or not x.strip() or len(x) > 240 for x in items):
            raise ValueError("Invalid proposal text")
    return value


SOURCE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "source_english": {"type": "string", "minLength": 1, "maxLength": 4000},
        "segment_id": {"type": "string", "minLength": 1, "maxLength": 240},
        "speaker": {"type": ["string", "null"], "maxLength": 240},
        "start_ms": {"type": ["integer", "null"], "minimum": 0, "maximum": 10800000},
        "end_ms": {"type": ["integer", "null"], "minimum": 0, "maximum": 10800000},
        "previous_context": {"type": "string", "maxLength": 4000},
        "following_context": {"type": "string", "maxLength": 4000},
    },
    "required": [
        "source_english",
        "segment_id",
        "speaker",
        "start_ms",
        "end_ms",
        "previous_context",
        "following_context",
    ],
}
DOCUMENT_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "urn:bsl-lecture-translator:bsl-research:1",
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "schema": {"const": SCHEMA},
        "label": {"const": LABEL},
        "target_language": {"const": "bfi"},
        "source": SOURCE_SCHEMA,
        "proposal": PAYLOAD_SCHEMA,
        "semantic_analysis": {"type": "object"},
        "dictionary_candidates": {"type": "array", "maxItems": 100, "items": {"type": "object"}},
        "unsupported_terminology": {"type": "array", "maxItems": 2000, "items": {"type": "object"}},
        "knowledge_sources": {"type": "array", "maxItems": 4, "items": {"type": "object"}},
        "provenance": {
            "type": "object",
            "required": [
                "provider",
                "model_version",
                "prompt_version",
                "mode",
                "prompt_sha256",
                "training_performed",
            ],
        },
        "review_status": {
            "enum": ["needs_qualified_bsl_review", "in_review", "approved", "rejected"]
        },
        "validated_bsl": {"const": False},
        "animation_eligible": {"const": False},
        "learner_distribution_allowed": {"const": False},
        "reference_bsl": {"type": "null"},
        "provider_error": {"type": ["string", "null"], "maxLength": 500},
        "model_output_valid": {"type": ["boolean", "null"]},
    },
}
DOCUMENT_SCHEMA["required"] = list(DOCUMENT_SCHEMA["properties"])


def empty_payload():
    return {key: "" if key == "intended_meaning" else [] for key in sorted(FIELDS)}


def validate_source(data):
    if set(data) - {
        "source_english",
        "start_ms",
        "end_ms",
        "speaker",
        "segment_id",
        "previous_context",
        "following_context",
    }:
        raise ValueError("Unknown/protected source fields")
    if (
        not isinstance(data.get("source_english"), str)
        or not 1 <= len(data["source_english"].strip()) <= 4000
    ):
        raise ValueError("Provide 1–4000 characters of English")
    for key in ("previous_context", "following_context"):
        if not isinstance(data.get(key, ""), str) or len(data.get(key, "")) > 4000:
            raise ValueError("Invalid bounded context")
    for key in ("speaker", "segment_id"):
        if data.get(key) is not None and (not isinstance(data[key], str) or len(data[key]) > 240):
            raise ValueError("Invalid segment/speaker")
    start, end = data.get("start_ms"), data.get("end_ms")
    if (start, end) != (None, None) and (
        type(start) is not int or type(end) is not int or not 0 <= start < end <= 10800000
    ):
        raise ValueError("Use original valid timestamps or two nulls for untimed text")
    return data


def validate_document(doc):
    from jsonschema import Draft202012Validator, ValidationError

    try:
        Draft202012Validator(DOCUMENT_SCHEMA).validate(doc)
    except ValidationError as error:
        raise ValueError(
            "Research document JSON Schema validation failed: " + error.message[:200]
        ) from error
    if (
        doc.get("schema") != SCHEMA
        or doc.get("target_language") != "bfi"
        or doc.get("label") != LABEL
    ):
        raise ValueError("Invalid research schema/language/label")
    if doc.get("validated_bsl") is not False or doc.get("animation_eligible") is not False:
        raise ValueError("Research suggestions cannot confer validation or animation eligibility")
    if doc.get("review_status") not in {
        "needs_qualified_bsl_review",
        "in_review",
        "approved",
        "rejected",
    }:
        raise ValueError("Invalid review state")
    validate_source(doc["source"])
    parse_payload(doc["proposal"], {r["entry_id"] for r in doc["dictionary_candidates"]})
    for key in ("semantic_analysis", "unsupported_terminology", "knowledge_sources", "provenance"):
        if key not in doc:
            raise ValueError("Incomplete structured representation")
    return doc

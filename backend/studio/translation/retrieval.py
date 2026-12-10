"""Live rights checks for dictionary metadata and text RAG, with private-resource isolation."""

import hashlib
import json
import math
import re

from catalogue.models import SignEntry, Usage
from catalogue.rights import require_permission
from django.core.exceptions import PermissionDenied
from django.db import connection
from django.db.models import Q

from studio.models import LinguisticResource

from .vector import vector


def dictionary(text="", *, ids=None):
    words = sorted(set(re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower())))[:100]
    query = (
        SignEntry.objects.filter(
            dataset__signed_language="bfi", dataset__provider__in=("bsldict", "custom")
        )
        .select_related("dataset__metadata_licence")
        .prefetch_related("dataset__metadata_licence__permissions")
    )
    query = (
        query.filter(pk__in=ids) if ids is not None else query.filter(normalized_label__in=words)
    )
    result = []
    for entry in query.order_by("pk")[: 100 if ids is not None else 40]:
        try:
            require_permission(entry.dataset.metadata_licence, Usage.METADATA, scope="metadata")
            require_permission(entry.dataset.metadata_licence, Usage.RESEARCH, scope="metadata")
        except PermissionDenied:
            continue
        result.append(
            {
                "entry_id": entry.pk,
                "dataset": entry.dataset.slug,
                "upstream_id": entry.upstream_id,
                "english_label": entry.english_label,
                "signed_language": "bfi",
                "licence": entry.dataset.metadata_licence.key,
                "attribution": entry.dataset.metadata_licence.attribution,
                "source_revision": entry.dataset.source_revision,
                "linguistic_match": "unverified_english_label_candidate",
                "motion_authorised": False,
            }
        )
    if ids is not None and {x["entry_id"] for x in result} != set(ids):
        raise PermissionDenied("Dictionary reference missing, non-BSL or no longer permitted")
    return result


def reviewed_resource_text(revision):
    """Exact approved source/proposal pair; unrelated text confers no linguistic approval."""
    return json.dumps(
        {key: revision.document[key] for key in ("source", "proposal")},
        ensure_ascii=False,
        sort_keys=True,
    )


def permitted_resource(resource, actor, seen=frozenset()):
    if resource.pk in seen or len(seen) >= 4:
        raise PermissionDenied("Cyclic or excessive linguistic provenance dependency")
    if not resource.shared and resource.owner_id != actor.pk:
        raise PermissionDenied("Private linguistic resource")
    if (
        not resource.source_audited
        or hashlib.sha256(resource.text.encode()).hexdigest() != resource.content_sha256
    ):
        raise PermissionDenied("Unverified or changed source")
    if not resource.source_url or not resource.provenance:
        raise PermissionDenied("Missing linguistic source provenance")
    for use in (Usage.STORAGE, Usage.RESEARCH, Usage.DERIVATIVES):
        require_permission(resource.licence, use, scope="linguistic")
    if resource.kind in ("example", "correction", "variant", "terminology"):
        from .review import current_approval

        revision = resource.reviewed_revision
        if not revision or revision.draft.owner_id != actor.pk:
            raise PermissionDenied(
                "Validated example requires a permitted private reviewed revision"
            )
        if revision.number != revision.draft.revision or not current_approval(revision.draft):
            raise PermissionDenied("Example approval revoked, stale or unverified")
        if (
            revision.qualification.synthetic_test_only
            or revision.document["provenance"].get("synthetic_fixture") is True
        ):
            raise PermissionDenied("Synthetic workflow approval is not a linguistic example")
        if resource.text != reviewed_resource_text(revision) or len(resource.text) > 1800:
            raise PermissionDenied(
                "Retrieve the exact bounded approved pair, not unrelated or truncated text"
            )
        if revision.draft.lecture_id:
            from .views import require_transcript

            require_transcript(revision.draft.lecture)
        recheck_document(revision.document, actor, seen | {resource.pk})


def resources(actor, text, *, guidance=False):
    query = (
        LinguisticResource.objects.filter(Q(shared=True) | Q(owner=actor))
        .select_related("licence", "reviewed_revision__draft")
        .prefetch_related("licence__permissions")
    )
    if guidance:
        query = query.filter(kind="grammar")
    elif connection.vendor == "postgresql":
        from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector

        tokens = sorted(set(re.findall(r"[a-z]{3,}", text.lower())))[:25]
        if re.search(r"\b(not|never|no|cannot)\b|n't", text.lower()):
            tokens.append("negation")
        search = SearchQuery(
            " | ".join(tokens) or "unmatchedquery", search_type="raw", config="english"
        )
        query = (
            query.annotate(rank=SearchRank(SearchVector("text", "title", config="english"), search))
            .filter(rank__gt=0)
            .order_by("-rank", "pk")
        )
    else:
        terms = re.findall(r"[a-z]{3,}", text.lower())[:20]
        predicate = Q(pk__in=[])
        for term in terms:
            predicate |= Q(text__icontains=term) | Q(title__icontains=term)
        query = query.filter(predicate)
    result = []
    for item in query[:50]:
        try:
            permitted_resource(item, actor)
        except PermissionDenied:
            continue
        result.append(
            {
                "id": item.pk,
                "key": item.key,
                "kind": item.kind,
                "title": item.title,
                "text": item.text[:1800],
                "sha256": item.content_sha256,
                "source_url": item.source_url,
                "licence": item.licence.key,
                "attribution": item.licence.attribution,
                "linguistic_status": "reference_not_sentence_translation"
                if item.kind == "grammar"
                else "reviewed_private_example",
            }
        )
        if len(result) >= 4:
            break
    return result


def semantic_resources(actor, embedding, model):
    """Optional real pgvector distance; caller must supply a separately reviewed local embedding."""
    vector(embedding)
    if not model or not math.sqrt(sum(x * x for x in embedding)):
        raise ValueError("A named embedding model and nonzero vector are required")
    if connection.vendor != "postgresql":
        raise ValueError("Semantic vector search requires PostgreSQL/pgvector")
    rows = (
        LinguisticResource.objects.filter(embedding_model=model, embedding__isnull=False)
        .filter(Q(shared=True) | Q(owner=actor))
        .extra(
            select={"distance": "embedding <=> %s::vector"}, select_params=[json.dumps(embedding)]
        )
        .order_by("distance")[:50]
    )
    result = []
    for item in rows:
        try:
            permitted_resource(item, actor)
        except PermissionDenied:
            continue
        result.append(item)
        if len(result) == 4:
            break
    return result


def recheck_document(doc, actor, seen=frozenset()):
    dictionary(ids=[r["entry_id"] for r in doc["dictionary_candidates"]])
    for snapshot in doc["knowledge_sources"]:
        try:
            item = LinguisticResource.objects.get(pk=snapshot["id"])
        except LinguisticResource.DoesNotExist as error:
            raise PermissionDenied("Knowledge source withdrawn") from error
        permitted_resource(item, actor, seen)
        if item.content_sha256 != snapshot["sha256"]:
            raise PermissionDenied("Knowledge version changed")

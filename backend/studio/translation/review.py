"""Independent qualified review with immutable revisions and live approval revocation."""

import copy
import hashlib

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from studio.models import ReviewerQualification, TranslationDraft, TranslationRevision

from .retrieval import dictionary, recheck_document
from .schema import FIELDS, parse_payload, validate_document

CHECKLIST = {
    "meaning",
    "grammar",
    "spatial_references",
    "non_manuals",
    "terminology",
    "sign_choices",
    "omissions",
}


def qualification_snapshot(q):
    return {
        "id": q.pk,
        "reviewer_id": q.user_id,
        "evidence_sha256": hashlib.sha256(q.evidence.encode()).hexdigest(),
        "verified_by_id": q.verified_by_id,
        "verified_at": q.verified_at.isoformat(),
        "expires_at": q.expires_at.isoformat(),
        "synthetic_test_only": q.synthetic_test_only,
        "fixture_sha256": q.fixture_sha256,
    }


def qualification_for(actor, doc):
    if not actor.is_active:
        raise PermissionDenied("Reviewer account is inactive")
    q = ReviewerQualification.objects.select_related("verified_by").filter(user=actor).first()
    if (
        not q
        or not q.active
        or not q.evidence.strip()
        or not q.verified_at
        or q.verified_at > timezone.now()
        or q.expires_at <= timezone.now()
    ):
        raise PermissionDenied("A current documented BSL reviewer qualification is required")
    if q.verified_by_id == actor.pk or not q.verified_by.is_active or not q.verified_by.is_staff:
        raise PermissionDenied("Independent administrative qualification verification required")
    if q.synthetic_test_only and (
        doc["provenance"].get("synthetic_fixture") is not True
        or hashlib.sha256(doc["source"]["source_english"].encode()).hexdigest() != q.fixture_sha256
    ):
        raise PermissionDenied("Synthetic test qualification cannot approve real research drafts")
    return q


def current_approval(draft):
    if draft.review_status != "approved":
        return False
    revision = (
        draft.revisions.filter(number=draft.revision, action="approve")
        .select_related("actor")
        .first()
    )
    if not revision or revision.actor_id != draft.assigned_reviewer_id:
        return False
    try:
        q = qualification_for(revision.actor, draft.document)
        return (
            q.pk == revision.qualification_id
            and revision.actor_id != draft.owner_id
            and revision.document["provenance"].get("reviewer_qualification")
            == qualification_snapshot(q)
        )
    except PermissionDenied:
        return False


def read_allowed(draft, actor):
    if actor.pk not in (draft.owner_id, draft.assigned_reviewer_id):
        raise PermissionDenied("Private translation")
    if draft.lecture_id:
        from .views import require_transcript

        require_transcript(draft.lecture)
    recheck_document(draft.document, draft.owner)


def initial_revision(draft, actor):
    return TranslationRevision.objects.create(
        draft=draft,
        number=1,
        document=copy.deepcopy(draft.document),
        actor=actor,
        action="generate",
    )


@transaction.atomic
def revise(pk, actor, data):
    draft = (
        TranslationDraft.objects.select_for_update(of=("self",))
        .select_related("owner", "lecture")
        .get(pk=pk)
    )
    read_allowed(draft, actor)
    if type(data.get("revision")) is not int or data["revision"] != draft.revision:
        raise ValueError("stale_revision")
    if set(data) - {
        "revision",
        "action",
        "proposal",
        "unsupported_terminology",
        "notes",
        "checklist",
        "reviewer_id",
    }:
        raise ValueError("Protected source/provenance/review fields cannot be overwritten")
    action = data.get("action")
    if action not in {"correct", "assign", "approve", "reject"}:
        raise ValueError("Unknown review action")
    notes = data.get("notes", "")
    if not isinstance(notes, str) or len(notes) > 16000:
        raise ValueError("Invalid bounded review notes")
    doc = copy.deepcopy(draft.document)
    qual = None
    if action == "assign":
        if actor.pk != draft.owner_id or set(data) - {"revision", "action", "reviewer_id", "notes"}:
            raise PermissionDenied("Only the owner can assign a reviewer")
        reviewer = ReviewerQualification.objects.select_related("user").get(
            user_id=data["reviewer_id"]
        )
        qualification_for(reviewer.user, doc)
        if reviewer.user_id == draft.owner_id:
            raise PermissionDenied("Approval requires an independent reviewer")
        draft.assigned_reviewer_id = reviewer.user_id
    elif action in {"approve", "reject"}:
        if actor.pk != draft.assigned_reviewer_id or actor.pk == draft.owner_id:
            raise PermissionDenied("Only the assigned independent BSL reviewer may decide")
        qual = qualification_for(actor, doc)
        if not notes.strip():
            raise ValueError("A reasoned review record is required")
    if action in {"correct", "approve", "reject"} and "proposal" in data:
        proposal = data["proposal"]
        if not isinstance(proposal, dict) or set(proposal) != FIELDS:
            raise ValueError("Provide the complete bounded proposal")
        ids = proposal.get("candidate_sign_ids", [])
        if not isinstance(ids, list) or len(ids) > 30 or any(type(i) is not int for i in ids):
            raise ValueError("Invalid sign identifiers")
        selected = dictionary(ids=ids)
        merged = {r["entry_id"]: r for r in [*doc["dictionary_candidates"], *selected]}
        doc["dictionary_candidates"] = list(merged.values())
        doc["proposal"] = parse_payload(proposal, set(merged))
    if "unsupported_terminology" in data:
        if not isinstance(data["unsupported_terminology"], list) or data["unsupported_terminology"]:
            raise ValueError("Resolve existing unsupported terms to [] or keep the unchanged list")
        doc["unsupported_terminology"] = []
    if action == "approve":
        checklist = data.get("checklist")
        if (
            not isinstance(checklist, dict)
            or set(checklist) != CHECKLIST
            or any(value is not True for value in checklist.values())
        ):
            raise ValueError("All linguistic review dimensions require explicit confirmation")
        if (
            not doc["proposal"]["intended_meaning"].strip()
            or not doc["proposal"]["provisional_gloss_sequence"]
            or doc["unsupported_terminology"]
            or doc["proposal"]["ambiguous_concepts"]
        ):
            raise ValueError(
                "Unresolved meaning, gloss, ambiguity or terminology cannot be approved"
            )
    draft.review_status = (
        action if action in {"approve", "reject"} else "needs_qualified_bsl_review"
    )
    draft.review_status = {"approve": "approved", "reject": "rejected"}.get(
        draft.review_status, draft.review_status
    )
    doc["review_status"] = draft.review_status
    doc["provenance"]["reviewer_qualification"] = qualification_snapshot(qual) if qual else None
    validate_document(doc)
    draft.revision += 1
    draft.document = doc
    draft.save(
        update_fields=["document", "review_status", "revision", "assigned_reviewer", "updated_at"]
    )
    TranslationRevision.objects.create(
        draft=draft,
        number=draft.revision,
        document=copy.deepcopy(doc),
        actor=actor,
        action=action,
        notes=notes,
        qualification=qual,
        checklist=data.get("checklist", {}),
    )
    return draft

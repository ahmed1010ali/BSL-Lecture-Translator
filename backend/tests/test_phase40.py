"""Research schema, reference gates, privacy and independent review; no BSL accuracy claims."""

import copy
import hashlib
import json
from datetime import timedelta
from unittest.mock import patch

import pytest
from catalogue.models import Dataset, Decision, Licence, LicencePermission, SignEntry, Usage
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.test import Client
from django.utils import timezone
from jsonschema import Draft202012Validator
from studio.models import (
    Lecture,
    LinguisticResource,
    ReviewerQualification,
    StudioRender,
    TranslationDraft,
)
from studio.translation.data import TERMS, evaluation_set
from studio.translation.engine import generate, semantic_analysis
from studio.translation.providers import NoRedirect, local_request
from studio.translation.retrieval import dictionary, resources, reviewed_resource_text
from studio.translation.review import CHECKLIST, current_approval, initial_revision, revise
from studio.translation.schema import (
    DOCUMENT_SCHEMA,
    empty_payload,
    parse_payload,
    validate_document,
    validate_source,
)
from studio.translation.vector import vector
from studio.translation.views import csv_cell


def licence(scope):
    item = Licence.objects.create(
        key="p40-" + scope,
        name="Synthetic unit evidence only",
        scope=scope,
        evidence=[{"unit_fixture": True}],
        reviewed_at=timezone.now(),
    )
    for use in (Usage.METADATA, Usage.RESEARCH, Usage.STORAGE, Usage.DERIVATIVES):
        LicencePermission.objects.create(
            licence=item,
            usage=use,
            decision=Decision.ALLOWED,
            rationale="Unit fixture only",
            evidence_url="https://example.invalid/unit",
            evidence_text="Original test data only",
            asset_scope="One unit test",
            conditions="No real source rights granted",
            reviewer="Unit fixture",
            verified_at=timezone.now(),
        )
    return item


@pytest.fixture
def setup(db):
    users = get_user_model()
    owner = users.objects.create_user(username="p40-owner", password="unit-only")
    other = users.objects.create_user(username="p40-other")
    metadata = licence("metadata")
    media = licence("media")
    text = licence("linguistic")
    dataset = Dataset.objects.create(
        slug="p40-fixture",
        name="Unit fixture",
        version="unit",
        signed_language="bfi",
        metadata_licence=metadata,
        media_licence=media,
        source_revision="unit",
    )
    sign = SignEntry.objects.create(
        dataset=dataset, upstream_id=0, english_label="risk", normalized_label="risk"
    )
    source = {
        "source_english": "Risk is not zero.",
        "start_ms": None,
        "end_ms": None,
        "speaker": None,
        "previous_context": "The register lists risks.",
        "following_context": "We will review it tomorrow.",
    }
    return owner, other, metadata, text, sign, source


def response(proposal):
    return {
        "raw_output": json.dumps(proposal),
        "finish_reason": "stop",
        "usage": {"completion_tokens": 12},
        "elapsed_seconds": 0.01,
        "model_version": "unit-model",
    }


def test_original_evaluation_covers_all_domains_and_required_phenomena_without_references():
    rows = evaluation_set()
    assert len(rows) == 100 and len({r["id"] for r in rows}) == 100
    assert len({r["domain"] for r in rows}) == 8
    assert {
        "question",
        "negation",
        "time",
        "comparison",
        "conditional",
        "numerical",
        "definition",
        "spatial",
        "context_dependent",
        "multi_sentence",
    } <= {p for r in rows for p in r["phenomena"]}
    assert all(
        r["reference_bsl"] is None and r["qualified_reviewer"] is None and not r["training_allowed"]
        for r in rows
    )
    assert sum(len(terms) for terms in TERMS.values()) == 40


@pytest.mark.parametrize(
    "mutation",
    [
        lambda p: p.update(validated_bsl=True),
        lambda p: p.update(candidate_sign_ids=[123456789]),
        lambda p: p.update(candidate_sign_ids=[True]),
        lambda p: p.update(candidate_sign_ids=[1.0]),
        lambda p: p.update(
            spatial_references=[{"referent_id": "x", "description": None, "locus": None}]
        ),
        lambda p: p.update(non_manual_markers=["headshake"]),
    ],
)
def test_untrusted_provider_cannot_invent_ids_or_override_review(mutation):
    proposal = empty_payload()
    mutation(proposal)
    with pytest.raises(ValueError):
        parse_payload(proposal, set())


def test_duplicate_json_keys_are_rejected_even_if_last_value_looks_valid():
    value = json.dumps(empty_payload())
    with pytest.raises(ValueError, match="Duplicate"):
        parse_payload(value[:-1] + ',"intended_meaning":"override"}', set())


def test_structured_unresolved_space_nonmanual_and_face_requirements_are_allowed():
    proposal = empty_payload()
    proposal["spatial_references"] = [
        {
            "referent_id": "person_1",
            "description": "A person mentioned in the source",
            "locus": None,
            "scope": None,
        }
    ]
    proposal["non_manual_markers"] = [
        {"marker": None, "linguistic_function": "Review negative scope", "scope": None}
    ]
    proposal["facial_expression_requirements"] = [{"description": None, "scope": None}]
    assert parse_payload(proposal, set()) == proposal
    Draft202012Validator.check_schema(DOCUMENT_SCHEMA)


@pytest.mark.parametrize(
    "source",
    [
        {"source_english": "x", "start_ms": False, "end_ms": 10},
        {"source_english": "x", "start_ms": 20, "end_ms": 10},
        {"source_english": "x", "start_ms": None, "end_ms": 10},
        {"source_english": "x", "validated_bsl": True},
    ],
)
def test_original_source_times_and_protected_fields_are_validated(source):
    with pytest.raises(ValueError):
        validate_source(source)


def test_english_rule_analysis_preserves_negation_numbers_and_context_warning():
    value = semantic_analysis("If it does not cost 10 pounds, will they approve it tomorrow?")
    assert value["question"] and value["conditional"] and value["negation_tokens"] == ["not"]
    assert value["numbers"] == ["10"] and "tomorrow" in value["time_mentions"]
    assert value["referents_requiring_context"] == ["it", "they", "it"]


@pytest.mark.parametrize(
    "url",
    [
        "https://example.org",
        "http://192.168.1.1",
        "http://127.0.0.1:8090@evil.test",
        "file:///tmp/model",
        "http://localhost/path",
    ],
)
def test_provider_never_sends_a_prompt_to_an_external_or_userinfo_url(url):
    with patch("urllib.request.build_opener") as opener:
        with pytest.raises(ValueError):
            local_request(url, "/v1/models")
        opener.assert_not_called()
    assert (
        NoRedirect().redirect_request(None, None, 307, "", {}, "https://external.invalid") is None
    )


def test_dictionary_ids_require_actual_bfi_rows_and_live_metadata_permission(setup):
    owner, other, meta, text, sign, source = setup
    assert dictionary("risk")[0]["entry_id"] == sign.pk
    sign.dataset.signed_language = "ase"
    sign.dataset.save()
    assert dictionary("risk") == []
    with pytest.raises(PermissionDenied):
        dictionary(ids=[sign.pk])
    sign.dataset.signed_language = "bfi"
    sign.dataset.save()
    meta.permissions.filter(usage=Usage.RESEARCH).update(decision=Decision.UNKNOWN)
    assert dictionary("risk") == []


def test_model_failure_keeps_actual_raw_output_and_never_repairs_it_into_success(setup):
    owner, _, _, _, sign, source = setup
    proposal = empty_payload()
    proposal["candidate_sign_ids"] = [999999]
    with patch("studio.translation.engine.LocalProvider.generate", return_value=response(proposal)):
        doc = generate(source, owner, provider="llama_cpp", model="unit-model", mode="C")
    assert doc["model_output_valid"] is False and doc["provider_error"]
    assert "999999" in doc["provenance"]["raw_model_output"]
    assert not doc["proposal"]["candidate_sign_ids"] and doc["validated_bsl"] is False
    validate_document(doc)


def test_identical_source_is_preserved_and_only_rag_supplies_actual_candidates(setup):
    owner, _, _, _, sign, source = setup
    original = copy.deepcopy(source)
    proposal = empty_payload()
    with patch(
        "studio.translation.engine.LocalProvider.generate", return_value=response(proposal)
    ) as model:
        doc = generate(source, owner, provider="llama_cpp", model="unit-model", mode="C")
    assert source == original and doc["source"]["source_english"] == source["source_english"]
    assert doc["source"]["start_ms"] is None and doc["model_output_valid"] is True
    sent = json.loads(model.call_args.args[2])
    assert sent["dictionary_candidates"] == [{"entry_id": sign.pk, "english_label": "risk"}]
    assert doc["unsupported_terminology"] and not doc["animation_eligible"]


def resource(owner, text, *, shared=False):
    content = "Original synthetic text about negation, not a validated BSL example."
    return LinguisticResource.objects.create(
        key="unit-source",
        title="Unit source",
        kind="grammar",
        text=content,
        content_sha256=hashlib.sha256(content.encode()).hexdigest(),
        source_url="https://example.invalid/unit",
        licence=text,
        owner=owner,
        shared=shared,
        source_audited=True,
        provenance={"unit_fixture": True},
    )


def test_corpus_session_references_are_not_promoted_to_dictionary_signs(setup):
    _, _, _, _, sign, _ = setup
    sign.dataset.provider = "bslcorpus"
    sign.dataset.save(update_fields=["provider"])
    assert SignEntry.objects.filter(pk=sign.pk).exists()
    assert dictionary("risk") == []
    with pytest.raises(PermissionDenied, match="non-BSL or no longer permitted"):
        dictionary(ids=[sign.pk])


def test_rag_private_sources_and_unapproved_examples_cannot_cross_the_boundary(setup):
    owner, other, _, text, _, source = setup
    item = resource(owner, text)
    assert len(resources(owner, "negation", guidance=True)) == 1
    assert resources(other, "negation", guidance=True) == []
    item.kind = "example"
    item.save()
    assert resources(owner, "negation") == []
    item.kind = "grammar"
    item.save()
    text.permissions.filter(usage=Usage.DERIVATIVES).update(decision=Decision.PROHIBITED)
    assert resources(owner, "negation", guidance=True) == []


def test_guidance_unavailability_is_recorded_without_calling_or_simulating_a_model(setup):
    owner, _, _, _, _, source = setup
    with patch("studio.translation.engine.LocalProvider.generate") as model:
        doc = generate(source, owner, provider="llama_cpp", model="unit-model", mode="B")
        model.assert_not_called()
    assert doc["provider_error"] == "authorised_linguistic_guidance_unavailable"
    assert doc["model_output_valid"] is None and doc["proposal"]["provisional_gloss_sequence"] == []


def test_revocation_during_generation_blocks_the_result(setup):
    owner, _, _, text, _, source = setup
    resource(owner, text)

    def revoke(*args):
        text.permissions.filter(usage=Usage.RESEARCH).update(decision=Decision.UNKNOWN)
        return response(empty_payload())

    with patch("studio.translation.engine.LocalProvider.generate", side_effect=revoke):
        with pytest.raises(PermissionDenied):
            generate(source, owner, provider="llama_cpp", model="unit-model", mode="B")


def draft_fixture(setup, *, synthetic=True):
    owner, _, _, _, _, source = setup
    doc = generate(source, owner)
    doc["provenance"]["synthetic_fixture"] = synthetic
    draft = TranslationDraft.objects.create(owner=owner, document=doc)
    initial_revision(draft, owner)
    return draft


def test_owner_corrections_are_versioned_and_stale_writes_do_not_replace_history(setup):
    draft = draft_fixture(setup)
    proposal = empty_payload()
    proposal["intended_meaning"] = "A synthetic unit meaning"
    result = revise(
        draft.pk,
        draft.owner,
        {"revision": 1, "action": "correct", "proposal": proposal, "notes": "Unit correction"},
    )
    assert result.revision == 2 and result.revisions.count() == 2
    assert result.revisions.get(number=1).document["proposal"]["intended_meaning"] == ""
    with pytest.raises(ValueError, match="stale_revision"):
        revise(draft.pk, draft.owner, {"revision": 1, "action": "correct", "proposal": proposal})


@pytest.mark.parametrize("synthetic", [True, False])
def test_qualified_independent_review_revocation_and_postapproval_edits(setup, synthetic):
    owner, other, _, _, _, source = setup
    draft = draft_fixture(setup, synthetic=synthetic)
    verifier = get_user_model().objects.create_user(username="unit-verifier", is_staff=True)
    q = ReviewerQualification.objects.create(
        user=other,
        verified_by=verifier,
        evidence="Synthetic test only; no human credential assertion",
        verified_at=timezone.now(),
        expires_at=timezone.now() + timedelta(days=1),
        active=True,
        synthetic_test_only=synthetic,
        fixture_sha256=hashlib.sha256(source["source_english"].encode()).hexdigest(),
    )
    draft = revise(draft.pk, owner, {"revision": 1, "action": "assign", "reviewer_id": other.pk})
    proposal = empty_payload()
    proposal["intended_meaning"] = "Synthetic review fixture"
    proposal["provisional_gloss_sequence"] = ["UNIT_TEST_ONLY"]
    with pytest.raises(ValueError, match="explicit confirmation"):
        revise(
            draft.pk,
            other,
            {
                "revision": 2,
                "action": "approve",
                "proposal": proposal,
                "unsupported_terminology": [],
                "checklist": {k: 1 for k in CHECKLIST},
                "notes": "Integer one is not boolean confirmation",
            },
        )
    draft = revise(
        draft.pk,
        other,
        {
            "revision": 2,
            "action": "approve",
            "proposal": proposal,
            "unsupported_terminology": [],
            "checklist": {k: True for k in CHECKLIST},
            "notes": "Synthetic workflow test, no genuine BSL approval",
        },
    )
    assert current_approval(draft) and draft.document["validated_bsl"] is False
    assert StudioRender.objects.count() == 0
    # Exact private approval cannot grant unrelated text or outlive the source rights.
    _, _, metadata, text, _, _ = setup
    item = resource(owner, text)
    item.kind = "correction"
    item.reviewed_revision = draft.revisions.get(number=3)
    item.text = reviewed_resource_text(item.reviewed_revision)
    item.content_sha256 = hashlib.sha256(item.text.encode()).hexdigest()
    item.save()
    if synthetic:
        assert resources(owner, "Risk") == []
    else:
        assert len(resources(owner, "Risk")) == 1
    item.text += " Unreviewed addition"
    item.content_sha256 = hashlib.sha256(item.text.encode()).hexdigest()
    item.save()
    assert resources(owner, "Risk") == []
    item.text = reviewed_resource_text(item.reviewed_revision)
    item.content_sha256 = hashlib.sha256(item.text.encode()).hexdigest()
    item.save()
    metadata.permissions.filter(usage=Usage.RESEARCH).update(decision=Decision.UNKNOWN)
    assert resources(owner, "Risk") == []
    metadata.permissions.filter(usage=Usage.RESEARCH).update(decision=Decision.ALLOWED)
    draft.lecture = Lecture.objects.create(
        owner=owner,
        title="Uncleared unit fixture",
        source_path="not-a-recording",
        source_sha256="0" * 64,
    )
    draft.save(update_fields=["lecture"])
    assert resources(owner, "Risk") == []
    draft.lecture = None
    draft.save(update_fields=["lecture"])
    original_evidence = q.evidence
    q.evidence = "Changed synthetic credential evidence after decision"
    q.save()
    assert not current_approval(draft)
    q.evidence = original_evidence
    q.active = False
    q.save()
    assert not current_approval(draft)
    q.active = True
    q.save()
    draft = revise(
        draft.pk,
        owner,
        {"revision": 3, "action": "correct", "proposal": proposal, "notes": "Reopen review"},
    )
    assert draft.review_status == "needs_qualified_bsl_review" and not current_approval(draft)


def test_synthetic_review_qualification_cannot_approve_real_user_drafts(setup):
    owner, other, _, _, _, source = setup
    draft = draft_fixture(setup)
    draft.document["provenance"].pop("synthetic_fixture")
    draft.assigned_reviewer = other
    draft.save()
    verifier = get_user_model().objects.create_user(username="v2", is_staff=True)
    ReviewerQualification.objects.create(
        user=other,
        verified_by=verifier,
        evidence="Synthetic only",
        verified_at=timezone.now(),
        expires_at=timezone.now() + timedelta(days=1),
        active=True,
        synthetic_test_only=True,
        fixture_sha256=hashlib.sha256(source["source_english"].encode()).hexdigest(),
    )
    with pytest.raises(PermissionDenied):
        revise(draft.pk, other, {"revision": 1, "action": "approve", "notes": "Attempt"})


def test_api_owner_csrf_mapping_and_legacy_mutation_boundaries(setup):
    owner, other, _, _, _, source = setup
    draft = draft_fixture(setup)
    url = f"/api/studio/translation/drafts/{draft.pk}/"
    assert Client().get(url).status_code == 403
    client = Client()
    client.force_login(other)
    assert client.get(url).status_code == 404
    client.force_login(owner)
    assert client.get(url + "mapping/").status_code == 403
    assert (
        client.patch(
            url,
            data=json.dumps({"revision": 1, "action": "correct", "review_status": "approved"}),
            content_type="application/json",
        ).status_code
        == 400
    )
    assert (
        client.patch(
            f"/api/studio/research/{draft.pk}/",
            data=json.dumps({"reviewer_notes": "hidden edit"}),
            content_type="application/json",
        ).status_code
        == 400
    )
    protected = Client(enforce_csrf_checks=True)
    protected.force_login(owner)
    assert (
        protected.post(
            "/api/studio/translation/drafts/",
            data=json.dumps({"source": source}),
            content_type="application/json",
        ).status_code
        == 403
    )
    csv_result = client.get(url + "export/csv/")
    assert csv_result.status_code == 200 and "NOT VALIDATED BSL" in csv_result.content.decode()
    assert client.get(url)["Cache-Control"] == "private, no-store"


@pytest.mark.parametrize("value", ["=1+1", "  @SUM(A1:A2)", "+42", "-5", "\tformula"])
def test_private_csv_neutralises_spreadsheet_formula_cells(value):
    assert csv_cell(value).startswith("'")


@pytest.mark.parametrize("value", [[0] * 383, [0] * 383 + [float("nan")], [0] * 383 + [True]])
def test_optional_vectors_must_be_numeric_finite_and_have_the_documented_dimension(value):
    with pytest.raises(ValueError):
        vector(value)


def test_original_seed_is_idempotent_and_preserves_operator_handling_requests(
    db, tmp_path, settings
):
    from studio.models import TerminologyEntry

    settings.TRANSLATION_ROOT = tmp_path
    call_command("prepare_phase40")
    term = TerminologyEntry.objects.first()
    actor = get_user_model().objects.create_user(username="term-operator", is_staff=True)
    call_command(
        "flag_academic_term",
        term.key,
        strategy="contextual_explanation",
        actor=actor.username,
        notes="Original synthetic handling request only",
    )
    call_command("prepare_phase40")
    term.refresh_from_db()
    assert TerminologyEntry.objects.count() == 40
    assert term.strategy == "contextual_explanation" and term.approved_sign_ids == []
    assert term.provenance["handling_requests"][0]["actor_id"] == actor.pk
    inputs = json.loads((tmp_path / "phase40/evaluation-inputs.json").read_text())["inputs"]
    assert len(inputs) == 100 and all(row["reference_bsl"] is None for row in inputs)
    with pytest.raises(ValueError, match="bounded reason"):
        call_command(
            "flag_academic_term",
            term.key,
            strategy="fingerspelling",
            actor=actor.username,
            notes=" ",
        )


def test_text_import_rejects_changed_source_evidence(db, tmp_path):
    (tmp_path / "source.html").write_text("Changed synthetic test evidence")
    manifest = tmp_path / "evidence.json"
    manifest.write_text(json.dumps({"source": {"sha256": "0" * 64}}))
    with pytest.raises(ValueError, match="Changed source/licence evidence"):
        call_command("import_phase40_reference", str(tmp_path), str(manifest))


def test_reviewer_command_requires_independent_verified_evidence_and_aware_expiry(db, tmp_path):
    actor = get_user_model().objects.create_user(username="invalid-unit-reviewer", is_staff=True)
    manifest = tmp_path / "qualification.json"
    manifest.write_text(
        json.dumps(
            {
                "reviewer_username": actor.username,
                "verified_by_username": actor.username,
                "expires_at": "2027-01-01T00:00:00",
                "evidence": "Unit test only",
                "credentials_independently_checked": False,
            }
        )
    )
    with pytest.raises(ValueError, match="independently checked"):
        call_command("record_bsl_reviewer", str(manifest))
    assert ReviewerQualification.objects.count() == 0

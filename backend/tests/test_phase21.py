"""Synthetic fixtures only; never import these records into the live catalogue."""

import copy
import hashlib
import json
from unittest.mock import patch

import pytest
from catalogue.annotations import parse_eaf
from catalogue.bslcorpus import discover_open_index, seed_corpus_licences
from catalogue.models import Dataset, Decision, MediaAsset, Usage
from catalogue.providers import BSLCorpusProvider, BSLDictProvider, CustomDatasetProvider
from catalogue.rights import require_operation, validate_derivative_release
from django.core.exceptions import PermissionDenied
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone
from processing.jobs import create_synthetic_job
from processing.tasks import validate_synthetic_job
from processing.timeline import active_cues, validate_motion, validate_timeline
from processing.transcripts import parse_transcript

pytestmark = pytest.mark.django_db

INDEX = "https://bslcorpusproject.org/data/region/belfast/lexical-elicitation-task/16-40/"
EAF = b"""<ANNOTATION_DOCUMENT VERSION="3.0"><HEADER>
<MEDIA_DESCRIPTOR MEDIA_URL="file:///never-open.mp4"/></HEADER>
<TIME_ORDER><TIME_SLOT TIME_SLOT_ID="t1" TIME_VALUE="0"/>
<TIME_SLOT TIME_SLOT_ID="t2" TIME_VALUE="1000"/></TIME_ORDER>
<TIER TIER_ID="gloss" PARTICIPANT="synthetic"><ANNOTATION>
<ALIGNABLE_ANNOTATION ANNOTATION_ID="a1" TIME_SLOT_REF1="t1" TIME_SLOT_REF2="t2">
<ANNOTATION_VALUE>SYNTHETIC</ANNOTATION_VALUE></ALIGNABLE_ANNOTATION></ANNOTATION></TIER>
<TIER TIER_ID="translation" PARENT_REF="gloss"><ANNOTATION>
<REF_ANNOTATION ANNOTATION_ID="a2" ANNOTATION_REF="a1">
<ANNOTATION_VALUE>Test only</ANNOTATION_VALUE>
</REF_ANNOTATION></ANNOTATION></TIER></ANNOTATION_DOCUMENT>"""


@pytest.fixture
def manifest(tmp_path):
    data = {
        "provider": "bslcorpus",
        "signed_language": "bfi",
        "slug": "synthetic-test-only",
        "name": "Synthetic provider fixture",
        "version": "test",
        "source_url": INDEX,
        "provenance": {"kind": "synthetic_test"},
        "candidate_lexical_prompts": ["TEST ONLY"],
        "records": [
            {
                "id": "fixture-l",
                "title": "Synthetic session",
                "source_page": INDEX,
                "attribution": "Synthetic test",
                "access": "open",
                "activity": "lexical",
                "pilot": True,
            }
        ],
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path, data


def imported(manifest):
    path, _ = manifest
    metadata, media = seed_corpus_licences("0" * 64)
    dataset = BSLCorpusProvider().import_metadata(
        path, metadata_licence=metadata, media_licence=media
    )
    return dataset, MediaAsset.objects.get(variant__entry__dataset=dataset)


def grant_synthetic(asset):
    asset.licence.permissions.update(decision=Decision.ALLOWED)
    asset.terms_status = Decision.ALLOWED
    asset.terms_evidence, asset.terms_reviewer = "Synthetic fixture only", "Test reviewer"
    asset.terms_verified_at = timezone.now()
    asset.save()


def test_provider_import_is_idempotent_attributed_and_unknown_media_remains_blocked(manifest):
    dataset, asset = imported(manifest)
    imported(manifest)
    assert Dataset.objects.count() == MediaAsset.objects.count() == 1
    provider = BSLCorpusProvider()
    assert provider.discover_media(dataset).count() == 1
    assert provider.discover_licences(dataset)["media"].scope == "media"
    assert provider.asset_provenance(asset)["source_record"] == "fixture-l"
    assert provider.attribution(asset)["source"] == "Synthetic test"
    with patch("catalogue.media.download") as network:
        with pytest.raises(PermissionDenied):
            provider.download_media(asset, object())
        network.assert_not_called()
    assert asset.duration_seconds is None and dataset.audit["vocabulary_labels"] is None


@pytest.mark.parametrize("activity", ["interview", "conversation", "n-c"])
def test_restricted_corpus_manifest_is_rejected_before_writes(manifest, activity):
    path, data = manifest
    data["records"][0]["activity"] = activity
    path.write_text(json.dumps(data))
    with pytest.raises(PermissionDenied):
        imported(manifest)
    assert not Dataset.objects.exists()


def test_provider_validation_rejects_duplicate_changed_and_wrong_language_metadata(manifest):
    path, data = manifest
    imported(manifest)
    path.write_text(json.dumps(data) + " ")
    with pytest.raises(ValueError, match="Immutable"):
        imported(manifest)
    data["records"] *= 2
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Duplicate"):
        imported(manifest)
    data["signed_language"] = "ase"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="BSL"):
        BSLCorpusProvider().discover_metadata(path)
    with pytest.raises(ValueError, match="never pickle"):
        BSLDictProvider().discover_metadata(path.with_suffix(".pkl"))


def test_dictionary_search_is_read_only_bounded_and_marks_unvalidated_labels(manifest, client):
    dataset, _ = imported(manifest)
    response = client.get("/api/catalogue/search/?q=Synthetic")
    assert response.status_code == 200 and len(response.json()["results"]) == 1
    assert response.json()["results"][0]["linguistic_status"] == "not_validated"
    assert client.get("/api/catalogue/search/?q=").json()["results"] == []
    assert client.post("/api/catalogue/search/", {}).status_code == 405
    dataset.provider = "custom"
    dataset.save()
    assert client.get("/api/catalogue/search/?q=Synthetic").json()["results"] == []
    assert client.get("/api/catalogue/datasets/").json()["datasets"] == []


def test_contract_copyright_privacy_evidence_and_sharealike_are_independent(manifest):
    _, asset = imported(manifest)
    asset.licence.permissions.update(decision=Decision.ALLOWED)
    with pytest.raises(PermissionDenied, match="contractual"):
        require_operation(asset, Usage.DOWNLOAD)
    grant_synthetic(asset)
    require_operation(asset, Usage.DOWNLOAD)
    privacy = asset.licence.permissions.get(usage=Usage.PRIVACY)
    privacy.decision = Decision.UNKNOWN
    privacy.save()
    with pytest.raises(PermissionDenied):
        require_operation(asset, Usage.MOTION)
    privacy.decision, privacy.legal_domain = Decision.ALLOWED, "copyright"
    privacy.save()
    with pytest.raises(PermissionDenied, match="Copyright"):
        require_operation(asset, Usage.TRAINING)
    privacy.legal_domain = "privacy"
    privacy.save()
    require_operation(asset, Usage.MOTION)
    with pytest.raises(PermissionDenied, match="ShareAlike|CC-BY-SA"):
        validate_derivative_release(
            asset, output_licence="proprietary", attribution="Test", changes="Test"
        )
    validate_derivative_release(
        asset, output_licence="CC-BY-SA-4.0", attribution="Test", changes="Test"
    )
    asset.licence.permissions.filter(usage=Usage.MOTION).update(reviewer="")
    with pytest.raises(PermissionDenied, match="evidence"):
        require_operation(asset, Usage.MOTION)


def test_permission_and_terms_commands_require_an_authorised_written_review(tmp_path):
    with pytest.raises(CommandError, match="authorised"):
        call_command("import_permission_review", str(tmp_path / "missing.json"))
    with pytest.raises(CommandError):
        call_command("review_asset_terms", str(tmp_path / "missing.json"))


def test_review_commands_verify_evidence_without_automatically_granting_other_rights(
    manifest, tmp_path
):
    _, asset = imported(manifest)
    evidence = tmp_path / "synthetic-written-review.txt"
    evidence.write_text("Synthetic unit evidence; not a real permission")
    digest = hashlib.sha256(evidence.read_bytes()).hexdigest()
    data = {
        "key": "synthetic-reviewed-grant",
        "name": "Synthetic test only",
        "scope": "media",
        "source_url": "https://example.org/test-only",
        "permission_reference": "TEST-ONLY",
        "evidence_file": evidence.name,
        "evidence_sha256": digest,
        "attribution": "Test",
        "conditions": "Synthetic test only",
        "permissions": [],
    }
    for usage in Usage.values:
        data["permissions"].append(
            {
                "usage": usage,
                "decision": "unknown",
                "evidence_url": "https://example.org/test-only",
                "evidence_text": "No grant",
                "asset_scope": "Synthetic unit fixture",
                "conditions": "No grant",
                "verified_at": "2026-12-06T12:00:00+02:00",
                "reviewer": "Synthetic test reviewer",
            }
        )
    path = tmp_path / "review.json"
    path.write_text(json.dumps(data))
    call_command("import_permission_review", str(path), attest_authorised_review=True)
    acceptance = {
        "evidence_file": evidence.name,
        "evidence_sha256": digest,
        "verified_at": "2026-12-06T12:00:00+02:00",
        "reviewer": "Test reviewer",
        "reference": "TEST-ONLY",
        "decision": "allowed",
        "asset_ids": [asset.pk],
    }
    path.write_text(json.dumps(acceptance))
    call_command("review_asset_terms", str(path), attest_authorised_review=True)
    asset.refresh_from_db()
    assert asset.terms_status == "allowed"
    assert digest in asset.terms_evidence
    with pytest.raises(PermissionDenied):
        require_operation(asset, Usage.DOWNLOAD)
    acceptance["evidence_sha256"] = "0" * 64
    path.write_text(json.dumps(acceptance))
    with pytest.raises(CommandError, match="evidence"):
        call_command("review_asset_terms", str(path), attest_authorised_review=True)


def test_custom_manifest_requires_written_scope_and_verifies_local_recording(
    manifest, tmp_path, settings
):
    path, data = manifest
    data["provider"] = "custom"
    row = data["records"][0]
    row.update(
        access="institution_owned",
        english_meaning="Synthetic English meaning",
        bsl_gloss="SYNTHETIC",
        context="Technical fixture",
        variant="test",
        contributor_id="synthetic",
        permission_reference="SYNTHETIC-NOT-A-REAL-GRANT",
        permission_scope=list(Usage.values),
        reviewer="Test reviewer",
        reviewed_at="2026-12-06T12:00:00+02:00",
        file="fixture.mp4",
        file_sha256=hashlib.sha256(b"synthetic technical bytes").hexdigest(),
    )
    provider = CustomDatasetProvider()
    missing = copy.deepcopy(row)
    del missing["permission_reference"]
    with pytest.raises(ValueError, match="written"):
        provider.validate_record(missing)
    path.write_text(json.dumps(data))
    metadata, media = seed_corpus_licences("0" * 64)
    media.evidence = [{"reference": row["permission_reference"]}]
    media.save()
    dataset = provider.import_metadata(path, metadata_licence=metadata, media_licence=media)
    asset = MediaAsset.objects.get(variant__entry__dataset=dataset)
    grant_synthetic(asset)
    recording = tmp_path / "fixture.mp4"
    recording.write_bytes(b"synthetic technical bytes")
    settings.MEDIA_ASSET_ROOT = tmp_path / "private"
    with patch(
        "catalogue.custom.verify_video",
        return_value={
            "sha256": row["file_sha256"],
            "bytes": recording.stat().st_size,
            "duration_seconds": 1.0,
        },
    ):
        assert provider.ingest_recording(asset, recording, tmp_path).verification == "verified"
    assert dataset.entries.get().english_label == row["english_meaning"]
    with pytest.raises(ValueError, match="root"):
        provider.ingest_recording(asset, recording, tmp_path / "other")
    recording.write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        provider.ingest_recording(asset, recording, tmp_path)


def test_elan_alignment_references_and_entity_rejection(manifest, tmp_path):
    parsed = parse_eaf(EAF)
    assert parsed["tiers"][1]["annotations"][0]["end_ms"] == 1000
    assert parsed["media_descriptors"][0]["MEDIA_URL"] == "file:///never-open.mp4"
    with pytest.raises(ValueError):
        parse_eaf(b'<!DOCTYPE x [<!ENTITY test SYSTEM "file:///private">]><x/>')
    with pytest.raises(ValueError):
        parse_eaf('<!DOCTYPE x [<!ENTITY test "expanded">]><x/>'.encode("utf-16"))
    with pytest.raises(ValueError, match="cyclic"):
        parse_eaf(EAF.replace(b'ANNOTATION_REF="a1"', b'ANNOTATION_REF="a2"'))
    _, asset = imported(manifest)
    grant_synthetic(asset)
    path = tmp_path / "synthetic.eaf"
    path.write_bytes(EAF)
    provider = BSLCorpusProvider()
    doc = provider.import_annotations(asset, path)
    assert provider.import_annotations(asset, path).pk == doc.pk
    assert asset.annotations.count() == 1


def test_open_index_parser_does_not_construct_stream_links_or_isolated_signs():
    html = '<rs-slide data-title="SYNTHETICl-comp"><div data-vimeoid="123"></div></rs-slide>'
    result = discover_open_index(html, INDEX, "lexical")
    assert result["records"][0]["download_url"] is None
    assert result["records"][0]["duration_seconds"] is None
    with pytest.raises(ValueError):
        discover_open_index(html, INDEX, "conversation")
    with pytest.raises(ValueError):
        discover_open_index(html.replace("l-comp", "n-c"), INDEX, "lexical")


def test_corpus_download_discovery_requires_exact_public_file_evidence(manifest):
    _, data = manifest
    row = data["records"][0]
    row["download_url"] = "https://example.org/synthetic.mp4"
    provider = BSLCorpusProvider()
    with pytest.raises(PermissionDenied, match="repository-confirmed"):
        provider.validate_record(row)
    row["file_evidence"] = {
        "asset_url": row["download_url"],
        "access": "open",
        "activity": "lexical",
        "record_url": "https://ucl.primo.exlibrisgroup.com/test-synthetic-record",
        "licence_url": "https://example.org/synthetic-terms",
        "source_document_sha256": "0" * 64,
        "reviewer": "Synthetic fixture reviewer",
        "verified_at": "2026-12-06T12:00:00+02:00",
    }
    provider.validate_record(row)


def test_transcript_timeline_preserves_time_speaker_and_flags_missing_or_overlapping_time():
    cues = parse_transcript(
        "WEBVTT\n\n1\n00:00:00.000 --> 00:00:02.000\n<v Lecturer>A &amp; B</v>\n", "vtt"
    )
    assert cues[0]["speaker"] == "Lecturer" and cues[0]["text"] == "A & B"
    assert active_cues(cues, 1999) == cues and active_cues(cues, 2000) == []
    assert validate_timeline(cues, 1000)[0]["issue"] == "beyond_lecture"
    assert validate_timeline(cues * 2, 2000)[0]["issue"] == "overlap_or_out_of_order"
    assert validate_timeline(parse_transcript("Untimed", "txt"), 2000)[0]["issue"] == "untimed"
    assert (
        parse_transcript("1\n00:00:01,100 --> 00:00:02,300\nSRT test", "srt")[0]["start_ms"] == 1100
    )


@pytest.mark.parametrize(
    "text", ["broken", "00:00:02.000 --> 00:00:01.000\nX", "00:60:00.000 --> 00:61:00.000\nX"]
)
def test_transcript_rejects_bad_timestamps(text):
    with pytest.raises(ValueError):
        parse_transcript(text, "vtt")


def test_motion_schema_rejects_nonfinite_and_false_bsl_claims():
    data = {
        "schema_version": 1,
        "kind": "synthetic_test",
        "is_bsl_translation": False,
        "coordinates": "normalized_2d",
        "joint_names": ["test_joint"],
        "provenance": {"generator": "synthetic unit fixture"},
        "frames": [{"time_ms": 0, "joints": [[0.0, 0.0]]}],
    }
    assert validate_motion(data) == data
    data["is_bsl_translation"] = True
    with pytest.raises(ValueError, match="BSL"):
        validate_motion(data)
    data["is_bsl_translation"] = False
    data["frames"][0]["joints"][0][0] = float("nan")
    with pytest.raises(ValueError, match="coordinates"):
        validate_motion(data)


def test_durable_job_resumes_committed_checkpoint_and_is_idempotent():
    data = [{"text": "Synthetic", "format": "txt"}, {"text": "bad", "format": "vtt"}]
    job = create_synthetic_job(data)
    assert validate_synthetic_job(str(job.pk), chunk_size=1) == {
        "status": "failed",
        "checkpoint": 1,
    }
    job.refresh_from_db()
    assert len(job.result) == 1
    assert validate_synthetic_job(str(job.pk), chunk_size=1)["checkpoint"] == 1
    job.refresh_from_db()
    assert len(job.result) == 1 and job.attempts == 2
    good = [{"text": "Synthetic A", "format": "txt"}, {"text": "Synthetic B", "format": "txt"}]
    resumed = create_synthetic_job(good)
    resumed.checkpoint, resumed.result = 1, [parse_transcript("Synthetic A", "txt")]
    resumed.save()
    assert validate_synthetic_job(str(resumed.pk), chunk_size=1)["checkpoint"] == 2
    assert validate_synthetic_job(str(resumed.pk))["status"] == "succeeded"
    resumed.refresh_from_db()
    assert len(resumed.result) == 2
    tampered = create_synthetic_job(good)
    tampered.input_data[0]["text"] = "changed"
    tampered.save()
    assert validate_synthetic_job(str(tampered.pk))["status"] == "failed"
    cancelled = create_synthetic_job([])
    cancelled.cancel_requested = True
    cancelled.save()
    assert validate_synthetic_job(str(cancelled.pk))["status"] == "cancelled"

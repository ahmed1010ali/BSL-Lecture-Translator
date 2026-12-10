"""Provider boundary: discovery never implies download, processing or linguistic approval."""

import hashlib
import json
import math
from abc import ABC, abstractmethod
from pathlib import Path
from urllib.parse import urlsplit

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .annotations import parse_eaf
from .bsldict import import_bsldict
from .http import file_sha256
from .media import download_asset, verify_video
from .models import AnnotationDocument, Dataset, MediaAsset, SignEntry, SignVariant, Usage
from .rights import require_operation, require_permission


class BaseDatasetProvider(ABC):
    key = "base"

    def discover_metadata(self, path):
        path = Path(path)
        if path.suffix != ".json" or path.stat().st_size > 100 * 1024 * 1024:
            raise ValueError("Only bounded inert JSON manifests accepted")
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or (
            data.get("provider") != self.key or data.get("signed_language") != "bfi"
        ):
            raise ValueError("Provider / BSL identity mismatch")
        return data

    @abstractmethod
    def import_metadata(self, path, **kwargs):
        pass

    def discover_licences(self, dataset):
        return {"metadata": dataset.metadata_licence, "media": dataset.media_licence}

    def attribution(self, asset):
        return {
            "dataset": asset.variant.entry.dataset.metadata_licence.attribution,
            "media": asset.licence.attribution,
            "source": asset.variant.source_attribution,
        }

    def discover_media(self, dataset):
        return MediaAsset.objects.filter(variant__entry__dataset=dataset)

    def validate_permission(self, asset, usage):
        require_operation(asset, usage)

    def download_media(self, asset, client):
        self.validate_permission(asset, Usage.DOWNLOAD)
        return download_asset(asset, client)

    def verify_download(self, path):
        return verify_video(path)

    def asset_provenance(self, asset):
        return {
            "provider": self.key,
            "source_url": asset.source_url,
            "sha256": asset.sha256,
            "dataset_sha256": asset.variant.entry.dataset.source_sha256,
            "source_record": asset.variant.upstream_key,
            "attribution": self.attribution(asset),
            "evidence": asset.provenance,
        }

    def import_annotations(self, asset, path, source_url=""):
        self.validate_permission(asset, Usage.STORAGE)
        path = Path(path)
        if path.stat().st_size > 10 * 1024 * 1024:
            raise ValueError("Annotation document exceeds 10 MiB")
        content = parse_eaf(path.read_bytes())
        return AnnotationDocument.objects.get_or_create(
            asset=asset,
            sha256=file_sha256(path),
            defaults={"source_url": source_url, "content": content},
        )[0]


class BSLDictProvider(BaseDatasetProvider):
    key = "bsldict"

    def discover_metadata(self, path):
        from .bsldict import validate_document

        path = Path(path)
        if path.suffix != ".json" or path.stat().st_size > 100 * 1024 * 1024:
            raise ValueError("Only bounded inert JSON is accepted; never pickle")
        return validate_document(json.loads(path.read_text(encoding="utf-8")))

    def import_metadata(self, path, **kwargs):
        return import_bsldict(path, **kwargs)


class ManifestProvider(BaseDatasetProvider):
    def validate_record(self, record):
        if not isinstance(record, dict) or not record.get("id") or not record.get("title"):
            raise ValueError("Source ID and actual title are required")
        if len(str(record["id"])) > 120 or len(record["title"]) > 1000:
            raise ValueError("Record identifiers exceed schema limits")
        if not record.get("source_page") or not record.get("attribution"):
            raise ValueError("Source page and attribution required")
        duration = record.get("duration_seconds")
        if duration is not None and (
            not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration <= 0
        ):
            raise ValueError("Duration must be positive and finite when supplied")

    @transaction.atomic
    def import_metadata(self, path, *, metadata_licence, media_licence):
        data = self.discover_metadata(path)
        require_permission(metadata_licence, Usage.METADATA, scope="metadata")
        if media_licence.scope != "media":
            raise ValueError("Original-media licence scope required")
        if any(
            not data.get(key) for key in ("slug", "name", "version", "source_url", "provenance")
        ):
            raise ValueError("Manifest identity, version and provenance required")
        rows = data.get("records")
        if not isinstance(rows, list) or not 0 < len(rows) <= 1000:
            raise ValueError("Expected 1–1000 source records")
        for row in rows:
            self.validate_record(row)
        if len({row["id"] for row in rows}) != len(rows):
            raise ValueError("Duplicate source ID")
        digest = file_sha256(path)
        dataset, created = Dataset.objects.get_or_create(
            slug=data["slug"],
            defaults={
                "provider": self.key,
                "name": data["name"],
                "version": data["version"],
                "source_url": data["source_url"],
                "metadata_url": data["source_url"],
                "source_sha256": digest,
                "normalized_sha256": digest,
                "source_revision": data["version"],
                "metadata_licence": metadata_licence,
                "media_licence": media_licence,
                "provenance": data.get("provenance", {}),
            },
        )
        if not created and (dataset.provider != self.key or dataset.source_sha256 != digest):
            raise ValueError("Immutable provider version conflict")
        for row in rows:
            entry, _ = SignEntry.objects.get_or_create(
                dataset=dataset,
                upstream_id=row["id"],
                defaults={
                    "english_label": row.get("english_meaning", row["title"]),
                    "bsl_gloss": row.get("bsl_gloss"),
                    "context": row.get("context", ""),
                    "is_pilot": row.get("pilot", False),
                },
            )
            variant, _ = SignVariant.objects.get_or_create(
                entry=entry,
                upstream_key=row["id"],
                defaults={
                    "source_page": row["source_page"],
                    "signer": row.get("contributor_id"),
                    "region": row.get("region"),
                    "source_attribution": row["attribution"],
                    "raw_metadata": row,
                },
            )
            url = row.get("download_url") or ""
            MediaAsset.objects.get_or_create(
                variant=variant,
                defaults={
                    "licence": media_licence,
                    "source_url": url,
                    "url_fingerprint": hashlib.sha256(url.encode()).hexdigest(),
                    "original_name": row["id"],
                    "activity": row["activity"],
                    "access_level": row["access"],
                    "is_pilot": row.get("pilot", False),
                    "duration_seconds": row.get("duration_seconds"),
                    "provenance": {
                        "source_page": row["source_page"],
                        "discovery": data["provenance"],
                    },
                },
            )
        dataset.import_complete = True
        dataset.import_cursor = len(rows)
        dataset.imported_at = timezone.now()
        dataset.audit = {
            "provider": self.key,
            "source_records": len(rows),
            "vocabulary_labels": len(rows) if self.key == "custom" else None,
            "media_records": len(rows),
            "missing_fields": {
                "download_url": sum(not row.get("download_url") for row in rows),
                "duration_seconds": sum(row.get("duration_seconds") is None for row in rows),
                "bsl_gloss": sum(not row.get("bsl_gloss") for row in rows),
            },
            "candidate_lexical_prompts": data.get("candidate_lexical_prompts", []),
            "candidate_note": (
                "Sessions/prompts are not isolated sign clips or validated translations."
                if self.key == "bslcorpus"
                else "Institution records require independent qualified BSL review."
            ),
        }
        dataset.save()
        return dataset


class BSLCorpusProvider(ManifestProvider):
    key = "bslcorpus"

    def validate_record(self, record):
        super().validate_record(record)
        if record.get("access") != "open" or record.get("activity") not in {"lexical", "narrative"}:
            raise PermissionDenied(
                "Restricted interview/conversation and mixed n-c records refused"
            )
        if not record.get("source_page", "").startswith(
            "https://bslcorpusproject.org/data/region/"
        ):
            raise ValueError("Expected an observed official open-access index")
        if record.get("download_url"):
            evidence = record.get("file_evidence", {})
            if (
                evidence.get("asset_url") != record["download_url"]
                or evidence.get("access") != "open"
                or evidence.get("activity") != record["activity"]
                or urlsplit(evidence.get("record_url", "")).hostname
                != "ucl.primo.exlibrisgroup.com"
                or not all(
                    evidence.get(key)
                    for key in ("licence_url", "source_document_sha256", "reviewer", "verified_at")
                )
                or not parse_datetime(evidence["verified_at"])
            ):
                raise PermissionDenied(
                    "A repository-confirmed downloadable file record is required"
                )
            # Evidence records discovery only. Operational copyright/contract/privacy
            # gates and public-host restrictions still apply to the eventual download.


class CustomDatasetProvider(ManifestProvider):
    key = "custom"

    def validate_record(self, record):
        super().validate_record(record)
        required = (
            "english_meaning",
            "bsl_gloss",
            "context",
            "variant",
            "contributor_id",
            "permission_reference",
            "permission_scope",
            "reviewer",
            "reviewed_at",
            "attribution",
            "file",
            "file_sha256",
        )
        if (
            any(not record.get(field) for field in required)
            or record.get("access") != "institution_owned"
        ):
            raise ValueError(
                "Custom recordings require full annotations and written permission review"
            )
        if record.get("activity") != "lexical" or not record["file"].lower().endswith(".mp4"):
            raise ValueError("Custom importer currently accepts lexical MP4 recordings")
        if not isinstance(record["permission_scope"], list) or not set(
            record["permission_scope"]
        ) <= set(Usage.values):
            raise ValueError("Explicit known permission scope required")
        if not parse_datetime(record["reviewed_at"]):
            raise ValueError("Permission review date must be an ISO datetime")
        if len(record["file_sha256"]) != 64 or any(
            char not in "0123456789abcdef" for char in record["file_sha256"]
        ):
            raise ValueError("Expected lowercase SHA-256 for institution recording")

    def ingest_recording(self, asset, source, authorized_root):
        from .custom import ingest_recording

        return ingest_recording(asset, source, authorized_root)


PROVIDERS = {
    provider.key: provider
    for provider in (BSLDictProvider, BSLCorpusProvider, CustomDatasetProvider)
}


def precomputed_provider():
    from .motion_provider import PrecomputedMotionProvider

    return PrecomputedMotionProvider()


def signverse_provider():
    from .motion_provider import SignVerseProvider

    return SignVerseProvider()


PROVIDERS.update(precomputed=precomputed_provider, signverse=signverse_provider)

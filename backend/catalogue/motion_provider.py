"""Precomputed motion boundary. Native bytes are never executed or implicitly licensed."""

import json
import shutil
from pathlib import Path

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone
from processing.motion import FORMATS, motion_quality, validate_motion_document

from .http import download, file_sha256
from .models import Dataset, Decision, MotionAsset, Usage
from .providers import BaseDatasetProvider
from .rights import require_permission


def require_motion_use(asset, usage):
    if asset.signed_language != "bfi":
        raise PermissionDenied("Non-BSL motion cannot enter the BSL library")
    require_permission(asset.licence, usage, scope="motion")
    # The derived-data publisher's grant does not settle inherited source/participant rights.
    source = asset.dataset.media_licence
    require_permission(source, Usage.DERIVATIVES, scope="media")
    # Copying/inspecting a licensed pose file is not copying/storing/displaying RGB footage.
    # Its inherited derivative and participant scope must still be cleared independently.
    if usage not in {Usage.DOWNLOAD, Usage.STORAGE, Usage.VISUALISATION}:
        require_permission(source, usage, scope="media")
    require_permission(source, Usage.PRIVACY, scope="media")
    require_permission(asset.licence, Usage.PRIVACY, scope="motion")
    if not all(
        (
            asset.terms_status == Decision.ALLOWED,
            asset.terms_evidence,
            asset.terms_reviewer,
            asset.terms_verified_at,
        )
    ):
        raise PermissionDenied("Motion conditions require separate authorised acceptance")


class PrecomputedMotionProvider(BaseDatasetProvider):
    key = "precomputed"

    def discover_media(self, dataset):
        return dataset.motions.all()

    def discover_licences(self, dataset):
        return {
            "metadata": dataset.metadata_licence,
            "source": dataset.media_licence,
            "motion": list({asset.licence_id for asset in dataset.motions.all()}),
        }

    def validate_permission(self, asset, usage):
        require_motion_use(asset, usage)

    def attribution(self, asset):
        return {
            "motion": asset.licence.attribution,
            "source": asset.dataset.media_licence.attribution,
            "source_reference": asset.source_id,
        }

    def asset_provenance(self, asset):
        return {
            "provider": asset.dataset.provider,
            "source_id": asset.source_id,
            "source_url": asset.source_url,
            "payload_sha256": asset.sha256,
            "format": asset.source_format,
            "metadata": asset.metadata,
            "licence": asset.licence.key,
            "source_licence": asset.dataset.media_licence.key,
        }

    @transaction.atomic
    def import_metadata(self, path, *, metadata_licence, media_licence, motion_licence):
        data = self.discover_metadata(path)
        require_permission(metadata_licence, Usage.METADATA, scope="metadata")
        if motion_licence.scope != "motion" or media_licence.scope != "media":
            raise ValueError("Motion and inherited media scopes must remain separate")
        rows = data.get("records", [])
        if not 0 < len(rows) <= 100000:
            raise ValueError("Invalid metadata reference count")
        seen = set()
        for row in rows:
            if row.get("sign_language") != "bfi":
                raise ValueError("Language filter refuses non-bfi references before writing")
            source_id = row.get("video_id")
            if not isinstance(source_id, str) or not 0 < len(source_id) <= 240 or source_id in seen:
                raise ValueError("Duplicate or invalid source identifier")
            seen.add(source_id)
            if row.get("format", "dwpose") not in FORMATS:
                raise ValueError("Unsupported source motion format")
        digest = file_sha256(path)
        dataset, created = Dataset.objects.get_or_create(
            slug=data["slug"],
            defaults={
                "provider": self.key,
                "name": data["name"],
                "version": data["revision"],
                "source_url": data["source_url"],
                "metadata_url": data["source_url"],
                "source_sha256": digest,
                "normalized_sha256": digest,
                "source_revision": data["revision"],
                "metadata_licence": metadata_licence,
                "media_licence": media_licence,
                "provenance": data.get("provenance", {}),
            },
        )
        if not created and (dataset.source_sha256 != digest or dataset.provider != self.key):
            raise ValueError("Immutable motion metadata version conflict")
        for index, row in enumerate(rows):
            MotionAsset.objects.get_or_create(
                dataset=dataset,
                source_id=row["video_id"],
                defaults={
                    "licence": motion_licence,
                    "source_format": row.get("format", "dwpose"),
                    "source_url": row.get("motion_url", ""),
                    "metadata": row,
                    "is_pilot": index < 3,
                },
            )
        dataset.audit = {
            "provider": self.key,
            "source_records": len(rows),
            "vocabulary_labels": None,
            "missing_fields": {},
            "candidate_note": (
                "Video-ID metadata references, not verified motion files or sign clips."
            ),
            "upstream_measurements": data.get("audit", {}),
        }
        dataset.import_complete, dataset.import_cursor = True, len(rows)
        dataset.imported_at = timezone.now()
        dataset.save()
        return dataset

    def verify_download(self, path):
        path = Path(path)
        if path.stat().st_size > 50 * 1024 * 1024:
            raise ValueError("Motion pilot payload exceeds 50 MiB")
        return {"bytes": path.stat().st_size, "sha256": file_sha256(path)}

    def ingest_local(self, asset, path, *, authorized_root):
        self.validate_permission(asset, Usage.STORAGE)
        path, root = Path(path), Path(authorized_root).resolve()
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError("Motion source must remain within its authorised root")
        if path.suffix.lower() not in FORMATS[asset.source_format]:
            raise ValueError("Source format/extension mismatch")
        receipt = self.verify_download(path)
        if receipt["sha256"] != asset.metadata.get("payload_sha256"):
            raise ValueError("Motion payload requires its expected metadata checksum")
        if path.suffix.lower() == ".json":
            document = validate_motion_document(json.loads(path.read_text(encoding="utf-8")))
            if document["source_format"] != asset.source_format:
                raise ValueError("Canonical format does not match its source descriptor")
            if document["signed_language"] != asset.signed_language:
                raise ValueError("Motion document and source language do not match")
            if document["provenance"].get("source_id") != asset.source_id:
                raise ValueError("Motion document source lineage mismatch")
        else:
            # Registration/byte preservation, not execution or a claim of landmark decoding.
            document = {
                "schema": "bsl-motion/1",
                "kind": "native_reference",
                "signed_language": "bfi",
                "is_bsl_translation": False,
                "linguistic_status": "not_validated",
                "source_format": asset.source_format,
                "native_sha256": receipt["sha256"],
                "frames": [],
                "provenance": {"source_id": asset.source_id, "native_metadata": asset.metadata},
            }
            validate_motion_document(document)
        destination_root = Path(settings.MEDIA_ASSET_ROOT).resolve() / "motion"
        destination_root.mkdir(parents=True, exist_ok=True)
        destination = destination_root / f"motion-{asset.pk}{path.suffix.lower()}"
        temporary = destination.with_suffix(destination.suffix + ".copying")
        if destination.is_symlink() or temporary.is_symlink():
            raise ValueError("Symlink motion destination refused")
        shutil.copyfile(path, temporary)
        if file_sha256(temporary) != receipt["sha256"]:
            raise ValueError("Motion copy checksum mismatch")
        temporary.replace(destination)
        asset.local_path, asset.sha256, asset.document = (
            destination.name,
            receipt["sha256"],
            document,
        )
        asset.verification = (
            "decoded_json" if document["kind"] != "native_reference" else "verified_bytes"
        )
        asset.save()
        return asset

    def download_media(self, asset, client):
        self.validate_permission(asset, Usage.DOWNLOAD)
        self.validate_permission(asset, Usage.STORAGE)
        if not asset.is_pilot or not asset.source_url or not asset.metadata.get("payload_sha256"):
            raise PermissionDenied("A selected pilot with direct URL and expected hash is required")
        suffix = asset.metadata.get("payload_extension", ".json")
        if suffix not in FORMATS[asset.source_format]:
            raise ValueError("Explicit supported payload extension required")
        path = Path(settings.MEDIA_ASSET_ROOT) / "motion-incoming" / f"{asset.pk}{suffix}"
        download(
            client,
            asset.source_url,
            path,
            max_bytes=50 * 1024 * 1024,
            expected_sha256=asset.metadata["payload_sha256"],
        )
        return self.ingest_local(asset, path, authorized_root=path.parent)

    def import_annotations(self, asset, path, source_url=""):
        self.validate_permission(asset, Usage.STORAGE)
        raise ValueError(
            "Use existing EAF provider import for videos; motion timing stays in its document"
        )

    def preview(self, asset):
        self.validate_permission(asset, Usage.STORAGE)
        self.validate_permission(asset, Usage.VISUALISATION)
        if asset.verification != "decoded_json" or not asset.document:
            raise ValueError("No verified landmark decoder output available")
        return {"document": asset.document, "quality": motion_quality(asset.document)}


class SignVerseProvider(PrecomputedMotionProvider):
    key = "signverse"

"""Schema validation, measured audit and resumable import of inert BSLDict JSON."""

import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from django.db import transaction
from django.utils import timezone

from .http import METADATA_URL, file_sha256
from .models import (
    Dataset,
    Decision,
    Licence,
    LicencePermission,
    MediaAsset,
    PilotSelection,
    SignEntry,
    SignVariant,
    Usage,
)
from .rights import require_permission

OFFICIAL = "https://www.robots.ox.ac.uk/~vgg/research/bsldict/"
LICENSE_URL = OFFICIAL + "license.txt"
SOURCE_SHA256 = "3e07487a7d64c2ece8a1cfffdc2ff54dd879bb6db2bb79e4e5e00bb9e9b415dc"
NORMALIZED_SHA256 = "8b292657f3a9e70222faac3d449d26dd5707123c4268e7bee2fe1f96cb58a25c"
LICENSE_SHA256 = "67eb931c56769329865b4450090877001b9219fea3419d59658c33ca22cef640"
ATTRIBUTION = (
    "Momeni, Varol, Albanie, Afouras and Zisserman. Watch, read and lookup: "
    "learning to spot signs from multiple supervisors. ACCV 2020. "
    "Oxford VGG BSLDict v1; CC BY 4.0."
)


class MetadataError(ValueError):
    pass


def resolve_source_url(value):
    # The real release contains 1,077 protocol-relative YouTube embed URLs.
    # Preserve the original in raw_metadata; resolve as an HTTPS page would.
    return "https:" + value if value and value.startswith("//") else (value or "")


def validate_document(data):
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise MetadataError("Expected the isolated converter's JSON schema version 1")
    if data.get("signed_language") != "bfi" or data.get("source_url") != METADATA_URL:
        raise MetadataError("Expected BSLDict / British Sign Language metadata")
    if not re.fullmatch(r"[0-9a-f]{64}", data.get("source_sha256", "")):
        raise MetadataError("Missing source checksum")
    words, mapping, normal = (
        data.get("words"),
        data.get("words_to_id"),
        data.get("words_normalised"),
    )
    rows = data.get("records")
    if (
        not isinstance(words, list)
        or not words
        or len(words) > 30000
        or not isinstance(mapping, dict)
        or not isinstance(normal, list)
        or len(normal) != len(words)
        or not isinstance(rows, list)
        or not rows
        or len(rows) > 30000
    ):
        raise MetadataError("Invalid vocabulary or record cardinality")
    if any(not isinstance(w, str) or not w for w in words) or len(set(words)) != len(words):
        raise MetadataError("Vocabulary labels must be unique non-empty strings")
    if any(
        type(mapping.get(word)) is not int or mapping.get(word) != index
        for index, word in enumerate(words)
    ):
        raise MetadataError("Vocabulary and words_to_id disagree")
    if any(not isinstance(w, str) for w in normal):
        raise MetadataError("Invalid normalised label")
    names = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise MetadataError(f"Record {index} is not an object")
        name, word_id = row.get("name"), row.get("word_id")
        if not isinstance(name, str) or not name or name in names or len(name) > 1000:
            raise MetadataError(f"Record {index} has a missing or duplicate upstream name")
        if (
            isinstance(word_id, bool)
            or not isinstance(word_id, int)
            or not 0 <= word_id < len(words)
        ):
            raise MetadataError(f"Record {index} has an invalid vocabulary ID")
        if row.get("word") != words[word_id]:
            raise MetadataError(f"Record {index} label does not match its vocabulary ID")
        names.add(name)
        for key in ("version_cnt_db", "video_cnt_in_version_db", "video_cnt_in_sign_db"):
            value = row.get(key)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, int) or value < 0
            ):
                raise MetadataError(f"Record {index} has invalid {key}")
        source_url = row.get("video_link_db")
        if source_url is not None and not isinstance(source_url, str):
            raise MetadataError(f"Record {index} has invalid source URL type")
        resolved = resolve_source_url(source_url)
        if resolved and (
            urlsplit(resolved).scheme not in {"http", "https"} or not urlsplit(resolved).hostname
        ):
            raise MetadataError(f"Record {index} has an unsupported source URL")
        props = row.get("videos_original", {})
        if not isinstance(props, dict):
            raise MetadataError(f"Record {index} has invalid media properties")
        for key in ("duration_sec", "fps", "T", "H", "W"):
            value = props.get(key)
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or value <= 0
            ):
                raise MetadataError(f"Record {index} has invalid {key}")
    return data


def audit_document(data):
    rows = data["records"]
    labels = Counter(row["word_id"] for row in rows)
    urls = Counter(row.get("video_link_db") for row in rows if row.get("video_link_db"))
    normalized = Counter(data["words_normalised"])
    missing = {}
    for field in ("video_link_db", "source_site_db", "sign_text_orig_db", "upload_date_db"):
        missing[field] = sum(
            row.get(field) is None or not str(row.get(field)).strip() for row in rows
        )
    missing["signer"] = sum(not row.get("signer") for row in rows)
    missing["region"] = sum(not row.get("region") for row in rows)
    return {
        "vocabulary_labels": len(data["words"]),
        "labels_with_media_records": len(labels),
        "labels_without_media_records": len(data["words"]) - len(labels),
        "media_records": len(rows),
        "distinct_source_urls": len(urls),
        "duplicate_url_records": sum(n - 1 for n in urls.values()),
        "duplicate_upstream_names": len(rows) - len({row["name"] for row in rows}),
        "labels_with_multiple_exemplars": sum(n > 1 for n in labels.values()),
        "exemplar_distribution": {
            str(n): count for n, count in sorted(Counter(labels.values()).items())
        },
        "distinct_normalized_labels": len(normalized),
        "normalized_label_collision_groups": sum(n > 1 for n in normalized.values()),
        "source_version_markers": {
            str(k): v
            for k, v in sorted(
                Counter(row.get("version_cnt_db") for row in rows).items(),
                key=lambda pair: str(pair[0]),
            )
        },
        "source_hosts": dict(
            Counter(urlsplit(row.get("video_link_db", "")).hostname or "missing" for row in rows)
        ),
        "source_url_formats": dict(
            Counter(
                "protocol_relative"
                if (row.get("video_link_db") or "").startswith("//")
                else urlsplit(row.get("video_link_db") or "").scheme or "missing"
                for row in rows
            )
        ),
        "providers": dict(
            Counter((row.get("source_site_db") or "").strip() or "missing" for row in rows)
        ),
        "missing_fields": missing,
        "duration_seconds": {
            "missing": sum(
                row.get("videos_original", {}).get("duration_sec") is None for row in rows
            ),
            "total_reported": round(
                sum(row.get("videos_original", {}).get("duration_sec") or 0 for row in rows), 3
            ),
        },
        "variant_caveat": (
            "Exemplars and source version markers are measured. No regional or "
            "linguistically verified variant identity is inferred."
        ),
        "link_audit": {"checked": 0, "unchecked": len(rows), "accessible": None, "broken": None},
    }


def seed_licences():
    metadata, _ = Licence.objects.get_or_create(
        key="bsldict-v1-metadata",
        defaults={
            "name": "Oxford VGG BSLDict metadata — CC BY 4.0",
            "scope": "metadata",
            "source_url": LICENSE_URL,
            "evidence_sha256": LICENSE_SHA256,
            "evidence": [
                {"url": LICENSE_URL, "sha256": LICENSE_SHA256},
                {"url": OFFICIAL},
                {"url": "https://creativecommons.org/licenses/by/4.0/legalcode.en"},
            ],
            "attribution": ATTRIBUTION,
            "conditions": (
                "Metadata only. Retain attribution, licence and disclaimer; indicate conversion "
                "changes. Does not clear original videos, privacy or performer rights."
            ),
            "reviewed_at": timezone.now(),
        },
    )
    media, _ = Licence.objects.get_or_create(
        key="bsldict-original-media-unknown",
        defaults={
            "name": "BSLDict original-provider media — permissions unknown",
            "scope": "media",
            "source_url": OFFICIAL,
            "evidence": [{"url": OFFICIAL}, {"url": "https://www.signbsl.com/about"}],
            "conditions": (
                "Original copyright remains with video owners. No provider-specific permission "
                "supplied; user requested uncleared media remain blocked."
            ),
            "reviewed_at": timezone.now(),
        },
    )
    for usage in Usage.values:
        allowed = usage in {
            Usage.RESEARCH,
            Usage.EDUCATION,
            Usage.COMMERCIAL,
            Usage.TRAINING,
            Usage.DERIVATIVES,
            Usage.PRODUCTION,
            Usage.METADATA,
            Usage.STORAGE,
        }
        LicencePermission.objects.get_or_create(
            licence=metadata,
            usage=usage,
            defaults={
                "decision": Decision.ALLOWED if allowed else Decision.UNKNOWN,
                "rationale": (
                    "CC BY 4.0 reproduction/adaptation grant, for metadata only "
                    "and subject to attribution."
                )
                if allowed
                else "Original-video uses are outside the supplied metadata grant.",
                "evidence_url": LICENSE_URL,
                "evidence_text": (
                    "Oxford supplied metadata is licensed CC BY 4.0; video rights separate."
                ),
                "asset_scope": "BSLDict v1 published metadata only",
                "legal_domain": "privacy" if usage == Usage.PRIVACY else "copyright",
                "conditions": metadata.conditions,
                "attribution_requirements": metadata.attribution,
                "verified_at": metadata.reviewed_at,
                "reviewer": "Documentation audit; no original-media clearance",
            },
        )
        LicencePermission.objects.get_or_create(
            licence=media,
            usage=usage,
            defaults={
                "decision": Decision.UNKNOWN,
                "rationale": (
                    "No original-provider clearance. Availability and embedding permission "
                    "do not establish download, training or derivative rights."
                ),
                "evidence_url": "https://www.signbsl.com/about",
                "evidence_text": "No provider-specific permission supplied.",
                "asset_scope": "BSLDict original media",
                "conditions": media.conditions,
                "verified_at": media.reviewed_at,
                "legal_domain": "privacy" if usage == Usage.PRIVACY else "copyright",
                "reviewer": "Documentation audit; no original-media clearance",
            },
        )
    return metadata, media


def import_bsldict(path, *, batch_size=500, max_batches=None):
    if not 1 <= batch_size <= 1000:
        raise MetadataError("Batch size must be between 1 and 1000")
    path = Path(path)
    if path.suffix != ".json" or path.stat().st_size > 100 * 1024 * 1024:
        raise MetadataError("Django accepts bounded inert JSON, never pickle")
    data = validate_document(json.loads(path.read_text(encoding="utf-8")))
    if data["source_sha256"] != SOURCE_SHA256:
        raise MetadataError("Source checksum is not the inspected BSLDict v1 release")
    normalized_sha = file_sha256(path)
    if normalized_sha != NORMALIZED_SHA256:
        raise MetadataError("Normalized JSON does not match the inspected conversion checksum")
    metadata_licence, media_licence = seed_licences()
    require_permission(metadata_licence, Usage.RESEARCH, scope="metadata")
    require_permission(metadata_licence, Usage.METADATA, scope="metadata")
    dataset, _ = Dataset.objects.get_or_create(
        slug="bsldict-v1",
        defaults={
            "name": "BSLDict",
            "version": "v1",
            "source_url": OFFICIAL,
            "metadata_url": METADATA_URL,
            "source_sha256": data["source_sha256"],
            "normalized_sha256": normalized_sha,
            "source_revision": data["repository_revision"],
            "metadata_licence": metadata_licence,
            "media_licence": media_licence,
            "provenance": {
                k: v
                for k, v in data.items()
                if k not in {"records", "words", "words_to_id", "words_normalised"}
            },
            "audit": audit_document(data),
        },
    )
    if dataset.normalized_sha256 != normalized_sha:
        raise MetadataError("This dataset version already has a different content hash")
    # Populate actual word-list entries, including labels with no remaining media rows.
    SignEntry.objects.bulk_create(
        [
            SignEntry(
                dataset=dataset,
                upstream_id=str(index),
                english_label=word,
                normalized_label=data["words_normalised"][index],
            )
            for index, word in enumerate(data["words"])
        ],
        ignore_conflicts=True,
    )
    entries = {int(entry.upstream_id): entry for entry in dataset.entries.all()}
    rows = data["records"]
    completed_batches = 0
    while dataset.import_cursor < len(rows):
        with transaction.atomic():
            dataset = Dataset.objects.select_for_update().get(pk=dataset.pk)
            end = min(dataset.import_cursor + batch_size, len(rows))
            batch = rows[dataset.import_cursor : end]
            SignVariant.objects.bulk_create(
                [
                    SignVariant(
                        entry=entries[row["word_id"]],
                        upstream_key=row["name"],
                        source_version_marker=row.get("version_cnt_db"),
                        video_index_in_version=row.get("video_cnt_in_version_db"),
                        source_page=urljoin("https://www.signbsl.com", row["sign_link_db"])
                        if row.get("sign_link_db")
                        else "",
                        source_attribution=(row.get("source_site_db") or "").strip(),
                        signer=row.get("signer"),
                        region=row.get("region"),
                        raw_metadata=row,
                    )
                    for row in batch
                ],
                ignore_conflicts=True,
            )
            variants = {
                item.upstream_key: item
                for item in SignVariant.objects.filter(
                    entry__dataset=dataset, upstream_key__in=[row["name"] for row in batch]
                )
            }
            MediaAsset.objects.bulk_create(
                [
                    MediaAsset(
                        variant=variants[row["name"]],
                        licence=media_licence,
                        source_url=resolve_source_url(row.get("video_link_db")),
                        url_fingerprint=hashlib.sha256(
                            resolve_source_url(row.get("video_link_db")).encode()
                        ).hexdigest(),
                        original_name=row["name"],
                        duration_seconds=row.get("videos_original", {}).get("duration_sec"),
                        width=row.get("videos_original", {}).get("W"),
                        height=row.get("videos_original", {}).get("H"),
                        fps=row.get("videos_original", {}).get("fps"),
                    )
                    for row in batch
                ],
                ignore_conflicts=True,
            )
            dataset.import_cursor = end
            dataset.import_complete = end == len(rows)
            dataset.imported_at = timezone.now()
            dataset.save(update_fields=["import_cursor", "import_complete", "imported_at"])
        completed_batches += 1
        if max_batches is not None and completed_batches >= max_batches:
            break
    return dataset


@transaction.atomic
def select_pilot(dataset, limit=100):
    if not dataset.import_complete or not 1 <= limit <= 100:
        raise MetadataError("Pilot requires a complete import and a limit from 1 to 100")
    require_permission(dataset.metadata_licence, Usage.RESEARCH, scope="metadata")
    dataset.entries.update(is_pilot=False)
    MediaAsset.objects.filter(variant__entry__dataset=dataset).update(is_pilot=False)
    chosen = []
    # Deterministic order, one real media reference per vocabulary label. No file download.
    for entry in dataset.entries.order_by("id").filter(variants__isnull=False).distinct()[:limit]:
        entry.is_pilot = True
        entry.save(update_fields=["is_pilot"])
        asset = MediaAsset.objects.filter(variant__entry=entry).order_by("id").first()
        asset.is_pilot = True
        asset.save(update_fields=["is_pilot"])
        chosen.append(entry.pk)
    PilotSelection.objects.update_or_create(
        dataset=dataset,
        defaults={
            "limit": limit,
            "purpose": Usage.RESEARCH,
            "rationale": (
                "Permitted CC BY metadata pilot only. Original videos remain blocked "
                "pending provider clearance."
            ),
        },
    )
    return len(chosen)

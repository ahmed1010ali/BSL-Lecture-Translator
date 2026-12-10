"""Observed public HTML catalogue adapter; no locked-record traversal or stream extraction."""

import hashlib
from html.parser import HTMLParser

from django.utils import timezone

from .models import Decision, Licence, LicencePermission, Usage

OPEN_TERMS = "https://bslcorpusproject.org/cava/open-access-data/"
CITATION = "https://bslcorpusproject.org/cava/acknowledgements-and-citation/"
CC = "https://creativecommons.org/licenses/by-sa/4.0/legalcode.en"
ATTRIBUTION = (
    "Schembri, Fenlon, Rentelis and Cormier (2011), British Sign Language Corpus Project, "
    "University College London, ESRC RES-620-28-6001, supplied by CAVA. "
    "Open narrative/lexical data: CC BY-SA 4.0; indicate changes. "
    "Annotations: cite the applicable 2014/2017 edition after file-level verification."
)


class OpenIndexParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.records = []
        self.current = None
        self.words = []
        self.word_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "rs-slide":
            self.current = {"id": attrs.get("data-title"), "embed_id": None}
        if self.current and attrs.get("data-vimeoid"):
            self.current["embed_id"] = attrs["data-vimeoid"]
        if tag == "div":
            if "panel-body" in attrs.get("class", ""):
                self.word_depth = 1
            elif self.word_depth:
                self.word_depth += 1

    def handle_endtag(self, tag):
        if tag == "rs-slide" and self.current:
            self.records.append(self.current)
            self.current = None
        if tag == "div" and self.word_depth:
            self.word_depth -= 1

    def handle_data(self, data):
        if self.word_depth:
            self.words.extend(line.strip() for line in data.splitlines() if line.strip())


def discover_open_index(content, source_url, activity):
    if activity not in {"lexical", "narrative"} or not source_url.startswith(
        "https://bslcorpusproject.org/data/region/"
    ):
        raise ValueError("Only official open lexical/narrative index pages")
    if (
        "/lexical-elicitation-task/" not in source_url
        if activity == "lexical"
        else "/narratives/" not in source_url
    ):
        raise ValueError("Activity must match the observed index path")
    parser = OpenIndexParser()
    parser.feed(content)
    rows = []
    for row in parser.records:
        suffix = "l-comp" if activity == "lexical" else "n-comp"
        if not row["id"] or not row["id"].endswith(suffix) or not row["embed_id"]:
            raise ValueError("Unclassified/combined/restricted session refused")
        rows.append(
            {
                "id": row["id"],
                "title": row["id"],
                "activity": activity,
                "access": "open",
                "source_page": source_url,
                "attribution": ATTRIBUTION,
                "embed_url": f"https://player.vimeo.com/video/{row['embed_id']}",
                "download_url": None,
                "duration_seconds": None,
                "region": "Belfast",
                "pilot": activity == "narrative" and len(rows) < 3,
            }
        )
    return {
        "records": rows,
        "prompts": parser.words,
        "sha256": hashlib.sha256(content.encode()).hexdigest(),
    }


def seed_corpus_licences(evidence_sha256):
    licences = []
    for scope in ("metadata", "media"):
        licence, _ = Licence.objects.get_or_create(
            key=f"bslcorpus-open-{scope}",
            defaults={
                "name": f"BSL Corpus open lexical/narrative {scope} — CC BY-SA 4.0 scope review",
                "scope": scope,
                "source_url": OPEN_TERMS,
                "evidence_sha256": evidence_sha256,
                "evidence": [
                    {"url": OPEN_TERMS, "sha256": evidence_sha256},
                    {"url": CC},
                    {"url": CITATION},
                ],
                "attribution": ATTRIBUTION,
                "conditions": (
                    "Only unlocked lexical/narrative files. Cite creators/CAVA; share new "
                    "annotations/transcriptions/translations with Registrar. Institutional "
                    "terms acceptance and file-level licence matching are required. A sampled "
                    "BF1n catalogue record states legacy BY-NC-SA 2.0 UK, conflicting with "
                    "the current project-wide BY-SA 4.0 notice. Privacy remains unresolved."
                ),
                "reviewed_at": timezone.now(),
            },
        )
        for usage in Usage.values:
            # These are copyright decisions, NOT operational clearance; require_operation
            # additionally checks contract, asset scope and privacy for derived/AI uses.
            allowed = scope == "metadata" and usage != Usage.PRIVACY
            if scope == "metadata" and usage in {
                Usage.DOWNLOAD,
                Usage.MOTION,
                Usage.RETARGET,
                Usage.AVATAR_DISTRIBUTION,
                Usage.REDISTRIBUTION,
                Usage.RECONSTRUCTION,
                Usage.VISUALISATION,
                Usage.MOTION_REDISTRIBUTION,
            }:
                allowed = False
            LicencePermission.objects.get_or_create(
                licence=licence,
                usage=usage,
                defaults={
                    "decision": Decision.ALLOWED if allowed else Decision.UNKNOWN,
                    "rationale": (
                        "Public index metadata use under the project CC BY-SA notice."
                        if allowed
                        else "No matched file-level clearance: legacy/current licence conflict, "
                        "delivery unavailable, and participant rights unresolved."
                    ),
                    "evidence_url": OPEN_TERMS,
                    "evidence_text": (
                        "Project notice: open narrative/lexical data CC BY-SA 4.0. "
                        "Sample BF1n CAVA metadata: BY-NC-SA 2.0 UK. Exact file/version "
                        "licence requires reconciliation. CC excludes privacy/personality rights."
                    ),
                    "asset_scope": (
                        f"Open BSLCP lexical/narrative {scope}; "
                        "excludes interviews/conversation/n-c"
                    ),
                    "legal_domain": "privacy" if usage == Usage.PRIVACY else "copyright",
                    "conditions": licence.conditions,
                    "attribution_requirements": ATTRIBUTION,
                    "sharealike": (
                        "CC BY-SA 4.0 adaptations require compatible ShareAlike distribution; "
                        "confirm file licence first. Assess models/software separately."
                    ),
                    "verified_at": timezone.now(),
                    "reviewer": (
                        "Automated official-document audit; no institutional/participant clearance"
                    ),
                },
            )
        licences.append(licence)
    return tuple(licences)

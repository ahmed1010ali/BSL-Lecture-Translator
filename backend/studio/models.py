"""Technical assets, private lectures and renders; linguistic approval is separate."""

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from .translation.vector import LocalVectorField


class AvatarAsset(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=240)
    source_url = models.URLField(max_length=2000)
    source_sha256 = models.CharField(max_length=64)
    licence = models.ForeignKey("catalogue.Licence", on_delete=models.PROTECT)
    manifest = models.JSONField(default=dict)
    glb_path = models.TextField(blank=True)
    clip_path = models.TextField(blank=True)
    sha256 = models.CharField(max_length=64, blank=True)
    verification = models.CharField(max_length=32, default="unverified")


class LectureAuthorisation(models.Model):
    """A reviewed grant binds to one recording hash, never to arbitrary uploads."""

    video_sha256 = models.CharField(max_length=64, unique=True)
    licence = models.ForeignKey("catalogue.Licence", on_delete=models.PROTECT)
    evidence = models.TextField()
    reviewer = models.CharField(max_length=240)
    reviewed_at = models.DateTimeField()
    terms_accepted = models.BooleanField(default=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)


class Lecture(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
    title = models.CharField(max_length=240)
    origin = models.CharField(max_length=32, default="authorised_upload")
    authorisation = models.ForeignKey(LectureAuthorisation, null=True, on_delete=models.PROTECT)
    source_path = models.TextField()
    source_sha256 = models.CharField(max_length=64)
    duration_ms = models.PositiveIntegerField(null=True)
    probe = models.JSONField(default=dict)
    cues = models.JSONField(default=list)
    transcript_path = models.TextField(blank=True)
    transcript_sha256 = models.CharField(max_length=64, blank=True)
    transcript_revision = models.PositiveIntegerField(default=0)
    groups = models.JSONField(default=list)
    timeline = models.JSONField(default=list)
    status = models.CharField(max_length=24, default="probing")
    created_at = models.DateTimeField(auto_now_add=True)


class StudioRender(models.Model):
    job = models.OneToOneField(
        "processing.ProcessingJob", primary_key=True, on_delete=models.CASCADE
    )
    lecture = models.ForeignKey(Lecture, on_delete=models.PROTECT)
    avatar = models.ForeignKey(AvatarAsset, null=True, blank=True, on_delete=models.PROTECT)
    signing_track = models.ForeignKey(
        "SigningTrack", null=True, blank=True, on_delete=models.PROTECT
    )
    alignment = models.ForeignKey(
        "SigningAlignment", null=True, blank=True, on_delete=models.PROTECT
    )
    config = models.JSONField(default=dict)
    metrics = models.JSONField(default=dict)
    output_path = models.TextField(blank=True)
    subtitle_path = models.TextField(blank=True)
    heartbeat = models.DateTimeField(null=True)
    lease_token = models.CharField(max_length=36, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        avatar__isnull=False, signing_track__isnull=True, alignment__isnull=True
                    )
                    | models.Q(
                        avatar__isnull=True, signing_track__isnull=False, alignment__isnull=False
                    )
                ),
                name="render_has_one_source",
            )
        ]


class SigningVideoAuthorisation(models.Model):
    """Operator-recorded rights to one exact file; never issued by the upload API."""

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    video_sha256 = models.CharField(max_length=64)
    source_type = models.CharField(
        max_length=32,
        choices=[
            (key, key.replace("_", " "))
            for key in (
                "human_interpreter",
                "external_ai",
                "local_ai",
                "rendered_avatar",
                "technical_fixture",
            )
        ],
    )
    declared_language = models.CharField(max_length=8)
    licence = models.ForeignKey("catalogue.Licence", on_delete=models.PROTECT)
    provenance = models.JSONField(default=dict)
    evidence = models.TextField()
    reviewer = models.CharField(max_length=240)
    reviewed_at = models.DateTimeField()
    terms_accepted = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "video_sha256"], name="owner_signing_grant_hash"
            )
        ]


class SigningTrack(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lecture = models.ForeignKey(Lecture, on_delete=models.PROTECT, related_name="signing_tracks")
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    authorisation = models.ForeignKey(SigningVideoAuthorisation, on_delete=models.PROTECT)
    source_type = models.CharField(
        max_length=32, choices=SigningVideoAuthorisation._meta.get_field("source_type").choices
    )
    declared_language = models.CharField(max_length=8)
    source_sha256 = models.CharField(max_length=64)
    source_path = models.TextField()
    provenance = models.JSONField(default=dict)
    probe = models.JSONField(default=dict)
    duration_ms = models.PositiveIntegerField(null=True)
    frame_rate = models.CharField(max_length=40, blank=True)
    timebase = models.CharField(max_length=40, blank=True)
    width = models.PositiveIntegerField(null=True)
    height = models.PositiveIntegerField(null=True)
    technical_status = models.CharField(max_length=24, default="probing")
    linguistic_status = models.CharField(max_length=24, default="needs_review")
    distribution_status = models.CharField(max_length=24, default="unknown")
    alignment_revision = models.PositiveIntegerField(default=0)
    assigned_reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="signing_reviews",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    ~models.Q(source_type="technical_fixture")
                    | models.Q(
                        declared_language="und",
                        linguistic_status="not_applicable",
                        distribution_status="prohibited",
                    )
                ),
                name="technical_track_never_bsl",
            )
        ]


class SigningAlignment(models.Model):
    """Append-only content revisions. Review binds this document hash, never a mutable timeline."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    track = models.ForeignKey(SigningTrack, on_delete=models.PROTECT, related_name="alignments")
    revision = models.PositiveIntegerField()
    document = models.JSONField()
    document_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    review_status = models.CharField(max_length=24, default="draft")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
    reviewed_at = models.DateTimeField(null=True)
    review_notes = models.TextField(blank=True)
    qualification = models.ForeignKey("ReviewerQualification", null=True, on_delete=models.PROTECT)
    qualification_snapshot = models.JSONField(default=dict)
    linguistic_approved = models.BooleanField(default=False)
    review_checklist = models.JSONField(default=dict)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["track", "revision"], name="signing_alignment_revision")
        ]


class TranslationDraft(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    document = models.JSONField(default=dict)
    review_status = models.CharField(max_length=32, default="needs_qualified_bsl_review")
    reviewer_notes = models.TextField(blank=True)
    revision = models.PositiveIntegerField(default=1)
    lecture = models.ForeignKey(Lecture, null=True, blank=True, on_delete=models.PROTECT)
    assigned_reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="assigned_bsl_drafts",
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)


class ReviewerQualification(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    evidence = models.TextField()
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bsl_qualification_checks"
    )
    verified_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    active = models.BooleanField(default=False)
    synthetic_test_only = models.BooleanField(default=False)
    fixture_sha256 = models.CharField(max_length=64, blank=True)


class TranslationRevision(models.Model):
    draft = models.ForeignKey(TranslationDraft, on_delete=models.PROTECT, related_name="revisions")
    number = models.PositiveIntegerField()
    document = models.JSONField()
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    action = models.CharField(max_length=24)
    notes = models.TextField(blank=True)
    checklist = models.JSONField(default=dict)
    qualification = models.ForeignKey(ReviewerQualification, null=True, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["draft", "number"], name="draft_revision_number")
        ]


class LinguisticResource(models.Model):
    key = models.SlugField(max_length=120, unique=True)
    title = models.CharField(max_length=240)
    kind = models.CharField(
        max_length=24,
        choices=[
            ("grammar", "Grammar reference"),
            ("example", "Validated example"),
            ("terminology", "Terminology"),
            ("correction", "Reviewer correction"),
            ("variant", "Context-specific variant"),
        ],
    )
    text = models.TextField()
    content_sha256 = models.CharField(max_length=64)
    source_url = models.URLField(max_length=2000)
    provenance = models.JSONField(default=dict)
    licence = models.ForeignKey("catalogue.Licence", on_delete=models.PROTECT)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
    shared = models.BooleanField(default=False)
    source_audited = models.BooleanField(default=False)
    reviewed_revision = models.ForeignKey(TranslationRevision, null=True, on_delete=models.PROTECT)
    embedding = LocalVectorField(null=True, blank=True)
    embedding_model = models.CharField(max_length=240, blank=True)


class TerminologyEntry(models.Model):
    key = models.SlugField(max_length=120, unique=True)
    domain = models.CharField(max_length=80)
    term = models.CharField(max_length=240)
    definition = models.TextField(blank=True)
    strategy = models.CharField(
        max_length=32,
        default="human_translation",
        choices=[
            ("existing_sign", "Existing sign"),
            ("contextual_explanation", "Contextual explanation"),
            ("fingerspelling", "Fingerspelling candidate"),
            ("specialist_sign", "Specialist-approved sign"),
            ("human_translation", "Human translation required"),
        ],
    )
    approved_sign_ids = models.JSONField(default=list)
    review_status = models.CharField(max_length=32, default="needs_qualified_bsl_review")
    provenance = models.JSONField(default=dict)


class CaptureSession(models.Model):
    """Private source-bound capture; no public/synthetic bypass on the upload API."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    authorisation = models.ForeignKey(LectureAuthorisation, on_delete=models.PROTECT)
    avatar = models.ForeignKey(AvatarAsset, on_delete=models.PROTECT)
    title = models.CharField(max_length=240)
    source_path = models.TextField()
    source_sha256 = models.CharField(max_length=64)
    status = models.CharField(max_length=24, default="uploaded")
    options = models.JSONField(default=dict)
    job = models.OneToOneField("processing.ProcessingJob", null=True, on_delete=models.PROTECT)
    output_manifest = models.JSONField(default=dict)
    diagnostics = models.JSONField(default=dict)
    lease_token = models.CharField(max_length=36, blank=True)
    heartbeat = models.DateTimeField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

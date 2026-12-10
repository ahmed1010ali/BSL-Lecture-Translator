from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Decision(models.TextChoices):
    ALLOWED = "allowed", "Allowed"
    PROHIBITED = "prohibited", "Prohibited"
    UNKNOWN = "unknown", "Unknown"


class Usage(models.TextChoices):
    VISUALISATION = "motion_visualisation", "Motion visualisation"
    RECONSTRUCTION = "motion_reconstruction", "Motion reconstruction"
    MOTION_REDISTRIBUTION = "motion_data_redistribution", "Motion data redistribution"
    METADATA = "metadata_import", "Metadata import"
    DOWNLOAD = "media_download", "Media download"
    STORAGE = "local_storage", "Local storage"
    RETARGET = "motion_retargeting", "Motion retargeting"
    AVATAR_DISTRIBUTION = "avatar_video_distribution", "Generated avatar video distribution"
    PRIVACY = "participant_privacy_likeness", "Participant privacy and likeness"
    RESEARCH = "research", "Research use"
    EDUCATION = "education", "Educational use"
    COMMERCIAL = "commercial", "Commercial use"
    REDISTRIBUTION = "original_video_redistribution", "Original video redistribution"
    MOTION = "motion_extraction", "Motion extraction"
    TRAINING = "model_training", "Model training"
    DERIVATIVES = "generated_derivative_assets", "Generated derivative assets"
    PRODUCTION = "production_deployment", "Production deployment"


class Licence(models.Model):
    key = models.SlugField(max_length=120, unique=True)
    name = models.CharField(max_length=240)
    scope = models.CharField(
        max_length=32,
        choices=[("metadata", "Metadata"), ("media", "Original media"), ("motion", "Motion data"),
                 ("avatar", "Generic avatar"), ("linguistic", "Linguistic text")],
    )
    source_url = models.URLField(max_length=2000, blank=True)
    evidence_sha256 = models.CharField(max_length=64, blank=True)
    evidence = models.JSONField(default=list)
    attribution = models.TextField(blank=True)
    conditions = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True)


class LicencePermission(models.Model):
    licence = models.ForeignKey(Licence, on_delete=models.CASCADE, related_name="permissions")
    usage = models.CharField(max_length=40, choices=Usage.choices)
    decision = models.CharField(max_length=16, choices=Decision.choices, default=Decision.UNKNOWN)
    rationale = models.TextField()
    evidence_url = models.URLField(max_length=2000, blank=True)
    evidence_text = models.TextField(blank=True)
    asset_scope = models.CharField(max_length=240, default="")
    legal_domain = models.CharField(
        max_length=20,
        default="copyright",
        choices=[
            ("copyright", "Copyright"),
            ("privacy", "Privacy/likeness"),
            ("contract", "Contract"),
        ],
    )
    conditions = models.TextField(blank=True)
    attribution_requirements = models.TextField(blank=True)
    sharealike = models.TextField(blank=True)
    verified_at = models.DateTimeField(null=True)
    reviewer = models.CharField(max_length=240, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["licence", "usage"], name="unique_licence_usage")
        ]


class Dataset(models.Model):
    provider = models.CharField(max_length=32, default="bsldict")
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=240)
    version = models.CharField(max_length=80)
    signed_language = models.CharField(max_length=8, default="bfi")
    source_url = models.URLField(max_length=2000)
    metadata_url = models.URLField(max_length=2000)
    source_sha256 = models.CharField(max_length=64)
    normalized_sha256 = models.CharField(max_length=64)
    source_revision = models.CharField(max_length=80)
    metadata_licence = models.ForeignKey(
        Licence, on_delete=models.PROTECT, related_name="metadata_datasets"
    )
    media_licence = models.ForeignKey(
        Licence, on_delete=models.PROTECT, related_name="media_datasets"
    )
    provenance = models.JSONField(default=dict)
    audit = models.JSONField(default=dict)
    imported_at = models.DateTimeField(null=True)
    import_cursor = models.PositiveIntegerField(default=0)
    import_complete = models.BooleanField(default=False)


class SignEntry(models.Model):
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="entries")
    upstream_id = models.CharField(max_length=120)
    english_label = models.CharField(max_length=1000)
    normalized_label = models.CharField(max_length=1000, null=True)
    is_pilot = models.BooleanField(default=False)
    bsl_gloss = models.CharField(max_length=1000, null=True)
    context = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["dataset", "upstream_id"], name="unique_dataset_sign")
        ]


class SignVariant(models.Model):
    """An upstream video exemplar, not an invented regional or linguistic variant."""

    entry = models.ForeignKey(SignEntry, on_delete=models.CASCADE, related_name="variants")
    upstream_key = models.CharField(max_length=1000)
    source_version_marker = models.PositiveIntegerField(null=True)
    video_index_in_version = models.PositiveIntegerField(null=True)
    source_page = models.URLField(max_length=2000, blank=True)
    signer = models.CharField(max_length=1000, null=True)
    region = models.CharField(max_length=240, null=True)
    source_attribution = models.TextField(blank=True)
    raw_metadata = models.JSONField(default=dict)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["entry", "upstream_key"], name="unique_sign_exemplar")
        ]


class MediaAsset(models.Model):
    variant = models.OneToOneField(SignVariant, on_delete=models.CASCADE, related_name="media")
    licence = models.ForeignKey(Licence, on_delete=models.PROTECT)
    source_url = models.URLField(max_length=2000, blank=True)
    url_fingerprint = models.CharField(max_length=64, db_index=True)
    original_name = models.CharField(max_length=1000)
    duration_seconds = models.FloatField(null=True, validators=[MinValueValidator(0)])
    width = models.PositiveIntegerField(null=True)
    height = models.PositiveIntegerField(null=True)
    fps = models.FloatField(null=True, validators=[MinValueValidator(0)])
    is_pilot = models.BooleanField(default=False)
    availability = models.CharField(max_length=32, default="unchecked")
    http_status = models.PositiveIntegerField(null=True)
    checked_at = models.DateTimeField(null=True)
    check_detail = models.TextField(blank=True)
    local_path = models.TextField(blank=True)
    sha256 = models.CharField(max_length=64, blank=True, db_index=True)
    file_bytes = models.PositiveBigIntegerField(null=True)
    verification = models.CharField(max_length=32, default="not_downloaded")
    verified_at = models.DateTimeField(null=True)
    duplicate_of = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True)
    activity = models.CharField(max_length=32, default="lexical")
    access_level = models.CharField(max_length=16, default="unknown")
    provenance = models.JSONField(default=dict)
    terms_status = models.CharField(
        max_length=16, choices=Decision.choices, default=Decision.UNKNOWN
    )
    terms_evidence = models.TextField(blank=True)
    terms_reviewer = models.CharField(max_length=240, blank=True)
    terms_verified_at = models.DateTimeField(null=True)


class AnnotationDocument(models.Model):
    asset = models.ForeignKey(MediaAsset, on_delete=models.CASCADE, related_name="annotations")
    source_url = models.URLField(max_length=2000, blank=True)
    sha256 = models.CharField(max_length=64)
    format = models.CharField(max_length=16, default="eaf")
    content = models.JSONField(default=dict)
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["asset", "sha256"], name="unique_annotation_hash")
        ]


class PilotSelection(models.Model):
    dataset = models.OneToOneField(Dataset, on_delete=models.CASCADE, related_name="pilot")
    limit = models.PositiveIntegerField(
        default=100, validators=[MinValueValidator(1), MaxValueValidator(100)]
    )
    selected_at = models.DateTimeField(auto_now=True)
    purpose = models.CharField(max_length=40, choices=Usage.choices, default=Usage.RESEARCH)
    rationale = models.TextField()


class MotionAsset(models.Model):
    """A source reference is distinct from a verified or displayable motion payload."""

    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="motions")
    source_id = models.CharField(max_length=240)
    signed_language = models.CharField(max_length=8, default="bfi")
    source_format = models.CharField(max_length=32)
    source_url = models.URLField(max_length=2000, blank=True)
    licence = models.ForeignKey(Licence, on_delete=models.PROTECT)
    metadata = models.JSONField(default=dict)
    document = models.JSONField(null=True)
    local_path = models.TextField(blank=True)
    sha256 = models.CharField(max_length=64, blank=True)
    verification = models.CharField(max_length=32, default="metadata_only")
    is_pilot = models.BooleanField(default=False)
    terms_status = models.CharField(
        max_length=16, choices=Decision.choices, default=Decision.UNKNOWN
    )
    terms_evidence = models.TextField(blank=True)
    terms_reviewer = models.CharField(max_length=240, blank=True)
    terms_verified_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["dataset", "source_id"], name="unique_dataset_motion")
        ]

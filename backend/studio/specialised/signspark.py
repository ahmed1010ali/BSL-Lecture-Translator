"""Fail-closed SignSparK boundary; no guessed language tag or implicit weight download."""

import copy
import hashlib
import json
from collections import OrderedDict

CODE_COMMIT = "916402d0ecd6322fb4a9e5f513229a94a57bf4b6"
CHECKPOINT_REVISION = "b907f25f9bb9f5a0adcaf131a23a155dc471d9a8"
LABEL = "AI-GENERATED SIGNING \u2014 NOT LINGUISTICALLY VALIDATED"
SENTENCES = (
    "Hello. Welcome to today's lecture.",
    "The meeting will start tomorrow.",
    "We need to identify the risks.",
    "The project is over budget.",
    "Please review the project schedule.",
)


class Cancelled(Exception):
    pass


class ControlledExecution:
    """Bounded worker orchestration; callers must authorise before each cache read/run.

    Worker input/output is numeric JSON, never native numpy/pickle/checkpoint files.
    Tests use explicit synthetic callbacks, not a substitute SignSparK model.
    """

    def __init__(self, *, retries=1, cache_size=8):
        if (
            type(retries) is not int
            or not 0 <= retries <= 2
            or type(cache_size) is not int
            or not 1 <= cache_size <= 32
        ):
            raise ValueError("Bounded retries/cache required")
        self.retries, self.cache_size = retries, cache_size
        self.cache = OrderedDict()

    def run(self, request, *, authorise, worker, validate, cancelled=lambda: False):
        authorise()
        if cancelled():
            raise Cancelled("Cancelled before dispatch")
        key = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
        if key in self.cache:
            value = copy.deepcopy(self.cache[key])
            validate(value)
            authorise()
            if cancelled():
                raise Cancelled("Cancelled before cached result")
            self.cache.move_to_end(key)
            return value
        for attempt in range(self.retries + 1):
            authorise()
            if cancelled():
                raise Cancelled("Cancelled before worker attempt")
            try:
                value = worker(copy.deepcopy(request), cancelled)
                break
            except PermissionError:
                raise
            except OSError:
                if attempt == self.retries:
                    raise
        validate(value)  # Invalid output / permission errors are never retried.
        authorise()
        if cancelled():
            raise Cancelled("Cancelled output discarded")
        self.cache[key] = copy.deepcopy(value)
        while len(self.cache) > self.cache_size:
            self.cache.popitem(last=False)
        return value


class SignSparKProvider:
    """Audited feasibility adapter. No inference backend has passed the required gates.

    There is deliberately no override flag, guessed token, synthetic motion fallback,
    model-loader import or automatically enabled execution path.
    """

    name = "signspark"

    @staticmethod
    def readiness():
        return {
            "permissions": {
                "internal_business_feasibility": "unknown",
                "checkpoint_download_and_execution": "unknown",
                "generated_motion_retargeting": "unknown",
                "private_avatar_rendering": "unknown",
                "commercial_deployment_under_published_terms": "prohibited",
            },
            "verified_bsl_model_token": None,
            "checkpoint_loaded": False,
            "text_only_runtime_verified": False,
            "source_fps_verified": None,
            "calibrated_source_rig": None,
            "blockers": [
                "written_internal_business_permission_unresolved",
                "exact_BSL_conditioning_value_not_published_in_audited_code",
                "checkpoint_config_and_text_encoder_compatibility_not_executed",
                "dataset_free_sampler_and_independent_duration_not_verified",
                "source_frame_rate_and_bone_axis_calibration_unverified",
            ],
        }

    def generate_motion(
        self,
        text,
        target_language="bfi",
        duration_hint=None,
        context=None,
        *,
        cancelled=lambda: False,
    ):
        if target_language != "bfi":
            raise ValueError("Only bfi is requested; no ASL or guessed BSL token fallback")
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 4000:
            raise ValueError("Bounded English text required")
        if duration_hint is not None and (
            type(duration_hint) not in (int, float) or not 0 < duration_hint <= 60
        ):
            raise ValueError("Duration hint is seconds, at most sixty; it is not a prediction")
        context = {} if context is None else context
        if (
            not isinstance(context, dict)
            or set(context) - {"previous", "following"}
            or any(not isinstance(v, str) or len(v) > 4000 for v in context.values())
        ):
            raise ValueError("Bounded explicit previous/following context required")
        state = self.readiness()
        return {
            "schema": "signspark-result/1",
            "status": "cancelled" if cancelled() else "blocked",
            "label": LABEL,
            "request": {
                "text": text,
                "target_language": target_language,
                "duration_hint_seconds": duration_hint,
                "context": copy.deepcopy(context),
            },
            "motion": None,
            "frame_rate": None,
            "generated_duration_seconds": None,
            "hand": None,
            "body": None,
            "face": None,
            "language_conditioning": {
                "application_target": "bfi",
                "model_token": None,
                "verified": False,
            },
            "checkpoint_provenance": {
                "repository": "LionelLow/SignSparK",
                "revision": CHECKPOINT_REVISION,
                "code_commit": CODE_COMMIT,
                "downloaded": False,
                "loaded": False,
            },
            "permission_status": state["permissions"],
            "warnings": state["blockers"],
            "linguistic_review_status": "needs_qualified_bsl_review",
            "model_inference_performed": False,
            "animation_eligible": False,
            "learner_distribution_allowed": False,
            "processing_seconds": None,
            "peak_ram_bytes": None,
            "peak_vram_bytes": None,
        }

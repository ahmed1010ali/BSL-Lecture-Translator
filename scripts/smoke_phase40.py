"""Real HTTP/session/CSRF, PostgreSQL and local-model checks. No human BSL claim.

Pipe into the running backend's Python, as documented in README.
Synthetic qualification is source-hash-bound, revoked on exit and never a real credential.
"""

import copy
import hashlib
import http.cookiejar
import json
import os
import secrets
import urllib.error
import urllib.request
import uuid
from datetime import timedelta

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django  # noqa: E402

django.setup()
from django.conf import settings  # noqa: E402
from django.contrib.auth import get_user_model  # noqa: E402
from django.db import connection, transaction  # noqa: E402
from django.utils import timezone  # noqa: E402
from studio.models import (  # noqa: E402
    ReviewerQualification,
    StudioRender,
    TranslationDraft,
)
from studio.storage import atomic_json  # noqa: E402
from studio.translation.engine import generate  # noqa: E402
from studio.translation.retrieval import resources  # noqa: E402
from studio.translation.review import CHECKLIST, initial_revision  # noqa: E402
from studio.translation.schema import validate_document  # noqa: E402

BASE = "http://127.0.0.1:8000/api/studio/"
checks = []


def passed(name):
    checks.append(name)
    print("PASS " + name, flush=True)


class Session:
    def __init__(self):
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
        )
        self.csrf = ""

    def call(self, path, body=None, *, method=None, expected=200, csrf=True):
        headers = {"Content-Type": "application/json"}
        if csrf:
            headers["X-CSRFToken"] = self.csrf
        req = urllib.request.Request(
            BASE + path,
            data=json.dumps(body).encode() if body is not None else None,
            headers=headers,
            method=method,
        )
        try:
            response = self.opener.open(req, timeout=120)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            assert response.code == expected, (path, response.code, expected)
            if path.startswith("translation/"):
                assert response.headers["Cache-Control"] == "private, no-store"
            return json.load(response)

    def login(self, user, password):
        self.csrf = self.call("session/")["csrf_token"]
        data = self.call("login/", {"username": user.username, "password": password})
        self.csrf = data["csrf_token"]
        assert data["authenticated"]


def main():
    suffix = uuid.uuid4().hex[:12]
    users = []
    qualification = None
    try:
        password = secrets.token_urlsafe(32)
        for role in ("owner", "other", "reviewer", "verifier"):
            users.append(
                get_user_model().objects.create_user(
                    username=f"p40-smoke-{role}-{suffix}",
                    password=password,
                    is_staff=role == "verifier",
                )
            )
        owner, other, reviewer, verifier = users
        anonymous, session, stranger, review_session = (Session() for _ in range(4))
        anonymous.call("translation/status/", expected=403)
        session.login(owner, password)
        stranger.login(other, password)
        review_session.login(reviewer, password)
        status = session.call("translation/status/")
        assert status["providers"]["llama_cpp"]["available"]
        assert "qwen2.5-0.5b-phase40" in status["providers"]["llama_cpp"]["models"]
        assert len(status["terminology"]) == 40
        assert status["semantic_embedding_model"] is None
        assert (
            session.call("translation/schema/")["properties"]["target_language"]["const"] == "bfi"
        )
        passed("authenticated real model/status/schema and 40-term registry")
        source = {
            "source_english": "Risk is not zero.",
            "start_ms": None,
            "end_ms": None,
            "previous_context": "We have identified a project risk.",
            "following_context": "Review the risk tomorrow.",
            "speaker": None,
        }
        session.call("translation/drafts/", {"source": source}, csrf=False, expected=403)
        session.call("translation/drafts/", {"source": source, "validated_bsl": True}, expected=400)
        session.call("translation/drafts/", {"lecture_id": "bad-uuid"}, expected=400)
        generated = session.call(
            "translation/drafts/",
            {
                "source": source,
                "provider": "llama_cpp",
                "model": "qwen2.5-0.5b-phase40",
                "mode": "C",
            },
            expected=201,
        )
        doc = validate_document(generated["document"])
        assert doc["source"]["source_english"] == source["source_english"]
        assert doc["source"]["start_ms"] is None
        assert doc["provenance"]["raw_model_output"]
        assert doc["reference_bsl"] is None and not generated["animation_eligible"]
        assert doc["knowledge_sources"]
        ids = {item["entry_id"] for item in doc["dictionary_candidates"]}
        assert set(doc["proposal"]["candidate_sign_ids"]) <= ids
        path = f"translation/drafts/{generated['id']}/"
        stranger.call(path, expected=404)
        session.call(path + "mapping/", expected=403)
        session.call(
            path,
            {"revision": 1, "action": "approve", "notes": "Owner cannot approve"},
            method="PATCH",
            expected=403,
        )
        session.call(path, {"revision": 99, "action": "correct"}, method="PATCH", expected=409)
        session.call(
            path, {"revision": 1, "action": "correct", "source": {}}, method="PATCH", expected=400
        )
        bad = copy.deepcopy(doc["proposal"])
        bad["candidate_sign_ids"] = [2147483647]
        session.call(
            path,
            {"revision": 1, "action": "correct", "proposal": bad},
            method="PATCH",
            expected=403,
        )
        export = session.call(path + "export/json/")
        assert export["id"] == generated["id"] and len(export["history"]) == 1
        stranger.call(path + "export/json/", expected=404)
        passed(
            "real model generation, source preservation, actual IDs, "
            "private export, CSRF/owner guards"
        )

        # A separate synthetic fixture tests mechanics. It supplies no authoritative BSL.
        fixture_doc = generate({"source_english": "Original synthetic review fixture."}, owner)
        fixture_doc["provenance"]["synthetic_fixture"] = True
        fixture = TranslationDraft.objects.create(owner=owner, document=fixture_doc)
        initial_revision(fixture, owner)
        qualification = ReviewerQualification.objects.create(
            user=reviewer,
            evidence="Synthetic integration mechanics only; NO human credentials",
            verified_by=verifier,
            verified_at=timezone.now(),
            expires_at=timezone.now() + timedelta(hours=1),
            active=True,
            synthetic_test_only=True,
            fixture_sha256=hashlib.sha256(
                fixture_doc["source"]["source_english"].encode()
            ).hexdigest(),
        )
        fpath = f"translation/drafts/{fixture.pk}/"
        session.call(
            path,
            {"revision": 1, "action": "assign", "reviewer_id": reviewer.pk},
            method="PATCH",
            expected=403,
        )
        assigned = session.call(
            fpath, {"revision": 1, "action": "assign", "reviewer_id": reviewer.pk}, method="PATCH"
        )
        assert assigned["revision"] == 2
        proposal = copy.deepcopy(fixture_doc["proposal"])
        proposal.update(
            intended_meaning="Synthetic API review test only",
            provisional_gloss_sequence=["SYNTHETIC-REVIEW-FIXTURE"],
            ambiguous_concepts=[],
        )
        renders_before = StudioRender.objects.count()
        approved = review_session.call(
            fpath,
            {
                "revision": 2,
                "action": "approve",
                "proposal": proposal,
                "unsupported_terminology": [],
                "notes": "Synthetic mechanical checklist only; no linguistic validation performed.",
                "checklist": {key: True for key in CHECKLIST},
            },
            method="PATCH",
        )
        assert approved["approval_current"] and approved["revision"] == 3
        assert not approved["animation_eligible"]
        assert not approved["document"]["validated_bsl"]
        assert session.call(fpath + "mapping/", expected=409)["mapping_ready"] is False
        assert StudioRender.objects.count() == renders_before
        qualification.active = False
        qualification.save(update_fields=["active"])
        assert not session.call(fpath)["approval_current"]
        reopened = session.call(
            fpath, {"revision": 3, "action": "correct", "notes": "Reopened fixture"}, method="PATCH"
        )
        assert reopened["effective_review_status"] == "needs_qualified_bsl_review"
        assert len(reopened["history"]) == 4
        passed(
            "independent source-bound synthetic review, history, revocation and no render dispatch"
        )
        assert resources(owner, "Risk is not zero.")
        with transaction.atomic(), connection.cursor() as cursor:
            cursor.execute(
                "SELECT format_type(atttypid, atttypmod) FROM pg_attribute "
                "WHERE attrelid='studio_linguisticresource'::regclass AND attname='embedding'"
            )
            assert cursor.fetchone()[0] == "vector(384)"
            cursor.execute(
                "CREATE TEMP TABLE phase40_vector_probe "
                "(id integer, embedding vector(384)) ON COMMIT DROP"
            )
            a, b = [1.0] + [0.0] * 383, [0.0, 1.0] + [0.0] * 382
            cursor.execute(
                "INSERT INTO phase40_vector_probe VALUES (1,%s::vector),(2,%s::vector)",
                [json.dumps(a), json.dumps(b)],
            )
            cursor.execute(
                "SELECT id, embedding <=> %s::vector AS distance "
                "FROM phase40_vector_probe ORDER BY distance",
                [json.dumps(a)],
            )
            assert cursor.fetchall() == [(1, 0.0), (2, 1.0)]
        passed("PostgreSQL licensed full-text retrieval and real vector(384) round trip/distance")
        atomic_json(
            settings.TRANSLATION_ROOT / "phase40/integration-results.json",
            {
                "checks": checks,
                "passed": len(checks),
                "model_output_valid": doc["model_output_valid"],
                "model_provider_error": doc["provider_error"],
                "synthetic_review_only": True,
                "qualified_human_review_performed": False,
                "semantic_embeddings_generated": False,
                "private_fixture_accounts_disabled_on_exit": True,
            },
        )
    finally:
        if qualification:
            ReviewerQualification.objects.filter(pk=qualification.pk).update(active=False)
        get_user_model().objects.filter(pk__in=[user.pk for user in users]).update(is_active=False)


if __name__ == "__main__":
    main()

"""Normal-speed independent timelines; no synthetic exercise rules or duration fitting."""

from processing.jobs import input_digest

TOP = {
    "schema",
    "lecture_sha256",
    "transcript_sha256",
    "transcript_revision",
    "signing_sha256",
    "revision",
    "segments",
}


def issues(document, track):
    errors = []
    lecture = track.lecture
    if (
        not isinstance(document, dict)
        or set(document) != TOP
        or document.get("schema") != "signing-alignment/1"
    ):
        return [{"code": "invalid_alignment_document"}]
    expected = {
        "lecture_sha256": lecture.source_sha256,
        "transcript_sha256": lecture.transcript_sha256,
        "transcript_revision": lecture.transcript_revision,
        "signing_sha256": track.source_sha256,
    }
    if not lecture.transcript_sha256 or not lecture.transcript_revision:
        errors.append({"code": "original_transcript_snapshot_required"})
    for key, value in expected.items():
        if document[key] != value or (
            key == "transcript_revision" and type(document[key]) is not int
        ):
            errors.append({"code": "changed_binding", "field": key})
    if type(document["revision"]) is not int or document["revision"] < 1:
        errors.append({"code": "invalid_revision"})
    segments = document["segments"]
    if not isinstance(segments, list) or not 1 <= len(segments) <= 2000:
        return errors + [{"code": "bounded_segments_required"}]
    cues = {c["id"]: c for c in lecture.cues}
    referenced, previous_end, previous_source = set(), 0, 0
    for index, item in enumerate(segments):

        def fail(code, index=index):
            errors.append({"index": index, "code": code})

        try:
            if not isinstance(item, dict):
                raise ValueError
            start, end = item["timeline_start_ms"], item["timeline_end_ms"]
            if (
                any(type(x) is not int for x in (start, end))
                or not 0 <= start < end <= lecture.duration_ms
            ):
                raise ValueError
            if start != previous_end:
                fail("overlap_or_unreviewed_gap")
            previous_end = end
            ids = item["cue_ids"]
            if (
                not isinstance(ids, list)
                or len(ids) > 10000
                or any(not isinstance(c, str) or c not in cues for c in ids)
            ):
                raise ValueError
            common = {"kind", "timeline_start_ms", "timeline_end_ms", "cue_ids"}
            if item["kind"] == "non_signing":
                if (
                    set(item) != common | {"reason"}
                    or not isinstance(item["reason"], str)
                    or not item["reason"].strip()
                    or len(item["reason"]) > 2000
                ):
                    raise ValueError
                if ids:
                    fail("non_signing_cannot_cover_spoken_meaning")
                continue
            expected_keys = common | {
                "source_in_ms",
                "source_out_ms",
                "meaning_start_ms",
                "meaning_end_ms",
                "natural_duration_ms",
                "interpretation_offset_ms",
            }
            if item["kind"] != "signing" or set(item) not in (
                expected_keys,
                expected_keys | {"source_gap_reason"},
            ):
                raise ValueError
            referenced.update(ids)
            a, b = item["source_in_ms"], item["source_out_ms"]
            m, n = item["meaning_start_ms"], item["meaning_end_ms"]
            natural, offset = item["natural_duration_ms"], item["interpretation_offset_ms"]
            if any(type(x) is not int for x in (a, b, m, n, natural, offset)):
                raise ValueError
            if (
                not track.duration_ms
                or not 0 <= a < b <= track.duration_ms
                or not 0 <= m < n <= lecture.duration_ms
            ):
                fail("source_or_meaning_bounds")
            if a < previous_source:
                fail("source_intervals_out_of_order_or_repeated")
            if (
                a > previous_source
                and previous_source > 0
                and (
                    not isinstance(item.get("source_gap_reason"), str)
                    or not item["source_gap_reason"].strip()
                    or len(item["source_gap_reason"]) > 2000
                )
            ):
                fail("unexplained_source_gap")
            previous_source = b
            if natural != b - a or natural != end - start or offset < 0 or offset != start - m:
                fail("natural_duration_or_offset_conflict")
            if not ids or any(cues[c]["start_ms"] < m or cues[c]["end_ms"] > n for c in ids):
                fail("meaning_cue_coverage")
        except (KeyError, TypeError, ValueError):
            fail("invalid_segment")
    if previous_end != lecture.duration_ms:
        errors.append({"code": "missing_timeline_coverage"})
    if referenced != set(cues):
        errors.append({"code": "missing_cue_coverage"})
    return errors


def binding(track, revision, segments):
    lecture = track.lecture
    return {
        "schema": "signing-alignment/1",
        "lecture_sha256": lecture.source_sha256,
        "transcript_sha256": lecture.transcript_sha256,
        "transcript_revision": lecture.transcript_revision,
        "signing_sha256": track.source_sha256,
        "revision": revision,
        "segments": segments,
    }


def verify_document(alignment, track):
    if alignment.track_id != track.pk or alignment.revision != track.alignment_revision:
        raise ValueError("Alignment revision changed")
    if input_digest(alignment.document) != alignment.document_sha256 or issues(
        alignment.document, track
    ):
        raise ValueError("Alignment content or source binding changed")

# BSLDict dataset audit — Phase 2

Audit date: **2026-12-06**. This report measures the downloaded release and the PostgreSQL
catalogue. It does not claim translation quality, original-video clearance or a validated
BSL dictionary. The user confirmed there are no existing provider permissions and requested
that uncleared media remain blocked.

## Source and acquisition evidence

- Repository: [gulvarol/bsldict](https://github.com/gulvarol/bsldict), inspected local commit
  `8629693ae210062a7cdb41373123ba2ca4e5d856`; no reference source was modified or installed
  into Django.
- [Official dataset page](https://www.robots.ox.ac.uk/~vgg/research/bsldict/) and
  [dataset-specific licence](https://www.robots.ox.ac.uk/~vgg/research/bsldict/license.txt)
  were retrieved. Unlike the unsuccessful Phase 1 fetch, this audit obtained the terms.
- Actual download mechanism in `bsldict/download_bsldict_metadata.sh`:
  `wget https://www.robots.ox.ac.uk/~vgg/research/bsldict/data/bsldict_v1.pkl`.
- Complete response size: **154,466,982 bytes**. ETag: `"934faa6-5b65ee1bdb95b"`;
  Last-Modified: `Sun, 13 Dec 2020 21:05:14 GMT`.
- Original SHA-256: `3e07487a7d64c2ece8a1cfffdc2ff54dd879bb6db2bb79e4e5e00bb9e9b415dc`.
- Normalized JSON SHA-256: `8b292657f3a9e70222faac3d449d26dd5707123c4268e7bee2fe1f96cb58a25c`.
- Licence-text SHA-256: `67eb931c56769329865b4450090877001b9219fea3419d59658c33ca22cef640`.

These hashes were measured locally, not published signatures. The pinned bytes, TLS source,
HTTP validators, repository revision and saved licence evidence support reproducibility;
they do not independently establish every underlying video's ownership.

The first transfer stopped at 152,000,000 bytes. Restricted conversion rejected the truncated
pickle. A HEAD request established the full size and validators; a range check confirmed the
existing prefix; the remaining bytes were resumed using Range/If-Range. Complete length,
checksum and successful restricted decoding were then verified. The shipped downloader
now refuses incomplete transfers before promoting `.part` files.

Oxford publishes this specific single-file wget download. That direct user-requested
metadata transfer is kept separate from web crawling: the general Oxford robots policy
disallows unlisted crawlers. The application does not crawl Oxford or impersonate an
allowlisted search bot. Media/link checking uses its own declared user agent, robots rules,
explicit public host allowlist and rate controls. No original video collection or model
checkpoint was downloaded.

## Actual format, including documentation discrepancies

The real file is a Python pickle containing `words`, `words_to_id`, `videos` and
`words_normalised`. It is not CSV, SQL or a list of independent sign dictionaries.
`videos` is a columnar dictionary of aligned lists and nested dictionaries. Some values
are NumPy arrays/scalars; I3D and MLP features are **lists** of per-video arrays.

The isolated converter uses Python 3.13.12 / NumPy 2.5.5 and an explicit NumPy reconstruction
allowlist. It rejects arbitrary pickle globals and persistent IDs. The final conversion ran
with networking disabled, a read-only root and source mount, capabilities removed, no new
privileges, a non-root user, and CPU/memory/process limits. Django receives JSON only and
rejects pickle imports. Full feature arrays are removed; only feature dimensions/counts
remain in provenance. Non-finite numeric values become null. The JSON import is hash-pinned
and validates IDs, vocabulary alignment, names, URL forms and numeric media properties.

| Actual field/group | Treatment |
|---|---|
| `words`, `words_to_id`, `words_normalised` | Preserve all source labels, source IDs and normalized labels independently |
| `word`, `word_id`, `name` | Source vocabulary association and stable exemplar filename, with uniqueness/alignment checks |
| `letter_db`, `page_db`, `sign_cnt_db` | Preserve original scrape coordinates; do not replace them with invented sign IDs |
| `sign_text_db`, `sign_text_orig_db`, `sign_link_db` | Preserve raw sign-page labels/relative path; resolve a present path against SignBSL |
| `version_cnt_db`, `video_cnt_in_version_db`, `video_cnt_in_sign_db` | Preserve source markers/indices; do not interpret them as certified regional variant IDs |
| `video_link_db`, `download_method_db`, `youtube_identifier_db` | Preserve raw values; resolve protocol-relative embed references to HTTPS for network checking |
| `source_site_db`, `upload_date_db` | Preserve available source attribution/date; trim display whitespace without discarding raw values |
| `videos_original`, `videos_360h_25fps` | Preserve reported frame counts, dimensions, FPS and durations; store original properties on media assets |
| `alternative_words`, `alternative_ix`, `how_to_db`, `see_also_db`, `similar_items_db`, `categories_db`, `within_this_cat_db` | Preserve raw metadata; no automatic semantic or linguistic validation |
| `bbox`, `bbox_openpose`, `temp_interval` | Preserve existing source annotations; no new motion is extracted |
| `features.i3d`, `features.mlp` | 14,122 arrays each; first vector dimensions 1,024 / 256; removed from application import |
| Signer identity / region | No dedicated fields in the release. Store null; never infer identity from a provider name or a face |

The actual release includes `alternative_ix` and `bbox_openpose`, which the checked-in schema
description does not list. Some `alternative_ix` values exceed the current record count;
they are retained as source annotations, not resolved as current database foreign keys.
Source version markers include zero and range through six. They are not treated as counts
of all variants, and no region or independently verified linguistic identity is invented.

There are **1,077 protocol-relative YouTube embed references**, **12,886 HTTPS references**
and **159 HTTP references**. An early strict URL check rejected the protocol-relative form;
the adapter was corrected to preserve it raw and resolve it explicitly. YouTube embed pages
are references, not MP4 files; no extractor or platform-restriction bypass is implemented.

## Measured catalogue and quality results

| Measurement | Actual result |
|---|---:|
| Source vocabulary labels / imported sign-entry records | **9,283** |
| Labels with remaining video records | **9,261** |
| Source labels without a video record | **22** |
| Source / imported exemplar and media-reference records | **14,122** |
| Distinct source URLs | **14,122** |
| Duplicate source URL records | **0** |
| Duplicate upstream filenames | **0** |
| Distinct normalized English labels | **9,147** |
| Normalized-label collision groups | **134** |
| Labels with multiple exemplars | **2,679** |
| Missing/blank source attribution | **2,451** |
| Missing original page label (`sign_text_orig_db`) | **100** |
| Missing upload date | **1,077** |
| Missing video URL / reported duration | **0 / 0** |
| Records without dedicated signer / region data | **14,122 / 14,122** |
| Total source-reported clip duration | **44,543.14 seconds** |

Exemplar counts per represented label: 6,582 labels have one, 1,495 have two, 622 have three,
315 have four, 134 have five, 65 have six, 29 have seven, 12 have eight, five have nine, and
two have ten. These measure media exemplars, not distinct BSL lexical senses or regional
variants. Normalized collisions are retained; entries are not silently merged by English
spelling. The 22 labels without media are real vocabulary-list entries, not generated signs.

Source URL hosts: media.signbsl.com **12,886**; www.youtube-nocookie.com **1,077**;
www.ssc.education.ed.ac.uk **159**. The original source-attribution strings remain attached
to each exemplar. Blank attribution is not filled using guesses about a URL host or signer.

## Pilot, reachability and file verification

The deterministic pilot contains **100 real metadata labels** with **100 selected media
references**, one per label. It is a **metadata-only pilot**, as authorised after the rights
clarification. No video is copied into the application, repository or Git history.

Ten selected public references were HEAD-checked with the declared audit user agent and a
minimum two-second request interval after consulting the host's robots policy:

| Scope | Measured result |
|---|---:|
| Selected references checked with HEAD | **10** |
| Reachable media-header responses in that sample | **10** |
| Broken URLs (404/410) in that sample | **0** |
| Unchecked references in the full release | **14,112** |
| Pilot original media affirmatively permitted for research | **0** |
| Rights-gated pilot downloads denied before file retrieval | **100** |
| Downloaded/verified original video files | **0 / 0** |
| Byte-level video duplicates | **Not measured — no videos downloaded** |

There is no claim that every collection URL works or that zero collection-wide links are
broken. HTTP 401/403, 429, robots denials, network errors and unchecked URLs remain separate
from 404/410. HEAD reachability is not full-file validation or a licence decision. General
checks stop on rate limiting; Retry-After cooldowns persist to private storage between runs.

The media module requires affirmative collection/item permissions and pilot membership
before contacting a video URL. It supports validator-bound resume, size/length/hash checks,
HTML rejection, private-host/redirect restrictions, duplicate hashes and FFprobe verification.
FFprobe is required before an authorised video download; it is not currently installed in
the backend, and no live video-validation success is claimed. Positive file/cache scenarios
use explicitly synthetic unit fixtures; the production catalogue still has zero verified files.

## Licence decisions and risks

The Oxford licence covers the data it supplies: URLs, categories, features and metadata,
under CC BY 4.0. Its page also retains original owners' video copyright. SignBSL's
[current access guidance](https://www.signbsl.com/about) asks accessibility/AI projects to
discuss video-data use because sources differ. Retaining copyright is compatible with a
CC licence; it does not itself prohibit use. However, this audit has no source-specific
evidence that clears all rights in the linked video files. Those operational permissions
remain unknown, not falsely labelled prohibited or allowed.

| Use | Published metadata only | Original video |
|---|---|---|
| Research | Allowed, CC attribution conditions | Unknown / blocked |
| Educational | Allowed, CC attribution conditions | Unknown / blocked |
| Commercial | Allowed, CC attribution conditions | Unknown / blocked |
| Original video redistribution | Unknown / outside metadata grant | Unknown / blocked |
| Motion extraction | Unknown / outside metadata grant | Unknown / blocked |
| Model training | Allowed for metadata copyright scope only | Unknown / blocked |
| Generated derivative assets | Allowed for metadata derivatives only | Unknown / blocked |
| Production deployment | Allowed for metadata use only | Unknown / blocked |

The unknown-media database record is a rights placeholder, not an invented licence grant.
No source explicitly prohibiting a use was found in the inspected dataset terms; the registry
supports prohibited decisions and tests them, but does not fabricate them. Allowed metadata
rights do not transfer to original video, motion, avatar likenesses or sign-language quality.
CC BY does not establish privacy/performer consent or rights the licensor cannot grant.

Attribution retained in the API/page and registry: L. Momeni, G. Varol, S. Albanie, T. Afouras
and A. Zisserman, *Watch, read and lookup: learning to spot signs from multiple supervisors*,
ACCV 2020; Oxford VGG BSLDict v1, CC BY 4.0. Conversion changes are recorded explicitly.

## Implementation and acceptance evidence

- Django models: dataset, licence, eight scoped permissions, sign entry, source exemplar,
  media asset and pilot selection. Unknown/prohibited/absent/unreviewed permissions deny use.
- Real import ran through Celery into PostgreSQL; batches commit their cursor atomically.
  Re-running imports is idempotent and resumes from the last committed batch. Changed
  version checksums are rejected rather than overwriting provenance.
- `/datasets` displays actual database counts; `GET /api/catalogue/datasets/` is a read-only
  aggregate endpoint. It returns an empty list before ingestion, not fabricated fixtures.
  Private file paths, original binaries and import/permission-editing APIs are not exposed.
- Automated tests cover schema errors, immutable hashes, interrupted import/download resume,
  duplicates, scope and permission denials, robots/private hosts, rate limits, file-validation
  failures and UI empty/error/unknown states. Restricted converter tests reject malicious
  globals and exercise NumPy column conversion separately from Django.
- See DEVELOPMENT_STATUS.md for the final executed test counts and receipts. Machine-readable
  source/schema evidence is in provenance/bsldict-source.json; database audit results are in
  provenance/bsldict-audit.json. Raw metadata and local logs remain ignored under datasets/
  and artifacts/.

Metadata inspection, PostgreSQL import, provenance, licence gates, measured reporting and
the metadata pilot are implemented. **Original-media pilot verification remains conditional
on provider clearance and the validation toolchain; it has not been passed off as complete.**
No translation, motion extraction, model training or avatar work has been started.

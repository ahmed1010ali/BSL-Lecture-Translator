# BSL data acquisition report

2026-12-09. **Annotation-only acquisition completed; human video/motion acquisition did
not proceed.** The commercial training gate remains closed. No cleared 20-100-pair BSL
media pilot exists. The 2-GiB new-media budget was respected: **0 bytes of new media**.

## Actual acquired payload

Downloaded the public English annotation archives from Zenodo record 8159071 v1.1,
following its CC BY 4.0 record. Copyright scope is kept separate from Parliament videos.
Attribution: Euan McGill and Horacio Saggion, Universitat Pompeu Fabra, BSL-Hansard (2023),
DOI 10.5281/zenodo.8159071. Analysis changes are recorded; raw ZIP bytes remain immutable.

| Actual URL suffix under `https://zenodo.org/records/8159071/files/` | Bytes | Complete request elapsed | SHA-256 |
| --- | ---: | ---: | --- |
| `aligned-subtitle.zip?download=1` | 2,876,863 | 2.884683 s | `b0f357a22365ad8e2ac4e5aeb131d75190e69626afe8c959a4440f8454a1326f` |
| `aligned-tsv.zip?download=1` | 2,570,902 | 2.220995 s | `38e3cd7f46ba5db9c497cd660503db043791636c8fbd291abe0415ce1c3bd508` |
| `transcript.zip?download=1` | 2,011,957 | 2.234033 s | `89e4eb46f66c2e398d2952f8380fa0eac49203777c49088a09ba0ab3eb1e7522` |

Archive total **7,459,722 bytes**, plus the separately recorded 7,565-byte release README.
Times include request/transfer overhead; they are not sustained bandwidth benchmarks.
Full URLs, retrieval UTC times, SHA-256, response bytes and failures are in
`artifacts/translation/phase51/source-receipt.json`. Local hashes also match all three
publisher MD5 values and listed sizes. All ZIP members passed CRC reading without unsafe
path extraction. No PAR archive was needed.

Each archive contains **669 regular annotation files**, **2,007 files total**, with the
same 669 recording stems. Raw archives remain under `artifacts/translation/phase51/evidence/`.
A separate ignored sample at
`datasets/open-bsl/phase51/annotations/hansard-text-only-pilot.json` contains **20 English
cue records from four source files** with original member hashes/times. They explicitly
have no signing intervals, motion or validated BSL pairs. This is a metadata pilot, not
a training sample. No source was uploaded externally.

## Why no video pilot

Hansard's smallest listed video archive, `2022-12-videos.zip`, is **2,838,620,934 bytes
(approximately 2.64 GiB)** before extraction, above the complete 2-GiB initial media budget.
Other archives are larger. We did not start a large transfer, assume a ZIP preview grants
member-level delivery or exceed the cap. A legitimate next route is a publisher-provided
20-100-clip subset, with exact rights and matching annotations cleared first. No archive
range trick, protected endpoint or streaming extraction was used.

Corpus's three new public lexical metadata responses expose no media links and retain
unavailable delivery. Existing file-specific licence/participant and acceptance gates were
preserved. SignVerse/SignSparK remain NC/restricted for this commercial context; BANZ-FS is
NC-SA and its BSL-only membership is unverified. No screen recordings of Signapse, Signa
or HandTalk were used. Independently open lexical/RF sources were considered, but do not
supply a suitable cleared visual paired pilot. [Inventory and rights](OPEN_BSL_DATASET_INVENTORY.md).

## Bounded failures and safeguards

Public metadata/documents were limited to 8 MB per response, with explicit URLs and paced
requests. Parliament's local GETs returned 403: relevant official text was read through the
web reader and the limitation recorded; no download headers or identity were changed to
bypass it. ECHO/UHH file requests failed TLS validation; no certificate checking was disabled.
UHH separately announces network/VPN-only storage. OpenReview challenge/403 was not bypassed.
Initial guesses of `main` for BANZ-FS returned 404/422; the actual public `master` commit
was identified and its pinned documents inspected. Failed guessed SignBank/SignON paths
are not whole-resource unavailability findings.

An audit helper initially classified octet-stream ZIPs as text; their unchanged original
bytes were identified by ZIP signature, renamed, checked against publisher checksums and
CRC-tested. Its generated text previews were removed. No dataset or application bytes
were repaired or rewritten. Full measured acquisition and verification summary:
`annotation-analysis.json`, `annotation-member-hashes.json`, `acceptance-receipt.json`.

Reproduction (project root; no application services needed):

```powershell
.venv/Scripts/python.exe artifacts/translation/phase51/analyse_annotations.py
.venv/Scripts/python.exe artifacts/translation/phase51/build_inventory.py
```

These local helpers inspect the saved evidence and do not fetch media, run an ML model or
grant permissions. For a fresh audit, review the explicit source JSON lists before running
`capture_public.py PATH_TO_LIST`; use a new phase/evidence directory rather than replacing
earlier snapshots. Do not run a broad model/dataset downloader.

# First real motion extraction results — Phase 5.3

2026-12-10. **BLOCKED: no documented operator processing review.** The user confirmed this
condition and instructed that extraction remain pending. Five real CC BY 4.0 BSL number
recordings were acquired and decoded; no MediaPipe invocation or human-motion output exists.

## Actual source-video validation

| English concept label | Bytes | Duration (s) | Decoded frames | PTS endpoint fps |
| --- | ---: | ---: | ---: | ---: |
| 1 | 675,314 | 1.833 | 54 | 29.4444 |
| 2 | 765,632 | 2.100 | 62 | 29.5114 |
| 3 | 816,707 | 2.233 | 66 | 29.5455 |
| 12 | 858,337 | 2.300 | 68 | 29.5545 |
| 19 | 780,734 | 2.100 | 62 | 29.5114 |
| Total | 3,896,724 | 10.566 | 312 | Not pooled as detector throughput |

Five complete decodes passed, with empty FFmpeg error output; all files are 1280x720,
silent, nominal 30 fps. Published SHA-1/size and local SHA-256 verified. Source-frame
timestamps are retained separately, including the actual 33-66 ms intervals. Container
duration includes neutral portions and must not be used as a verified signing interval.

Original-frame strips show a single visible signer, face and active hand. Resting hands
approach the lower crop; moving fingers show blur, particularly in the dynamic number
examples. No anatomical hand identity, signer identity, mirroring, temporal completeness
or linguistic correctness is certified by these static observations. Full temporal scene
and multiple-person detection were not run. See the private
[original review gallery](artifacts/translation/phase53/review.html).

## Detector and motion measurements

| Requested measurement/output | Actual result |
| --- | --- |
| Authorised detector runs / extracted clips / motion frames | 0 / 0 / 0 |
| Extraction wall time, detector FPS, CPU utilisation, peak RSS | Unmeasured; null |
| Left/right hand and facial coverage | Unmeasured; null |
| Confidence values / missing-observation masks | No detections; null |
| Tracking interruptions / temporal discontinuities | Unmeasured; null |
| Raw/processed motion storage | No motion files created |
| Landmark overlay / motion skeleton / avatar preview | Not generated |
| Anatomical accuracy / independent BSL semantic review | Not evaluated |
| Approximate sentence alignment / verified English-BSL pairs | 0 / 0 |

Decoded source frames are not motion frames. FFmpeg validation time is not detector
throughput. The PTS intervals above are source-video observations, not tracking failures.
No zero-valued coverage or invented joints substitute for absent inference.

The real OSF CSV contributes 234 lexical annotation rows, **no acquired OSF video or
motion**, and no verified sentence pairs. Its handshape/location/movement fields compare
BSL and DGS categories rather than specify finger joints or trajectories.

## Ready inputs and existing execution boundary

Originals: `datasets/open-bsl/phase53/originals/`. Pending file-specific review records:
`datasets/open-bsl/phase53/rights/`. Source hashes, labels, properties and null motion fields:
[source and motion manifest](BSL_SOURCE_AND_MOTION_MANIFEST.json).

After an actual supported operator review, reuse `import_permission_review` and
`review_capture` to bind the exact source and owner. The web intake accepts MP4: preserve
each immutable WebM and, if authorised, create a separately hashed faithful MP4 derivative
with explicit lineage, original PTS and duration checks. Do not rename a WebM as MP4.
Use the existing pinned CPU capture provider, keep raw and filtered observations separate,
measure actual missingness and create authorised overlays. The current 60-second limit is
sufficient for these complete takes; no meaning needs truncation.

Training, linguistic approval and commercial outputs remain separately gated. No model
training, additional ML stack, avatar change or source-specific exception was introduced.

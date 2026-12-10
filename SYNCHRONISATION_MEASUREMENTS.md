# Actual synchronisation measurements - Phase 4.4

2026-12-08. Original technical media only; **NOT BSL**. All 4,500 frames in the six final selected
outputs were decoded to RGB and inspected programmatically. Thirty-six original decoded PNGs
and six contact sheets were produced; final contact sheets were opened directly at start,
middle, end and both sides of chunk boundaries. Browser playback was not inspected.

## Measurement method

The project-authored inputs contain visible frame numbers/timestamps and independent binary
frame markers: 12 frame-number bits plus a fixed 0xA signature, on a black strip. A magenta
border identifies the actual source rectangle after scaling/letterboxing. The decoder samples
marker **pixels in the output**, verifies the signature and converts the observed source frame
number using the measured 24-fps input timebase. Invalid/unreadable markers fail the check;
expected source timestamps are never substituted for observations.

Each CSV row contains output frame/presentation time, independently observed lecture content
time, expected secondary time, observed secondary time, absolute error and expected visibility.
Expected secondary time uses the lecture/output presentation clock L and the reviewed mapping:
`source_in + L - timeline_start`. It is compared with the actual secondary counter. Source cue
times are unchanged. A frame-aware tolerance was set to one input plus one output frame:
83.333333 ms for 24-to-24, 75 ms for 24-to-30. These are sampling bounds, not linguistic tolerances.

| Case | Frames | Max presentation-clock error ms | Max around 10/20-s chunk boundaries ms | Selected source frames absent | Repeated secondary frame observations |
|---|---:|---:|---:|---:|---:|
| A continuous PiP | 720 | 0 | 0 | 0 | 0 |
| B side-by-side/captions | 720 | 0 | 0 | 0 | 0 |
| C variable durations | 720 | 0 | 0 | 0 | 0 |
| D two-second offset | 720 | 0 | 0 | 0 | 0 |
| F cancellation/resume | 720 | 0 | 0 | 0 | 0 |
| H landscape 24-to-30 | 900 | 25 | 8.333333 | 0 | 180 |

The 180 repeats in H are the measured 24-to-30 sampling expansion, not a loop to fill an English
cue. Its primary lecture counter also repeats 180 times. Zero errors at 24 fps mean equality
at the counter's 41.666667-ms resolution, not proven continuous-time/subframe accuracy.

Examples from actual decoded CSV rows:

| Case / output frame | Output presentation ms | Observed lecture content ms | Expected secondary ms | Observed secondary ms | Absolute error ms |
|---|---:|---:|---:|---:|---:|
| A / 240 | 10000 | 10000 | 10000 | 10000 | 0 |
| C / 360 | 15000 | 15000 | 17000 | 17000 | 0 |
| D / 360 | 15000 | 15000 | 13000 | 13000 | 0 |
| H / 2 | 66.666667 | 41.666667 | 66.666667 | 41.666667 | 25 |

H's last example illustrates a common frame hold during resampling: both input content counters
show 41.666667 ms while the output presentation clock is 66.666667 ms. A separate diagnostic
compares the two **observed** content counters using the same segment offset. Maximum relative
content error is 0 at counter resolution in all cases (floating-point epsilon below 4e-12 ms in
C/D). This is distinct from the reported 25-ms presentation-clock quantisation bound. The raw
rows and `relative-source-clock-diagnostics.json` preserve both interpretations.

## Natural durations, visibility, audio and aspect

C selects source 2-9 s, 9-19 s and 19-30 s, places their natural 7/10/11-second durations at
lecture 0-7/7-17/17-28 s, then explicitly hides the window for 28-30 s. D explicitly hides it
for 0-2 s, then plays source 0-28 s at lecture 2-30 s. The unselected source lead-in/tail is a
declared fixture window, not dropped output frames or omitted BSL meaning. Neither fixture is a
translation. All expected-visible secondary counters were readable; no counter appeared during
the explicitly hidden intervals. Missing coverage and silence/meaning substitution are rejected
by the separate alignment validator.

All selected output durations are 30,000 ms. Every output passed full FFmpeg decoding, original
AAC payload equality and 0-ms observed audio start/duration difference. Secondary source audio
was muted. Duration equality alone was not used to establish synchronisation.

Actual observed border ratios for portrait sources were 0.560606 (A/C/D), 0.562264 (B) and
0.562745 (F), versus source 0.5625. H's observed border ratio was 1.786047 versus 1.777778;
its thresholded magenta border is 384x215 pixels inside a 384x216 window. Rounding and chroma
edge detection account for these pixel-scale bounds; all satisfy the declared three-pixel border
tolerance. FFmpeg preserves the full source with scale-to-fit/padding and square pixels, never
a body crop. All source borders were inspected. These geometry checks do not validate human
hand visibility, expression or linguistic content, which still require real-source review.

## Rejected initial measurement

Initial C placed the portrait window over the primary lecture marker: **672 lecture counter
reads were unavailable**. Its measurement failed even though secondary counter reads were valid.
No zero-error pass was fabricated. The initial MP4/screens/CSV/log remain under
`outputs/C-variable-initial-marker-occluded/` and `measurements-initial.*`. Corrected placement
and a protected marker region made both clocks readable. Initial caption proximity in B was
also preserved; a caption-safe guard and revised export keep captions below the full video.

Canonical data: `artifacts/studio/phase44/measurements.json`, each selected
`outputs/*/frame-measurements.csv`, `measurement-summary.json`, `alignment.json`, `metrics.json`
and the local review gallery. Re-run `phase44_measure.py` in the existing media worker to decode
the actual files again; README gives the commands. No inference, two-hour render or BSL score
is part of these measurements.

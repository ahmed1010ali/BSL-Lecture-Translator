# Motion extraction benchmark

2026-12-09. **Not executed on human BSL data: 0 permitted acquired media/motion samples.**
There are no measured pose-processing FPS, CPU utilisation, memory peak, coverage,
confidence, discontinuities, storage expansion or tracking failures in this phase.
These fields are null in `artifacts/translation/phase51/experiment-status.json`, not zero
performance or a successful benchmark. No synthetic recording was substituted.

## Existing components and decision

Reuse the isolated MediaPipe capture pipeline, installed task assets and raw/filtered
separation. Its body/hands/face output contract is described in
[the quality report](BSL_TRAINING_DATA_QUALITY_REPORT.md). The existing capture container is
configured for **8 CPUs / 4 GiB RAM** and remains stopped. The Django environment has no
Torch/MediaPipe/NumPy installed; no dependency was added there or elsewhere for this audit.

DWPose provides whole-body 2D channels, potentially useful on difficult broadcast footage,
but source code Apache-2.0 does not establish every detector/checkpoint/source-image right
or practical speed on the GTX 660. OpenPose's current software licence limits the free
grant to noncommercial use; it is not a free commercial replacement. No heavy estimator
was installed or benchmark claim made. Official licence snapshots are saved under
`evidence/`. [DWPose source](https://github.com/IDEA-Research/DWPose),
[OpenPose licence](https://github.com/CMU-Perceptual-Computing-Lab/openpose/blob/master/LICENSE).

## Controlled benchmark after a cleared pilot exists

Choose 3-5 representative original 5-15-second sequences across multiple permitted signers
and conditions. First FFprobe and fully decode each file, inspect actual PTS and hand/face
visibility, then run the current provider once, sequentially, with pinned detector/model
hashes. Measure source frames, analysed frames, wall/process CPU time, peak RSS, output bytes
and per-channel missing observations. Report FPS as analysed frames / elapsed seconds,
normalised CPU utilisation with core count, warm-up separately and resource limits.

Save untouched raw detections before filtering. Record both-hand confidence separately,
handedness flips, face absence, occlusions, temporal gaps and candidate persistent-tracking
errors. Inspect overlays on the actual authorised frames without identity recognition.
Without ground truth, report coverage/consistency, not anatomical accuracy. If duration
exceeds the existing capture limit, choose reviewed independent semantic intervals or
design a separately reviewed streaming adapter; never fabricate or speed up motion.

Only compare a second estimator if the first actual pilot shows a material defect and the
second estimator's code/weight/data licence and resource envelope are established.
No extraction or training is queued automatically when permission is missing.

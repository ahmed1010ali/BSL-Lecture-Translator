# Hand tracking and articulation report

Human acceptance: **pending an authorised recording**. Analytical fixtures exercise the mapping and renderer; a separate detector probe uses an existing licensed CG avatar video. Neither is a human tracking benchmark.

## Implemented observations and mapping

MediaPipe Hand Landmarker produces 21 image/world points and handedness classification when a hand is detected. Its world origin differs from Pose world origin. Each hand is associated to the nearest observed body wrist in the unmirrored source; classifier label/score and all raw detections are retained. An ambiguous duplicate association is removed from the assigned channel and warned, rather than assigning two detections to one anatomical hand silently. Classification score is not presented as per-landmark confidence: the latter is unknown when the SDK does not supply it.

The target's thirty phalanges retain their measured local hinge axes and limits. Independent MCP curl, interphalange flexion, bounded spread, palm basis, wrist swing/twist and approximate thumb opposition are mapped. A calibrated neutral offset is preserved. Joint-limit actions are measured. Source and target finger lengths/skin geometry differ; matching joint angles does not guarantee fingertip contact.

## Detection and quality warnings

Diagnostics report missing hands/points, low confidence, body/hand wrist disagreement, possible temporal assignment swaps, hand bone-length variation, non-adjacent segment proximity, thumb/index contact candidates and body/face proximity proxies. They distinguish possible failure from confirmed identity swaps. Contact may be intentional: no algorithm automatically pushes fingers or hands apart. Body/face comparisons anchor hand-local points to the corresponding body wrist before comparing positions. Segment/ellipsoid/sphere proxies are not skin, face or cloth collision guarantees.

## Actual CG detector measurements

Input: the project's existing ten-second 1080p/24fps upper-body MakeHuman calibration video, not a human recording. Actual SDK output: **240 samples** across 9,958 ms.

| Channel | Observed / possible landmarks | Missing-channel frames |
|---|---|---|
| Body | 7,920 / 7,920 | 0 |
| Anatomical left hand | 4,935 / 5,040 | 5 |
| Anatomical right hand | 4,872 / 5,040 | 8 |
| Face | 0 / 114,720 | 240 |

This is availability of SDK estimates, not visibility verification or accuracy; low-confidence/out-of-frame estimates can still be present in raw results. Compared with the actual Blender wrist projection in the same CG source, 480 image-space wrist samples have mean error **16.2476 pixels**, maximum **38.1401 pixels** at 1920x1080. This measures only the selected CG reference; it is not a human motion/handshape accuracy percentage. Possible identity disagreement and varying hand bone lengths were flagged for review. Receipt: `artifacts/studio/phase32/cg-probe/result.json`; raw observations are retained separately.

The original blank runtime test returned zero body/hand/face observations over 48 samples. The real HTTP/worker test retained those observations under `needs_review` and did not create an avatar. Actual human occlusion, intentional two-hand interactions, thumb contact and reconstructed finger accuracy remain untested.

## Remaining hand limits

Actual nonempty observations from that licensed CG clip were replayed through filters,
constraints and Blender GLB export. Raw/filtered mean wrist target-fit errors were 1.139/0.485 mm,
with maximum errors 38.410/24.671 mm. These compare software IK results to fitted targets,
not to human hand or fingertip ground truth. Five angular-speed warnings remain after filtering;
see `artifacts/studio/phase32/cg-retarget/quality-benchmark.json` and the benchmark report.
The actual synthetic hand close-up and its inspected PNG demonstrate articulation and palm
orientation, but do not verify exact fingertip contact or two-hand collision accuracy.

The estimator is monocular and cannot recover hidden joints reliably. Palm orientation can become degenerate during occlusion; proximity is not proof of collision. Thumb opposition, metacarpal motion, hyperextension and skin contact are simplified. Long missing-hand gaps require review; short interpolation can still distort a fast motion. Inspect raw and filtered previews at low speed and the actual original frames. No sign handshape, meaning or BSL intelligibility has been validated.

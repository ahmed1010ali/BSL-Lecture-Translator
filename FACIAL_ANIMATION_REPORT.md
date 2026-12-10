# Facial capture and actual avatar support

The approved MakeHuman source has six authored facial controls. They are actual shape keys retained in generated GLBs, not labels for nonexistent rig features. Source avatar inspection is recorded in `artifacts/studio/phase32/avatar-inspection.json`.

| Source information | Target support | Limit |
|---|---|---|
| `browInnerUp` / `browOuterUpLeft` | `brow_left` | Approximate summed/clamped raise; no separately rigged inner/outer brow |
| `browInnerUp` / `browOuterUpRight` | `brow_right` | Same limitation |
| `eyeBlinkLeft` / `eyeBlinkRight` | `blink_left` / `blink_right` | Closing and return to neutral opening; no extra wide-eye morph |
| `jawOpen` | `jaw_open` | Approximate existing jaw/mouth opening target |
| `mouthSmileLeft` / `mouthSmileRight` | `smile` | Averaged bilateral smile; separate asymmetry unavailable |
| Eye/chin face-plane orientation | Head/neck bones | Calibrated monocular proxy, bounded to 45 degrees, not metric head-pose ground truth |
| SDK facial transformation matrix | Raw inspection/provenance | Retained; a new unverified matrix convention is not treated as calibrated rig rotation |

Unsupported controls include individual lip shaping/phonemes, lip roll, purse/pucker, asymmetric mouth corners, cheek inflation, tongue, independently animated eyes/gaze and wide-eye expressions beyond the neutral opening. No fake slider claims these features. Mouth opening and jaw opening share the existing supported target; they are not counted as two independent controls.

All three actual detector models loaded and ran locally. **No face was detected in either the blank probe or the 240-frame CG probe.** Therefore real facial inference, head tracking and expression fidelity on a person remain unverified. The synthetic eleven-case fixture supplies explicitly generated coefficients to exercise the six target controls; this tests rig plumbing/animation only. It does not establish that a human facial capture is correct.

Ordinary expression tracking is not linguistic BSL non-manual-marker analysis. No grammar, mouthing, affect, facial timing, gaze/spatial reference or meaning is automatically approved. An authorised human recording and qualified BSL/Deaf review are still required for the relevant acceptance gates.

The final thirty-second 1080p/24fps synthetic face video passed full decoding and hash
verification. Its frame at 25.917 seconds was directly inspected at the generated expression
peak. The result exercises the supported authored controls on the preserved character; it
provides no evidence of actual detected human facial expressions. See the
[local gallery](artifacts/studio/phase32/review.html) for the video and PNG.

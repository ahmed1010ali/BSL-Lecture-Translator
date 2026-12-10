# Wrist-position measurement audit — Phase 4.0

Read the actual source/target measurement code, archived JSON and the approved native Blender
file. A read-only Blender process verified the rig transforms/units and recalculated the existing
CG wrist discrepancies. No render, avatar save or stable motion-setting change was performed.
Receipt: `artifacts/translation/phase40/wrist-measurement-audit.json`.

## Coordinates, units and scaling

`research/phase31/animate_avatar.py` records source `pose.bone.head` wrist positions in **armature object
space**, not camera pixels. Phase 3.3's instrumented `render_capture.py` records target FK bone
heads in the same basis. The selected native `EducatorRig` has the identity `matrix_world`, object
scale `(1,1,1)`, METRIC scene units with `scale_length=1`, and recorded height **1.726094674 m**.
Consequently those object-space position distances equal world-space distances in metres for
this exact native file. A future scaled/non-identity rig requires explicit transform handling.

The SHA-256 is unchanged:
`e6efa0de2ae91b9539489583b39cc83e4d0431fd99da10b5fd4f06ac1a2bbe1e`.
Source and reconstruction use the same approved skeleton/rest geometry; there is no distinct
source-versus-target rest offset to subtract from these final FK reference comparisons.

Capture converts MediaPipe camera coordinates `(x,y,z)` into Blender `(x,z,-y)`, a proper axis
rotation. Body-world landmarks originate at the hips; hand-world landmarks have their separate
local origin. The existing retargeter recentres body positions at the shoulder midpoint and scales
them by target native shoulder span / median source span from the first 24 valid calibration
frames. This is estimated monocular reconstruction/calibration, not recovery of camera-independent
ground-truth human metric pose. The reference is used for evaluation, never injected into capture.
For the archived baseline/candidate, actual source/target shoulder spans are 0.346555/0.370515 m,
giving a scale of 1.069137. The audit also verified matching source/target frame timestamps.

## Recalculated reference displacements

For each of 240 visible CG frames at 24 fps, take the Euclidean norm between the final reconstructed
hand-bone head and the original same-native wrist head, for each side: 480 samples per branch.
The extra final hold sample is excluded. Earlier replay instrumentation had verified zero
quaternion difference between instrumented and actually rendered target poses.

| Archived branch | Mean wrist displacement | Maximum | Samples |
|---|---:|---:|---:|
| Stable baseline | 98.0077 mm | 213.7066 mm | 480 |
| Experimental “improved” settings | 99.5927 mm | 213.7066 mm | 480 |
| Holistic alternative | 114.0425 mm | 199.9611 mm | 480 |

These are genuine same-rig CG spatial discrepancies, including the capture/calibration/retargeting
chain. They do not measure human signing fidelity, handshape correctness or language quality.
The much smaller IK **target-fit** errors (approximately 0.485/0.692/3.799 mm) compare a reconstructed
wrist to its estimated solver target, not to the original source. They cannot replace reference
accuracy. Existing finger errors compare joint heads; fingertip/surface ground truth is unavailable.

The experimental filter removed five speed warnings but increased mean CG wrist error by about
1.585 mm. This audit found no units or rest-offset correction that reverses that conclusion.
The stable baseline remains unchanged. Human motion, fingertip contact, facial fidelity and
linguistic acceptance remain pending; none is inferred from zero velocity warnings.

Reproduce the read-only audit using the already built isolated capture image:

```powershell
docker compose --profile capture run --rm --no-deps `
  --volume "${PWD}\research\translation:/translation-tools:ro" `
  --volume "${PWD}\artifacts\translation:/data/translation" `
  capture_worker /opt/blender/blender --background --disable-autoexec `
  /data/studio/phase31/avatar/educator-source.blend --python-exit-code 1 `
  --python /translation-tools/wrist_audit.py
```

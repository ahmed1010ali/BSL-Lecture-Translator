# Avatar and motion diagnosis

## Inspected baseline

`research/studio/render_avatar.py`, `backend/studio/rig.py`, actual previous `rig-manifest.json`, GLB and source manifest were inspected. The Quaternius character was intentionally a stylised superhero, with exaggerated muscles and shorts; a renderer cannot fix the original clothing/proportion choice. Its 65-bone hierarchy was not itself proof of corrupt rigging. Source has no authored facial morph set; prior project blink translated eye vertices, rather than deforming anatomical eyelids.

Legacy target construction added small offsets to the extended-arm rest wrists. Consequently playback retained the authored wide arm posture. Per-hand pole offsets and shared local-X finger bends were not model-independent anatomical calibration. Body-bounds framing included hips/thighs and did not measure fingertip safety. Arbitrary quaternion smoothing could not solve those target/rest-pose design errors. No claim is made that every old transform was wrong.

## Implemented correction

The 53-bone MakeHuman rig is preserved in its authored bind pose; calibrated idle is a distinct animation pose. A configurable canonical-to-source map binds 42 required upper-body/finger joints. Actual rest-global and rest-local matrices, lengths and parent names are exported. Coordinates are metres, right-handed Z-up in Blender; glTF exporter performs Y-up conversion. Python public quaternion math uses XYZW; Blender uses its native quaternion API; glTF exports XYZW.

Analytic two-bone IK uses measured arm lengths and rest vectors, a stable body-relative elbow pole, and target radius clamping corresponding to 12-140 degree elbow flexion. Desired world/pose rotations are converted through Blender POSE-to-LOCAL matrices. Bone scales remain one; the solver does not stretch limbs. Wrist swing and twist are bounded at 65 degrees. The initial palm-across axes contained a longitudinal component (left index local Y approximately -0.372), which introduced axial twisting during flexion. Active finger hinges now project perpendicular to each bone's local Y shaft. The original 0.07-radian relaxed neutral is preserved explicitly, and flexion is applied as a quaternion delta around the corrected hinge. Non-thumb limits are 1.45 radians for the first/third joints and 1.75 for the second; thumb limits are 1.10/1.25/1.25. These are conservative configured technical bounds, not a clinical hand model. Thumb opposition uses a separate axis derived from actual thumb/index rest geometry, rather than only rolling around the thumb shaft. Neck/head and genuine authored facial targets have independent channels.

Original synthetic target curves use bounded amplitudes and quintic approach/return envelopes. Combined sections ease through the same relaxed neutral. Samples are linearly interpolated with no Bezier overshoot; frame detail is retained. Temporal samples, source targets, actual joint positions, elbow/shoulder measurements, clamp actions, quaternion norms and projected wrist/fingertip points are saved per frame. Each animation includes a closing neutral key for looping. These are technical exercises, not a BSL vocabulary or inferred translation.

## Limits

Collision checks are conservative wrist-to-wrist distance and torso-ellipsoid proxies; they are not mesh collision detection. Shoulder twist, cloth collisions, eyelash contact, thumb skin folds and exact anatomical hand limits require human review. Solving feasible IK and staying in frame do not establish linguistic or clinical anatomical validity. The current wrist orientation interpolates between neutral and elevated technical poses; it does not retarget arbitrary recorded wrist frames. No human motion ingestion engine is claimed validated.


## Actual visual iterations and measured fixes

The first generated MakeHuman neutral PNG was inspected directly. Its skin was washed out because the source game-engine material could include emission and did not provide a reliable exportable PBR texture graph. The selected CC0 skin image is now explicitly connected to Principled Base Color, with controlled roughness/specular/subsurface values. Key/fill/rim powers were reduced to 200/100/120 W. The actual fitted long-sleeved clothing uses plain dark navy fabric.

Initial fingertip projections crossed the vertical six-percent camera margin. The final orthographic signing frame uses horizontal span 1.18 times body height, centred at Z=0.765 times height. Actual tested hands are checked frame by frame before rendering. This waist-focused framing includes upper hips so relaxed fingertips remain visible; it is not a tightly cropped torso portrait. The portrait compositor removes only the empty transparent side margins (23% at each side); a separate publication check rejects hand points entering those margins.

A 0.65-second individual-finger pulse originally reused a 0.9-second ramp and reached only about 0.108 radians including neutral. Independent 0.15-second approach/return ramps now reach 0.67 radians, with other fingers remaining relaxed. Direct PNG inspection of the initial hand closure then exposed residual twisting and insufficient middle-joint closure. Separate phalange limits, perpendicular hinge axes, front-facing palm presentation and per-hand thumb opposition were inspected in actual closed-hand stills before adoption. Final hand/combined videos were rendered again with this calibration and passed strict verification; discarded versions remain diagnostic evidence only.

The completed idle, upper-body and face tracks were compared against their earlier immutable GLBs after the hand correction. Maximum component difference was 1.7881393432617188e-7. Their neutral/non-finger movements were preserved; the corresponding completed frames remain valid. The actual binary GLB calibration also supplies the browser's per-joint delta axes relative to loaded neutral, including the thumb's neutral offset. No unverified global XYZ axis swap is applied to local controls.

The legacy composer used ultrafast/CRF28. An optional visual-review profile now uses x264 fast/CRF20 while retaining the original draft defaults. This improves small hand/face detail without changing the established long-duration path. The actual one-minute review export is checked independently for original AAC packet identity and timing.

The actual GLB base node and its first animated thumb quaternion differ. The browser now samples all actual clips at time zero before capturing manual-control neutral rotations; it no longer treats bind/rest node rotations as calibrated idle. A real Three.js AnimationMixer unit test exercises this distinction without claiming WebGL visual inspection.

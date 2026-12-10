# Calibrated landmark retargeting

The Phase 3.1 character, its CC0 provenance and native source are preserved. Native SHA-256 is `e6efa0de2ae91b9539489583b39cc83e4d0431fd99da10b5fd4f06ac1a2bbe1e`. No generic human rig is substituted for the approved MakeHuman model. Missing source files or mismatched native/selected rig data fail closed.

## Actual baseline and root causes

The existing `studio/calibration.py` generated procedural wrist targets, finger angles and six facial coefficients. `research/phase31/animate_avatar.py` used analytic two-bone IK, calibrated rest transforms, direct axis-angle finger deltas and a height-dependent palm presentation. It was not a human motion-capture engine. Manually chosen target paths, a fixed elbow pole, limited wrist reconstruction, simple thumb rotation and sampled coefficients explain robotic/limited motion without proving that the underlying skeleton is corrupt. Phase 3.1's rest/global matrices, bone mapping and finger axes remain useful calibrated inputs.

## Source and target spaces

`local-capture/1` keeps image-normalised coordinates separate from body-world metres (hip origin) and independently centred hand-world metres. Pose world points map from camera `(x,y,z)` to Blender `(x,z,-y)` with determinant +1. Hands are recentered at their own wrist before body-relative contact proxies; their world origins are never added directly to body coordinates.

The target has 53 bones and 42 required mappings. Scale is fitted from the median of up to 24 valid source shoulder spans and the actual target shoulder span. Wrist/elbow targets are body-relative constraints in target metres. Pelvis landmarks define torso orientation when observed; an explicitly warned nose/shoulder proxy supports upper-body clips with unobserved hips. Missing calibration is not reconstructed from a made-up pose. Clothing and body dimensions are unchanged.

The body and hand landmark topologies differ from the avatar skeleton. Upper arms/forearms are solved from measured target lengths and a source elbow pole. The renderer converts desired pose/world rotations through each target bone's actual rest/parent transforms. Reach clamps bound elbow flexion to 12–140 degrees, shoulder targets to a 150-degree cone and wrist swing/twist to 65 degrees. Small bounded clavicle motion follows elevation. Bone scales stay one; targets outside feasible reach are reported rather than solved by stretching the avatar.

## Hands, head and interpolation

A palm frame is reconstructed from wrist, index/middle/pinky landmarks and aligned to the actual target rest-palm frame. Curl and splay are separate: MCP curl uses the palm normal; subsequent phalanges use successive segment angles. Canonical joints map to actual calibrated local hinges, with per-phalange bounds, thumb opposition axes and the existing relaxed thumb offset. This is an approximation, not an anatomical contact solver. See HAND_TRACKING_REPORT.md.

Head orientation uses a calibrated normalised face-plane proxy and is bounded/split between neck and head. The raw SDK face matrix is retained for inspection; no unverified matrix convention is silently substituted. Monocular metric head pose is unvalidated. Six existing actual shape keys receive supported facial coefficients. Unsupported lip/eye controls remain explicit.

Quaternions are normalised and sign-corrected against the preceding sample. Position constraints use timestamp-based interpolation; rotation constraints use SLERP. The configurable boundary envelope blends into the calibrated relaxed wrist/arm posture, rather than the bind/T-pose. Internal motion speed is not uniformly stretched or automatically capped. Missing observations are masked, short gaps annotated and longer losses flagged/returned toward a known neutral arm pose. Uncertain finger/palm losses still require review; no contact is automatically removed.

## Temporal filtering

The implemented [One Euro filter](https://gery.casiez.net/1euro/) adapts its cutoff to speed. Actual frame timestamps, configurable minimum cutoff/beta and confidence-aware gain are used. Low-confidence points are marked absent before filtering; absent per-point confidence stays unknown in the stored document. A two-sided gap may be interpolated only within the configured maximum (default 100 ms, maximum 200 ms). Raw records are immutable and interpolation is annotated. `filter=none` disables temporal smoothing while retaining explicit quality masking/gap options.

[Savitzky–Golay](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.savgol_filter.html) was considered for offline, uniformly sampled, uninterrupted traces. It is not exposed as a working control: choosing a fixed window across missing/VFR observations or rapid handshape changes needs additional evaluation. SciPy was not added just to advertise an untested filter. The raw/filtered visual comparison remains the decision aid; reduced jitter or speed alone is not linguistic preservation.

## Measured boundary

Actual Blender measurements include target-fit wrist error, joint-limit actions, quaternion angular velocity, speed-change proxies and projected fingertips. The camera expands only as required to keep tested hands in frame; empty transparent side margins are skipped during ray tracing without cropping the output canvas. Exact fingertip error requires independent correspondences/ground truth and remains null when unavailable. A valid rig, target-fit error or a synthetic fixture cannot establish human reconstruction fidelity or BSL correctness.

# Phase 3 motion retargeting

This implementation animates original synthetic technical exercises. Language is `und`; no
exercise is a sign, BSL gloss, fingerspelling alphabet or human motion reconstruction.
Existing dataset provider and motion permission checks remain in place.

## Implemented path

`studio.rig` maps canonical joint names to the audited humanoid skeleton. It provides finite
normalised glTF XYZW quaternions, basis conjugation, shortest-path SLERP and analytic planar
two-bone IK. `retarget_rotations` accepts calibrated local rest-relative rotations and explicit
basis/rest offsets; unknown joints and invalid quaternions are rejected. Y-up to Z-up uses
a positive 90-degree X basis rotation. Positions and units are not guessed.

The Blender script generates a periodic 10-second exercise. It keys both wrists, all 30 finger
phalanges, spine/chest, neck/head and the original technical face morphs. Separate wrist targets
and elbow pole targets solve two-bone arm IK. The evaluated constraints are baked into local bone
transforms; exported GLB works without a browser-side IK solver. Rest-to-target blending uses
SLERP. Sampling includes the closing loop pose while rendered video has exactly ten seconds.

Individual joint channels are independently keyed and numerically tested. Separate verified GLBs
select head/neck (2 channels), wrists (2), left index (3), upper body (2) and face (3); the studio
can play each isolated exercise. These derivatives filter actual combined-animation channels and
retain original sample times. The delivered offline video is the combined joint exercise.
Actual binary inspection confirmed 40 varying joints in the calibrated asset, including both
elbows and every required finger joint. Earlier registered versions have 39; their identities are
retained for existing benchmark outputs. New cache versions do not overwrite earlier assets.
Three.js AnimationMixer samples the exported tracks using the
lecture video's actual `currentTime`. Play, pause, backwards/forwards seek and replay do not
accumulate a second independent lecture clock. The standalone exercise uses a local preview clock.

## Scheduling and conflicts

The original transcript parser supplies VTT/Teams speaker tags, SRT, cue IDs and timestamps.
Grouping joins nearby cues for the same speaker while preserving each original cue. New schedules
associate intersecting cue IDs with explicitly labelled synthetic animation windows; this is
temporal mapping, not translation of those cues. Benchmark records created before the cue-ID
annotation extension still retain all original cues and timing.

The timeline editor exposes actual schedule JSON. Motion runs at rate one, with ten-second
asset durations. Overlap, out-of-bounds windows, alternate asset IDs and duration/rate conflicts
are reported; exports refuse unresolved conflicts. Gaps are intentional periods with no avatar
animation. A remainder shorter than a full exercise is left blank rather than truncating a clip.
Timelines cannot change while work is queued/running. Render input hashes detect later changes.

## Why 2D DWPose is insufficient

Existing numeric 2D inspection is reused but never promoted into 3D signing. A single image
does not determine depth, bone twist, palm normal or occluded finger joints. Camera projection,
scale, mirroring, identity tracking, bone lengths and source rest pose must be calibrated.
Reliable signing additionally needs three-dimensional wrists and finger joints with confidence,
handshape/orientation/contact constraints, collision handling, stable temporal reconstruction,
eye gaze, mouth/eyebrow controls, spatial reference and qualified BSL linguistic review.
Technical blink/smile deformations and generic arm IK do not establish these capabilities.

Real human motion would still require independent source, motion, participant and contract
permissions, a verified decoder, an audited rig mapping and qualified signing review. This phase
does not supply or infer those prerequisites, and research glosses cannot select render assets.

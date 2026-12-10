# SMPL-X / MakeHuman adapter boundary - Phase 4.2

**A mathematical adapter and unresolved calibration template are prepared. No real SignSparK
output has been inspected, converted or rendered. End-to-end retargeting is not established.**

Source evidence: pinned `DATA.md`, loader and `tools/visualize.py`; target evidence: the existing
`artifacts/studio/phase31/avatar/rig-source.json`. No SMPL-X model/software execution was used.

## Inspected feature contract

The documented full frame has 296 values: left finger rotations 90, right finger rotations 90,
upper-body rotations 60, jaw rotation 6 and expression coefficients 50. The sampler actually
exports separate streams in pickle-based NPY dictionaries. Hand samples are interleaved
L0/R0/L1/R1; body and face use their original sample order. A future isolated worker must align
candidate/sample IDs, valid lengths and all stream timing, then export bounded **numeric JSON**.
The app does not open NPZ, LMDB, NPY object dictionaries or `.pt` files.

The body loader slices from column 66 onward; the intended remaining ten joints correspond to
the standard SMPL-X body-pose suffix (root excluded):

| Body slot | Intended canonical target | Existing MakeHuman bone |
|---:|---|---|
| 0 | neck | neck_01 |
| 1 / 2 | left / right clavicle | clavicle_l / clavicle_r |
| 3 | head | head |
| 4 / 5 | left / right shoulder | upperarm_l / upperarm_r |
| 6 / 7 | left / right elbow | lowerarm_l / lowerarm_r |
| 8 / 9 | left / right wrist | hand_l / hand_r |

The hand order is index, middle, pinky, ring, thumb, each with three joints, separately for left
and right. These map by name to `index_01_l` through the existing corresponding finger bones,
not by an assumed shared integer index. Wrist rotation comes from the body stream, not a
sixteenth finger joint. All 40 intended target names were checked against the actual registered
rig document; synthetic one-joint-at-a-time tests exercise every mapping. Actual released
extraction ordering remains unverified until permitted output/author confirmation is available.
`DATA.md` says body features are at least 126 wide, while the uncapped slice only yields 60 if
the actual width is exactly 126; the numeric boundary rejects incompatible dimensions.

## Rotations, rest frames and timing

`studio.specialised.smplx_adapter` independently implements the inspected **row-based** Rot6D
convention: orthonormalise the first two row vectors, take their cross product for row three,
then produce XYZW quaternions. Reflections, scale/shear matrices, nonfinite or degenerate values
raise errors; invalid poses are not silently replaced with neutral identity. Source-normalisation
must explicitly be `raw_rot6d`. No external mean/std transform is called in the inspected
sampling/visualisation path; applicability to actual checkpoint outputs is still untested.

For a left hand stored in the model's right-hand frame, each finger matrix is conjugated by
diag(1,-1,-1). This proper 180-degree local-axis transform is **not** a blanket geometric mirror
of body positions or a negation of all quaternion components. The input must explicitly identify
`right_frame` or `smplx_left`; no convention is guessed.

Rest/bone-axis conversion is mandatory and source-specific. Per joint, the adapter removes the
explicit source reference rotation, conjugates the relative rotation into the verified target
local basis and applies an explicit target offset. It preserves quaternion sign continuity.
The profile must identify the source rig, target native hash, evidence and every joint calibration.
The generated template has null axes/rest offsets and `verified: false`; it cannot retarget real
data. No identity calibration is promoted from synthetic unit tests. Target spine/parent rest
transforms remain the existing MakeHuman hierarchy; missing root/lower-body motion is flagged.
Source parent conventions and neutral geometry still require validation against the permitted
SMPL-X extraction/rig. Unknown calibration is a blocking condition, not a scale/pose guess.

FPS must be supplied explicitly; the visualiser's default 20 is not proof of source timebase.
Frame k is at k*1000/FPS ms and T frames span T/FPS seconds, preserving the final frame interval.
The output `calibrated-local-rotations/1` uses the existing MakeHuman bone names/XYZW convention.
It is a private numeric integration boundary; it is **not an already verified compositor or
capture-IK input**, and always keeps animation eligibility false. Actual Blender animation
binding/rendering requires the missing source calibration and permitted generated stream.

## Face limitations

Jaw quaternion and 50 expression coefficients are preserved in decoded data. The existing
character has brow_left/right, blink_left/right, smile and jaw_open controls. Those six controls
have no established linear equivalence to the 50 source coefficients or source jaw axes.
No arbitrary smile/mouthing/eyegaze conversion is installed. Jaw, expression, root translation
and lower body remain explicitly unmapped in retargeted output. The upstream visualiser also
distinguishes standard SMPL-X from its paper's SMPLFX/FLAME surface; importing either would need
independent asset permission and calibration. The user-approved appearance was not modified.

# Rig validation

`backend/studio/rig_validation.py` validates configurable mappings, missing/duplicate bones, parent cycles, finite, affine, orthonormal and right-handed 4x4 rest transforms, positive lengths, mapped anatomical chains, calibrated unit control axes, perpendicular finger hinges and finite per-joint limits, coordinate system/units and facial controls. Forward kinematics composes parent multiplied by rest-local multiplied by local quaternion delta. Missing mappings fail closed; they are not skipped.

Actual generated character: MakeHuman game_engine, **53 bones**, **42/42 required mapped joints**, **30 independently controlled finger bones**, **six authored face morph channels** (left/right brows, left/right blink, smile, jaw opening). Machine report: `artifacts/studio/phase31/clips/idle/rig-validation.json`; complete authored rest matrices, axes and source hashes: `artifacts/studio/phase31/avatar/rig-source.json`.

`glb_validation.py` separately reads actual binary animation data, skin joint names, morph names, track duration, quaternion norms and largest adjacent rotation. `register_phase31` requires all 18 calibration reports, hands in the measured camera safety rectangle, and the five complete offline previews. Registered versions are content-addressed snapshots; editing development files cannot overwrite earlier job assets. Browser controls load the same registered GLB and expose actual loaded rotations/world positions, not a replacement decorative skeleton.

Structural validity is distinct from visual quality. Mesh weight quality, all facial contact/collision cases and genuine signing intelligibility are not established by this report. Final measured clip values and visual observations are recorded in MOTION_QUALITY_REPORT.md.


The final binary inspector measures all 30 independently varying finger tracks in `individual-fingers`, and all six varying morph tracks in `face`; names alone are not treated as demonstration. It also records exact clip duration, local delta axes, quaternion norm error and largest adjacent rotation. Results are in `artifacts/studio/phase31/glb-verification.json`.

Source dependency audit: **29 actual selected files** matched their recorded hashes, including skin/part textures and face targets. Receipt: `source-verification.json`. Original native character SHA256 remains `e6efa0de2ae91b9539489583b39cc83e4d0431fd99da10b5fd4f06ac1a2bbe1e`; hand calibration is separately recorded in the source rig JSON. The generator computes this metadata reproducibly from the actual rest rig. Publication binds GLB, measured motion JSON, alpha MOV and preview MP4 hashes, and rejects an unfinished render state.

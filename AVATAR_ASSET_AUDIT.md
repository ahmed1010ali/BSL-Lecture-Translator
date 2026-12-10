# Phase 3 generic avatar asset audit

Selected the free **Quaternius Universal Base Characters Standard** generic male humanoid.
This is an authored fictional character, not a scan or recreation of a dataset participant.
Creator sources: [official pack](https://quaternius.com/packs/universalbasecharacters.html),
[creator download page](https://quaternius.itch.io/universal-base-characters).
The advertised free tier was downloaded through the normal anonymous zero-price download flow;
the paid Source tier was not purchased, downloaded or bypassed.

The official pack explicitly identifies CC0 and educational/commercial use. The downloaded
`License_Standard.txt` independently identifies CC0 1.0. Under the
[CC0 dedication](https://creativecommons.org/publicdomain/zero/1.0/), copying, modification and
distribution of the covered work are permitted. This review covers the generic avatar's copyright,
including technical renders, derivative morphs and video distribution. It confers no permission
over dataset participants, original signing video, private lectures, model checkpoints or trademarks.

## Actual downloaded asset

- Archive: `datasets/avatar-audit/universal-base-standard.zip`, **128,968,391 bytes**.
- Archive SHA-256: `fdbf1804c90dfc1ea03e992bff7da2dfd1a79318e13270a660180f9308455f40`.
- Licence SHA-256: `0f4beaf0fe360a7732e58bbe3dbf60a2422367fbea60cb9ea4add968f383268e`.
- Selected glTF: `Base Characters/Godot - UE/Superhero_Male_FullBody.gltf` and only its dependencies.
- **65 skin joints**; 30 articulated finger phalanges plus fingertip leaf joints; hands, lower/upper
  arms, clavicles, spine, neck and head verified by inspecting actual glTF nodes and Blender import.
- **Zero source morph targets**. Do not describe the upstream model as having facial blendshapes.
- Original technical smile, brow-raise and blink deformation controls are added to the CC0 derivative;
  actual modified vertex counts are recorded in `rig-manifest.json`. These are rough geometry
  exercises and do not implement validated BSL non-manual markers, gaze or phonology.
- The package's glTF contains two missing normal-map aliases. `prepare_avatar.py` maps them to
  the corresponding existing Hair/Eye normal maps and records both corrections; no texture is invented.

## Registry and rendering boundary

`AvatarAsset` binds the licence, archive hash, dependency hashes, derived GLB hash, alpha-clip
hash, rig manifest and real render metrics. The existing `Licence` registry has an independent
`avatar` scope. Research, education, commercial copyright use, derivatives and avatar-video
distribution are allowed for this asset; unrelated uses remain unknown. Runtime checks require
per-decision source evidence. Dataset/media/motion grants remain separate and unchanged.

Generated GLB, PNGs, MOV/MP4 and downloaded ZIP/textures remain under ignored private local
data directories. They are excluded from Git and application build contexts. Three.js is MIT;
Blender/FFmpeg/container dependency licences are separate from CC0 and from output content.
Source-code redistribution and a distributable product/image need their own dependency notices.
No claim of production or linguistic readiness is made.

## Reproduce

```powershell
.venv\Scripts\python.exe scripts/fetch_avatar.py
.venv\Scripts\python.exe scripts/prepare_avatar.py
docker compose build studio_worker
docker compose run --rm --no-deps studio_worker python manage.py studio_avatar --render
```

Registration fails if the selected release or dependencies differ from the audited hashes.
Do not repin to an arbitrary replacement asset without reviewing its licence and actual rig.

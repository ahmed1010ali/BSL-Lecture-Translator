# Phase 3.1 avatar licence audit

Scope: the generic generated educator and its selected source assets, not BSLDict videos, UCL recordings, SignVerse participants, lecture recordings or real human motion.

Selected sources:
- MPFB v2.0.18 commit `d0a32e57a7f915cb2f2b95410e2117648c7bbb7e`; archive SHA256 `b50c69cea33cce250ca49d838079904da7fb84a21943f3cb7fc5a9bb3e0165f8`.
- Official `makehuman_system_assets_cc0.zip`; SHA256 `b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107`.
- Source tooling: official Blender 4.5.3 LTS Linux archive, SHA256 `975c58fcb244273838534bba771e64ad87739216b0f9b39a888531a49a72d845`; verified against official checksum file. Pinned for compatibility, not described as the newest release.

The actual MPFB `LICENSE.ASSETS.md` dedicates core character assets under CC0. The system pack is explicitly the CC0 pack; selected `male_casualsuit01`, `high-poly` eyes, `eyebrow001`, `short02` hair and `teeth_base` MHCLO files contain CC0 author statements (Data Collection AB, Joel Palmius, Jonas Hauquier). Skin is the actual middleage_lightskinned_male_diffuse texture. Six compressed author-provided face targets come from MPFB core assets. Every selected local file is hashed in `avatar/rig-source.json`; archive hashes bind the core rig, base mesh and phenotype targets. No third-party marketplace asset is included.

The plain fabric shader, generic phenotype settings and synthetic exercises are project-authored modifications. MPFB addon code GPL3 and Blender software terms remain separate from the CC0 asset terms. Their source is used only by the isolated generation tool, not imported into Django. This audit does not relicense the upstream software or promise trademark/identity clearance for arbitrary future assets.

| Registry use | Decision for selected generic avatar | Scope |
|---|---|---|
| Research / education / commercial | Allowed | CC0 character copyright |
| Generated derivatives / avatar redistribution | Allowed | Selected CC0 character and modifications |
| Original signing-video redistribution, motion extraction, human model training, production deployment, privacy/consent, storage of human recordings | Unknown in this avatar licence | Separate evidence required; unknown remains blocked |

`register_phase31` records per-use evidence and the actual CC0 licence text in a new avatar-scope registry entry. It cannot change media/motion permissions. Existing deny-by-default gates remain active, including reviewed file-specific grants for uploaded lectures. No real signing media is downloaded or unlocked by this work.

Evidence: [MPFB software/asset distinction](https://github.com/makehumancommunity/mpfb2/blob/v2.0.18/LICENSE.md), [CC0 asset text](https://github.com/makehumancommunity/mpfb2/blob/v2.0.18/LICENSE.ASSETS.md), [official system assets](https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html). Local source evidence and receipts: `datasets/avatar-audit/phase31/` (Git-ignored).

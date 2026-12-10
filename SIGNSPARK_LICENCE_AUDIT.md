# SignSparK licence audit - 2026-12-08

The [code licence](https://github.com/JianHe0628/SignSparK/blob/916402d0ecd6322fb4a9e5f513229a94a57bf4b6/LICENSE)
is Apache-2.0. It does not license the released model weights, corpus payloads, performer likeness
or SMPL-X body models. Public availability and a Hugging Face `other` tag are not permission for
the application's intended business use.

The [checkpoint card](https://huggingface.co/LionelLow/SignSparK/blob/b907f25f9bb9f5a0adcaf131a23a155dc471d9a8/README.md)
restricts release to non-commercial research under source-dataset terms. The
[data card](https://huggingface.co/datasets/LionelLow/SignSparK_data/blob/9fe7e04ef59204c787cd6094c747f889efff6ba0/README.md)
also carries inherited non-commercial/source restrictions. Exact evidence hashes are in the
phase42 provenance receipt. No agreement was accepted on the user's behalf.

## Separate decisions for this project

| Use | Decision now | Reason |
|---|---|---|
| Inspect Apache code / implement independent adapter | allowed | Audited software licence; retained notices in ignored reference copy |
| Download/execute weights for internal business feasibility | unknown | No explicit organisation/purpose-specific clearance |
| Non-commercial research eligibility of this organisation | unknown | Educational business/local-only intent does not establish eligibility |
| Educational deployment | unknown | A future educational use is not automatically covered by research permission |
| Commercial deployment under published checkpoint terms | prohibited | Published release is restricted to non-commercial research |
| Original corpus-video redistribution | unknown | No source-specific grant; not attempted |
| Human motion extraction | unknown | Checkpoint access would not grant recording/participant clearance |
| New model training/fine-tuning | unknown | Inherited rights unresolved; no training authorised in this phase |
| Generated motion export / MakeHuman retargeting / private avatar video | unknown | Downstream scope and inherited restrictions require clarification |
| Production or learner publication | unknown | No deployment, source, participant or linguistic acceptance grant established |

Unknown decisions are enforced as blocked by the default provider. The prohibited commercial
row describes the published terms, not a claim that a separately negotiated licence is impossible.
No existing database licence was changed to allowed and no generic model licence clears a source
recording. Existing corpus, HandTalk, SignVerse and participant gates remain in force.

## Inherited source conditions

- [BOBSL official terms page](https://www.robots.ox.ac.uk/~vgg/data/bobsl/)
  requires BBC approval and explicitly excludes commercial organisations and independent
  researchers from its standard data access. Whether and how that restriction applies to this
  released checkpoint/downstream assets needs clarification from the relevant rights holders.
- [How2Sign](https://how2sign.github.io/) identifies research-only data and CC BY-NC 4.0.
- [CSL-Daily](https://ustc-slr.github.io/datasets/2021_csl_daily/) limits release to universities/
  research institutes with an agreement signed by an eligible staff member.
- README's actual-training note additionally names CSL-News, while its licence paragraph also
  names PHOENIX. The model card, actual-training note and public data listing differ. Their exact
  relationship to the pinned checkpoints must be confirmed; missing terms are not replaced with
  a guessed permissive licence.
- [SMPL-X model terms](https://smpl-x.is.tue.mpg.de/modellicense.html) independently restrict
  model/software use and distribution and identify a separate commercial licensing route.
  No SMPL-X model download, registration or acceptance occurred. A mathematical rotation adapter
  is not a redistribution of the SMPL-X model or a grant to render a restricted human likeness.

No licence decision is inferred from a paper's visual examples or accuracy claims. Viewing the
public paper/cards for audit did not trigger weights, data or video acquisition. The author enquiry
is in [SIGNSPARK_PERMISSION_ENQUIRY.md](SIGNSPARK_PERMISSION_ENQUIRY.md); it has **not been sent**.

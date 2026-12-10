# Translation resource audit — 2026-12-06

## Decision

No inspected resource establishes a rights-cleared, locally runnable and linguistically validated
English-to-BSL lecture translator for this project. This is a bounded investigation, not proof that
no other model exists. No checkpoint was downloaded or run. Existing `translation_available=false`
and qualified-review requirements remain unchanged. A pose corpus is training material, not a
translation engine; sign recognition has the reverse input/output relationship to generation.

Searches covered English-to-BSL generation/checkpoints, gloss resources, BSL-specific production
research and public model cards/listings. Source evidence was inspected on 2026-12-06 and retained
under `datasets/motion-audit/evidence/`. Generic search results containing `bsl` are not proof of
ISO `bfi` support. Spoken-language abbreviations and ASL models are explicitly excluded.

## Candidate capabilities and availability

| Resource | Direction / continuous sentences | Grammar, space, face and terminology | Local inference and deployment evidence |
|---|---|---|---|
| [SignVerse SignDW research](https://arxiv.org/html/2605.01720v1) | Text-to-2D-pose benchmark described, with BSL among reported evaluation languages | Back-translation scores are research metrics, not Deaf-user comprehension or validated BSL grammar/spatial reference. 68 face points give partial non-manual information; lecture terminology unverified | Linked [GitHub tree](https://github.com/SignerX/SignVerse-2M) contains project documentation/site assets, no observed training implementation or checkpoint. HF repository contains data/processing tools, not an inspected generation checkpoint. Claimed benchmark is not currently a verified local translator; derived data is NC with inherited rights unresolved |
| [English2BSL](https://aclanthology.org/2023.ltedi-1.2/) | Actual English-to-BSL rule-based research application; reorders glosses and plays isolated videos sequentially | Paper reports short-input rules, 45-character input cap, 213 videos / 273 glosses and 150 evaluation sentences. These limited research results do not establish continuous lecture grammar, spatial referent management or full non-manual/technical coverage | Not a neural checkpoint. Local reimplementation may be technically conceivable, but source/recording/reuse licence and a deployable package were not established. No videos copied or rules adopted as validated BSL |
| [spoken-to-signed-translation](https://github.com/sign-language-processing/spoken-to-signed-translation) | General text→gloss→pose→video pipeline; BSL appears in its language table | Current BSL NMT link is `TODO-model-link`; BSL lexicon source says coming soon. Lemmatization/lookup/concatenation does not establish BSL grammar, discourse or non-manual production | Local framework exists, with separately licensed assets/models required. Existing inspected source licence does not clear BSL lexicons or weights. No usable validated BSL checkpoint identified |
| [bsl-experiment](https://github.com/chrisns/bsl-experiment) | Isolated BSL recognition via MediaPipe/ONNX, not sentence generation | Actual metadata: 18,871 classifier labels, input dimension 142. README explicitly limits grammar and Deaf-user evaluation; cloud LLM experiments do not settle those gaps | ONNX file is listed (31,652,333 bytes), not fetched. MIT code is separate from patchwork training-data/weight rights. It cannot be adopted as an English-to-BSL generator |
| [BOBSL](https://www.robots.ox.ac.uk/~vgg/data/bobsl/) | BSL video→spoken text, recognition and alignment resources; useful parallel/gloss supervision, not itself a generator | Page describes manual continuous annotations (5K sentences / 48K glosses), subtitle alignments and broad broadcast topics. Their existence does not validate inverse generation or lecture terminology | Precomputed features and annotations require applicable BBC access/terms. No generation weights or educational deployment clearance established; locked files untouched |
| [SIGNATURE-BSL](https://iet.open.ac.uk/projects/signature-bsl) | BSL capture/animation and generation research aims, public demonstrator | Proposed hand/body/face capture and Unity/XR work; no inspected sentence-level grammar, space or technical-lecture benchmark | No open model checkpoint, training corpus download or reuse licence established on inspected pages; demonstration alone does not grant local deployment rights |
| [SignGPT](https://cogvis-cvssp.github.io/signgpt/research.html) | Explicit bidirectional BSL–English research aims include continuous English→BSL generation | Programme addresses grammar, spatial reference, non-manuals and community evaluation. Aims are not a validated release | Inspected benchmark/toolkit entries state forthcoming; no downloadable production checkpoint found there. No model installed |
| [Progressive Transformers](https://github.com/BenSaunders27/ProgressiveTransformersSLP) | Genuine text→continuous skeleton generation research | Inspected instructions target PHOENIX14T German signing/weather data. This does not establish English→BSL support | Trainable research code, source/data/weights review needed; no BSL checkpoint established. German signing cannot substitute for BSL |
| [Signapse technical description](https://www.signapse.ai/post/how-does-our-ai-technology-work) | Proprietary service claims English→continuous BSL production | Vendor describes spatial direction/non-manual handling and multiple Deaf-user QC stages, while acknowledging limitations for complex sentences. These are vendor assertions, not this project's independent evaluation | No public local weights or self-hosted licence supplied in inspected material. No paid API used, account created or lecture transmitted. A commercial service is not an open checkpoint |

## False-positive checkpoint inspection

The public `dapooni/sorsolingo-mt-en-bsl` repository does list `model.safetensors`. Its saved
auto-generated card claims Apache-2.0, bases the model on `Helsinki-NLP/opus-mt-en-bcl`, calls
its fine-tuning dataset unknown, and leaves intended use/data descriptions incomplete. Its
reverse-direction sibling has similar omissions. Neither inspected card establishes `bfi`,
sign-language gloss supervision or animation output. **The substring `bsl` is insufficient.**
No British signing capability, linguistic score, training-data permission or educational suitability
was inferred from the repository name. This is an unverified identity candidate, not an adopted
BSL checkpoint. The reported BLEU value is not used as BSL evidence. No weights were fetched.

## Readiness requirements before adoption

A future candidate must supply the exact checkpoint/config/tokenizer and reproducible local
inference instructions; actual `bfi` training/evaluation data and permitted derivative lineage;
sentence-level meaning, grammatical/spatial/non-manual representation; unknown-terminology
handling; and evaluation led by qualified BSL/Deaf reviewers on appropriate held-out lecture
material. Rights must separately cover model use, motion assets, participants and output release.
Code availability, a general LLM gloss, isolated lookup, lexical BLEU, or fluent-looking movement
cannot confer that approval. Technical, licensing and linguistic review states remain independent.

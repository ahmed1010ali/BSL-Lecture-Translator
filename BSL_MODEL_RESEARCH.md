# BSL model and linguistic-resource investigation

Checked public primary pages on **2026-12-07**. A paper, repository, demo, dataset and usable
checkpoint are separate evidence. No reviewed source below supplied a verified, locally usable,
appropriately licensed general English-to-BSL translation checkpoint for this project. This is
the result of these checks, not proof that no BSL checkpoint exists anywhere.

| Resource | Actual evidence inspected | Checkpoint and adoption conclusion |
|---|---|---|
| [English2BSL, Pinney & Batista-Navarro (2023)](https://aclanthology.org/2023.ltedi-1.2/) | ACL paper describes a rule-based English-to-BSL system | Not a downloadable pretrained neural BSL model. Its publication does not grant unrelated dictionary-video rights. No rules/assets imported as validated BSL. |
| [Spoken-to-Signed Translation](https://github.com/sign-language-processing/spoken-to-signed-translation) | Actual README and code/pipeline documentation; code MIT; text→gloss→pose→video components | The `bfi` NMT link in the [raw README](https://raw.githubusercontent.com/sign-language-processing/spoken-to-signed-translation/main/README.md) is still `TODO-model-link`; BSL lexicon says WordNet Coming Soon. Latest English sense/rule service describes ASL, not a BSL replacement. No usable BSL checkpoint verified from that route. |
| [UK SignGPT programme](https://cogvis-cvssp.github.io/signgpt/research.html) | BSL production/recognition, spatial grammar, non-manual modelling and Deaf-community co-design research programme | Site labels the BSL benchmark and visual-language toolkit forthcoming. A programme objective is not released model weights. No local BSL checkpoint adopted. |
| [Li et al., SignGPT, arXiv 2609.21709](https://arxiv.org/abs/2609.21709) | Separate September 2026 paper with the same name | Its abstract evaluates How2Sign ASL and Phoenix-2014T DGS, with an ASL user study. It supplies no evidence of BSL validation; do not confuse it with the UK programme or relabel its results BSL. |
| [sign-language-processing/sign-gpt](https://github.com/sign-language-processing/sign-gpt) | Separate repository, archived May 2026; multi-task text/notation/pose ideas | No independently verified usable BSL checkpoint in the inspected README. No code/data imported. |
| [SOKE / Signs as Tokens](https://github.com/Lceoliu/soke) | Official README lists continuous generation experiments on How2Sign, CSL-Daily and Phoenix-2014T, and links tokenizer/model prerequisites | Model/tokenizer links exist; those listed datasets are not a BSL checkpoint. SMPL-family prerequisites also need independent terms. No weights downloaded or ASL/CSL/DGS result substituted for BSL. |
| [Everybody Sign Now / SignGAN](https://arxiv.org/abs/2011.09846) | Continuous pose-conditioned sign video production paper | Published production research does not establish an accessible, source-cleared checkpoint for this application. No broadcast recordings imported. |
| ProgressiveTransformersSLP | Previously audited local reference and `TRANSLATION_MODEL_AUDIT.md` | The audited PHOENIX/DGS route remains a language mismatch. Its code is not an English-to-BSL model. |
| Qwen2.5-0.5B-Instruct-GGUF | Actual official checkpoint, licence card, verified bytes, loaded CPU model and retained inference outputs | General language model only. Selected as a technical structured-output baseline, not specialised or validated BSL. See LOCAL_LLM_ASSESSMENT. |

Search also returned ASL gloss and How2Sign generation checkpoints. Their availability is not
evidence of BSL capability; none was used. Existing SignVerse/BSLDict metadata or dataset cards
do not settle rights for human video, extracted motion, training or generated distribution.

## Grammar, space and non-manuals

The inspected UK SignGPT page treats signing space, manual phonology and non-manual channels as
research requirements. These motivated separate unresolved structured fields and explicit review
dimensions, not automatic motion rules. A gloss sequence alone omits important simultaneous
information and cannot certify an intelligible signed sentence.

One narrow reference was eligible for local text retrieval: Hodge et al. (2025),
[BSL clause-negation study](https://www.research.ed.ac.uk/en/publications/bsl-signers-combine-different-semiotic-strategies-to-negate-claus/),
whose institutional record identifies CC BY 4.0. The project imports an attributed short paraphrase,
not corpus media or authoritative sentence translations. It cautions against deriving a universal
negative-clause recipe. Source/licence hashes and scope are in RAG_ARCHITECTURE and provenance.

There are no approved spatial-grammar examples, qualified terminology translations or reference
BSL sentences in this phase. Source material remains untrusted prompt data. Condition D assists
English meaning preservation with deterministic feature flags; it is not an implementation of
the published English2BSL system and is not labelled verified BSL grammar.

Before adopting a future checkpoint: verify `bfi` target, exact files/revision/hash and architecture,
checkpoint-specific licence, training-source permissions and local hardware requirements; then
evaluate with qualified BSL reviewers and Deaf users on authorised references. Do not infer
these from a repository licence, generated gloss appearance or a paper's headline score.

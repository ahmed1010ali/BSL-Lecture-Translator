# Independent BSL model roadmap

2026-12-09. Proposal for review only; stop after Phase 5.1. No dependency on an author
reply or subscription-based translation provider. Signapse's user-reported attractive
previews/paid downloads and Signa's rejected appearance are context, not newly measured
outputs or training data.

1. **Establish an owned or expressly commercially licensed pilot.** Obtain 20-100 complete
   academic meanings signed naturally by qualified BSL contributors, preferably multiple
   signers and variants. Commissioning or partnership may cost money; no commitment was made.
   Resolve recording copyright, performer/participant consent, motion/face extraction and
   storage, commercial training/fine-tuning, weight distribution, derivative animation/video,
   likeness versus generic avatar, educational output/compositing, retention/takedown and
   any cloud processing scope in one specific written agreement. Preserve all exact-file
   source/permission/reviewer hashes through existing intake. Do not request identity cloning.
2. **Verify data before a model.** Full decode/probe, actual timestamps/visibility and
   matched original English/BSL semantic intervals. Run the existing MediaPipe detector on
   3-5 authorised sequences and measure coverage/resources. Do not promise accurate 3D from
   one camera. Preserve raw detections, then reviewed transforms and quality masks. Use
   `bsl-motion/1`, with the proposed training sidecar, rather than another motion format.
3. **Build a bounded approved-phrase baseline.** Review whole phrases and meaning equivalence;
   CPU retrieval must abstain on unsupported requests, negation/quantity changes or ambiguous
   neighbours. Measure coverage and wrong acceptance, not a general translator claim. The
   original academic benchmark and fresh held-out utterances remain outside training.
4. **Profile one small independent model only after the pilot gate passes.** A separate
   offline research environment, permitted software, no restricted pretrained weights,
   all body/hand/face channels and natural duration. At most 30 minutes of smoke compute,
   measure actual forward/backward memory/step time. Review before scaling to 1k/10k or
   larger real aligned samples. Keep signer/recording-aware held-out sets, including unseen
   terminology/compositions; avoid adjacent-clip or same-speaker leakage.
5. **Linguistic evaluation before realism.** Independent BSL grammar/meaning/manual/non-manual
   review, Deaf comprehension and timecoded error analysis. Evaluate conditions, negation,
   probability, numbers/dates, technical vocabulary, fingerspelling and spatial relations.
   Distinguish ground-truth pose accuracy from coverage/consistency. Reject missing meaning;
   no favourable video score can compensate for mistranslation.
6. **Rendering and delivery last.** Use preserved MakeHuman for technical motion inspection;
   investigate a permitted pose-controlled renderer only after valid motion exists. Track
   hand/face fidelity and hallucinations across chunks. Attach genuine authorised video
   through the existing SigningTrack/SigningAlignment/private compositor; preserve natural
   signing duration and original transcript revision. Two-hour delivery needs reviewed
   semantic segmentation and continuity, not single-word concatenation or acceleration.

Progress to each gate requires concrete evidence, not dates promised without data. Record
data/annotation/review labour, storage, compute and maintenance costs separately. A small
academic domain can reduce initial vocabulary/meaning coverage; it does not turn 100
examples into unrestricted BSL. No full training, photorealistic experiment or new lecture
render is part of this phase.

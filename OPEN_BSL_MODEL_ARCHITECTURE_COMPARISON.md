# Open model architecture comparison

2026-12-09. Public source/config/licence inspection only. **No model was installed,
loaded, fine-tuned or trained.** Public checkpoint links are distinguished from verified
usable weights. No candidate is an accepted English-to-BSL engine for this commercial
project. Full pins/source hashes are under `artifacts/translation/phase51/evidence/`.

## Candidates

| Candidate | Architecture, input/output and articulators | Code / weights and rights | Data, adaptation, duration and compute |
| --- | --- | --- | --- |
| [SignSparK](https://github.com/JianHe0628/SignSparK) | Text-conditioned flow matching, separate temporal hand/body/face UNets; source-specific SMPL-X rotations/expressions | Apache-2.0 code; restricted released weights/data remain NO-GO. Architecture can be studied independently | Requires newly permitted paired BSL and a new input/output contract if trained on landmarks; source LMDB/length assumptions cannot be reused as data clearance. Exact full parameter count not established. No verified LoRA path; existing CUDA 12.8 target incompatible with GTX 660 |
| [SignLLM](https://signllm.github.io/) | Multilingual sign-production research; preprocessing is not released inference | Model not open-sourced according to official page; Prompt2Sign data/code inheritance not a commercial weight grant | No usable BSL checkpoint/parameter count/runtime established. Reuse Phase 5.0 findings; no new LLM experiments |
| [Ham2Pose](https://github.com/rotem-shalev/Ham2Pose) | HamNoSys-to-2D pose Transformer; body, hands, face via 137-point OpenPose representation | Actual code and checkpoint path exist; no root software licence in inspected tree, checkpoint licence not established | Actual config: hidden 128, 2 text / 4 pose encoder layers, 25 fps, max 200 frames. Listed languages PJM/DGS/GSL/LSF, not verified BSL. Needs notation-pose pairs plus a separate English-to-BSL linguistic stage. Legacy Torch 1.7.1 / Python 3.7 stack; no verified CPU/LoRA route or exact parameter count |
| [SOKE](https://github.com/Lceoliu/soke) | Body/left/right decoupled motion tokenizers + retrieval-enhanced mBART autoregression; 3D SMPL-X-dependent sign production | Real training/config and tokenizer/model links; no root licence in inspected tree, weight/source/body-model terms require separate review | How2Sign/CSL-Daily/Phoenix, no BSL release. Config uses 20 fps, 40-400 frames; tokenizer batch 320 / 6 GPUs and generator batch 32 / 6 GPUs are upstream settings, not minimum VRAM. Facial/non-manual completeness not established. Fine-tuning stages exist; LoRA not verified. Full parameter total unknown |
| [MotionGPT](https://github.com/OpenMotionLab/MotionGPT) | VQ motion tokenizer + language model; general text-to-human-motion, not BSL; HumanML3D does not contain complete fingers/face | MIT code; public model links. Separate dataset/SMPL/weight licences must be checked | README describes T5-770M backbone, not exact total model parameters; selected config uses a pretrained tokenizer. Training stages allow adaptation, but topology/BSL hands/face must be redesigned. No verified LoRA/CPU BSL run; Torch/Lightning/Transformers stack |
| [MotionDiffuse](https://github.com/mingyuan-zhang/MotionDiffuse) | Text-conditioned diffusion Transformer; general body motion | **S-Lab licence 1.0, noncommercial source/binary use**, not MIT; model links do not remove this restriction | HumanML3D/KIT-style body output lacks full signing channels. CPU evaluation option documented, not CPU training performance. Single/multi-GPU batch-128 examples are not measured requirements for this project. Exact parameter count/LoRA unverified; exclude commercial code adoption |
| [MDM](https://github.com/GuyTevet/motion-diffusion-model) | Diffusion with Transformer encoder/decoder or GRU; text/action-to-body motion | MIT code; public general-motion checkpoints. No commercial BSL weight/data grant established | Actual loader uses HumanML 263 / KIT 251 features or 25x6 SMPL defaults, not complete BSL hands/face. A new whole-body/hand/face representation and permitted data would be required. Useful licensed architectural reference for training independently, not a ready signing engine. Exact parameter count variant-dependent; no verified project LoRA/CPU throughput |
| [HandMDM](https://github.com/leorebensabath/HandMDM) | Textual **hand-motion descriptions**, not academic meaning, to short SMPL-X-derived motion; 274 body/hands/jaw/expression features | Code/model links exist, no root licence in inspected tree; BOBSL3DT motion requires signed BBC agreement. No restricted download | README trained 14-frame windows at 25 fps (0.56 s); config bounds up to 3 s. 512 hidden, 8 layers, 8 heads; exact total including CLIP unknown. Python 3.9.21 / Torch 2.4.1 CUDA 11.8. CPU device option exists but unmeasured. Not a continuous semantic English-to-BSL translator |
| [Stable Signer](https://stablesigner.github.io/) | T5 prompt/text-to-gloss, lexical NPZ-to-pose, reference-image pose-to-video/refinement | Actual pipeline at HF revision `a16e5a28…`; no verified complete commercial BSL stack grant. One-to-All component Apache-2.0 is not a complete asset licence | Inspected WLASL ASL defaults; no BSL checkpoint. Requires source pose dictionary and image; 1.3B video stage, exact combined parameter count unknown. Do not fine-tune with restricted motion or adopt lexical concatenation as contextual translation |
| [Progressive Transformers SLP](https://github.com/BenSaunders27/ProgressiveTransformersSLP) | Autoregressive gloss/text-to-pose sequence design | Previously audited source; not newly installed. Current licence/weights not promoted by this phase | Existing PHOENIX/DGS route is not BSL. Exposure bias/duration and complete non-manual/hand fidelity require evaluation. No usable BSL pretrained contract established |
| Proposed small independent model | Masked variable-length text-to-landmark Transformer or conditional temporal flow decoder, explicit duration head and body/hand/face channels | Fresh implementation using permitted software, without restricted pretrained weights. **Design candidate, not existing executable model** | Start 10-30M trainable-parameter planning envelope only after new authorised data; exact count/VRAM/time need a real forward pass. A 20-100-sample pilot cannot justify fluent or unrestricted translation |

No model with missing articulated hands/non-manuals is recommended as a complete signer.
Changing a general motion model's input dimension does not supply BSL grammar or semantic
training supervision. Fine-tuning support in training scripts is not evidence of legal
or language compatibility; LoRA is appropriate only when a permitted, compatible pretrained
backbone and actual low-rank target modules are identified. None qualifies here.

Exact inspected code commits:

| Source | Commit |
| --- | --- |
| Ham2Pose | `25a5cd7221dfb81a24088e4f38bca868d8e896fc` |
| SOKE | `f38900577350ec11f6af3beb32a3a2d8dff0d17e` |
| MotionGPT | `001aaca8d0ee218fc17f8265d11ac124044fe42f` |
| MotionDiffuse | `aba848edd22133919ca96b67f4908399c67685b1` |
| MDM | `ef8edce6a53c6ab19e53b4d4dcf15bc0bc60a778` |
| HandMDM | `ed146a853ecabac9f3ac879050700acd1880847d` |
| VideoX-Fun | `7db4beaa19cd70ea4a5eca7d3740c711599bd10a` |

Unknown parameter totals were not guessed from checkpoint file sizes or instantiated
through unaudited code. Frozen encoders/tokenizers, body models and preprocessing assets
have separate memory/licence costs. No source package was imported into Django.

## Motion to realistic video

| Renderer | Actual contract / availability | Rights and preservation limits | Hardware and duration evidence |
| --- | --- | --- | --- |
| [SignRefine](https://cogvis-cvssp.github.io/papers/signrefine/) | 2D body/hand/face conditions + reference image; frozen Wan2.1-1.3B-Fun-Control with regional hand/face adapters. Project Code label has no verified downloadable implementation/checkpoint | Website/paper licence is not a released adapter/weight/dataset grant. Promising visual/user-study claims, not our measured BSL correctness | Paper reports training on **4 GH200 GPUs**, batch 1/GPU with accumulation; 81-frame inference takes minutes on high-end GPUs. No measured current-machine peak or two-hour continuity |
| [Wan2.1-Fun-1.3B-Control](https://huggingface.co/alibaba-pai/Wan2.1-Fun-1.3B-Control) | Public pose/depth/edge-controlled video model and source; nominal 1.3B video backbone, separate encoder/VAE; HF pin `ce96ebd52b1134d2c8a903ceb491ab27aa1e5b7c` | Card Apache-2.0; this does not clear reference person, source data or guarantee sign fidelity | Card reports 19-GB package, approx 60-GB free-disk environment, 81-frame/16-fps training windows and generic 12/24-GB GPU environments. These are not verified SignRefine training minima or a maximum continuous signing guarantee |
| One-to-All Animation | Actual reference-image + pose-video two-stage script inspected in Phase 5.0; 1.3B / 14B alternatives | Component Apache-2.0 README; separately audit model/image/source rights. No genuine BSL retention test | Exact project VRAM/time/duration unknown; no weights downloaded |
| SignGAN / signing-specific neural renderers | Pose-conditioned signing-video research, typically subject/domain-specific | Requires authorised target-person footage and applicable pretrained/source licences | No independently cleared local checkpoint or general BSL two-hour capacity established |
| Existing MakeHuman | Current rig/quaternions/morph controls and isolated Blender pipeline preserved | Existing generic avatar rights remain; motion still needs rights and linguistic review | Historical actual CPU technical renders exist; no new render. Engineering fallback, not photorealistic or validated BSL |

Long delivery would require semantically reviewed chunks, boundary pose/non-manual
continuity, appearance/reference consistency, unchanged natural time and full output review.
General diffusion can blur/hallucinate fingers or expressions and alter linguistic content;
overlap/crossfade is not automatically safe. An 81-frame training context is not a model
for an uninterrupted two-hour signing performance. Rendering cannot solve missing translation.

Recommendation: build an approved phrasebank first; once independently permitted aligned
motion exists, evaluate a small whole-channel model from scratch. MIT MDM or Apache
flow-matching code are architectural references, not pretrained BSL solutions. No current
model fine-tuning or photorealistic rendering experiment is authorised by evidence alone.

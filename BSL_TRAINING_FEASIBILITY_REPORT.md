# Independent BSL training feasibility

2026-12-09. **NO-GO for training now:** 0 operationally cleared commercial English-BSL
video/motion pairs, 0 acquired human motion and no compatible permitted pretrained BSL
checkpoint. No smoke test, loss curve or synthetic forward pass was substituted. This
decision is independent of receiving a SignSparK author response.

## Four strategies

| Strategy | Prerequisites and realistic scope | Data/compute and risks | Decision |
| --- | --- | --- | --- |
| A: semantic retrieval | Complete authorised BSL phrases with independent meaning approval; exact equivalence or reviewed paraphrase, abstain otherwise | A 20-100-phrase pilot can test controlled coverage and rejection, not general lectures. CPU indexing/retrieval is practical in principle; no approved pairs exist for a real retrieval score | Best first controlled application after data rights/review |
| B: lightweight text-to-motion | Paired academic English and complete BSL motion, reviewed semantic boundaries; duration/missing masks and signer-aware split | A planning 10-30M Transformer/flow model is simpler than a large video model; actual dimensions/count/RAM need profiling. 1k or 10k samples are scenarios, not fluency guarantees. Limited domain reduces coverage demands but compositional grammar remains hard | Conditional research route after permitted data pilot |
| C: fine-tune permitted pretrained model | Exact compatible hands/face topology, weights/data/output grants and BSL adaptation target | None established. General body weights omit important channels; incompatible motion tokenizers/SMPL source restrictions are not fixed by LoRA. Must profile full or partial tuning against permitted representation | NO-GO now; no claimed legally compatible BSL model |
| D: independent training on open architecture | Own-cleared data and permitted software; build/retain duration and simultaneous hand/face channels | Apache SignSparK architecture can be studied separately from its restricted weights, and MIT MDM can inform a new complete-channel model. Existing defaults are not plug-compatible. More data/engineering/linguistic review; no source-response dependency | Most defensible long-term independent route, conditional on data |

Semantic similarity must never approve changed meaning. Future A tests should include exact
approved meanings, genuine paraphrases, polarity changes, changed numbers/dates, probability
versus impact, conditional versus factual statements and unsupported academic terms. A
retrieved neighbour is a candidate, not a translation. Do not concatenate arbitrary phrases
to claim full lecture translation. The Phase 5 passage remains held out.

## Transparent planning, not measured model requirements

`artifacts/translation/phase51/training-planning.json` contains reproducible arithmetic.
Assume **10 s/sample, 25 fps, 553 detector points**, four float32 fields per point (x/y/z
or separate confidence as applicable), one mask byte/point and an 8-byte timestamp.
This is a dense numeric storage floor, not a new motion format or proof every channel
has four real observations. JSON/raw/filtered copies and provenance require more space.
Assume video 4 Mbit/s only for planning; actual source bitrates are unmeasured.

| Scenario | Dense motion floor, GiB | Video at assumed rate, GB decimal | Steps at batch 8, 100 epochs |
| --- | ---: | ---: | ---: |
| 1,000 aligned samples | 2.19 | 5 | 12,500 |
| 10,000 | 21.91 | 50 | 125,000 |
| 50,000 | 109.54 | 250 | 625,000 |
| 100,000 | 219.07 | 500 | 1,250,000 |

Use `ceil(N/batch) * epochs * measured_step_seconds` for training time. **Step time is
unknown**, so this phase provides no fabricated hours/days forecast. Epoch/batch values
are sensitivity inputs, not a recommended training schedule. Larger corpora scale storage
linearly but need actual semantic diversity, reliable labels and held-out evaluation;
50k/100k noisy speech-aligned captions may be less useful than a smaller carefully reviewed
corpus. No sample threshold guarantees natural BSL.

For FP32 Adam, a transparent parameter-state floor is 4 bytes weights + 4 gradients +
8 moment states = **16 bytes/trainable parameter**, excluding activations, text encoder,
temporary buffers, allocator and data. Mixed precision/master copies change the breakdown.

| Parameter planning case | FP32 weights, MB decimal | FP32 Adam + gradients, GiB |
| --- | ---: | ---: |
| 10M | 40 | 0.149 |
| 30M | 120 | 0.447 |
| 100M | 400 | 1.490 |
| 770M | 3,080 | 11.474 |
| 1.3B | 5,200 | 19.372 |

A hypothetical 6-layer, batch-8, 8-head, 250-frame FP16 attention-score tensor alone takes
48,000,000 bytes across layers; Q/K/V, FFN, saved backward values and other activations
are extra. This example is **not total peak VRAM**. Sequence lengths, full face channels,
padding and cross-attention must be profiled. LoRA saves trainable state but retains base
weights/activations and does not add missing fingers or BSL supervision.

## Next bounded computational experiment

Only after a real permitted paired pilot exists: separate research environment, no restricted
weights, one real sample/short batch, pin all inputs/software, measure forward/backward
RSS/VRAM and step time. Start batch 1, 125-250 real frames with loss masks, retain complete
natural samples and explicit duration. Stop within **30 minutes** and earlier on unsafe
RAM/paging/OOM. Do not silently cut meaning to fit the window. A successful forward pass
or tiny-dataset overfit would establish mechanics only.

After measured feasibility, consider modest 1k/10k domain scenarios and enlarge only with
evidence. Keep validation/test independent by signer and recording; report semantic/Deaf
comprehension separately from pose metrics. Qualified contributors and review are necessary
development costs. Avoiding recurring translation API charges does not eliminate data,
annotation, compute, maintenance or evaluation costs.

# BSL language conditioning - Phase 4.2

**Application language: `bfi`. Verified SignSparK BSL token: unknown. No ASL fallback.**
Evidence is pinned to code commit `916402d0ecd6322fb4a9e5f513229a94a57bf4b6`.

`PoseDataset_Lmdb.__getitem__` constructs a text string by prefixing the record's `language`
value inside angle brackets when `specify_lang=True`. Both train and inference YAML enable that
flag. No vocabulary or mapping from BOBSL/BSL to the actual record string is declared in the
inspected source/configs/cards. The published LMDB listing has CSL-Daily, How2Sign and PHOENIX;
no BOBSL record was obtained to inspect its tag. The paper's language-token discussion gives an
ASL example; it does not establish the exact released BSL input string.

The source implements generic string conditioning through a frozen multilingual text encoder,
not an explicit `bfi` enum or a separate language-class embedding. Default encoder is
`M-CLIP/XLM-Roberta-Large-Vit-B-16Plus`, projected from 640 features into the model's time/text
conditioning. `encode_text` tokenises, runs the transformer, attention-mask mean-pools and applies
the text model's linear transformation. There is no BSL validator in that pathway. Construction
can automatically fetch the encoder/tokenizer, so an authorised offline worker would need
separately pinned pre-provisioned files, licences and offline settings before initialisation.

`specify_lang=True` is source/config evidence. It does not prove the exact released checkpoint
used the same setting or encoder. No state dict was loaded and `strict=True` compatibility was
not tested. The model card says its checkpoint saw BOBSL; that is a publisher training claim,
not local proof of independent BSL/ASL selection or useful arbitrary-English BSL production.

Other discrepancies to resolve with the authors:

- Model card names CSL-Daily/How2Sign/BOBSL; README's actual-training note adds CSL-News and
  excludes PHOENIX, while the general licence text names PHOENIX.
- The project page names a four-language set including GSL; repo/data documentation describes
  Chinese CSL material. Do not infer a language map from that inconsistent list.
- Default sampling selects CSL-Daily, not British signing. Running the default command cannot
  be described as a BSL test.
- The shared hand model receives repeated text for left/right samples, with the left hand
  represented in a right-hand frame. Source inspection alone does not establish bimanual
  coherence in a pose-free BSL inference run.

The provider keeps `model_token: null`, `verified: false`, target `bfi` and a blocking warning.
Neither a guessed `<BSL>`/`<bfi>` nor a How2Sign/ASL selection is accepted as verification.
Required evidence is a named author configuration or an appropriately permitted source record,
matched to the exact checkpoint and demonstrated by actual independent BSL/ASL inference.

Sources: [pinned data loader](https://github.com/JianHe0628/SignSparK/blob/916402d0ecd6322fb4a9e5f513229a94a57bf4b6/signspark/pose_datasets_lmdb.py),
[pinned model wrapper](https://github.com/JianHe0628/SignSparK/blob/916402d0ecd6322fb4a9e5f513229a94a57bf4b6/signspark/unet_model.py),
[paper v4](https://arxiv.org/html/2603.10446v4), [model card](https://huggingface.co/LionelLow/SignSparK).

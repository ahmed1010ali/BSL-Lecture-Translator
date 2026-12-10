# Phase 5.2 decision

2026-12-09. **NO-GO for commercial BSL model training/fine-tuning or general automatic
lecture translation now. Conditional GO for a rights-cleared original-data pilot only.**
The Phase 5.1 investigation is complete; subsequent work requires user review. No full
model experiment, cloud purchase or new infrastructure should start automatically.

| Required final question | Evidence-based answer |
| --- | --- |
| 1. Genuinely usable BSL dataset identified? | Several real BSL resources identified; none established here as an operationally cleared commercial paired visual/motion training corpus. Open English/lexical metadata and a BSL radar dataset are not that corpus |
| 2. Confirmed data permitted for intended training? | **0 usable aligned human signing pairs / 0 hours** cleared through current source/participant/contract gates. This is this audited project inventory, not a universal absence claim |
| 3. Actual newly downloaded data? | Three English annotation ZIPs, **7,459,722 bytes**, plus release README/public source documents. **0 media/motion bytes**; no weights. All hashes/elapsed times retained |
| 4. Verified English-BSL pairs? | **0**. 669 common recording-name references, 49,197 English cues and 20 selected annotation records are not verified BSL pairs |
| 5. Usable body/hand/face extraction? | Existing pipeline supports the channels, but human extraction/coverage/accuracy not run because no permitted pilot exists |
| 6. Best architecture? | Approved complete-phrase retrieval first. Then profile a small independently trained full-channel Transformer/flow model on authorised data; MIT MDM/Apache flow code are architectural references, no ready BSL engine selected |
| 7. Fine-tune without restricted weights? | No suitable permitted pretrained BSL stack established. Training new random weights on owned data is a separate strategy, not fine-tuning a validated BSL model |
| 8. Independent limited-domain training possible? | Plausible research route **conditional on new aligned, reviewed data and measured feasibility**; not demonstrated or guaranteed by a tiny pilot |
| 9. Current hardware actually does what? | Actual metadata acquisition, ZIP integrity, 669-VTT parsing and inventory. CPU AVX2 available; real pose and training throughput unknown. GTX 660 unsupported for selected modern GPU stacks |
| 10. Future hardware? | Profile a small model first; 12/16/24/32/48-GB tiers are conditional envelopes, not proven sufficiency. Photorealism is separately costly; SignRefine reports 4 GH200 training |
| 11. Remaining risks? | Source/participant/contract rights; NC/commercial mismatch; absent media delivery and BSL-only subset manifests; speech versus signing timing; noisy/missing hands/face; source leakage; inadequate semantic diversity; non-manual accuracy; privacy; compute and qualified review costs |
| 12. Exact Phase 5.2? | Secure an owned/expressly licensed 20-100-sentence pilot, verify files/semantic pairing, measure current detector on 3-5 clips, and prepare independent review plus a bounded phrase-retrieval baseline. Review those receipts before any training |

This route does not require a SignSparK reply, restricted BBC datasets, Signapse downloads,
Signa output or another synthetic demo. It does require actual authorised BSL contributors
or an independently cleared source. Do not weaken existing permission gates to create
apparent progress. [Roadmap](BSL_MODEL_DEVELOPMENT_ROADMAP.md),
[licensing matrix](OPEN_BSL_LICENSING_MATRIX.csv),
[hardware](GPU_AND_STORAGE_REQUIREMENTS.md), [training analysis](BSL_TRAINING_FEASIBILITY_REPORT.md).

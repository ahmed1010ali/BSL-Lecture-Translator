# Local translation experiment — Phase 4.0

**Completed on 2026-12-07: 400 actual local generations, 100 inputs x four conditions.**
No linguistic accuracy has been measured. Authoritative BSL reference translations and qualified
human evaluations remain absent. Schema validity cannot establish BSL competence.

## Evaluation design

The dataset contains 100 unique, original project-authored English sentences, spanning Project
Controls, Project Management, Risk Management and Cost Management (13 each), plus Earned Value
Management, Scheduling, Marketing and Business Management (12 each). Every reference BSL and
qualified-reviewer field is null. Sentences cover 8 statements, 8 questions, 16 negative statements,
8 time references, 8 comparisons, 8 conditionals, 12 numerical cases, 8 definitions, 8 spatial
relationships, 8 context-dependent terms and 8 multi-sentence explanations. These English
phenomenon labels are not BSL annotations or independent linguistic validation.

Each identical source/context/segment is submitted sequentially in four conditions:

| Condition | Actual method |
|---|---|
| A | General local LLM with bounded structured prompting and no supplied dictionary IDs/text reference |
| B | Same model plus the one permitted attributed BSL-negation research reference |
| C | Same model plus local PostgreSQL full-text retrieval and actual permitted dictionary candidates; approved translation examples available: zero |
| D | Same model plus deterministic English question, negation, number, time, conditional and unresolved-referent flags; no purported universal BSL reordering rule |

All conditions preserve source/context and calculate unsupported terminology on the server.
Candidate sign selection is limited to IDs actually supplied in C; A/B/D have no permitted model
selection IDs. Unresolved fields and empty gloss lists are allowed, as required. BSL grammar,
space, facial and non-manual proposals remain unverified regardless of JSON validity.

The actual checkpoint/runtime configuration is in LOCAL_LLM_ASSESSMENT.md. Prompt version is
`phase40.1`; temperature 0, seed 42, context 4096, output limit 384, one CPU inference slot and
eight threads. This is a single-model condition comparison, not an empirical ranking of Qwen,
Gemma and Llama families. Fixed A/B/C/D ordering, shared-host activity, prompt caching and other
service checks can affect latency. It is not a randomised or isolated performance benchmark.

## Actual results

All 400 server research envelopes passed the full document schema; **344 original model outputs
passed proposal validation and 56 failed**. Every failure reported `finish_reason: length` at the
384-token limit. They retain raw incomplete responses and a false model-validity flag. There were
no blocked-guidance rows, substitute responses or fabricated reference scores.

| Mode | Runs | Valid original model JSON | Failed/incomplete | Mean s | Median s | P95 s | Nonempty gloss fields | Selected-ID fields |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 100 | 99 | 1 | 5.60 | 5.36 | 6.74 | 2 | 0 |
| B | 100 | 83 | 17 | 9.67 | 8.97 | 14.64 | 0 | 0 |
| C | 100 | 62 | 38 | 12.09 | 11.63 | 17.23 | 0 | 8 |
| D | 100 | 100 | 0 | 7.23 | 7.16 | 8.54 | 0 | 0 |

These counts are **technical**, not correct translations. Among the 344 valid responses, 342
left gloss empty. The two nonempty gloss fields occurred in basic condition A:

- `p40-086`, about the meaning of a market segment, instead supplied an intended meaning about
  an advertisement being noticed and customers needing clarification. Its gloss field contained
  three full English sentences about that neighbouring context.
- `p40-098`, about a governing board versus timber, supplied full English sentences including
  the source and adjacent statements about office location and a new service's value proposition.

This is observable English/context copying and meaning drift, not evidence of BSL grammar or a
useful sign-language translation. No qualified reviewer rated either output. C selected actual
catalogue IDs in eight valid responses; those IDs were checked against the supplied permitted
BSLDict entries, but their semantic suitability remains unreviewed. All other valid outputs had
empty selected-ID fields. B retrieved the licensed grammar text in all 100 runs; C's full-text
search retrieved it in 40. Approved examples retrieved: zero in every condition. English coverage/
specialist flags averaged 2.85 per input across all conditions; that heuristic is not a linguistic
error rate. Non-manual, spatial and facial suggestions have no qualified acceptance.

Summed measured wall time was **57.64 minutes**. The original inference container's measured
cgroup memory peak was **1,566,425,088 bytes (1,493.86 MiB)** under its 4-GiB limit. This includes
file cache, startup/probes and the complete experiment; it is **not process RSS**. The receipt is
`runtime-metrics.json`. Timing includes provider/database overhead and host contention. D's
100/100 JSON validity does not establish superior BSL quality, and B/C's extra context did not
demonstrate a useful translation improvement in this setup.

The experiment retained one fingerprint and 400 unique input/condition pairs. A final UTF-8
validation verified identical English/context and dictionary snapshots across all conditions for
each of the 100 inputs. Every actual candidate snapshot came from `bsldict-v1`. The final lexical
provider filter also explicitly excludes corpus session references. All animation/validation/
learner-distribution flags remain false; all human/reference/accuracy fields remain pending.

Measured files under `artifacts/translation/phase40/`: `experiments.jsonl`, `model-comparison.json`,
`evaluation-metrics.json`, `experiment-summary.csv`, `artifact-validation.json`,
`runtime-metrics.json`, `database-audit.json` and `integration-results.json`. Rerunning the completed
management command skipped all 400 pairs and preserved the output file. JSONL is UTF-8; a first
post-hoc Windows default-codepage read failed on the em dash, then explicit UTF-8 reading validated
all original bytes without modifying model outputs.

The initial model download timeout, failed host-port 501 probe and successful internal path are
recorded in LOCAL_LLM_ASSESSMENT. A startup guard separately rejected an explicitly synthetic bad
checksum fixture; the final real checkpoint passed the guard, loaded and generated again. Live
HTTP/PostgreSQL/private-review/infrastructure checks passed after the final rebuild. React tests
and real Vite/API proxy checks passed. A browser visual inspection could not run because the
browser access host was unavailable; no visual acceptance is claimed.

## Measurement and reproducibility

`experiments.jsonl` retains full source/proposals, raw responses, provider errors, token usage,
finish reasons, source/licence provenance and wall time for every input/condition. A failed raw
model response has `model_schema_valid: false`, even when the server stores a valid envelope with
an empty safe proposal. There are no silently repaired successes. All authoritative language scores
remain null. The experimental fingerprint prevents mixing input/model/prompt/checkpoint versions;
resuming skips completed pairs, including failures.

After the full run, reproduce the technical aggregates with:

```powershell
.venv/Scripts/python.exe scripts/report_phase40.py
```

It rejects duplicate pairs, mixed fingerprints, changed source/context between conditions and an
incomplete 100-by-four run. `--allow-partial` is only for explicitly labelled progress diagnostics.
The output includes per-condition counts, wall-time mean/median/nearest-rank P95, nonempty gloss/
selected-ID counts, retrieved-source counts and the observed unsupported-term burden. The CSV
is a compact technical index; JSONL contains the original raw outputs. See README for model,
licensed reference import and resumable evaluation commands.

## Human acceptance

An authorised qualified BSL reviewer still needs to supply reference translations and assess
meaning, omissions, specialist terminology, grammar, space, non-manual information and sign
choices, followed by appropriate Deaf-user evaluation. Synthetic review fixtures test only
permissions/history mechanics. They never become linguistic reference examples. No learner
asset, animation mapping, model training or restricted-source motion extraction was enabled.

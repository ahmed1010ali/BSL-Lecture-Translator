# Local language-model assessment — 2026-12-07

The official **Qwen2.5-0.5B-Instruct-GGUF Q4_K_M** checkpoint actually loaded and generated local
structured research JSON using CPU llama.cpp. This is a hardware/structured-output baseline,
not a BSL-trained model or an endorsement of its linguistic output.

## Actual machine and runtime

Fresh CIM/NVIDIA observations are saved in `artifacts/translation/phase40/hardware.json`:
Windows 10 Pro 10.0.19045; Xeon E5-2680 v4 2.40 GHz, 14 physical/28 logical cores; approximately
31.92 GiB visible RAM and 6.25 GiB free at that recorded sample; GTX 660 with 2,048 MiB VRAM,
driver 456.71. Free memory changes with other applications. The NVIDIA diagnostic is outside
PATH under `C:\Program Files\NVIDIA Corporation\NVSMI`. No driver, CUDA or host ML-stack change
was made. The old 2-GiB GPU was not used; the inference container exposes no GPU device.

No Ollama executable was found on PATH or at the usual per-user Windows installation location;
no Ollama process was observed and the configured local API was unavailable. The pre-existing
optional Compose Ollama definition remains available but unprovisioned. Installing Ollama would
require the official Windows installer or the pinned Compose research profile, enough disk/RAM
for an explicitly selected licensed model and a reachable local API. No global installation or
automatic `ollama pull` was performed. See [official Windows documentation](https://docs.ollama.com/windows).
The current Windows guide specifies Windows 10 22H2+, at least 4 GB for the application plus
model storage, and NVIDIA driver 551.61+ for its NVIDIA path; this machine's 456.71 driver is
older. CPU inference avoided assuming compatibility or changing that driver. The provider adapter
reports actual availability and can use installed Ollama models later.

The executed official CPU image is pinned to
`ghcr.io/ggml-org/llama.cpp@sha256:fd349ea1bebb5b2eb1e31987260d955261d6c9f2d72bf7768d7922e76f0dcb1a`.
Its observed server reports **1.1.1-dev, build 13043, commit 6606b17dd**, Linux x86_64. Configuration:
eight CPU threads, one slot, 4,096-token context, 384 maximum output tokens, temperature 0,
seed 42, zero GPU layers, 4-GiB cgroup memory limit. There is no external inference or fine-tuning.

## Checkpoints and licence choices

| Candidate inspected | Licence / actual availability | Decision in this phase |
|---|---|---|
| [Official Qwen2.5-0.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) | Exact official Q4_K_M file available; card declares Apache-2.0 | Downloaded, SHA-verified, loaded and evaluated. Small enough for the observed free-RAM margin and CPU baseline. |
| [Official Qwen2.5-1.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/main) | Real GGUF file listing, Apache-2.0 model card | Plausible later CPU comparison with more RAM/time; not downloaded or benchmarked. No linguistic ranking inferred from size. |
| [Gemma 3 1B instruction model](https://huggingface.co/google/gemma-3-1b-it) | Official weights repository exists; access requires accepting Gemma usage terms | No acceptance bypass, download or benchmark. Custom model licence, not a blanket Apache grant. |
| [Llama 3.2 1B Instruct](https://huggingface.co/meta-llama/Llama-3.2-1B-Instruct) | Official weights repository exists with gated access, Llama 3.2 Community Licence and acceptable-use conditions | Not downloaded or benchmarked. Separate access/redistribution conditions would need audit. |

Larger CPU quantisations might fit nominal system RAM, but free RAM was much smaller while the
web/database/capture environment was present. Only the selected small checkpoint has measured
runtime evidence here. General-family multilingual ability is not demonstrated English-to-BSL
competence, and licences must be checked per checkpoint rather than extrapolated across a family.

## Exact transfer, operation and failed attempts

`provenance/phase40-models.json` pins revision `9217f5db79a29953eb74d5343926648285ec7e67`,
file `qwen2.5-0.5b-instruct-q4_k_m.gguf`, **491,400,032 bytes**, SHA-256
`74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.
Private storage: `datasets/translation-models/phase40/`, including the model card/evidence manifest.
Weights are excluded from Git and application builds. No restricted BSL recordings were acquired.

The first streaming transfer timed out after 121,110,528 bytes. The explicit Phase 4 downloader
resumed in bounded four-MiB HTTP ranges, checked 206/Content-Range and the complete final SHA
before promotion. It rejects ignored ranges and corrupt files; unit tests exercise these paths.
The final Compose entrypoint rechecks the exact checkpoint hash before starting the server.
There is no download-on-start behaviour.

An initial direct host-port 8090 `/v1/models` probe returned HTTP 501, including an elevated retry.
Its cause was not established. Container/internal-network probes returned real HTTP 200, listed
the expected alias and generated JSON successfully. The final service has **no published model
port**; Django calls `http://llm:8080` over the internal network. The server's deprecated
`--no-webui` alias warning is retained; it did not prevent startup. Do not route private material
to a public service to work around a local provider failure.

The direct internal probe took **6.74 seconds** and produced schema-valid JSON with unresolved
gloss and repeated alternatives. That demonstrates execution, not useful BSL. The full paired
experiment records, validity/failure counts, elapsed-time distributions and memory observations
are in [TRANSLATION_EVALUATION_REPORT](TRANSLATION_EVALUATION_REPORT.md). Invalid or truncated
responses are retained as failures; no repair is reported as original model success.


Final measured outcome: 400 requests on 100 paired inputs, 344 valid original JSON proposals and
56 token-limit failures; 57.64 summed wall minutes. Container cgroup peak was 1,493.86 MiB,
including file cache (not process RSS). Only two valid responses populated the gloss field; both
contained full English/context sentences. No linguistic usefulness or BSL accuracy was established.
The final hash-guarded service was recreated healthy with no host port and passed live inference
again. Exact per-condition measurements and failure interpretation are in the evaluation report.

Project services were stopped after verification, with data/volumes preserved; see
`artifacts/phase40-services-stopped.json` and README startup commands.

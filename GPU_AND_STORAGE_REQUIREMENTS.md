# GPU, CPU and storage requirements

2026-12-09. Fresh read-only measurements in `artifacts/translation/phase51/hardware.json`,
`nvidia-smi.csv`, `runtime.json`, `docker-resources.json` and capture-resource receipts.
Resource availability is a timestamped snapshot, not a reservation.

| Item | Actual current observation |
| --- | --- |
| OS / application Python | Windows 10 Pro 10.0.19045 / Python 3.13.12 |
| CPU | Xeon E5-2680 v4, 14 cores / 28 logical threads, 2.4-GHz advertised clock |
| CPU feature probe | Windows reports SSE2, AVX, AVX2 available; AVX512F unavailable |
| RAM visible / available at sample | 31.92 / approximately 7.00 GiB |
| GPU | NVIDIA GTX 660, 2,048 MiB total; 976 MiB free at sample |
| Driver | NVIDIA 456.71; CIM 27.21.14.5671 |
| Free C: | 11,789,258,752 bytes, approximately 10.98 GiB |
| Free D: | 212,608,245,760 bytes, approximately 198.01 GiB |
| Docker engine resource ceiling | 28 CPUs, 16,722,767,872 bytes RAM (approximately 15.57 GiB), Linux/x86_64, engine 29.4.3 |
| Existing capture container limit | 8 CPUs / 4,294,967,296 bytes RAM; stopped |
| Project workloads | All nine Compose containers exited; none started for this phase |

Docker's visible ceiling is not actual reserved/free host RAM. CIM's virtualization flag
was false despite the working Docker read-only engine query; no conclusion that Docker
is unavailable, BIOS changes or allocation modifications followed. Initial sandbox CIM
queries were denied; scoped read-only queries succeeded. Docker's first hand-written JSON
template lost key quoting in Windows argument passing; the raw result is retained, with
normalised measured fields in the acceptance receipt.

## Runtime compatibility

NVIDIA lists GTX 660 at **compute capability 3.0**. CUDA 11 removed sm_30 support;
modern CUDA targets used by the investigated models do not support it. Installing a new
driver cannot add missing architecture support or VRAM. No legacy unofficial wheel,
driver upgrade or source build was attempted.
[NVIDIA legacy list](https://developer.nvidia.com/cuda/gpus/legacy),
[CUDA 11 release notes](https://docs.nvidia.com/cuda/archive/11.0/cuda-toolkit-release-notes/index.html).

Actual PyPI metadata reports Torch **2.15.0**, Python >=3.11 and a Windows cp313 wheel.
This verifies availability, **not** a CPU import/forward pass or compatibility with old
research packages. The public start page still displays an older selector; do not use it
to claim a tested version. Torch/NumPy/MediaPipe/psutil are absent from the stable Django
environment; existing isolated capture assets/containers are separate. A future permitted
small CPU experiment needs its own audited environment. [Package metadata](https://pypi.org/pypi/torch/json).

## Practical capabilities and conditional GPU tiers

| Configuration | Appropriate next scope and limit |
| --- | --- |
| Current CPU-only path | Actual annotation CRC/hash/parsing/inventory completed. CPU phrase retrieval and bounded pose preprocessing are plausible; real pose FPS, small-model training and learned inference are **unmeasured**. Keep within current free RAM |
| Current GTX 660 / 2 GB | NO-GO for the selected modern GPU stacks and meaningful modern sign/video fine-tuning |
| 12 GB VRAM | Candidate for profiling a small landmark model at batch 1/short sequences. VideoX lists generic 12-GB inference environments; not proof of SignRefine training or complete BSL suitability |
| 16 GB | More room for small motion batches, subject to actual activation/encoder measurements. No sufficiency guarantee |
| 24 GB | Sensible class to evaluate a small custom motion model later. Generic VideoX 24-GB support is documented; full-resolution signing fidelity/training is not measured |
| 32 GB | Larger activation/sequence headroom; still requires actual compatible kernels, CPU RAM, data throughput and profiling |
| 48 GB | Candidate for larger tokenizers/models or controlled rendering investigation. Does not establish that a 1.3B video model plus encoder/activations or full fine-tuning fits. SignRefine reports multi-GH200 training |

These are **conditional experiment envelopes**, not hardware purchase recommendations.
VRAM size alone omits compute generation, memory bandwidth, precision/kernel support,
CPU RAM, input length and checkpoint activation strategy. See parameter-state arithmetic
in [training feasibility](BSL_TRAINING_FEASIBILITY_REPORT.md).

## Storage and cost

D: can hold a cleared <=2-GiB pilot and small motion research assets; the approximately
598.6-GB SignVerse current-tree inventory does not fit. Hansard's approximately 48.6-GB
compressed release would need extraction/copies and is not cleared. C: has insufficient
headroom for the approximately 19-GB Wan package plus runtime/cache; no download occurred.
Do not spend the remaining disk on mixed-language/uncleared data. Plan separate raw,
derived, filtered, split/normalisation and checkpoint retention; JSON may exceed the dense
numeric storage floors substantially.

For orientation only, [Runpod's dated public price page](https://www.runpod.io/pricing)
lists RTX A6000 48 GB at USD 0.69/h, A40 48 GB at USD 0.59/h, L40S 48 GB at USD 1.09/h,
and RTX 5090 32 GB at USD 1.39/h. Availability, region, cloud tier, disk, tax and pricing
can differ at checkout. At the displayed A6000 rate, 30 minutes of GPU time is USD 0.345
before extras; this is arithmetic, not a booked/quoted experiment. Training total remains
unknown without measured hours. No account, instance, upload, reservation or purchase made.

Local inference after training elsewhere may remove per-translation API fees for a small
permitted model, but CPU latency/quality are not demonstrated. Photorealistic diffusion
would remain a separate expensive stage. Cloud transfer needs source/participant permission
for the processing environment; a commercial model licence alone does not grant it.

# SignSparK hardware assessment - 2026-12-08

Fresh CIM/NVIDIA/storage observations are in `artifacts/translation/phase42/hardware.json`.
No weights, CUDA package or PyTorch package was installed to obtain these observations.

| Item | Actual observation |
|---|---|
| OS | Windows 10 Pro 10.0.19045 |
| CPU | Xeon E5-2680 v4, 14 physical / 28 logical cores |
| Visible / free RAM at sample | 31.92 / 6.60 GiB |
| GPU / VRAM | GeForce GTX 660 / 2,048 MiB |
| NVIDIA driver | 456.71 |
| CUDA compiler on PATH | not found; this is not proof of an installed toolkit elsewhere |
| Free D: project disk | 212,790,235,136 bytes, about 198.18 GiB |
| Free C: disk | 11,496,394,752 bytes, about 10.71 GiB |
| Application Python | 3.13.12; torch/numpy distributions not installed in the web environment |

The three published checkpoint files total **16,742,608,923 bytes**, approximately 16.74 decimal
GB / 15.59 GiB, from Hugging Face LFS metadata. Each stream is about 5.58 GB. These are file sizes,
not measured VRAM or process RAM. No inference RAM/VRAM peak is available.

The inspected release targets Python 3.10, `torch==2.10.0+cu128`, `torchvision==0.25.0+cu128`,
NumPy 2.2.6 and additional text/ODE/data dependencies. The existing app was not altered to match
that environment. NVIDIA's [legacy capability table](https://developer.nvidia.com/cuda/gpus/legacy)
places GTX 660 at compute capability 3.0. The published CUDA 12.8/PyTorch stack cannot be assumed
to support this legacy GPU/driver; 2 GiB is also below a stream's reported FP32-scale weight size.
No driver upgrade or GPU inference was attempted.

`dist_util.dev()` has a CPU fallback and selects Gloo for CPU distributed setup. This is static
source evidence, **not a successful CPU checkpoint load**. The loader reads a complete checkpoint
into a bytes buffer before `torch.load`, while an instantiated model/text encoder also resides in
memory. State-dict/buffer/module copies and activations mean the observed 6.60 GiB free RAM is
not a demonstrated safe budget. CPU paging or throughput was not benchmarked. D: has room for
the files, but disk capacity does not establish runtime feasibility; C: is too constrained for
placing the complete weight set plus dependencies/cache there.

`sample_all.py` already launches hand/body/face sequentially in separate processes, reducing
simultaneous stream residency. However, its broad batch/evaluation defaults should not be used
for a first feasibility test. An authorised test should use one stream, one sample, batch one,
an explicitly bounded sequence, pre-provisioned encoder/tokenizer and an offline isolated worker.
No AMP/autocast/half-precision path is selected in the inspected sampling entry point. FP16/BF16
memory savings and this CPU/GPU's kernel support remain untested; changing dtype is not evidence
of checkpoint compatibility.

Actual independent execution used a clean `--without-pip` environment under ignored
`artifacts/translation/phase42/adapter-env`, running the dependency-free audit/adapter scaffold.
This is **not** the upstream ML inference environment and contains no model. After rights and
language configuration are established, a separate Python 3.10 research environment/container
would still need audited, pinned dependencies and compatible hardware. No model environment
is installed automatically by a web request or provider preflight.

See [NVIDIA compatibility documentation](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html)
and the pinned upstream `environment.yml` / `requirements.txt` for the actual software target.

# Phase 3 hardware assessment

Observed on 2026-12-06; host receipt: `artifacts/phase3-host.json`. Values are snapshots.

| Component | Actual observation |
|---|---|
| OS | Windows 10 Pro, 10.0.19045 |
| CPU | Intel Xeon E5-2680 v4 @ 2.40GHz; 14 physical cores, 28 logical processors |
| RAM | 34,272,137,216 bytes installed (31.92 GiB); 7,430,000,640 bytes free at assessment |
| C: storage | 36,788,158,464 free / 261,502,353,408 bytes |
| D: storage, project | 224,464,756,736 free / 249,964,785,664 bytes |
| E: storage | 995,414,704,128 free / 1,000,202,039,296 bytes |
| GPU | NVIDIA GeForce GTX 660, 2,048 MiB VRAM |
| Driver | NVIDIA 456.71; `nvidia-smi` advertises CUDA 11.1 compatibility; `nvcc` absent |
| GPU monitoring | Utilisation reports N/A; no reliable GPU-utilisation measurement available |
| Native Python | Project `.venv`: Python 3.13.12; base executable from `E:\minconda` |
| Node | 24.15.0 |
| WSL | WSL2, Ubuntu and docker-desktop available/running; Ubuntu Python 3.12.3 |
| Docker | Engine 29.4.3; Linux engine exposes 28 CPUs and 16,722,767,872 bytes RAM |
| Native media tools | Blender and FFmpeg not found on PATH; no host install performed |
| Isolated media tools | Debian Blender 3.4.1; FFmpeg/FFprobe 5.1.9-0+deb12u1; Python 3.13.12 control process, Blender Python 3.11 |
| Ollama | Executable/installed application not found; localhost:11434/api/tags refused connection; no available models evaluated |

## Dependency and execution choices

Use CPU Cycles and software libx264. The media service is independently capped at four CPUs,
3 GiB RAM, concurrency one; no NVIDIA device, Docker socket or host executable is mounted.
The GTX 660 and driver do not establish compatibility with a current ML/CUDA/Blender stack.
`h264_nvenc` appearing in FFmpeg's compiled encoder list does not establish working GPU encoding.
No CUDA/PyTorch/model stack or new Ollama model was installed. GPU metrics are null, never
reported as zero utilisation or accelerated rendering.

Available software encoders include libx264, libx265, PNG, qtrle and ProRes. The prototype uses
RGBA PNG, lossless alpha qtrle MOV, and H.264/yuv420p MP4 with original AAC packets copied.
Four-sample CPU Cycles renders are intentionally rough technical tests. They are not a quality
or throughput estimate for realistic educational signing, high-frame-rate rendering or ML inference.

Blender's Debian glTF importer needed `python3-numpy`; its removed `np.bool` alias is restored
only inside the isolated Blender script. Optional denoising is disabled because this build lacks
OpenImageDenoiser. Both initial failures are retained in the development record. Media dependencies
are in `research/studio`, outside core web requirements.

Recheck hardware with `Get-CimInstance Win32_Processor`, `Get-CimInstance Win32_OperatingSystem`,
`Get-CimInstance Win32_LogicalDisk`, `nvidia-smi`, `wsl --list --verbose`, `docker info`, and
`docker compose run --rm --no-deps studio_worker blender --version`.

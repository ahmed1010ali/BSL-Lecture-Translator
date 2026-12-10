# Foundation environment audit

For the 2026-12-06 Phase 3 reassessment and actual isolated Blender/FFmpeg/Ollama observations,
read [HARDWARE_ASSESSMENT.md](HARDWARE_ASSESSMENT.md). The original snapshot below is retained
with its original date; available memory/storage change with workload.

Inspected 2026-12-05, using Windows CIM, tool version commands, NVIDIA's installed
diagnostic utility and the running Docker engine. No model, GPU workload or translation
engine was started. These are observations of this workstation, not deployment minimums.

| Item | Observed result |
|---|---|
| Host OS | Microsoft Windows 10 Pro, 64-bit, 10.0.19045 |
| CPU | Intel Xeon E5-2680 v4 @ 2.40GHz; 14 physical cores, 28 logical processors |
| RAM | 31.92 GiB installed; 5.29 GiB free at inspection (changes with workload) |
| Project disk D: | 232.80 GiB total; 209.34 GiB free at inspection |
| System disk C: | 243.54 GiB total; 40.39 GiB free at inspection |
| Disk E: | 931.51 GiB total; 927.05 GiB free at inspection |
| Python | 3.13.12; project-local .venv present |
| Node / npm | Node 24.15.0; npm 12.0.2; use npm.cmd in this PowerShell environment |
| Docker | CLI/server 29.4.3; bundled Compose 5.1.3; Docker Desktop Linux engine running |
| Docker resources | x86_64, 28 CPUs reported; 16,722,767,872 bytes (~15.57 GiB) memory available to the engine |
| GPU | NVIDIA GeForce GTX 660, 2,048 MiB VRAM |
| GPU driver | NVIDIA 456.71; Windows driver version 27.21.14.5671 |
| GPU diagnostic | Found outside PATH at C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe |
| FFmpeg / FFprobe | Neither executable found on PATH; no video processing capability claimed |

The GPU was identified only. CUDA toolkit compatibility, container GPU passthrough,
compute capability for any future model and pose/render performance have not been tested.
Phase 1 runs CPU-only and does not install ML packages. FFmpeg/FFprobe are not required for
the foundation; their installation and verification precede later media-processing work.

## Repeating the audit

Run in a normal PowerShell session with permission to read local CIM information:

```powershell
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,OSArchitecture,TotalVisibleMemorySize,FreePhysicalMemory
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion
Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | Select-Object DeviceID,Size,FreeSpace
python --version
node --version
npm.cmd --version
docker --version
docker compose version
docker info --format 'OS={{.OperatingSystem}} CPUs={{.NCPU}} RAM={{.MemTotal}}'
Get-Command ffmpeg,ffprobe,nvidia-smi -ErrorAction SilentlyContinue
& 'C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe' --query-gpu=name,driver_version,memory.total --format=csv,noheader
```

The managed sandbox initially denied CIM and Docker configuration/engine access; scoped
host reads succeeded. No machine policy or global Git configuration was changed. Repository
Git defaults are local: core.autocrlf=false (with .gitattributes), core.safecrlf=warn,
pull.ff=only, fetch.prune=true. User identity and credentials were not changed.

Phase 2.1 added an isolated `research/video` test image. An actual network-disabled run used
FFmpeg 5.1.9-0+deb12u1 to compose and fully decode a 2-second synthetic fixture. This does not
install FFmpeg on the Windows host or in the lean Django image. Future authorised institution
MP4 ingestion requires FFprobe in the chosen private validation environment.


## Phase 4.0 local model observations - 2026-12-07

Fresh CIM/NVIDIA measurements are in `artifacts/translation/phase40/hardware.json`. The same
Xeon E5-2680 v4 (14 cores / 28 threads), GTX 660 2-GiB / driver 456.71 and Windows 10 Pro
10.0.19045 were observed. Visible RAM is about 31.92 GiB; free RAM at that later sample was
about 6.25 GiB while services were present. No Ollama executable on PATH/usual per-user path or
running Ollama API was available. A pinned official CPU llama.cpp container actually executed
the licensed Qwen2.5-0.5B Q4_K_M checkpoint with eight threads and a 4-GiB limit. No GPU/driver
change or core ML-stack installation occurred. LOCAL_LLM_ASSESSMENT.md records exact versions,
checkpoint hashes, official installation requirements and actual failures; the evaluation report
records measured processing times. The existing isolated capture image still passes Django's
import/system check; its capture packages were not replaced.

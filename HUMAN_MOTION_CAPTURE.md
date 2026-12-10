# Local human motion capture

The capture pipeline is implemented; **actual human acceptance is pending an authorised recording**. No human capture performance, sign-language recognition or translation accuracy is claimed. The supplied short demonstrations use explicitly labelled original synthetic data.

## Runtime and provider audit

Current official MediaPipe documentation describes [Holistic](https://developers.google.com/edge/mediapipe/solutions/vision/holistic_landmarker) and separate [Pose](https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker?tab=Python), [Hand](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker?tab=Python) and [Face](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker?tab=Python) Tasks. The installed 1.3.0 SDK exposes HolisticLandmarker. This implementation selects the separate Tasks to retain explicit hand-to-body association, independent missing detections and facial coefficients. It uses 33 body, 21 landmarks per hand and 478 face points when detected; no missing channel is silently filled by a different detector or synthetic gesture.

Actual Linux Python 3.13 compatibility was verified in a separate image: MediaPipe 1.3.0, NumPy 2.5.5 and OpenCV-contrib 5.1.0.95. All three model bundles loaded and executed on CPU. The web environment keeps its existing Django requirements. The resolved capture lock is `research/phase32/requirements.txt`; do not install it into the web virtual environment. A GLES loader library is required even when the selected execution delegate is CPU.

[RTMPose WholeBody](https://github.com/open-mmlab/mmpose/tree/main/projects/rtmpose) and the [MMPose installation requirements](https://mmpose.readthedocs.io/en/latest/installation.html) were inspected as alternatives. Their PyTorch/MMCV stack, detector dependency and different topology/coordinate assumptions require a separate adapter and model-specific audit. No RTMPose weights, CUDA environment or unverified 2D-to-3D lifting were installed. It is not shown as a working provider. The `CaptureProvider` protocol and allowlisted provider factory permit a future reviewed adapter; unknown providers fail explicitly.

## Installation and startup

Prerequisites: the existing Phase 1/3.1 development environment, the approved registered educator and the checksum-verified `bsl-avatar-quality:0.31` base image. Follow README's Phase 3.1 commands first on a fresh machine. Preserve `.env` privately.

```powershell
# Explicit download only: three model files, approximately 21 MB in total.
.venv/Scripts/python.exe scripts/fetch_phase32_models.py
docker compose --profile capture build capture_worker
docker compose --profile capture up -d --build --wait
```

The model pins and model-specific licence references are in `provenance/phase32-models.json`. Downloads live in ignored `datasets/capture-models/phase32/`; the provisioning script checks published sizes/SHA-256 and saves pinned model cards. The selected cards declare Apache-2.0: [pose](https://huggingface.co/litert-community/MediaPipe-PoseLandmarker-Full), [hand](https://huggingface.co/litert-community/MediaPipe-HandLandmarker-Full), [face](https://huggingface.co/litert-community/MediaPipe-FaceLandmarker). The cards are linked by current official Task documentation. This model copyright audit does not clear recordings, performer privacy, model training or production use of any captured content.

On this Windows installation, when Docker plugin discovery is unavailable, use the existing `.docker-local` configuration and the bundled executable described in README. Its equivalent command prefix is:

```powershell
$env:DOCKER_HOST='npipe:////./pipe/dockerDesktopLinuxEngine'
$env:DOCKER_CONFIG="$PWD\.docker-local"
& 'C:\Program Files\Docker\cli-plugins\docker-compose.exe' --profile capture up -d --wait
```

The capture worker has eight CPU/4 GiB limits, dropped capabilities, no-new-privileges, read-only models/assets/code mounts and no published port. Its Docker network is internal; PostgreSQL/Redis also retain their existing application network. No recording is uploaded to an external AI service. Other services and models are independent. The pipeline does not flip pixels; the coordinate contract's “unmirrored” describes that operation, not verification of an original camera/selfie setting. Original-source mirroring and anatomical hand identity still require review.

## Authorise, upload, extract and review

1. Use an existing local account and a short single-person recording you own or are explicitly permitted to process. Prefer a stable front view with visible hands, head and shoulders; estimated monocular depth remains uncertain. Webcam intake is deferred; no camera permission is requested.
2. Record real copyright, privacy/likeness and applicable contractual permissions in the existing media-scope registry (`import_permission_review`; see PHASE21_SETUP.md). Unknown/prohibited decisions remain blocked. Calculate the exact lowercase hash using `(Get-FileHash -Algorithm SHA256 path-to-video.mp4).Hash.ToLowerInvariant()`.
3. Fill `examples/capture-permission-review.template.json` with actual evidence and an existing reviewed licence key. Keep the completed manifest in ignored `artifacts/studio/private/capture-review.json`, accessible through the private studio mount. Run `docker compose exec -T backend python manage.py review_capture /data/studio/private/capture-review.json`. This binds the existing decisions to that file/owner; it does not create allowed permissions.
4. Open `http://localhost:5173/capture`, sign in, select the registered MakeHuman educator and upload the exact MP4. No transcript is required. Select the private session and queue local extraction/retargeting. Input byte, MP4, dimensions, sixty-second duration and file integrity checks run before inference/rendering.
5. Inspect original video/landmarks and the actual avatar with a shared clock, raw/filtered views, playback speed, frame stepping, skeleton overlay and tracking warnings. Filter controls apply to a new run. Missing body calibration produces actual observations and `needs_review`; it never borrows the synthetic calibration as a human result.
6. Export only the outputs covered by the exact current permissions. Revoke permissions to block the next read/export request. Review BSL meaning and non-manual markers separately with qualified reviewers; capture does not validate language.

Intake requires storage, research and participant clearance. Extraction additionally checks motion extraction, retargeting, derivatives and visualisation. Raw/filtered motion export checks motion-data redistribution. Animated GLB export checks both motion and avatar redistribution. Avatar-video export checks avatar redistribution; original/overlay comparison export additionally checks original-video redistribution. None is inferred from upload or an avatar's CC0 licence.

## Reproduce the synthetic calibration

This workflow uses only the original analytical fixture. It requires the downloaded pinned
models, the Phase 3.1 native educator/rig/assets and the built capture image described above.
It does not require a human recording or create recording permissions. Preserve the current
output directory separately before rerunning if its existing review files are needed.

```powershell
docker compose --profile capture run --rm --no-deps capture_worker python /capture-tools/calibrate.py prepare
docker compose --profile capture run --rm --no-deps capture_worker python /capture-tools/calibrate.py render --branch raw
docker compose --profile capture run --rm --no-deps capture_worker python /capture-tools/calibrate.py encode --branch raw
docker compose --profile capture run --rm --no-deps capture_worker python /capture-tools/calibrate.py render --branch filtered
docker compose --profile capture run --rm --no-deps capture_worker python /capture-tools/calibrate.py encode --branch filtered
docker compose --profile capture run --rm --no-deps capture_worker python /capture-tools/calibrate.py compare
# Recheck existing files without recomposing or rerendering:
docker compose --profile capture run --rm --no-deps capture_worker python /capture-tools/calibrate.py compare --collect-only
```

Each render writes 720 real PNG frames. The measured CPU render passes took approximately
43 minutes per branch on this host; this is not a real-time demonstration. The final step
validates dimensions, duration, frame count, encoder hashes and full decoding of all eight
MP4s, records six screenshot hashes, and writes `artifacts/studio/phase32/review.html`.
Open that HTML file directly for the static gallery. All outputs are explicitly synthetic
and require user visual review. The original-human comparison remains pending.

## Jobs, recovery and limitations

Phase 3.3 adds two opt-in API/CLI configuration fields: `boundary_mode=preserve` retains actual
clip endpoint poses while keeping tracking-loss transitions; `joint_filter=one_euro` filters
derived finger flexion adaptively after angle reconstruction. Defaults remain `neutral` and
`none`. Neither setting grants source rights. The CG experiment reduced speed warnings but
slightly worsened true wrist error, so it is not a default or linguistic-quality recommendation.
The alternate Holistic graph remains a research-only candidate outside the web provider
allowlist. See PHASE33_HANDTALK_EXPERIMENT.md and MOTION_WARNING_ANALYSIS.md.

Each run has an input hash, new UUID/lease directory, raw observations, filtered derivatives, measured reports and bound output hashes. Long-running children recheck revocation/cancellation; incomplete outputs are not published. To recover stale queued/running leases after checking worker health:

```powershell
docker compose exec -T backend python manage.py recover_capture_jobs
```

The command rechecks file permissions and the exact source. Completed versions are retained. There is no unrestricted local-path/URL importer, unsafe pickle/NPZ loader or public permission editor. Current capture is a single-performer prototype; crowded scenes, identity ambiguities, occlusion, source mirroring, severe perspective and fast finger motion require review. No inference success on a real person is claimed until an authorised human test is supplied.

Stop temporary services without removing data:

```powershell
docker compose --profile capture stop
```

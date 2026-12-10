from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_reference_media_excluded_from_application_build():
    ignored = (ROOT / ".dockerignore").read_text()
    assert "references" in ignored.splitlines()
    prohibited = {".pth", ".onnx", ".pkl", ".mp4", ".blend", ".sigml", ".ttf", ".jar"}
    for directory in ("backend", "frontend/src"):
        assert not [p for p in (ROOT / directory).rglob("*") if p.suffix in prohibited]


def test_required_project_documents_exist():
    for name in (
        "AGENTS.md",
        "PROJECT_PLAN.md",
        "ARCHITECTURE.md",
        "REFERENCE_AUDIT.md",
        "LICENSING.md",
        "DEVELOPMENT_STATUS.md",
    ):
        assert (ROOT / name).is_file(), name


def test_private_data_and_credentials_are_excluded_from_git():
    import subprocess

    paths = [
        "datasets/private.csv",
        "uploads/lecture.mp4",
        "weights/model.onnx",
        "downloads/private-model.gguf",
        "generated/output.mp4",
        ".env",
        "secrets/api.json",
        "credentials-local.json",
    ]
    result = subprocess.run(
        ["git", "check-ignore", "--stdin", "-z"],
        input="\0".join(paths).encode(),
        capture_output=True,
        cwd=ROOT,
        check=True,
    )
    assert set(result.stdout.decode().rstrip("\0").split("\0")) == set(paths)

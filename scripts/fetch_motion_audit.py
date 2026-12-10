"""Bounded explicit documentation/API requests; never downloads motion, videos or weights."""

import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "datasets/motion-audit/evidence"
SOURCES = {
    "hf-bsl-model-search.json": "https://huggingface.co/api/models?search=bsl&limit=50",
    "hf-en-bsl-card.md": "https://huggingface.co/dapooni/sorsolingo-mt-en-bsl/raw/main/README.md",
    "hf-en-bsl-api.json": "https://huggingface.co/api/models/dapooni/sorsolingo-mt-en-bsl",
    "hf-bsl-en-card.md": "https://huggingface.co/dapooni/sorsolingo-mt-bsl-en/raw/main/README.md",
    "english2bsl-paper.html": "https://aclanthology.org/2023.ltedi-1.2/",
    "signverse-visualizer-source.py": "https://huggingface.co/datasets/SignerX/SignVerse-2M/resolve/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/scripts/visualize_dwpose_npz.py",
    "signverse-pipeline-caption.py": "https://huggingface.co/datasets/SignerX/SignVerse-2M/resolve/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/scripts/pipeline01_download_video_fix_caption.py",
    "signverse-pipeline-upload.py": "https://huggingface.co/datasets/SignerX/SignVerse-2M/resolve/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/scripts/pipeline03_upload_to_huggingface.py",
    "experiment-sources.md": "https://raw.githubusercontent.com/chrisns/bsl-experiment/ac0aee044e24949382436d798c4cd04f4925fb9d/docs/bsl-data-sources.md",
    "experiment-model-metadata.json": "https://raw.githubusercontent.com/chrisns/bsl-experiment/ac0aee044e24949382436d798c4cd04f4925fb9d/frontend/model_metadata.json",
    "experiment-license.txt": "https://raw.githubusercontent.com/chrisns/bsl-experiment/ac0aee044e24949382436d798c4cd04f4925fb9d/LICENSE",
    "signature-demo.html": "https://iet.open.ac.uk/tetavi/index.html",
    "progressive-readme.md": "https://raw.githubusercontent.com/BenSaunders27/ProgressiveTransformersSLP/master/README.md",
    "spoken-signed-readme.md": "https://raw.githubusercontent.com/sign-language-processing/spoken-to-signed-translation/main/README.md",
    "signgpt.html": "https://cogvis-cvssp.github.io/signgpt/research.html",
    "signverse-original.csv": "https://huggingface.co/datasets/SignerX/SignVerse-2M/resolve/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/Sign-DWPose-2M-metadata_ori.csv",
    "signverse-split.csv": "https://huggingface.co/datasets/SignerX/SignVerse-2M/resolve/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/SignVerse-2M-metadata_split.csv",
    "signverse-processed.csv": "https://huggingface.co/datasets/SignerX/SignVerse-2M/resolve/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/runtime_state/SignVerse-2M-metadata_processed.csv",
    "signverse-upload-progress.json": "https://huggingface.co/datasets/SignerX/SignVerse-2M/resolve/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/runtime_state/archive_upload_progress.json",
    "signverse-metadata.json": "https://huggingface.co/datasets/SignerX/SignVerse-2M/resolve/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/metadata.json",
    "signverse-pose-source.py": "https://huggingface.co/datasets/SignerX/SignVerse-2M/resolve/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/scripts/pipeline02_extract_dwpose_from_video.py",
    "signverse-croissant-shards.csv": "https://huggingface.co/datasets/SignerX/SignVerse-2M/resolve/0c7e956a8471acad3a9cebaeb66bb23bf5deaafa/debug/croissant_shard_manifest.csv",
    "signverse-api.json": "https://huggingface.co/api/datasets/SignerX/SignVerse-2M",
    "signverse-card.md": "https://huggingface.co/datasets/SignerX/SignVerse-2M/raw/main/README.md",
    "signverse-tree.json": "https://huggingface.co/api/datasets/SignerX/SignVerse-2M/tree/main?recursive=true&limit=1000",
    "signverse-code-api.json": "https://api.github.com/repos/SignerX/SignVerse-2M/git/trees/main?recursive=1",
    "signavatars-tree.json": "https://api.github.com/repos/ZhengdiYu/SignAvatars/git/trees/main?recursive=1",
    "signavatars-readme.md": "https://raw.githubusercontent.com/ZhengdiYu/SignAvatars/main/README.md",
    "galt-readme.md": "https://raw.githubusercontent.com/StudioGalt/Sign-Language-Mocap-Archive/main/README.md",
    "galt-license.txt": "https://raw.githubusercontent.com/StudioGalt/Sign-Language-Mocap-Archive/main/LICENSE",
    "galt-summary.md": "https://raw.githubusercontent.com/StudioGalt/Sign-Language-Mocap-Archive/main/catalog/SUMMARY.md",
    "experiment-tree.json": "https://api.github.com/repos/chrisns/bsl-experiment/git/trees/main?recursive=1",
    "experiment-readme.md": "https://raw.githubusercontent.com/chrisns/bsl-experiment/main/README.md",
    "bobsl.html": "https://www.robots.ox.ac.uk/~vgg/data/bobsl/",
    "signature.html": "https://iet.open.ac.uk/projects/signature-bsl",
}


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    receipts = []
    for name, url in SOURCES.items():
        path = EVIDENCE / name
        row = {"file": name, "url": url}
        if not path.exists():
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "BSLLectureTranslatorMetadataAudit/0.22",
                    "Accept-Encoding": "identity",
                },
            )
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    content = response.read(8 * 1024 * 1024 + 1)
                    if len(content) > 8 * 1024 * 1024:
                        raise ValueError("Metadata response exceeds 8 MiB")
                    row["pagination_link"] = response.headers.get("Link")
                    path.write_bytes(content)
            except urllib.error.HTTPError as exc:
                row["http_status"] = exc.code
                receipts.append(row)
                if exc.code in {401, 403, 429}:
                    break  # No automated retries or access restriction bypass.
                continue
            time.sleep(2)
        content = path.read_bytes()
        row.update(sha256=hashlib.sha256(content).hexdigest(), bytes=len(content), http_status=200)
        receipts.append(row)
        print(json.dumps(row), flush=True)
    (EVIDENCE / "receipts.json").write_text(json.dumps(receipts, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

"""Read public package metadata to choose compatible exact Phase 1 pins."""

import concurrent.futures
import json
import urllib.request

PYTHON_PACKAGES = [
    "Django",
    "djangorestframework",
    "celery",
    "channels",
    "channels-redis",
    "daphne",
    "psycopg",
    "redis",
    "pgvector",
    "pytest",
    "pytest-django",
    "ruff",
    "pip-tools",
]
NODE_PACKAGES = [
    "react",
    "react-dom",
    "vite",
    "@vitejs/plugin-react",
    "typescript",
    "tailwindcss",
    "@tailwindcss/vite",
    "@types/react",
    "@types/react-dom",
    "@types/node",
    "vitest",
    "@testing-library/react",
    "@testing-library/jest-dom",
    "jsdom",
]


def inspect(item):
    kind, name = item
    url = (
        f"https://pypi.org/pypi/{name}/json"
        if kind == "python"
        else f"https://registry.npmjs.org/{name}/latest"
    )
    with urllib.request.urlopen(url, timeout=30) as response:
        data = json.load(response)
    if kind == "python":
        info = data["info"]
        if name == "Django":
            versions = [v for v in data["releases"] if v.startswith("5.2.") and v[4:].isdigit()]
            version = max(versions, key=lambda v: int(v.split(".")[-1]))
            with urllib.request.urlopen(
                f"https://pypi.org/pypi/Django/{version}/json", timeout=30
            ) as response:
                info = json.load(response)["info"]
        else:
            version = info["version"]
        return dict(kind=kind, name=name, version=version, python=info.get("requires_python"))
    return dict(
        kind=kind,
        name=name,
        version=data["version"],
        engines=data.get("engines"),
        peers=data.get("peerDependencies"),
    )


if __name__ == "__main__":
    items = [("python", n) for n in PYTHON_PACKAGES] + [("node", n) for n in NODE_PACKAGES]
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        for result in executor.map(inspect, items):
            print(json.dumps(result))

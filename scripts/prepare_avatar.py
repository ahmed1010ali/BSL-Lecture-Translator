"""Extract only the selected CC0 glTF and its bounded local dependencies."""

import hashlib
import json
import pathlib
import zipfile

archive = pathlib.Path("datasets/avatar-audit/universal-base-standard.zip")
target = pathlib.Path("artifacts/studio/avatar/source")
target.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(archive) as bundle:
    model = next(
        n for n in bundle.namelist() if n.endswith("Godot - UE/Superhero_Male_FullBody.gltf")
    )
    prefix = model.rsplit("/", 1)[0] + "/"
    document = json.loads(bundle.read(model))
    corrections = []
    for dependency in document["buffers"] + document.get("images", []):
        name = dependency["uri"]
        if pathlib.PurePosixPath(name).name != name or ":" in name or "\\" in name:
            raise ValueError("Nonlocal glTF dependency")
        upstream = prefix + name
        if upstream not in bundle.namelist():
            # The distributed glTF references two normal-map aliases absent from its ZIP.
            alternate = name.replace("_png.png", ".png")
            upstream = prefix + alternate
            if upstream not in bundle.namelist():
                raise ValueError(f"Missing dependency: {name}")
            corrections.append({"reference": name, "archive_file": alternate})
        item = bundle.getinfo(upstream)
        if item.file_size > 32 * 1024 * 1024 or item.is_dir():
            raise ValueError("Oversized dependency")
        (target / name).write_bytes(bundle.read(item))
    (target / "avatar.gltf").write_text(json.dumps(document), encoding="utf-8")
    licence = bundle.read(next(n for n in bundle.namelist() if n.endswith("License_Standard.txt")))
    (target / "LICENSE.txt").write_bytes(licence)
    manifest = {
        "source": "https://quaternius.com/packs/universalbasecharacters.html",
        "author": "Quaternius",
        "licence": "CC0-1.0",
        "selected": model,
        "archive_sha256": hashlib.file_digest(archive.open("rb"), "sha256").hexdigest(),
        "licence_sha256": hashlib.sha256(licence).hexdigest(),
        "nodes": [n.get("name") for n in document["nodes"]],
        "skin_joint_count": len(document["skins"][0]["joints"]),
        "source_morph_target_count": sum(
            len(p.get("targets", [])) for m in document["meshes"] for p in m["primitives"]
        ),
        "dependency_alias_corrections": corrections,
        "files": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in target.iterdir()
            if p.is_file()
        },
        "signed_language": "und",
        "linguistic_status": "TEST MOTION - NOT BSL",
    }
    (target.parent / "source-manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in manifest.items() if k not in {"files", "nodes"}}, indent=2))

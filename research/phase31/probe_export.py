import bpy

properties = bpy.ops.export_scene.gltf.get_rna_type().properties
print(
    "ANIMATION_EXPORT_OPTIONS",
    [
        (p.identifier, str(p.default) if hasattr(p, "default") else "")
        for p in properties
        if "slide" in p.identifier or "frame" in p.identifier
    ],
)
print(
    "DENOISER_OPTIONS",
    [
        (p.identifier, str(p.default) if hasattr(p, "default") else "")
        for p in bpy.context.scene.cycles.bl_rna.properties
        if "denois" in p.identifier
    ],
)

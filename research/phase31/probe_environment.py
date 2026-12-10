"""Read-only Blender runtime API capability receipt for the isolated extension setup."""

import json

import bpy

print(
    json.dumps(
        {
            "blender": bpy.app.version_string,
            "repository_creation_parameters": [
                p.identifier
                for p in bpy.context.preferences.extensions.repos.bl_rna.functions["new"].parameters
            ],
            "online_access": bpy.app.online_access,
        }
    )
)

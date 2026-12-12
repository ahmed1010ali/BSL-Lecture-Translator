"""Processing operations, independent of linguistic approval and rights decisions."""

MODES = ("extract", "visualise", "avatar")


def processing_mode(value):
    if value not in MODES:
        raise ValueError("Unknown capture processing mode")
    return value

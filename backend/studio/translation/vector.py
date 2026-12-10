"""Nullable pgvector storage; SQLite text keeps unit tests independent of a vector server."""

import math

from pgvector.django import VectorField


def vector(value):
    if (
        not isinstance(value, list)
        or len(value) != 384
        or any(
            isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x)
            for x in value
        )
    ):
        raise ValueError("Expected 384 finite numeric embedding values")
    return value


class LocalVectorField(VectorField):
    description = "Optional 384-dimensional embedding from a separately reviewed local model"

    def __init__(self, *args, dimensions=384, **kwargs):
        if dimensions != 384:
            raise ValueError("This optional embedding column uses 384 dimensions")
        super().__init__(*args, dimensions=dimensions, **kwargs)

    def db_type(self, connection):
        return super().db_type(connection) if connection.vendor == "postgresql" else "text"

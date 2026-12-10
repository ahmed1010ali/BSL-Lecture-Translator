"""Small finite vector/quaternion geometry, XYZW; no ML import in Django."""

import math

from studio.rig import multiply, normalize, slerp


def add(a, b):
    return tuple(x + y for x, y in zip(a, b, strict=False))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=False))


def scale(a, s):
    return tuple(x * s for x in a)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=False))


def length(a):
    return math.sqrt(dot(a, a))


def unit(a):
    n = length(a)
    if n < 1e-8:
        raise ValueError("Degenerate landmark geometry")
    return scale(a, 1 / n)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def angle(a, b):
    return math.acos(max(-1, min(1, dot(unit(a), unit(b)))))


def axis_angle(axis, value):
    return (*scale(unit(axis), math.sin(value / 2)), math.cos(value / 2))


def camera_to_blender(p):
    # x screen-right, y down, z away -> x right, y away, z up. Determinant +1.
    return (p[0], p[2], -p[1])


def frame_quaternion(across, forward):
    y = unit(forward)
    x = unit(sub(across, scale(y, dot(across, y))))
    z = unit(cross(x, y))
    # Numerically stable matrix -> XYZW; columns are the orthonormal basis.
    m = [[x[i], y[i], z[i]] for i in range(3)]
    trace = sum(m[i][i] for i in range(3))
    if trace > 0:
        s = math.sqrt(trace + 1) * 2
        return normalize(
            ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4)
        )
    i = max(range(3), key=lambda j: m[j][j])
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(max(0, 1 + m[i][i] - m[j][j] - m[k][k])) * 2
    q = [0.0] * 4
    q[i], q[j], q[k], q[3] = (
        s / 4,
        (m[j][i] + m[i][j]) / s,
        (m[k][i] + m[i][k]) / s,
        (m[k][j] - m[j][k]) / s,
    )
    return normalize(q)


def inverse(q):
    return (-q[0], -q[1], -q[2], q[3])


def continuous(previous, q):
    q = normalize(q)
    return tuple(-v for v in q) if previous and dot(previous, q) < 0 else q


def relative(a, b):
    return normalize(multiply(inverse(a), b))


def bounded(q, limit):
    q = continuous((0, 0, 0, 1), q)
    theta = 2 * math.acos(max(-1, min(1, q[3])))
    return (slerp((0, 0, 0, 1), q, limit / theta), True) if theta > limit else (q, False)

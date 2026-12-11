"""Small geodesy helpers. Coordinates are (lat, lon) tuples."""
import math
from bisect import bisect_right

EARTH_RADIUS_MI = 3958.7613
METERS_PER_MILE = 1609.344


def haversine_mi(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_MI * math.asin(math.sqrt(h))


def cumulative_miles(points):
    total, out = 0.0, [0.0]
    for a, b in zip(points, points[1:]):
        total += haversine_mi(a, b)
        out.append(total)
    return out


def interpolate(xs, ys, x):
    """Piecewise-linear y(x) for non-decreasing xs, clamped at both ends."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect_right(xs, x)
    x0, x1 = xs[i - 1], xs[i]
    if x1 == x0:
        return ys[i - 1]
    return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - x0) / (x1 - x0)


def point_at(points, cum, mile):
    """Position at an along-line distance, in O(log n)."""
    if mile <= cum[0]:
        return points[0]
    if mile >= cum[-1]:
        return points[-1]
    i = bisect_right(cum, mile)
    (lat0, lon0), (lat1, lon1) = points[i - 1], points[i]
    span = cum[i] - cum[i - 1]
    t = (mile - cum[i - 1]) / span if span else 0.0
    return lat0 + (lat1 - lat0) * t, lon0 + (lon1 - lon0) * t


def slice_line(points, cum, start, end):
    """Vertices of the line between two along-line distances, ends interpolated."""
    first = bisect_right(cum, start)
    last = bisect_right(cum, end)
    inner = [points[i] for i in range(first, last) if cum[i] < end]
    return [point_at(points, cum, start), *inner, point_at(points, cum, end)]


def _thin(points, min_gap):
    """Drop vertices closer than min_gap degrees to the last one kept (O(n))."""
    kept = [points[0]]
    limit = min_gap * min_gap
    last_lat, last_lon = points[0]
    for lat, lon in points[1:-1]:
        if (lat - last_lat) ** 2 + (lon - last_lon) ** 2 >= limit:
            kept.append((lat, lon))
            last_lat, last_lon = lat, lon
    kept.append(points[-1])
    return kept


def simplify(points, tolerance_deg=0.0004):
    """Thinning plus iterative Douglas-Peucker, to shrink geometry for the browser."""
    if len(points) < 3:
        return list(points)
    points = _thin(points, tolerance_deg)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    limit = tolerance_deg * tolerance_deg
    while stack:
        first, last = stack.pop()
        (ay, ax), (by, bx) = points[first], points[last]
        dx, dy = bx - ax, by - ay
        norm = dx * dx + dy * dy
        worst, index = limit, None
        for i in range(first + 1, last):
            py, px = points[i]
            ox, oy = px - ax, py - ay
            if norm:
                t = (ox * dx + oy * dy) / norm
                if t > 1.0:
                    ox, oy = px - bx, py - by
                elif t > 0.0:
                    ox, oy = ox - t * dx, oy - t * dy
            dist = ox * ox + oy * oy
            if dist > worst:
                worst, index = dist, i
        if index is not None:
            keep[index] = True
            stack.append((first, index))
            stack.append((index, last))
    return [p for p, k in zip(points, keep) if k]

"""Checkpoints along real route geometry, with segment bounds and arrival times.

Segment convention: each checkpoint represents the road from the midpoint to the
previous checkpoint up to the midpoint to the next one. The first segment starts
at mile 0 and the last ends at the destination, so segment lengths always add up
to the route distance with no gaps and no double counting.

ETA: the routing provider's cumulative travel time per geometry vertex is
linearly interpolated at the checkpoint's distance. No rest breaks or
hours-of-service stops are added.
"""
from datetime import timedelta

from . import geo

ALLOWED_INTERVALS = (10, 25, 50)
MIN_FINAL_GAP_MI = 0.5


def checkpoint_miles(total_mi, interval_mi):
    """0, interval, 2*interval, ... and always the destination itself."""
    if interval_mi not in ALLOWED_INTERVALS:
        raise ValueError(f"Interval must be one of {ALLOWED_INTERVALS}.")
    miles = [0.0]
    step = 1
    while step * interval_mi < total_mi - MIN_FINAL_GAP_MI:
        miles.append(float(step * interval_mi))
        step += 1
    if total_mi > 0:
        miles.append(float(total_mi))
    return miles


def segment_bounds(miles):
    mids = [(a + b) / 2 for a, b in zip(miles, miles[1:])]
    starts = [miles[0], *mids]
    ends = [*mids, miles[-1]]
    return list(zip(starts, ends))


class RouteLine:
    """Route geometry addressed by the provider's road miles.

    Haversine vertex distances are rescaled so they end exactly at the
    provider's total distance.
    """

    def __init__(self, points, seconds, distance_mi):
        raw = geo.cumulative_miles(points)
        scale = distance_mi / raw[-1] if raw[-1] > 0 else 1.0
        self.points = points
        self.cum = [d * scale for d in raw]
        self.seconds = seconds
        self.distance_mi = distance_mi

    def point(self, mile):
        return geo.point_at(self.points, self.cum, mile)

    def seconds_at(self, mile):
        return geo.interpolate(self.cum, self.seconds, mile)


def build_checkpoints(line, interval_mi, departure):
    miles = checkpoint_miles(line.distance_mi, interval_mi)
    checkpoints = []
    for number, (mile, (start, end)) in enumerate(zip(miles, segment_bounds(miles)), start=1):
        lat, lon = line.point(mile)
        elapsed = line.seconds_at(mile)
        checkpoints.append(
            {
                "number": number,
                "mile": mile,
                "lat": lat,
                "lon": lon,
                "elapsed_seconds": elapsed,
                "eta": departure + timedelta(seconds=elapsed),
                "segment_start_mi": start,
                "segment_end_mi": end,
                "segment_miles": end - start,
            }
        )
    return checkpoints

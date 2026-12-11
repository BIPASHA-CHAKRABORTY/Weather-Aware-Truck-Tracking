"""Alternative driving routes from TomTom (truck) or OSRM (car).

Every route comes from the routing provider. When the provider offers fewer
than three alternatives, additional requests through an offset via point ask it
for genuinely different roads; those are accepted only if they are sufficiently
distinct, free of out-and-back spurs and not an excessive detour, and are
labelled as such. If three still cannot be found, fewer are returned.
"""
import math
import time
from dataclasses import dataclass

from django.conf import settings
from django.core.cache import cache

from ..exceptions import NoRouteFound, ProviderUnavailable, ServiceError
from . import geo
from .http import get_json

TARGET_ROUTES = 3
MAX_DETOUR_RATIO = 1.5
MAX_OVERLAP = 0.8
MAX_SPUR = 0.02
LB_TO_KG = 0.45359237
CACHE_S = 600


@dataclass
class RawRoute:
    points: list  # [(lat, lon)]
    seconds: list  # cumulative travel time at each point
    distance_mi: float
    duration_s: float
    source: str = "provider"  # or "via_point"


# --- providers -------------------------------------------------------------
class OsrmProvider:
    name = "OSRM demo server"
    profile = "car"
    notice = (
        "Routes use OSRM's CAR profile: truck height, weight and road restrictions are not applied "
        "and travel times are car times. Add a TomTom key for truck routing."
    )
    _last_call = 0.0

    def fetch(self, stops, *, departure, load_lb, alternatives):
        wait = settings.OSRM_MIN_INTERVAL_S - (time.monotonic() - OsrmProvider._last_call)
        if wait > 0:
            time.sleep(wait)
        coords = ";".join(f"{s[1]:.6f},{s[0]:.6f}" for s in stops)
        params = {"overview": "full", "geometries": "geojson", "annotations": "duration"}
        if alternatives:
            params["alternatives"] = str(TARGET_ROUTES)
        data = get_json(
            "OSRM",
            f"{settings.OSRM_BASE_URL}/route/v1/driving/{coords}",
            params,
            accept_statuses=(200, 400),
        )
        OsrmProvider._last_call = time.monotonic()
        if data.get("code") in ("NoRoute", "NoSegment"):
            raise NoRouteFound("No drivable route was found between those locations.")
        if data.get("code") != "Ok":
            raise ProviderUnavailable("OSRM could not process the route request.")
        return [self.parse(route) for route in data["routes"]]

    @staticmethod
    def parse(route):
        points = [(lat, lon) for lon, lat in route["geometry"]["coordinates"]]
        durations = [d for leg in route["legs"] for d in leg.get("annotation", {}).get("duration", [])]
        seconds = [0.0]
        if len(durations) == len(points) - 1:
            for d in durations:
                seconds.append(seconds[-1] + d)
        else:  # no per-segment detail: assume uniform speed
            cum = geo.cumulative_miles(points)
            seconds = [route["duration"] * c / (cum[-1] or 1) for c in cum]
        return RawRoute(points, seconds, route["distance"] / geo.METERS_PER_MILE, seconds[-1])


class TomTomProvider:
    name = "TomTom Routing (truck)"
    profile = "truck"
    notice = None

    def fetch(self, stops, *, departure, load_lb, alternatives):
        locations = ":".join(f"{s[0]:.6f},{s[1]:.6f}" for s in stops)
        params = {
            "key": settings.TOMTOM_API_KEY,
            "travelMode": "truck",
            "vehicleCommercial": "true",
            "vehicleWeight": round((load_lb + settings.TRUCK_TARE_LB) * LB_TO_KG),
            "extendedRouteRepresentation": "travelTime",
            "routeRepresentation": "polyline",
            "traffic": "true",
        }
        if departure.timestamp() > time.time() + 60:
            params["departAt"] = departure.isoformat(timespec="seconds")
        if alternatives:
            params["maxAlternatives"] = TARGET_ROUTES - 1
        data = get_json(
            "TomTom Routing",
            f"https://api.tomtom.com/routing/1/calculateRoute/{locations}/json",
            params,
            accept_statuses=(200, 400),
        )
        if "routes" not in data:
            detail = data.get("error", {}).get("description") or "no truck route between those locations"
            raise NoRouteFound(f"TomTom could not route this trip: {detail}")
        return [self.parse(route) for route in data["routes"]]

    @staticmethod
    def parse(route):
        points = [(p["latitude"], p["longitude"]) for leg in route["legs"] for p in leg["points"]]
        summary = route["summary"]
        duration = float(summary["travelTimeInSeconds"])
        cum = geo.cumulative_miles(points)
        progress = [
            p for p in route.get("progress", []) if "travelTimeInSeconds" in p and p["pointIndex"] < len(points)
        ]
        if len(progress) >= 2:
            marks = [cum[p["pointIndex"]] for p in progress]
            times = [p["travelTimeInSeconds"] for p in progress]
            seconds = [geo.interpolate(marks, times, c) for c in cum]
        else:  # uniform speed
            seconds = [duration * c / (cum[-1] or 1) for c in cum]
        return RawRoute(points, seconds, summary["lengthInMeters"] / geo.METERS_PER_MILE, duration)


def get_provider():
    return TomTomProvider() if settings.TOMTOM_API_KEY else OsrmProvider()


# --- distinctness ----------------------------------------------------------
def _cells(points, size=0.01):
    """Ordered grid cells (about 0.7 mi) visited, densified between vertices."""
    cells = []
    for (lat1, lon1), (lat2, lon2) in zip(points, points[1:]):
        steps = max(1, int(max(abs(lat2 - lat1), abs(lon2 - lon1)) / (size / 2)) + 1)
        for i in range(steps + 1):
            t = i / steps
            cell = (round((lat1 + (lat2 - lat1) * t) / size), round((lon1 + (lon2 - lon1) * t) / size))
            if not cells or cells[-1] != cell:
                cells.append(cell)
    return cells


def overlap(a, b):
    """Share of route a's cells that route b also passes through (or next to)."""
    mine, theirs = set(_cells(a)), set(_cells(b))
    near = {(r + dr, c + dc) for r, c in theirs for dr in (-1, 0, 1) for dc in (-1, 0, 1)}
    return len(mine & near) / len(mine) if mine else 1.0


def spur_ratio(points):
    """Share of the route spent revisiting a cell left long before (out-and-back)."""
    cells = _cells(points)
    first_seen, repeats = {}, 0
    for index, cell in enumerate(cells):
        if cell in first_seen and index - first_seen[cell] > 3:
            repeats += 1
        first_seen.setdefault(cell, index)
    return repeats / len(cells) if cells else 0.0


def is_distinct(candidate, routes):
    return all(overlap(candidate.points, r.points) <= MAX_OVERLAP for r in routes)


def via_points(base, origin, destination):
    """Points offset to either side of the primary route."""
    cum = geo.cumulative_miles(base.points)
    straight = geo.haversine_mi(origin, destination)
    bearing = math.atan2(
        (destination[1] - origin[1]) * math.cos(math.radians(origin[0])), destination[0] - origin[0]
    )
    for scale, fraction in ((0.10, 0.5), (0.18, 0.5), (0.14, 0.33)):
        offset = min(max(straight * scale, 3.0), 150.0)
        lat, lon = geo.point_at(base.points, cum, cum[-1] * fraction)
        for side in (math.pi / 2, -math.pi / 2):
            dlat = offset * math.cos(bearing + side) / 69.0
            dlon = offset * math.sin(bearing + side) / (69.0 * max(math.cos(math.radians(lat)), 0.2))
            yield (lat + dlat, lon + dlon)


# --- entry point -----------------------------------------------------------
def get_routes(origin, destination, *, departure, load_lb):
    """Returns (routes, provider, notices). origin/destination are (lat, lon)."""
    provider = get_provider()
    key = "route:{}:{:.5f},{:.5f}:{:.5f},{:.5f}:{}:{}".format(
        provider.profile, *origin, *destination, load_lb, int(departure.timestamp() // 900)
    )
    routes = cache.get(key)
    if routes is None:
        options = {"departure": departure, "load_lb": load_lb}
        offered = provider.fetch([origin, destination], alternatives=True, **options)
        if not offered:
            raise NoRouteFound("No drivable route was found between those locations.")
        routes = [offered[0]]
        for route in offered[1:]:
            if len(routes) < TARGET_ROUTES and is_distinct(route, routes):
                routes.append(route)
        if len(routes) < TARGET_ROUTES:
            _add_via_routes(provider, routes, origin, destination, options)
        cache.set(key, routes, CACHE_S)

    notices = [provider.notice] if provider.notice else []
    if any(r.source == "via_point" for r in routes):
        notices.append(
            "The routing provider offered fewer than 3 alternatives, so some options were requested "
            "from it through an intermediate point. They are real roads, marked \"via detour point\"."
        )
    if len(routes) < TARGET_ROUTES:
        notices.append(f"Only {len(routes)} distinct route(s) exist for this trip according to {provider.name}.")
    return routes, provider, notices


def _add_via_routes(provider, routes, origin, destination, options):
    limit = routes[0].duration_s * MAX_DETOUR_RATIO
    for via in via_points(routes[0], origin, destination):
        if len(routes) >= TARGET_ROUTES:
            return
        try:
            candidate = provider.fetch([origin, via, destination], alternatives=False, **options)[0]
        except NoRouteFound:
            continue
        except ServiceError:
            return  # keep what we have rather than failing the whole analysis
        if candidate.duration_s <= limit and spur_ratio(candidate.points) <= MAX_SPUR and is_distinct(candidate, routes):
            candidate.source = "via_point"
            routes.append(candidate)

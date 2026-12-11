"""Test doubles for the HTTP layer only. Never imported by application code.

Responses follow the providers' documented JSON shapes; the values are synthetic.
"""
import math
from datetime import datetime, timezone
from urllib.parse import unquote


class Response:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


def line(stops, n=240):
    """A densified polyline through (lon, lat) stops."""
    out = []
    for (x0, y0), (x1, y1) in zip(stops, stops[1:]):
        out += [[x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n] for i in range(n)]
    out.append(list(stops[-1]))
    return out


def miles(coords):
    total = 0.0
    for (x0, y0), (x1, y1) in zip(coords, coords[1:]):
        total += math.hypot((x1 - x0) * 69.17 * math.cos(math.radians((y0 + y1) / 2)), (y1 - y0) * 69.0)
    return total


def osrm_route(coords, mph=55.0):
    durations = [miles([a, b]) / mph * 3600 for a, b in zip(coords, coords[1:])]
    return {
        "geometry": {"type": "LineString", "coordinates": coords},
        "legs": [{"annotation": {"duration": durations}}],
        "distance": miles(coords) * 1609.344,
        "duration": sum(durations),
    }


class FakeInternet:
    """Stands in for requests.Session.get."""

    def __init__(self, alternatives=3, weather=None):
        self.alternatives = alternatives
        self.weather = weather or (lambda lat, lon, ts: {})
        self.calls = []
        self.fail = {}  # url fragment -> HTTP status

    def get(self, url, params=None, timeout=None):
        params = params or {}
        self.calls.append((url, params))
        for fragment, status in self.fail.items():
            if fragment in url:
                return Response(status, {})
        if "/route/v1/driving/" in url:
            return self._osrm(url, params)
        if "/v1/forecast" in url:
            return self._open_meteo(params)
        if url.endswith("/api/"):
            return self._photon(params["q"])
        if "calculateRoute" in url:
            return self._tomtom(url, params)
        if "/search/2/search/" in url:
            query = unquote(url.rsplit("/", 1)[1][:-5])
            return Response(200, {"results": [{"position": {"lat": 41.0, "lon": -90.0},
                                               "address": {"freeformAddress": query, "country": "United States"}}]})
        raise AssertionError(f"unexpected URL {url}")

    def _osrm(self, url, params):
        stops = [tuple(map(float, p.split(","))) for p in url.rsplit("/", 1)[1].split(";")]
        if len(stops) == 2:
            a, b = stops
            routes = []
            for bend in (0.0, 0.9, -0.9)[: self.alternatives]:
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + bend)
                routes.append(osrm_route(line([a, mid, b])))
        else:
            routes = [osrm_route(line(stops))]
        return Response(200, {"code": "Ok", "routes": routes})

    def _open_meteo(self, params):
        parse = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
        times = list(range(parse(params["start_hour"]), parse(params["end_hour"]) + 1, 3600))
        entries = []
        for lat, lon in zip(params["latitude"].split(","), params["longitude"].split(",")):
            hourly = {"time": times}
            rows = [self.weather(float(lat), float(lon), t) for t in times]
            for name, default in (("wind_speed_10m", 5.0), ("wind_gusts_10m", 9.0), ("rain", 0.0),
                                  ("showers", 0.0), ("snowfall", 0.0)):
                hourly[name] = [row.get(name, default) for row in rows]
            entries.append({"hourly_units": {"wind_speed_10m": "mp/h", "rain": "inch", "snowfall": "inch"},
                            "hourly": hourly})
        return Response(200, entries if len(entries) > 1 else entries[0])

    def _photon(self, query):
        places = {"chicago": (-87.63, 41.88), "st louis": (-90.20, 38.63), "nowhereville": None}
        point = places.get(query.lower(), (-87.63, 41.88))
        features = [] if point is None else [
            {"geometry": {"coordinates": list(point)}, "properties": {"name": query, "country": "United States"}}
        ]
        return Response(200, {"features": features})

    def _tomtom(self, url, params):
        coords = url.split("calculateRoute/")[1].split("/")[0]
        stops = [(float(c.split(",")[1]), float(c.split(",")[0])) for c in coords.split(":")]
        count = 1 + params.get("maxAlternatives", 0)
        routes = []
        for bend in (0.0, 0.9, -0.9)[: min(count, self.alternatives)]:
            mid = ((stops[0][0] + stops[-1][0]) / 2, (stops[0][1] + stops[-1][1]) / 2 + bend)
            coords_ = line([stops[0], mid, stops[-1]], n=100)
            meters = miles(coords_) * 1609.344
            seconds = int(miles(coords_) / 55 * 3600)
            routes.append({
                "summary": {"lengthInMeters": int(meters), "travelTimeInSeconds": seconds},
                "legs": [{"points": [{"latitude": y, "longitude": x} for x, y in coords_]}],
                "progress": [{"pointIndex": 0, "travelTimeInSeconds": 0},
                             {"pointIndex": len(coords_) - 1, "travelTimeInSeconds": seconds}],
            })
        return Response(200, {"routes": routes})

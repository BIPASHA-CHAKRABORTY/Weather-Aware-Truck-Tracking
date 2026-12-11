"""Corridor heatmap: risk per route segment for each forecast hour offset 0-48.

Offset N means "conditions along the corridor N hours after the departure time".
It reuses the series already fetched for the checkpoints, so moving the slider
needs no further weather requests. null means no forecast, never "low".
"""
from datetime import timedelta

from . import geo, weather_service
from .risk_engine import assess

SLIDER_HOURS = 48


def build_corridor(shape, distance_mi, checkpoints, series, departure, load_lb):
    simple = geo.simplify(shape, 0.003)
    simple_cum = geo.cumulative_miles(simple)
    scale = distance_mi / simple_cum[-1] if simple_cum[-1] else 1.0
    simple_cum = [c * scale for c in simple_cum]

    segments = []
    for cp in checkpoints:
        data = series[weather_service.grid_key(cp["lat"], cp["lon"])]
        risk, wind, rain, snow = [], [], [], []
        for hour in range(SLIDER_HOURS + 1):
            values = data.at(departure + timedelta(hours=hour))
            if values is None:
                for column in (risk, wind, rain, snow):
                    column.append(None)
                continue
            result = assess(values["wind_mph"], values["rain_in"], values["snow_in"], load_lb)
            risk.append(int(result["overall"]))
            wind.append(round(values["wind_mph"], 1))
            rain.append(round(values["rain_in"], 3))
            snow.append(round(values["snow_in"], 2))
        coords = geo.slice_line(simple, simple_cum, cp["segment_start_mi"], cp["segment_end_mi"])
        segments.append(
            {
                "checkpoint": cp["number"],
                "coordinates": [[round(lon, 5), round(lat, 5)] for lat, lon in coords],
                "risk": risk,
                "wind": wind,
                "rain": rain,
                "snow": snow,
            }
        )
    available = [h for h in range(SLIDER_HOURS + 1) if any(s["risk"][h] is not None for s in segments)]
    return {
        "departure": departure.isoformat(),
        "max_offset_hours": SLIDER_HOURS,
        "available_offsets": available,
        "segments": segments,
    }

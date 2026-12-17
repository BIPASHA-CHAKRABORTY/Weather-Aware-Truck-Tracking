"""Orchestrates one analysis: routes -> checkpoints -> weather -> risk -> ranking."""
from datetime import timedelta

from django.db import transaction

from ..models import Analysis, Route
from ..exceptions import InvalidLocation, ServiceError
from . import geo, geocoding_service, heatmap_service, recommendation_engine, routing_service, weather_service
from .checkpoint_service import RouteLine, build_checkpoints
from .risk_engine import Risk, assess

MAX_TRIP_MILES = 3500
MIN_TRIP_MILES = 0.5


class TripTooLong(ServiceError):
    status_code = 422
    code = "trip_too_long"


def _assess_checkpoint(cp, series, load_lb):
    values = series[weather_service.grid_key(cp["lat"], cp["lon"])].at(cp["eta"])
    out = {
        "number": cp["number"],
        "mile": round(cp["mile"], 2),
        "lat": round(cp["lat"], 5),
        "lon": round(cp["lon"], 5),
        "eta": cp["eta"].isoformat(timespec="seconds"),
        "elapsed_seconds": round(cp["elapsed_seconds"]),
        "segment_start_mi": cp["segment_start_mi"],
        "segment_end_mi": cp["segment_end_mi"],
        "segment_miles": cp["segment_miles"],
        "forecast_available": values is not None,
        "wind_mph": None,
        "gust_mph": None,
        "rain_in": None,
        "snow_in": None,
        "wind_risk": None,
        "rain_risk": None,
        "snow_risk": None,
        "overall_risk": None,
        "load_warning": None,
    }
    if values is None:
        return out
    result = assess(values["wind_mph"], values["rain_in"], values["snow_in"], load_lb)
    out.update(values)
    out.update(
        wind_risk=int(result["wind_risk"]),
        rain_risk=int(result["rain_risk"]),
        snow_risk=int(result["snow_risk"]),
        overall_risk=int(result["overall"]),
        load_warning=result["load_warning"],
    )
    return out


def run_analysis(*, origin, destination, departure, load_lb, interval_mi):
    start = geocoding_service.resolve(origin, "origin")
    end = geocoding_service.resolve(destination, "destination")
    a, b = (start["lat"], start["lon"]), (end["lat"], end["lon"])
    if geo.haversine_mi(a, b) < MIN_TRIP_MILES:
        raise InvalidLocation("Origin and destination are the same place.", field="destination")
    if geo.haversine_mi(a, b) > MAX_TRIP_MILES:
        raise TripTooLong(f"Trips over {MAX_TRIP_MILES:,} miles are not supported.")

    raw_routes, provider, notices = routing_service.get_routes(a, b, departure=departure, load_lb=load_lb)
    if raw_routes[0].distance_mi > MAX_TRIP_MILES:
        raise TripTooLong(f"Trips over {MAX_TRIP_MILES:,} miles are not supported.")

    lines = [RouteLine(r.points, r.seconds, r.distance_mi) for r in raw_routes]
    plans = [build_checkpoints(line, interval_mi, departure) for line in lines]

    latest = max(cps[-1]["eta"] for cps in plans)
    window_end = max(latest, departure + timedelta(hours=heatmap_service.SLIDER_HOURS))
    locations = [(cp["lat"], cp["lon"]) for cps in plans for cp in cps]
    series = weather_service.fetch_series(locations, departure, window_end)

    summaries, details = [], []
    for index, (raw, line, plan) in enumerate(zip(raw_routes, lines, plans)):
        checkpoints = [_assess_checkpoint(cp, series, load_lb) for cp in plan]
        metrics = recommendation_engine.summarize(checkpoints)
        summaries.append(
            {
                "index": index,
                "name": f"Route {'ABC'[index]}",
                "source": raw.source,
                "distance_miles": raw.distance_mi,
                "duration_seconds": raw.duration_s,
                "arrival_time": (departure + timedelta(seconds=raw.duration_s)).isoformat(timespec="seconds"),
                "checkpoint_count": len(checkpoints),
                **metrics,
            }
        )
        shape = geo.simplify(raw.points)
        geometry = [[round(lon, 5), round(lat, 5)] for lat, lon in shape]
        corridor = heatmap_service.build_corridor(shape, line.distance_mi, plan, series, departure, load_lb)
        details.append((geometry, checkpoints, corridor))

    warnings = list(notices)
    missing = [s["name"] for s in summaries if s["unknown_miles"] > 0.05]
    if missing:
        warnings.append(
            f"No forecast for part of {', '.join(missing)}: arrival there is beyond the "
            f"{weather_service.forecast_days()}-day window or the provider has no data. "
            "Those miles are shown as unavailable, not as low risk."
        )

    with transaction.atomic():
        analysis = Analysis.objects.create(
            origin=start, destination=end, departure=departure, load_lb=load_lb, interval_mi=interval_mi
        )
        saved = []
        for summary, (geometry, checkpoints, corridor) in zip(summaries, details):
            route = Route(
                analysis=analysis,
                position=summary["index"],
                geometry=geometry,
                checkpoints=checkpoints,
                corridor=corridor,
            )
            summary["id"] = str(route.id)
            route.summary = summary
            saved.append(route)
        ordered, recommendation = recommendation_engine.rank_routes(summaries)
        for rank, summary in enumerate(ordered, start=1):
            summary["rank"] = rank
            summary["recommended"] = summary["id"] == recommendation["route_id"]
        Route.objects.bulk_create(saved)

    return {
        "analysis_id": str(analysis.id),
        "inputs": {
            "origin": start,
            "destination": end,
            "departure": departure.isoformat(),
            "load_lb": load_lb,
            "interval_mi": interval_mi,
        },
        "providers": {
            "routing": provider.name,
            "routing_profile": provider.profile,
            "weather": weather_service.provider_name(),
            "geocoding": geocoding_service.provider_name(),
        },
        "recommendation": recommendation,
        "warnings": warnings,
        "routes": [{**r.summary, "geometry": r.geometry, "checkpoints": r.checkpoints} for r in saved],
        "risk_levels": [{"value": int(r), "key": r.key, "label": r.label} for r in Risk],
    }

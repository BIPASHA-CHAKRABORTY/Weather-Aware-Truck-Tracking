"""Thin HTTP layer: validate, delegate to services, serialise."""
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .models import Route
from .serializers import AnalyzeRequestSerializer
from .services import analysis_service, geocoding_service, http, routing_service, weather_service


class AnalyzeThrottle(AnonRateThrottle):
    scope = "analyze"


class GeocodeThrottle(AnonRateThrottle):
    scope = "geocode"


@api_view(["GET"])
def status(request):
    """Configuration and last observed health. Makes no upstream calls."""
    provider = routing_service.get_provider()
    geocoder = geocoding_service.provider_name()

    def entry(name, health_key):
        last = http.health(health_key)
        return {"provider": name, "last_call_ok": last["ok"] if last else None}

    return Response(
        {
            "ok": True,
            "routing_profile": provider.profile,
            "services": {
                "routing": entry(provider.name, "TomTom Routing" if settings.TOMTOM_API_KEY else "OSRM"),
                "geocoding": entry(geocoder, "TomTom Search" if settings.TOMTOM_API_KEY else "Photon"),
                "weather": entry(weather_service.provider_name(), weather_service.provider_name()),
            },
            "forecast_horizon": weather_service.horizon_end().isoformat(),
        }
    )


@api_view(["GET"])
@throttle_classes([GeocodeThrottle])
def geocode(request):
    query = request.query_params.get("q", "").strip()
    if len(query) < 3:
        return Response({"results": []})
    return Response({"results": geocoding_service.search(query[:200])})


@api_view(["POST"])
@throttle_classes([AnalyzeThrottle])
def analyze(request):
    serializer = AnalyzeRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    return Response(analysis_service.run_analysis(**serializer.validated_data), status=201)


def _route(route_id):
    return get_object_or_404(Route, pk=route_id)


@api_view(["GET"])
def route_detail(request, route_id):
    route = _route(route_id)
    return Response({**route.summary, "geometry": route.geometry})


@api_view(["GET"])
def route_checkpoints(request, route_id):
    route = _route(route_id)
    return Response({"route_id": str(route.id), "checkpoints": route.checkpoints})


@api_view(["GET"])
def route_forecast(request, route_id):
    route = _route(route_id)
    return Response({"route_id": str(route.id), **route.corridor})

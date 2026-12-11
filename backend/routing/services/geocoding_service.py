"""Autocomplete and geocoding: TomTom when a key is set, otherwise Photon."""
import hashlib
from urllib.parse import quote

from django.conf import settings
from django.core.cache import cache

from ..exceptions import InvalidLocation
from .http import get_json

CACHE_S = 3600


def provider_name():
    return "TomTom Search" if settings.TOMTOM_API_KEY else "Photon (OpenStreetMap)"


def _tomtom(query, limit):
    data = get_json(
        "TomTom Search",
        f"https://api.tomtom.com/search/2/search/{quote(query, safe='')}.json",
        {"key": settings.TOMTOM_API_KEY, "typeahead": "true", "limit": limit},
    )
    results = []
    for item in data.get("results", []):
        position, address = item.get("position"), item.get("address", {})
        if not position:
            continue
        label = address.get("freeformAddress") or item.get("poi", {}).get("name")
        extra = [address.get("countrySubdivision"), address.get("country")]
        label = ", ".join([label, *[e for e in extra if e and e not in label]])
        results.append({"label": label, "lat": position["lat"], "lon": position["lon"]})
    return results


def _photon(query, limit):
    data = get_json("Photon", f"{settings.PHOTON_BASE_URL}/api/", {"q": query, "limit": limit, "lang": "en"})
    results = []
    for feature in data.get("features", []):
        lon, lat = feature["geometry"]["coordinates"]
        p = feature.get("properties", {})
        parts = []
        for part in (p.get("name"), p.get("city"), p.get("state"), p.get("country")):
            if part and part not in parts:
                parts.append(part)
        results.append({"label": ", ".join(parts), "lat": lat, "lon": lon})
    return results


def search(query, limit=6):
    query = " ".join(query.split())
    digest = hashlib.sha1(f"{provider_name()}|{query.lower()}|{limit}".encode()).hexdigest()
    cached = cache.get(f"geo:{digest}")
    if cached is not None:
        return cached
    results = (_tomtom if settings.TOMTOM_API_KEY else _photon)(query, limit)
    cache.set(f"geo:{digest}", results, CACHE_S)
    return results


def resolve(location, field):
    """A {label, lat, lon} for a location chosen from autocomplete or typed as text."""
    if location.get("lat") is not None and location.get("lon") is not None:
        return {"label": location["label"], "lat": location["lat"], "lon": location["lon"]}
    matches = search(location["label"], limit=1)
    if not matches:
        raise InvalidLocation(
            f"Could not find {field} \"{location['label']}\". Pick a suggestion from the list.", field=field
        )
    return matches[0]

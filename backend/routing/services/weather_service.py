"""Hourly forecasts from Open-Meteo for many locations in few requests.

Timing convention: Open-Meteo's rain, showers and snowfall are totals for the
hour *ending* at each timestamp, so an arrival at 10:30 uses the 11:00 value.
Wind speed is instantaneous, so the nearest hour is used. Rain = rain + showers.
Missing values stay None; they are never replaced with zero or older data.
"""
import math
from datetime import datetime, timedelta, timezone

from django.conf import settings
from django.core.cache import cache

from ..exceptions import ProviderUnavailable
from .http import get_json

MAX_FORECAST_DAYS = 16
GRID_DEG = 0.05  # about 3.5 mi; nearby samples share one forecast
BATCH_SIZE = 100
CACHE_S = 900
HOUR = 3600
VARIABLES = "wind_speed_10m,wind_gusts_10m,rain,showers,snowfall"


def provider_name():
    return "WeatherAPI" if settings.WEATHERAPI_API_KEY else "Open-Meteo"


def forecast_days():
    return 3 if settings.WEATHERAPI_API_KEY else MAX_FORECAST_DAYS


def horizon_end(now=None):
    """Last timestamp the provider can serve."""
    now = now or datetime.now(timezone.utc)
    if settings.WEATHERAPI_API_KEY:
        # WeatherAPI's free plan provides hourly forecasts for three days.
        return now + timedelta(days=forecast_days())
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return today + timedelta(days=MAX_FORECAST_DAYS) - timedelta(hours=1)


def grid_key(lat, lon):
    return (round(round(lat / GRID_DEG) * GRID_DEG, 3), round(round(lon / GRID_DEG) * GRID_DEG, 3))


class Series:
    """Hourly values for one location, indexed by provider timestamp."""

    def __init__(self, hours, *, precip_ends=True, irregular_hours=False):
        self.hours = hours  # {unix_ts: {wind, gust, rain, snow}}
        self.precip_ends = precip_ends
        self.irregular_hours = irregular_hours

    def at(self, when):
        if not self.hours:
            return None
        ts = when.timestamp()
        if self.irregular_hours:
            # Provider timestamps can fall at :30 or :45 UTC when the
            # location's timezone has a fractional-hour offset. Match wind
            # to the nearest sample and precipitation to its containing hour.
            nearest = min(self.hours, key=lambda sample: abs(sample - ts))
            prior_samples = [sample for sample in self.hours if sample <= ts]
            if not prior_samples or abs(nearest - ts) > HOUR / 2:
                return None
            precip_ts = max(prior_samples)
            if ts - precip_ts >= HOUR:
                return None
        else:
            nearest = int(math.floor(ts / HOUR + 0.5)) * HOUR
            precip_hour = math.ceil(ts / HOUR) if self.precip_ends else math.floor(ts / HOUR)
            precip_ts = int(precip_hour) * HOUR
        wind_row, precip_row = self.hours.get(nearest), self.hours.get(precip_ts)
        if not wind_row or not precip_row:
            return None
        values = {
            "wind_mph": wind_row["wind"],
            "gust_mph": wind_row["gust"],
            "rain_in": precip_row["rain"],
            "snow_in": precip_row["snow"],
        }
        if any(values[k] is None for k in ("wind_mph", "rain_in", "snow_in")):
            return None
        return values


def _parse(entry):
    hourly = entry.get("hourly") or {}
    units = entry.get("hourly_units") or {}
    if units.get("wind_speed_10m") not in (None, "mp/h", "mph"):
        raise ProviderUnavailable("Open-Meteo returned wind speed in an unexpected unit.")
    snow_scale = 1 / 2.54 if units.get("snowfall") == "cm" else 1.0
    rows = {}
    for i, ts in enumerate(hourly.get("time", [])):
        get = lambda name: (hourly.get(name) or [None] * (i + 1))[i]  # noqa: E731
        rain, showers, snow = get("rain"), get("showers"), get("snowfall")
        rows[int(ts)] = {
            "wind": get("wind_speed_10m"),
            "gust": get("wind_gusts_10m"),
            "rain": None if rain is None else rain + (showers or 0.0),
            "snow": None if snow is None else snow * snow_scale,
        }
    return Series(rows)


def _parse_weatherapi(payload):
    """Convert WeatherAPI hourly values into the service's canonical units."""
    rows = {}
    for day in (payload.get("forecast") or {}).get("forecastday") or []:
        for hour in day.get("hour") or []:
            ts = int(hour["time_epoch"])
            snow_cm = hour.get("snow_cm")
            # Some WeatherAPI responses omit the numeric snowfall amount in
            # warm regions while still explicitly reporting will_it_snow=0.
            # In that case zero is provider-confirmed, rather than inferred.
            if snow_cm is None and hour.get("will_it_snow") == 0:
                snow_cm = 0.0
            rows[ts] = {
                "wind": hour.get("wind_mph"),
                "gust": hour.get("gust_mph"),
                "rain": hour.get("precip_in"),
                "snow": None if snow_cm is None else snow_cm / 2.54,
            }
    # WeatherAPI timestamps local hourly periods; their UTC epochs can be
    # offset from exact UTC hours, so use the sample-aware lookup above.
    return Series(rows, irregular_hours=True)


def _fetch_weatherapi(key):
    payload = get_json(
        "WeatherAPI",
        "https://api.weatherapi.com/v1/forecast.json",
        {
            "key": settings.WEATHERAPI_API_KEY,
            "q": f"{key[0]},{key[1]}",
            "days": 3,
            "aqi": "no",
            "alerts": "no",
        },
    )
    series = _parse_weatherapi(payload)
    if not series.hours:
        raise ProviderUnavailable("WeatherAPI returned no hourly forecast data for a location.")
    return series


def _hour_label(dt):
    return dt.strftime("%Y-%m-%dT%H:00")


def fetch_series(locations, start, end):
    """{grid_key: Series} covering [start, end], clipped to the forecast horizon."""
    start = start.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    end = min(end.astimezone(timezone.utc) + timedelta(hours=1), horizon_end())
    keys = list(dict.fromkeys(grid_key(lat, lon) for lat, lon in locations))
    if start > end:
        return {key: Series({}) for key in keys}

    window = f"{_hour_label(start)}:{_hour_label(end)}"
    result, missing = {}, []
    for key in keys:
        cached = cache.get(f"wx:{key[0]},{key[1]}:{window}")
        if cached is None:
            missing.append(key)
        else:
            result[key] = Series(cached, irregular_hours=bool(settings.WEATHERAPI_API_KEY))

    if settings.WEATHERAPI_API_KEY:
        for key in missing:
            series = _fetch_weatherapi(key)
            result[key] = series
            cache.set(f"wx:{key[0]},{key[1]}:{window}", series.hours, CACHE_S)
        return result

    for offset in range(0, len(missing), BATCH_SIZE):
        batch = missing[offset : offset + BATCH_SIZE]
        params = {
            "latitude": ",".join(str(k[0]) for k in batch),
            "longitude": ",".join(str(k[1]) for k in batch),
            "hourly": VARIABLES,
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timeformat": "unixtime",
            "timezone": "GMT",
            "start_hour": _hour_label(start),
            "end_hour": _hour_label(end),
        }
        if settings.OPEN_METEO_API_KEY:
            params["apikey"] = settings.OPEN_METEO_API_KEY
        data = get_json("Open-Meteo", f"{settings.OPEN_METEO_BASE_URL}/v1/forecast", params)
        entries = data if isinstance(data, list) else [data]
        if len(entries) != len(batch):
            raise ProviderUnavailable("Open-Meteo returned an incomplete response.")
        for key, entry in zip(batch, entries):
            series = _parse(entry)
            result[key] = series
            cache.set(f"wx:{key[0]},{key[1]}:{window}", series.hours, CACHE_S)
    return result

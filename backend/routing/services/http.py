"""One place for outbound HTTP: timeouts, retries and error translation."""
import logging
import time

import requests
from django.core.cache import cache

from ..exceptions import ProviderConfigError, ProviderRateLimited, ProviderUnavailable

log = logging.getLogger(__name__)
_session = requests.Session()
_session.headers["User-Agent"] = "WeatherRoute/1.0 (truck routing assessment app)"

TIMEOUT_S = 25


def record_health(provider, ok):
    cache.set(f"health:{provider.replace(' ', '_')}", {"ok": ok, "at": time.time()}, 3600)


def health(provider):
    return cache.get(f"health:{provider.replace(' ', '_')}")


def get_json(provider, url, params=None, *, accept_statuses=(200,), retries=1):
    """GET a JSON document. Keys never appear in raised messages or logs."""
    for attempt in range(retries + 1):
        try:
            response = _session.get(url, params=params, timeout=TIMEOUT_S)
        except requests.RequestException as exc:
            log.warning("%s request failed: %s", provider, type(exc).__name__)
            if attempt < retries:
                time.sleep(0.8)
                continue
            record_health(provider, False)
            raise ProviderUnavailable(f"Could not reach {provider}. Check your connection and try again.") from None

        status = response.status_code
        if status == 429:
            record_health(provider, False)
            raise ProviderRateLimited(f"{provider} rate limit reached. Wait a minute and try again.")
        if status in (401, 403):
            record_health(provider, False)
            raise ProviderConfigError(f"{provider} rejected the request. Check the API key and its quota.")
        if status >= 500 and attempt < retries:
            time.sleep(0.8)
            continue
        try:
            body = response.json()
        except ValueError:
            body = None
        if status not in accept_statuses or body is None:
            log.warning("%s returned HTTP %s", provider, status)
            record_health(provider, False)
            raise ProviderUnavailable(f"{provider} returned an error (HTTP {status}).")
        record_health(provider, True)
        return body

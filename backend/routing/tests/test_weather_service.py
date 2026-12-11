from datetime import datetime, timedelta, timezone
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase

from routing.exceptions import ProviderRateLimited, ProviderUnavailable
from routing.services import http, weather_service as ws

from .fakes import FakeInternet


class WeatherTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(hours=2)

    def fetch(self, net, locations=((40.0, -90.0),), hours=6, start=None):
        start = start or self.start
        with mock.patch.object(http._session, "get", net.get):
            return ws.fetch_series(list(locations), start, start + timedelta(hours=hours))

    def test_uses_forecast_for_arrival_time(self):
        base = self.start.timestamp()
        net = FakeInternet(weather=lambda la, lo, t: {"wind_speed_10m": (t - base) / 3600 * 10,
                                                     "rain": (t - base) / 3600 * 0.1, "showers": 0.05})
        series = self.fetch(net)[ws.grid_key(40, -90)]
        values = series.at(self.start + timedelta(hours=2, minutes=20))
        self.assertAlmostEqual(values["wind_mph"], 20)  # nearest hour
        self.assertAlmostEqual(values["rain_in"], 0.35)  # hour ending 03:00, rain + showers

    def test_missing_values_stay_missing(self):
        series = self.fetch(FakeInternet(weather=lambda *_: {"wind_speed_10m": None}))
        self.assertIsNone(series[ws.grid_key(40, -90)].at(self.start))

    def test_outside_horizon_makes_no_request(self):
        net = FakeInternet()
        series = self.fetch(net, start=self.start + timedelta(days=25))
        self.assertEqual(net.calls, [])
        self.assertIsNone(series[ws.grid_key(40, -90)].at(self.start + timedelta(days=25)))

    def test_batches_dedupes_and_caches(self):
        net = FakeInternet()
        points = [(30 + i * 0.1, -90) for i in range(150)] + [(30.0, -90.001)]
        self.fetch(net, points)
        self.assertEqual(len(net.calls), 2)  # 150 unique cells, 100 per request
        self.fetch(net, points)
        self.assertEqual(len(net.calls), 2)

    def test_rate_limit_and_outage_raise(self):
        for status, error in ((429, ProviderRateLimited), (500, ProviderUnavailable)):
            cache.clear()
            net = FakeInternet()
            net.fail["/v1/forecast"] = status
            with mock.patch("routing.services.http.time.sleep"), self.assertRaises(error):
                self.fetch(net)

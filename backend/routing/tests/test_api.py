"""End-to-end through the REST API with only the network faked."""
from datetime import datetime, timedelta, timezone
from unittest import mock

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from routing.services import http, routing_service

from .fakes import FakeInternet, line


def storm_on_direct_route(lat, lon, ts):
    # 50 mph winds in a box that only the straight Chicago - St Louis line crosses.
    if 39.9 < lat < 40.45 and -89.2 < lon < -88.7:
        return {"wind_speed_10m": 50.0}
    return {}


@override_settings(TOMTOM_API_KEY="", OSRM_MIN_INTERVAL_S=0)
class AnalyzeApiTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.net = FakeInternet(weather=storm_on_direct_route)
        patcher = mock.patch.object(http._session, "get", self.net.get)
        patcher.start()
        self.addCleanup(patcher.stop)

    def payload(self, **changes):
        data = {
            "origin": {"label": "Chicago", "lat": 41.88, "lon": -87.63},
            "destination": {"label": "St Louis", "lat": 38.63, "lon": -90.20},
            "departure": (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat(),
            "load_lb": 35000,
            "interval_mi": 10,
        }
        data.update(changes)
        return data

    def post(self, **changes):
        return self.client.post("/api/routes/analyze/", self.payload(**changes), format="json")

    def test_full_flow(self):
        response = self.post()
        self.assertEqual(response.status_code, 201, response.data)
        data = response.json()
        self.assertEqual(len(data["routes"]), 3)
        direct = data["routes"][0]
        self.assertGreater(direct["risk_miles"]["no_travel"], 0)
        self.assertEqual(direct["safety_status"], "no_travel")
        best = next(r for r in data["routes"] if r["recommended"])
        self.assertNotEqual(best["id"], direct["id"])
        self.assertEqual(best["risk_miles"]["no_travel"], 0)
        for r in data["routes"]:
            total = sum(r["risk_miles"].values()) + r["unknown_miles"]
            self.assertAlmostEqual(total, r["distance_miles"], places=6)

        rid = best["id"]
        self.assertEqual(self.client.get(f"/api/routes/{rid}/").status_code, 200)
        cps = self.client.get(f"/api/routes/{rid}/checkpoints/").json()["checkpoints"]
        self.assertEqual(len(cps), best["checkpoint_count"])
        forecast = self.client.get(f"/api/routes/{rid}/forecast/").json()
        self.assertEqual(len(forecast["segments"][0]["risk"]), 49)
        self.assertEqual(forecast["available_offsets"], list(range(49)))
        weather_calls = [c for c in self.net.calls if "forecast" in c[0]]
        self.assertLessEqual(len(weather_calls), 3)

    def test_light_load_changes_classification(self):
        data = self.post(load_lb=20000).json()
        self.assertEqual(data["routes"][0]["risk_miles"]["no_travel"], 0)
        self.assertGreater(data["routes"][0]["risk_miles"]["severe"], 0)

    def test_intervals_change_checkpoint_count_not_distance(self):
        counts = {}
        for interval in (10, 25, 50):
            route = self.post(interval_mi=interval).json()["routes"][0]
            counts[interval] = route["checkpoint_count"]
        self.assertGreater(counts[10], counts[25])
        self.assertGreater(counts[25], counts[50])

    def test_via_point_fills_missing_alternative(self):
        self.net.alternatives = 1
        data = self.post().json()
        self.assertEqual(len(data["routes"]), 3)
        self.assertEqual([r["source"] for r in data["routes"]], ["provider", "via_point", "via_point"])
        self.assertTrue(any("via detour point" in w for w in data["warnings"]))

    def test_reports_when_three_routes_do_not_exist(self):
        self.net.alternatives = 1
        with mock.patch.object(routing_service, "via_points", lambda *a: iter([])):
            data = self.post().json()
        self.assertEqual(len(data["routes"]), 1)
        self.assertTrue(any("Only 1 distinct" in w for w in data["warnings"]))

    def test_validation_errors(self):
        past = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
        for changes, field in (
            ({"departure": past}, "departure"),
            ({"departure": "soon"}, "departure"),
            ({"load_lb": -1}, "load_lb"),
            ({"load_lb": "heavy"}, "load_lb"),
            ({"interval_mi": 20}, "interval_mi"),
            ({"destination": {"label": "chicago"}}, "destination"),
            ({"destination": {"label": "Other", "lat": 41.88, "lon": -87.63}}, "destination"),
            ({"origin": {"label": "Nowhereville"}}, "origin"),
        ):
            with self.subTest(changes=changes):
                response = self.post(**changes)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json()["error"]["fields"])

    def test_provider_failures_are_errors_not_fake_results(self):
        for fragment, status, code in (("/route/", 500, "provider_unavailable"), ("forecast", 429, "rate_limited")):
            cache.clear()
            self.net.fail = {fragment: status}
            with mock.patch("routing.services.http.time.sleep"):
                response = self.post()
            self.assertEqual(response.json()["error"]["code"], code)
            self.assertNotIn("routes", response.json())

    def test_beyond_forecast_window_is_unavailable(self):
        data = self.post(departure=(datetime.now(timezone.utc) + timedelta(days=20)).isoformat()).json()
        self.assertEqual(data["recommendation"]["status"], "unavailable")
        for r in data["routes"]:
            self.assertEqual(sum(r["risk_miles"].values()), 0)
            self.assertAlmostEqual(r["unknown_miles"], r["distance_miles"])
            self.assertIsNone(r["average_risk"])

    def test_unknown_route_is_404(self):
        self.assertEqual(self.client.get("/api/routes/00000000-0000-0000-0000-000000000000/").status_code, 404)

    def test_geocode_and_status(self):
        results = self.client.get("/api/geocode/?q=chicago").json()["results"]
        self.assertEqual(results[0]["lat"], 41.88)
        self.assertEqual(self.client.get("/api/geocode/?q=ch").json()["results"], [])
        self.assertEqual(self.client.get("/api/status/").json()["routing_profile"], "car")

    @override_settings(TOMTOM_API_KEY="secret-key")
    def test_tomtom_truck_provider(self):
        response = self.post()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.json()["providers"]["routing_profile"], "truck")
        params = next(p for u, p in self.net.calls if "calculateRoute" in u)
        self.assertEqual(params["travelMode"], "truck")
        self.assertEqual(params["vehicleWeight"], round(70000 * 0.45359237))
        self.assertNotIn("secret-key", response.content.decode())

    def test_overlap_detects_duplicate_geometry(self):
        a = [(lat, lon) for lon, lat in line([(-90, 40), (-89, 41)])]
        self.assertAlmostEqual(routing_service.overlap(a, a), 1.0)
        spur = [(lat, lon) for lon, lat in line([(-90, 40), (-89, 40), (-89, 41), (-89, 40), (-88, 40)])]
        self.assertGreater(routing_service.spur_ratio(spur), 0.1)

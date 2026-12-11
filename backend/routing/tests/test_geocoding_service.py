"""Tests for geocoding service."""
from unittest import mock

from django.core.cache import cache
from django.test import SimpleTestCase, override_settings

from routing.exceptions import InvalidLocation
from routing.services.geocoding_service import provider_name, resolve, search


class ProviderSelectionTests(SimpleTestCase):
    @override_settings(TOMTOM_API_KEY="secret")
    def test_tomtom_when_key_set(self):
        self.assertEqual(provider_name(), "TomTom Search")

    @override_settings(TOMTOM_API_KEY="")
    def test_photon_when_no_key(self):
        self.assertEqual(provider_name(), "Photon (OpenStreetMap)")


@override_settings(TOMTOM_API_KEY="")
class PhotonGeocodingTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    @mock.patch("routing.services.geocoding_service.get_json")
    def test_search_returns_formatted_results(self, mock_get):
        mock_get.return_value = {
            "features": [
                {
                    "geometry": {"coordinates": [-87.63, 41.88]},
                    "properties": {"name": "Chicago", "state": "Illinois", "country": "United States"},
                }
            ]
        }
        results = search("Chicago")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["label"], "Chicago, Illinois, United States")
        self.assertAlmostEqual(results[0]["lat"], 41.88)
        self.assertAlmostEqual(results[0]["lon"], -87.63)

    @mock.patch("routing.services.geocoding_service.get_json")
    def test_search_caches_results(self, mock_get):
        mock_get.return_value = {"features": []}
        search("Test City")
        search("Test City")
        self.assertEqual(mock_get.call_count, 1)

    @mock.patch("routing.services.geocoding_service.get_json")
    def test_search_case_insensitive_cache(self, mock_get):
        mock_get.return_value = {"features": []}
        search("CHICAGO")
        search("chicago")
        self.assertEqual(mock_get.call_count, 1)

    @mock.patch("routing.services.geocoding_service.get_json")
    def test_search_normalises_whitespace(self, mock_get):
        mock_get.return_value = {"features": []}
        search("  New   York  ")
        search("New York")
        self.assertEqual(mock_get.call_count, 1)

    @mock.patch("routing.services.geocoding_service.get_json")
    def test_photon_deduplicates_name_parts(self, mock_get):
        mock_get.return_value = {
            "features": [
                {
                    "geometry": {"coordinates": [-0.12, 51.51]},
                    "properties": {"name": "London", "city": "London", "country": "United Kingdom"},
                }
            ]
        }
        results = search("London")
        self.assertEqual(results[0]["label"], "London, United Kingdom")


class ResolveTests(SimpleTestCase):
    def test_resolve_with_coordinates_passes_through(self):
        loc = {"label": "Chicago", "lat": 41.88, "lon": -87.63}
        result = resolve(loc, "origin")
        self.assertEqual(result, loc)

    @mock.patch("routing.services.geocoding_service.search")
    def test_resolve_without_coordinates_geocodes(self, mock_search):
        mock_search.return_value = [{"label": "Chicago, IL", "lat": 41.88, "lon": -87.63}]
        result = resolve({"label": "Chicago"}, "origin")
        self.assertEqual(result["lat"], 41.88)

    @mock.patch("routing.services.geocoding_service.search")
    def test_resolve_raises_on_no_matches(self, mock_search):
        mock_search.return_value = []
        with self.assertRaises(InvalidLocation) as ctx:
            resolve({"label": "Nowhereville"}, "origin")
        self.assertEqual(ctx.exception.field, "origin")


@override_settings(TOMTOM_API_KEY="test-key")
class TomTomGeocodingTests(SimpleTestCase):
    def setUp(self):
        cache.clear()

    @mock.patch("routing.services.geocoding_service.get_json")
    def test_tomtom_format(self, mock_get):
        mock_get.return_value = {
            "results": [
                {
                    "position": {"lat": 41.88, "lon": -87.63},
                    "address": {"freeformAddress": "Chicago, IL", "countrySubdivision": "IL", "country": "USA"},
                }
            ]
        }
        results = search("Chicago")
        self.assertEqual(len(results), 1)
        self.assertIn("Chicago", results[0]["label"])

    @mock.patch("routing.services.geocoding_service.get_json")
    def test_tomtom_skips_entries_without_position(self, mock_get):
        mock_get.return_value = {
            "results": [
                {"address": {"freeformAddress": "No position"}},
                {"position": {"lat": 1, "lon": 2}, "address": {"freeformAddress": "With position"}},
            ]
        }
        results = search("test")
        self.assertEqual(len(results), 1)

"""Tests for corridor heatmap generation."""
from datetime import datetime, timezone

from django.test import SimpleTestCase

from routing.services.heatmap_service import SLIDER_HOURS, build_corridor
from routing.services.weather_service import HourlySeries, grid_key


def _make_series(checkpoints, departure, wind=10, rain=0.0, snow=0.0):
    """Create a series dict keyed by grid_key for each checkpoint."""
    result = {}
    for cp in checkpoints:
        key = grid_key(cp["lat"], cp["lon"])
        if key not in result:
            hourly = {}
            for h in range(72):
                hourly[h] = {"wind_mph": wind, "rain_in": rain, "snow_in": snow}
            result[key] = HourlySeries(hourly, departure)
    return result


class HeatmapBuildTests(SimpleTestCase):
    def setUp(self):
        self.departure = datetime(2030, 6, 15, 12, tzinfo=timezone.utc)
        self.shape = [(40.0, -90.0), (40.5, -89.5), (41.0, -89.0)]
        self.checkpoints = [
            {"number": 1, "lat": 40.0, "lon": -90.0, "segment_start_mi": 0, "segment_end_mi": 25},
            {"number": 2, "lat": 40.5, "lon": -89.5, "segment_start_mi": 25, "segment_end_mi": 50},
            {"number": 3, "lat": 41.0, "lon": -89.0, "segment_start_mi": 50, "segment_end_mi": 75},
        ]

    def test_corridor_has_correct_number_of_hours(self):
        series = _make_series(self.checkpoints, self.departure)
        corridor = build_corridor(self.shape, 75, self.checkpoints, series, self.departure, 30000)
        self.assertEqual(corridor["max_offset_hours"], SLIDER_HOURS)
        for seg in corridor["segments"]:
            self.assertEqual(len(seg["risk"]), SLIDER_HOURS + 1)
            self.assertEqual(len(seg["wind"]), SLIDER_HOURS + 1)
            self.assertEqual(len(seg["rain"]), SLIDER_HOURS + 1)
            self.assertEqual(len(seg["snow"]), SLIDER_HOURS + 1)

    def test_corridor_segment_count_matches_checkpoints(self):
        series = _make_series(self.checkpoints, self.departure)
        corridor = build_corridor(self.shape, 75, self.checkpoints, series, self.departure, 30000)
        self.assertEqual(len(corridor["segments"]), len(self.checkpoints))

    def test_low_wind_produces_risk_zero(self):
        series = _make_series(self.checkpoints, self.departure, wind=10)
        corridor = build_corridor(self.shape, 75, self.checkpoints, series, self.departure, 0)
        for seg in corridor["segments"]:
            for risk in seg["risk"]:
                if risk is not None:
                    self.assertEqual(risk, 0)  # Low

    def test_high_wind_with_heavy_load_produces_no_travel(self):
        series = _make_series(self.checkpoints, self.departure, wind=56)
        corridor = build_corridor(self.shape, 75, self.checkpoints, series, self.departure, 50000)
        for seg in corridor["segments"]:
            for risk in seg["risk"]:
                if risk is not None:
                    self.assertEqual(risk, 4)  # No Travel

    def test_available_offsets_lists_hours_with_data(self):
        series = _make_series(self.checkpoints, self.departure)
        corridor = build_corridor(self.shape, 75, self.checkpoints, series, self.departure, 30000)
        self.assertIn(0, corridor["available_offsets"])
        self.assertEqual(len(corridor["available_offsets"]), SLIDER_HOURS + 1)

    def test_departure_iso_format(self):
        series = _make_series(self.checkpoints, self.departure)
        corridor = build_corridor(self.shape, 75, self.checkpoints, series, self.departure, 30000)
        self.assertEqual(corridor["departure"], self.departure.isoformat())

    def test_coordinates_are_lon_lat_pairs(self):
        series = _make_series(self.checkpoints, self.departure)
        corridor = build_corridor(self.shape, 75, self.checkpoints, series, self.departure, 30000)
        for seg in corridor["segments"]:
            for coord in seg["coordinates"]:
                self.assertEqual(len(coord), 2)
                lon, lat = coord
                self.assertGreaterEqual(lat, 39)
                self.assertLessEqual(lat, 42)

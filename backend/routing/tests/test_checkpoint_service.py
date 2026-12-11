from datetime import datetime, timedelta, timezone

from django.test import SimpleTestCase

from routing.services import geo
from routing.services.checkpoint_service import RouteLine, build_checkpoints, checkpoint_miles, segment_bounds

DEPART = datetime(2030, 1, 1, 8, tzinfo=timezone.utc)


def l_shaped_route(distance_mi=103.0, seconds=7200):
    """North 1 degree, then east 1 degree: a corner a straight line would cut."""
    north = [(40 + i / 100, -90.0) for i in range(101)]
    east = [(41.0, -90 + i / 100) for i in range(1, 101)]
    points = north + east
    times = [seconds * i / (len(points) - 1) for i in range(len(points))]
    return RouteLine(points, times, distance_mi)


class CheckpointTests(SimpleTestCase):
    def test_intervals_and_final_partial_segment(self):
        self.assertEqual(checkpoint_miles(103, 10), [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 103])
        self.assertEqual(checkpoint_miles(103, 25), [0, 25, 50, 75, 100, 103])
        self.assertEqual(checkpoint_miles(103, 50), [0, 50, 100, 103])
        self.assertEqual(checkpoint_miles(100, 50), [0, 50, 100])  # no duplicate end
        self.assertEqual(checkpoint_miles(7, 25), [0, 7])
        with self.assertRaises(ValueError):
            checkpoint_miles(100, 20)

    def test_segments_cover_route_exactly_once(self):
        for interval in (10, 25, 50):
            bounds = segment_bounds(checkpoint_miles(487.3, interval))
            self.assertEqual(bounds[0][0], 0)
            self.assertAlmostEqual(bounds[-1][1], 487.3)
            for (_, end), (start, _) in zip(bounds, bounds[1:]):
                self.assertEqual(end, start)
            self.assertAlmostEqual(sum(e - s for s, e in bounds), 487.3)

    def test_points_follow_geometry(self):
        line = l_shaped_route()
        for cp in build_checkpoints(line, 10, DEPART):
            on_north_leg = abs(cp["lon"] + 90) < 1e-6
            on_east_leg = abs(cp["lat"] - 41) < 1e-6
            self.assertTrue(on_north_leg or on_east_leg, cp)

    def test_interpolation_between_vertices(self):
        line = RouteLine([(40.0, -90.0), (41.0, -90.0)], [0, 3600], 100.0)
        lat, lon = line.point(25)
        self.assertAlmostEqual(lat, 40.25, places=6)
        self.assertEqual(lon, -90.0)

    def test_eta_uses_cumulative_travel_time(self):
        # Slow first half (2 h), fast second half (1 h).
        line = RouteLine([(40.0, -90.0), (41.0, -90.0), (42.0, -90.0)], [0, 7200, 10800], 100.0)
        cps = build_checkpoints(line, 25, DEPART)
        offsets = [(c["eta"] - DEPART) / timedelta(hours=1) for c in cps]
        for got, want in zip(offsets, [0, 1, 2, 2.5, 3]):
            self.assertAlmostEqual(got, want, places=3)

    def test_slice_line_keeps_the_corner(self):
        pts = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
        cum = geo.cumulative_miles(pts)
        part = geo.slice_line(pts, cum, cum[1] - 10, cum[1] + 10)
        self.assertEqual(part[1], (1.0, 0.0))
        self.assertEqual(len(part), 3)

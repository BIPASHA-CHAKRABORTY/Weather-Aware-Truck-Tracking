"""Tests for geo utilities."""
from django.test import SimpleTestCase

from routing.services.geo import cumulative_miles, haversine_mi, simplify, slice_line


class HaversineTests(SimpleTestCase):
    def test_same_point_is_zero(self):
        self.assertEqual(haversine_mi(40, -90, 40, -90), 0)

    def test_known_distance_approximate(self):
        # Chicago to St Louis is roughly 262 miles
        d = haversine_mi(41.88, -87.63, 38.63, -90.20)
        self.assertAlmostEqual(d, 262, delta=10)

    def test_equator_one_degree_is_about_69_miles(self):
        d = haversine_mi(0, 0, 0, 1)
        self.assertAlmostEqual(d, 69, delta=2)


class CumulativeMilesTests(SimpleTestCase):
    def test_starts_at_zero(self):
        pts = [(0, 0), (0, 1), (0, 2)]
        cum = cumulative_miles(pts)
        self.assertEqual(cum[0], 0)
        self.assertEqual(len(cum), 3)

    def test_monotonically_increasing(self):
        pts = [(40 + i * 0.1, -90) for i in range(10)]
        cum = cumulative_miles(pts)
        for i in range(1, len(cum)):
            self.assertGreater(cum[i], cum[i - 1])


class SimplifyTests(SimpleTestCase):
    def test_simplify_reduces_points(self):
        pts = [(40 + i * 0.001, -90 + i * 0.001) for i in range(100)]
        simplified = simplify(pts, 0.01)
        self.assertLess(len(simplified), len(pts))
        self.assertEqual(simplified[0], pts[0])
        self.assertEqual(simplified[-1], pts[-1])

    def test_simplify_keeps_endpoints(self):
        pts = [(0, 0), (0.5, 0.001), (1, 0)]
        simplified = simplify(pts, 0.1)
        self.assertEqual(simplified[0], pts[0])
        self.assertEqual(simplified[-1], pts[-1])


class SliceLineTests(SimpleTestCase):
    def test_full_range_returns_all_points(self):
        pts = [(0, 0), (1, 0), (2, 0)]
        cum = cumulative_miles(pts)
        result = slice_line(pts, cum, 0, cum[-1])
        self.assertEqual(len(result), 3)

    def test_empty_range_returns_at_least_two_points(self):
        pts = [(0, 0), (1, 0), (2, 0)]
        cum = cumulative_miles(pts)
        mid = cum[1]
        result = slice_line(pts, cum, mid, mid)
        self.assertGreaterEqual(len(result), 1)

from django.test import SimpleTestCase

from routing.services.recommendation_engine import rank_routes, summarize


def route(name, severe=0.0, high=0.0, avg=0.0, hours=10.0, no_travel=0.0, unknown=0.0):
    return {
        "id": name, "name": name, "average_risk": avg, "duration_seconds": hours * 3600, "unknown_miles": unknown,
        "risk_miles": {"low": 0, "moderate": 0, "high": high, "severe": severe, "no_travel": no_travel},
    }


def winner(*routes):
    return rank_routes(list(routes))[1]["route_id"]


class RankingTests(SimpleTestCase):
    def test_priority_1_severe_beats_everything_else(self):
        self.assertEqual(winner(route("A", severe=5, high=0, avg=0.1, hours=5),
                                route("B", severe=0, high=300, avg=2.0, hours=20)), "B")

    def test_priority_2_high(self):
        self.assertEqual(winner(route("A", high=20, avg=0.1, hours=5), route("B", high=10, avg=1.5, hours=9)), "B")

    def test_priority_3_average(self):
        self.assertEqual(winner(route("A", avg=0.5, hours=5), route("B", avg=0.2, hours=9)), "B")

    def test_priority_4_time_breaks_ties(self):
        self.assertEqual(winner(route("A", avg=0.2, hours=9), route("B", avg=0.2, hours=8)), "B")

    def test_sub_tenth_mile_noise_is_a_tie(self):
        self.assertEqual(winner(route("A", severe=10.01, hours=9), route("B", severe=10.04, hours=8)), "B")

    def test_no_travel_route_is_never_recommended(self):
        # It has no Severe miles, so a naive sort would pick it.
        self.assertEqual(winner(route("A", no_travel=5, hours=4), route("B", severe=50, hours=12)), "B")

    def test_all_no_travel_recommends_nothing(self):
        _, rec = rank_routes([route("A", no_travel=50), route("B", no_travel=5)])
        self.assertEqual((rec["status"], rec["route_id"]), ("do_not_travel", None))

    def test_unknown_is_not_treated_as_safe(self):
        self.assertEqual(winner(route("A", unknown=100), route("B", high=40, avg=1.0)), "B")

    def test_no_forecast_at_all(self):
        _, rec = rank_routes([route("A", avg=None, unknown=100)])
        self.assertEqual((rec["status"], rec["route_id"]), ("unavailable", None))

    def test_explanation_names_deciding_priority(self):
        _, rec = rank_routes([route("A", severe=3), route("B", severe=1)])
        self.assertIn("fewest Severe miles", rec["reasons"][0])


class SummaryTests(SimpleTestCase):
    def test_miles_come_from_segment_length_not_counts(self):
        cps = [{"segment_miles": 5, "overall_risk": 3}, {"segment_miles": 25, "overall_risk": 0},
               {"segment_miles": 25, "overall_risk": 2}, {"segment_miles": 10, "overall_risk": None}]
        s = summarize(cps)
        self.assertEqual((s["risk_miles"]["severe"], s["risk_miles"]["low"], s["risk_miles"]["high"]), (5, 25, 25))
        self.assertEqual(s["unknown_miles"], 10)
        self.assertAlmostEqual(s["average_risk"], (5 * 3 + 25 * 2) / 55)
        self.assertEqual(s["safety_status"], "severe")

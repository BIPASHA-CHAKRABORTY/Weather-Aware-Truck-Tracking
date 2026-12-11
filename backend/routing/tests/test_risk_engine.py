from django.test import SimpleTestCase

from routing.services.risk_engine import Risk, apply_load_rules, assess, classify_rain, classify_snow, classify_wind

L, M, H, S, N = Risk


class ThresholdTests(SimpleTestCase):
    def check(self, fn, table):
        for value, expected in table:
            with self.subTest(value=value):
                self.assertEqual(fn(value), expected)

    def test_wind_boundaries(self):
        self.check(classify_wind, [(0, L), (24.9, L), (25, M), (34, M), (34.9, M), (35, H), (44, H), (44.9, H),
                                   (45, S), (54, S), (54.9, S), (55, N), (90, N)])

    def test_rain_boundaries(self):
        self.check(classify_rain, [(0, L), (0.099, L), (0.10, M), (0.249, M), (0.25, H), (0.499, H), (0.50, S),
                                   (1.00, S), (1.001, N)])

    def test_snow_boundaries(self):
        self.check(classify_snow, [(0, L), (0.49, L), (0.5, M), (0.99, M), (1.0, H), (1.99, H), (2.0, S),
                                   (3.0, S), (3.01, N)])

    def test_load_rules(self):
        table = [
            # wind, load, expected, warns
            (55, 0, N, True), (55, 80_000, N, True),
            (45, 30_000, S, False), (45, 30_001, N, True), (54.9, 30_001, N, True),
            (44.9, 30_001, H, False),
            (35, 40_000, H, False), (35, 40_001, S, True), (44.9, 40_001, S, True),
            (34.9, 80_000, M, False), (24, 80_000, L, False),
        ]
        for wind, load, expected, warns in table:
            with self.subTest(wind=wind, load=load):
                risk, warning = apply_load_rules(wind, load)
                self.assertEqual(risk, expected)
                self.assertEqual(warning is not None, warns)

    def test_overall_is_highest(self):
        self.assertEqual(assess(10, 0.6, 0.0, 0)["overall"], S)
        self.assertEqual(assess(10, 0.0, 3.5, 0)["overall"], N)
        self.assertEqual(assess(40, 0.0, 0.0, 45_000)["overall"], S)
        self.assertEqual(assess(50, 0.0, 0.0, 31_000)["overall"], N)
        mixed = assess(26, 0.3, 0.6, 0)
        self.assertEqual((mixed["wind_risk"], mixed["rain_risk"], mixed["snow_risk"], mixed["overall"]), (M, H, M, H))

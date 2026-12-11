"""Weather risk classification: the single source of truth for the assignment's rules.

Boundary convention (the assignment's ranges share endpoints, e.g. rain
"0.10-0.25" / "0.25-0.50"): a shared endpoint belongs to the higher level.
"No Travel" for rain and snow is strictly greater than 1.00 and 3.0 in/hr, so
those exact values are Severe. Wind >= 55 mph is No Travel.
"""
from enum import IntEnum


class Risk(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4

    @property
    def key(self):
        return self.name.lower()

    @property
    def label(self):
        return self.name.replace("_", " ").title()


HEAVY_LOAD_LB = 30_000  # strictly greater than
VERY_HEAVY_LOAD_LB = 40_000  # strictly greater than


def classify_wind(mph):
    if mph >= 55:
        return Risk.NO_TRAVEL
    if mph >= 45:
        return Risk.SEVERE
    if mph >= 35:
        return Risk.HIGH
    if mph >= 25:
        return Risk.MODERATE
    return Risk.LOW


def _classify_precip(value, moderate, high, severe, no_travel_above):
    if value > no_travel_above:
        return Risk.NO_TRAVEL
    if value >= severe:
        return Risk.SEVERE
    if value >= high:
        return Risk.HIGH
    if value >= moderate:
        return Risk.MODERATE
    return Risk.LOW


def classify_rain(in_per_hr):
    return _classify_precip(in_per_hr, 0.10, 0.25, 0.50, 1.00)


def classify_snow(in_per_hr):
    return _classify_precip(in_per_hr, 0.5, 1.0, 2.0, 3.0)


def apply_load_rules(wind_mph, load_lb):
    """Wind risk after load rules, plus an explanation when a load rule applies."""
    base = classify_wind(wind_mph)
    wind = f"{wind_mph:.1f} mph wind"
    if wind_mph >= 55:
        return Risk.NO_TRAVEL, f"{wind} is at or above 55 mph: No Travel for any load."
    if wind_mph >= 45 and load_lb > HEAVY_LOAD_LB:
        return Risk.NO_TRAVEL, (
            f"{wind} (45-54 mph band) with a {load_lb:,} lb load (over 30,000 lb) "
            f"raises Severe to No Travel."
        )
    if 35 <= wind_mph < 45 and load_lb > VERY_HEAVY_LOAD_LB:
        return Risk.SEVERE, (
            f"{wind} (35-44 mph band) with a {load_lb:,} lb load (over 40,000 lb) "
            f"raises High to Severe."
        )
    return base, None


def assess(wind_mph, rain_in, snow_in, load_lb):
    """Full checkpoint assessment. Overall risk is the highest applicable level."""
    wind_risk, warning = apply_load_rules(wind_mph, load_lb)
    rain_risk = classify_rain(rain_in)
    snow_risk = classify_snow(snow_in)
    return {
        "wind_risk": wind_risk,
        "rain_risk": rain_risk,
        "snow_risk": snow_risk,
        "overall": max(wind_risk, rain_risk, snow_risk),
        "load_warning": warning,
    }

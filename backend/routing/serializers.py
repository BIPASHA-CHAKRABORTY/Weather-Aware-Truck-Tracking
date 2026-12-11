from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from .services.checkpoint_service import ALLOWED_INTERVALS

MAX_LOAD_LB = 150_000
PAST_GRACE = timedelta(minutes=5)
MAX_AHEAD = timedelta(days=30)


class LocationSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=200, min_length=2)
    lat = serializers.FloatField(required=False, allow_null=True, min_value=-90, max_value=90)
    lon = serializers.FloatField(required=False, allow_null=True, min_value=-180, max_value=180)


class AnalyzeRequestSerializer(serializers.Serializer):
    origin = LocationSerializer()
    destination = LocationSerializer()
    departure = serializers.DateTimeField(
        error_messages={"invalid": "Enter a valid departure date and time."}
    )
    load_lb = serializers.IntegerField(
        min_value=0,
        max_value=MAX_LOAD_LB,
        error_messages={
            "invalid": "Load weight must be a whole number of pounds.",
            "min_value": "Load weight cannot be negative.",
            "max_value": f"Load weight cannot exceed {MAX_LOAD_LB:,} lb.",
        },
    )
    interval_mi = serializers.ChoiceField(choices=ALLOWED_INTERVALS, default=25)

    def validate_departure(self, value):
        now = timezone.now()
        if value < now - PAST_GRACE:
            raise serializers.ValidationError("Departure time is in the past.")
        if value > now + MAX_AHEAD:
            raise serializers.ValidationError("Departure must be within the next 30 days.")
        return value

    def validate(self, data):
        a, b = data["origin"]["label"], data["destination"]["label"]
        if a.strip().lower() == b.strip().lower():
            raise serializers.ValidationError({"destination": ["Origin and destination must be different."]})
        return data

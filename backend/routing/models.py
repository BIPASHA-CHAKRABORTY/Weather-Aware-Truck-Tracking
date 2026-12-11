import uuid

from django.db import models


class Analysis(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    origin = models.JSONField()
    destination = models.JSONField()
    departure = models.DateTimeField()
    load_lb = models.PositiveIntegerField()
    interval_mi = models.PositiveSmallIntegerField()


class Route(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    analysis = models.ForeignKey(Analysis, on_delete=models.CASCADE, related_name="routes")
    position = models.PositiveSmallIntegerField()
    summary = models.JSONField()
    geometry = models.JSONField()  # [[lon, lat], ...]
    checkpoints = models.JSONField()
    corridor = models.JSONField()  # heatmap data per forecast offset

    class Meta:
        ordering = ["position"]

from django.urls import path

from . import views

urlpatterns = [
    path("status/", views.status),
    path("geocode/", views.geocode),
    path("routes/analyze/", views.analyze),
    path("routes/<uuid:route_id>/", views.route_detail),
    path("routes/<uuid:route_id>/checkpoints/", views.route_checkpoints),
    path("routes/<uuid:route_id>/forecast/", views.route_forecast),
]

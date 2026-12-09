from django.urls import path

from explorer import api_views


urlpatterns = [
    path("laptops/", api_views.explorer_laptops, name="api_explorer_laptops"),
]

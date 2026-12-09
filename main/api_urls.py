from django.urls import path
from main import api_views

app_name = "api"
urlpatterns = [
    path("auth/token/", api_views.CustomAuthToken.as_view(), name="api_token_auth"),
    path("auth/logout/", api_views.api_logout, name="api_logout"),
    path("profile/", api_views.profile_list, name="api_profile_list"),
    path("profile/<uuid:profile_id>/", api_views.profile_detail, name="api_profile_detail"),
    path("profile/<uuid:profile_id>/report/", api_views.profile_report, name="api_profile_report"),
    path("reports/", api_views.report_list, name="api_report_list"),
    path("explorer/laptops/", api_views.explorer_laptops, name="api_explorer_laptops"),
]

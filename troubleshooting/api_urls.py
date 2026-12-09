from django.urls import path
from . import api_views

urlpatterns = [
    path('articles/', api_views.article_list_api, name='api_troubleshooting_list'),
    path('articles/<slug:slug>/', api_views.article_detail_api, name='api_troubleshooting_detail'),
    path('articles/<slug:slug>/bookmark/', api_views.toggle_bookmark_api, name='api_troubleshooting_bookmark'),
    path('articles/<slug:slug>/feedback/', api_views.article_feedback_api, name='api_troubleshooting_feedback'),
    path('articles/<slug:slug>/helpful/', api_views.mark_helpful_api, name='api_troubleshooting_helpful'),
]

from django.urls import path
from . import api_views

urlpatterns = [
    path('threads/', api_views.thread_list_create_api, name='api_thread_list_create'),
    path('threads/<slug:slug>/', api_views.thread_detail_api, name='api_thread_detail'),
    path('threads/<slug:slug>/upvote/', api_views.upvote_thread_api, name='api_thread_upvote'),
    path('threads/<slug:slug>/comments/', api_views.add_comment_api, name='api_thread_comment'),
    path('reviews/', api_views.review_list_create_api, name='api_review_list_create'),
    path('reviews/<int:review_id>/', api_views.review_delete_api, name='api_review_delete'),
]
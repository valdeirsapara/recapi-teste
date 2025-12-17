# straming/urls.py
from django.urls import path
from .views import serve_hls, list_streams

urlpatterns = [
    path('list/', list_streams, name='stream-list'),
    path('hls/<str:stream_id>/<str:filename>', serve_hls, name='serve-hls'),
]
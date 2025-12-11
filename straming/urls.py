# straming/urls.py
from django.urls import path
from .views import start_stream, stop_stream, serve_hls, list_streams, convert_ps_to_hls

urlpatterns = [
    path('start/', start_stream, name='stream-start'),
    path('stop/', stop_stream, name='stream-stop'),
    path('list/', list_streams, name='stream-list'),
    # path('convert/', convert_ps_to_hls, name='convert-ps-to-hls'),
    path('hls/<str:stream_id>/<str:filename>', serve_hls, name='serve-hls'),
]
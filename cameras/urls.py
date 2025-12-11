from rest_framework.routers import DefaultRouter
from django.urls import path

from .views import CameraView, CameraChannelView, CameraDetailView

router = DefaultRouter()
router.register(r'', CameraView, basename='cameras')

urlpatterns = [
    path('<str:serial>', CameraDetailView.as_view({"post": "start_stream"}), name='camera'),
    path('<int:camera_id>/channels/', CameraChannelView.as_view({'get': 'list'}), name='camera-channels'),
]

urlpatterns += router.urls
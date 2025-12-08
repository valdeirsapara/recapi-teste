from rest_framework.routers import DefaultRouter
from django.urls import path

from .views import CameraView

router = DefaultRouter()
router.register(r'', CameraView, basename='cameras')

urlpatterns = [
    path('<str:serial>', CameraView.as_view({'get': 'get'}), name='camera'),
]
urlpatterns += router.urls
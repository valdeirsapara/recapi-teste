from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import ClienteView


router = DefaultRouter()
router.register(r'', ClienteView, basename='clientes')


urlpatterns = router.urls
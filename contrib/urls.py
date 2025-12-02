from django.urls import path
from contrib.views import DebugView




urlpatterns = [
    path('debug/', DebugView.as_view(), name='debug'),
]
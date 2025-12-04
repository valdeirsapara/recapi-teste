from django.urls import path
from .views import LocalidadeView



urlpatterns = [
    path('', LocalidadeView.as_view(), name='localidades'),
]
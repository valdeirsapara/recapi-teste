from django_filters import rest_framework as filters
from .models import Camera

class CameraFilter(filters.FilterSet):
    serial = filters.CharFilter(field_name="serial", lookup_expr='icontains')
    nome = filters.CharFilter(field_name="nome", lookup_expr='icontains')
    modelo = filters.CharFilter(field_name="modelo", lookup_expr='icontains')
    status = filters.BooleanFilter(field_name="status")
    cliente = filters.CharFilter(field_name="cliente__slug", lookup_expr='exact')

    class Meta:
        model = Camera
        fields = ['serial', 'nome', 'modelo', 'status', 'cliente']


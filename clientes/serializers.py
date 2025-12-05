from rest_framework import serializers
from .models import Cliente

class ClienteSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = Cliente
        fields = [
            'id',
            'nome',
            'service_provider',
            'custom_fields',
            'criado_por',
            'criado_em',
            'modificado_por',
            'modificado_em',
        ]
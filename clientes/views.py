from rest_framework.views import Response
from rest_framework.viewsets import ViewSet, ModelViewSet
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from services.hikvision.locais import LocalidadesService

from .serializers import ClienteSerializer
from .models import Cliente

class ClienteView(ModelViewSet):
    queryset = Cliente.objects.filter(ativo=True)
    serializer_class = ClienteSerializer
    service = LocalidadesService()


    def list(self, request, *args, **kwargs):
        params = request.query_params

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        response = self.service.add(
            name=serializer.validated_data['nome'],
            timeZone=serializer.validated_data.get('custom_fields', {}).get('timeZone', None),
            siteCity=serializer.validated_data.get('custom_fields', {}).get('siteCity', None),
            siteState=serializer.validated_data.get('custom_fields', {}).get('siteState', None),
            siteStreet=serializer.validated_data.get('custom_fields', {}).get('siteStreet', None),
            location=serializer.validated_data.get('custom_fields', {}).get('location', None),
            timeSync=serializer.validated_data.get('custom_fields', {}).get('timeSync', None),
        )

        try:
            cliente = Cliente.objects.create(
                nome=serializer.validated_data['nome'],
                service_provider=serializer.validated_data['service_provider'],
            )

            if serializer.validated_data.get('custom_fields') is not None:
                cliente.custom_fields = serializer.validated_data.get('custom_fields')
                cliente.save()

            get_localidade = self.service.search(search=serializer.validated_data['nome'])
            cliente.uuid = get_localidade.json()['data']['rows'][0]['id']
            cliente.save()

            return Response(ClienteSerializer(cliente).data, status=status.HTTP_201_CREATED)

        except Exception as e:
            raise e

        
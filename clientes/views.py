from rest_framework.views import Response
from rest_framework.viewsets import ViewSet, ModelViewSet
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from services.hikvision.locais import LocalidadesService

from .serializers import ClienteSerializer
from .models import Cliente

class ClienteView(ModelViewSet):
    queryset = Cliente.objects.filter(desativado_em__isnull=True)
    serializer_class = ClienteSerializer
    service = LocalidadesService()

    @swagger_auto_schema(
        operation_description="Lista os clientes",
        manual_parameters=[
            openapi.Parameter(
                name='search',
                in_=openapi.IN_QUERY,
                description="Buscar por nome",
                type=openapi.TYPE_STRING,
            ),
        ],
        responses={
            200: ClienteSerializer(many=True),
        }
    )
    def list(self, request, *args, **kwargs):
        params = request.query_params
        search = params.get('search', None)
        
        # Se não há busca, retorna lista padrão
        if not search:
            return super().list(request, *args, **kwargs)
        
        # Busca no banco de dados local
        clientes = Cliente.objects.filter(nome__icontains=search, desativado_em__isnull=True)
        
        if clientes.exists():
            serializer = self.get_serializer(clientes, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        try:
            response_api = self.service.search(search=search)
            api_data = response_api.json()
            
            # Verifica se encontrou resultados na API
            if api_data.get('data', {}).get('rows'):
                rows = api_data['data']['rows']
                clientes_criados = []
                
                # Cadastra cada cliente encontrado na API
                for row in rows:
                    # Verifica se já existe pelo uuid antes de criar
                    cliente_existente = Cliente.objects.filter(uuid=row.get('id')).first()
                    
                    if not cliente_existente:
                        cliente = Cliente.objects.create(
                            nome=row.get('siteName'),
                            uuid=row.get('id'),
                            service_provider='hikvision',
                            custom_fields={
                                'timeZone': row.get('timeZone'),
                                'siteCity': row.get('siteCity'),
                                'siteState': row.get('siteState'),
                                'siteStreet': row.get('siteStreet'),
                                'location': row.get('location'),
                                'sharedInfo': row.get('sharedInfo'),
                            }
                        )
                        clientes_criados.append(cliente)
                    else:
                        clientes_criados.append(cliente_existente)
                
                serializer = self.get_serializer(clientes_criados, many=True)
                return Response(serializer.data, status=status.HTTP_200_OK)
            
            # Se não encontrou na API, retorna lista vazia
            return Response([], status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {'error': f'Erro ao buscar na API Hikvision: {str(e)}'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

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

    @swagger_auto_schema(
        operation_description="Atualiza um cliente",
        request_body=ClienteSerializer,
        responses={
            200: ClienteSerializer(),
            404: "Cliente não encontrado",
            500: "Erro ao atualizar na API Hikvision"
        }
    )
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        
        # Se o cliente tem UUID, atualiza na API Hikvision primeiro
        if instance.uuid:
            try:
                custom_fields = serializer.validated_data.get('custom_fields', instance.custom_fields or {})
                
                self.service.update(
                    id=instance.uuid,
                    name=serializer.validated_data.get('nome', instance.nome),
                    timeZone=custom_fields.get('timeZone'),
                    siteCity=custom_fields.get('siteCity'),
                    siteState=custom_fields.get('siteState'),
                    siteStreet=custom_fields.get('siteStreet'),
                    location=custom_fields.get('location'),
                )
            except Exception as e:
                return Response(
                    {'error': f'Erro ao atualizar na API Hikvision: {str(e)}'}, 
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        # Atualiza no banco de dados local
        self.perform_update(serializer)
        
        return Response(serializer.data, status=status.HTTP_200_OK)

    def perform_update(self, serializer):
        serializer.save()

    @swagger_auto_schema(
        operation_description="Deleta um cliente (soft delete)",
        responses={
            204: "Cliente deletado com sucesso",
            404: "Cliente não encontrado",
            500: "Erro ao deletar na API Hikvision"
        }
    )
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        # Se o cliente tem UUID, deleta na API Hikvision primeiro
        if instance.uuid:
            try:
                self.service.delete(id=instance.uuid)
            except Exception as e:
                return Response(
                    {'error': f'Erro ao deletar na API Hikvision: {str(e)}'}, 
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        # Faz soft delete no banco de dados local
        self.perform_destroy(instance)
        
        return Response(status=status.HTTP_204_NO_CONTENT)

    def perform_destroy(self, instance):
        from django.utils import timezone
        instance.desativado_em = timezone.now()
        if self.request.user.is_authenticated:
            instance.desativado_por = self.request.user
        instance.save()
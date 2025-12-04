from rest_framework.views import APIView, Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from services.hikvision.locais import LocalidadesService
from .serializers import LocalidadeSerializer


class LocalidadeView(APIView):
    """
    View para listar localidades da API Hikvision.
    
    Permite buscar e paginar localidades com suporte a filtros de pesquisa.
    """
    
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter(
                'search',
                openapi.IN_QUERY,
                description="Termo de busca para filtrar localidades",
                type=openapi.TYPE_STRING,
                required=False
            ),
            openapi.Parameter(
                'page',
                openapi.IN_QUERY,
                description="Número da página",
                type=openapi.TYPE_INTEGER,
                default=1
            ),
            openapi.Parameter(
                'page_size',
                openapi.IN_QUERY,
                description="Quantidade de itens por página",
                type=openapi.TYPE_INTEGER,
                default=10
            ),
        ],
        responses={
            200: openapi.Response(
                description="Lista de localidades",
                schema=LocalidadeSerializer(many=True)
            ),
            400: openapi.Response(
                description="Erro na requisição",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'error': openapi.Schema(type=openapi.TYPE_STRING)
                    }
                )
            ),
            500: openapi.Response(
                description="Erro interno do servidor",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'error': openapi.Schema(type=openapi.TYPE_STRING)
                    }
                )
            ),
        },
        tags=['Localidades']
    )
    def get(self, request, *args, **kwargs):
        params = request.query_params
        page = params.get('page', 1)
        page_size = params.get('page_size', 10)
        search = params.get('search', '')
        
        response = LocalidadesService().search(page=page, page_size=page_size, search=search)

        return Response(response.json())


    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                'name': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Nome da localidade",
                ),
                'timeZone': openapi.Schema(
                    type=openapi.TYPE_INTEGER,
                    default=223,
                    description="Fuso horário da localidade",
                ),
                'siteCity': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Cidade da localidade"
                ),
                'siteState': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Estado da localidade"
                ),
                'siteStreet': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Rua da localidade"
                ),
                'location': openapi.Schema(
                    type=openapi.TYPE_STRING,
                    description="Localização da localidade"
                ),
                'timeSync': openapi.Schema(
                    type=openapi.TYPE_BOOLEAN,
                    description="Sincronização de tempo"
                ),
            },
            required=['name', 'timeZone']
        ),
        responses={
            201: openapi.Response(
                description="Localidade criada com sucesso",
                schema=LocalidadeSerializer
            ),
            400: openapi.Response(
                description="Erro na requisição",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'error': openapi.Schema(type=openapi.TYPE_STRING)
                    }
                )
            ),
            500: openapi.Response(
                description="Erro interno do servidor",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'error': openapi.Schema(type=openapi.TYPE_STRING)
                    }
                )
            ),
        },
        tags=['Localidades']
    )
    def post(self, request, *args, **kwargs):
        response = LocalidadesService().add(
            name=request.data.get('name'),
            timeZone=request.data.get('timeZone'),
            siteCity=request.data.get('siteCity'),
            siteState=request.data.get('siteState'),
            siteStreet=request.data.get('siteStreet'),
            location=request.data.get('location'),
            timeSync=request.data.get('timeSync'),
            sharedInfo_shareType=request.data.get('sharedInfo_shareType')
        )
        return Response(response.json(), status=status.HTTP_201_CREATED)
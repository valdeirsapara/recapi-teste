from rest_framework.views import APIView, Response
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from services.hikvision.api import HikvisionService
from .serializers import LocalidadeSerializer


hikvision_service = HikvisionService()


class LocalidadeView(APIView):
    """
    View para listar localidades da API Hikvision.
    
    Permite buscar e paginar localidades com suporte a filtros de pesquisa.
    """
    
    @swagger_auto_schema(
        operation_description="""
        Retorna uma lista de localidades obtidas da API Hikvision.
        
        **Parâmetros de Query:**
        - `page`: Número da página (padrão: 1)
        - `page_size`: Quantidade de itens por página (padrão: 10)
        - `search`: Termo de busca para filtrar localidades (opcional)
        
        **Respostas:**
        - `200`: Lista de localidades retornada com sucesso
        - Outros códigos de status: Erro na comunicação com a API Hikvision
        """,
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
        
        response = hikvision_service.get_locations(page=page, page_size=page_size, search=search)

        if response.status_code != 200:
            return Response({"error": "Failed to get locations"}, status=response.status_code)

        serializer = LocalidadeSerializer(response.json()['data']['rows'], many=True)
        return Response(serializer.data)
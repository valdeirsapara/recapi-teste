from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet, ViewSet

from clientes.models import Cliente
from services.hikvision.devices import DevicesService

from .filters import CameraFilter
from .models import Camera
from .serializers import CameraSerializer
from .utils import hikvision_sync_cameras

# Create your views here.
class CameraView(ModelViewSet):
    queryset = Camera.objects.all()
    serializer_class = CameraSerializer
    filterset_class = CameraFilter

    def list(self, request, *args, **kwargs):
        cameras = self.filterset_class(request.query_params, queryset=self.queryset).qs

        if not cameras.exists():
            cameras = hikvision_sync_cameras(
                request=request,
                site_id=request.query_params.get("cliente"),
                device_serial=request.query_params.get("serial"),
                page=request.query_params.get("page"),
                page_size=request.query_params.get("page_size"),
            )

        serializer = CameraSerializer(cameras, many=True, context={'request': request})
        return Response(serializer.data)

    @swagger_auto_schema(
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            required=["serial", "cliente_id", "validade_code"],
            properties={
                "serial": openapi.Schema(type=openapi.TYPE_STRING),
                "cliente_id": openapi.Schema(type=openapi.TYPE_INTEGER),
                "validade_code": openapi.Schema(type=openapi.TYPE_STRING),
                "extended_info": openapi.Schema(type=openapi.TYPE_STRING),
            },
        ),
        responses={
            201: CameraSerializer(),
            400: "Erro ao criar a câmera",
            500: "Erro ao buscar na API Hikvision",
        },
        tags=["camera"],
    )
    def create(self, request, *args, **kwargs):
        serial = request.data.get("serial")
        cliente_id = request.data.get("cliente_id")
        validade_code = request.data.get("validade_code")
        extended_info = request.data.get("extended_info")


        try:
            camera = Camera.objects.get(serial=serial)
            return Response(
                {"error": f"Câmera {serial} já cadastrada"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Camera.DoesNotExist:
            pass

        try:
            cliente = Cliente.objects.get(id=cliente_id)
        except Cliente.DoesNotExist:
            return Response(
                {"error": f"Cliente {cliente_id} não encontrado"},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            print("O slug do cliente",cliente.slug)
            response = DevicesService().add(
                device_serial=serial,
                site_id=cliente.slug,
                validade_code=validade_code,
                extended_info=extended_info,
            )
            if response.get("errorCode") == "0":
                camera, _ = Camera.objects.get_or_create(
                    slug=response.get("data").get("addSuccessList")[0].get("deviceId"),
                    cliente=cliente,
                    serial=response.get("data").get("addSuccessList")[0].get("deviceSerial"),
                    nome=response.get("data").get("addSuccessList")[0].get("deviceName"),
                    verification_code=validade_code,
                    criado_por=request.user,
                )
                if camera:
                    camera.save()
                    serializer = CameraSerializer(camera, context={'request': request})
                    return Response(serializer.data, status=status.HTTP_201_CREATED)
                else:
                    return Response(
                        {"error": "Câmera já cadastrada"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

        except Exception as e:
            return Response(
                {"error": f"Erro ao criar a câmera: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def get_channels(self, request, camera_id: int):
        try:
            camera = Camera.objects.get(id=camera_id)
            channels = DevicesService().get_channels(camera.serial)
            return Response(channels)
        except Camera.DoesNotExist:
            return Response(
                {"error": f"Câmera {camera_id} não encontrada"},
                status=status.HTTP_404_NOT_FOUND,
            )

    def destroy(self, request, pk: int):
        try:
            camera = Camera.objects.get(id=pk)
            response = DevicesService().delete(id=camera.slug)
            print("response", response)
            if response.get("errorCode") == "0":
                self.perform_destroy(camera)
                return Response(status=status.HTTP_204_NO_CONTENT)
            else:
                return Response(
                    {"error": "Erro ao deletar a câmera"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )
        except Camera.DoesNotExist:
            return Response(
                {"error": f"Câmera {pk} não encontrada"},
                status=status.HTTP_404_NOT_FOUND,
            )
        except Exception as e:
            return Response(
                {"error": f"Erro ao deletar a câmera: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class CameraDetailView(ViewSet):
    @swagger_auto_schema(
        operation_description="Obtém uma câmera",
        responses={
            200: CameraSerializer(),
            404: "Camera não encontrada",
            500: "Erro ao buscar na API Hikvision",
        },
        manual_parameters=[
            openapi.Parameter(
                name="serial",
                in_=openapi.IN_PATH,
                description="Serial da câmera",
                type=openapi.TYPE_STRING,
            ),
        ],
        tags=["camera"],
    )
    def get(self, request, serial: str, *args, **kwargs):
        try:
            camera = Camera.objects.get(serial=serial)
        except Camera.DoesNotExist:
            device = DevicesService().list(
                device_serial=serial,
            )["data"]["rows"][0]

            cliente = Cliente.objects.get(slug=device["siteID"])
            camera, created = Camera.objects.get_or_create(
                slug=device["id"],
                cliente=cliente,
                serial=device["deviceSerial"],
                nome=device["deviceName"],
                modelo=device["deviceType"],
                status=device["deviceOnlineStatus"] == 1,
            )
            camera.save()

            serializer = CameraSerializer(camera, context={'request': request})
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {"error": f"Erro ao buscar na API Hikvision: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class CameraChannelView(ViewSet):
    @swagger_auto_schema(
        operation_description="Obtém os canais de uma câmera",
        manual_parameters=[
            openapi.Parameter(
                name="camera_id",
                in_=openapi.IN_PATH,
                description="ID da câmera",
                type=openapi.TYPE_INTEGER,
            ),
        ],
        tags=["camera"],
    )
    def list(self, request, camera_id: int):
        try:
            camera = Camera.objects.get(id=camera_id)
            channels = DevicesService().get_channels(camera.serial)
            return Response(channels)
        except Camera.DoesNotExist:
            return Response(
                {'error': f'Câmera {camera_id} não encontrada'}, 
                status=status.HTTP_404_NOT_FOUND
            )

# straming/views.py
import os
import subprocess
import time
from django.http import FileResponse, Http404
from django.views.decorators.http import require_http_methods
from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

from .utils import *

@swagger_auto_schema(
    method='post',
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['device_serial', 'verification_code'],
        properties={
            'device_serial': openapi.Schema(
                type=openapi.TYPE_STRING,
                description='Serial da câmera (ex: GC6830377)'
            ),
            'channel': openapi.Schema(
                type=openapi.TYPE_INTEGER,
                description='Canal da câmera (padrão: 1)',
                default=1
            ),
            'verification_code': openapi.Schema(
                type=openapi.TYPE_STRING,
                description='Código de verificação da câmera'
            )
        }
    ),
    responses={
        200: openapi.Response(
            description='Stream iniciado com sucesso',
            examples={
                'application/json': {
                    'status': 'started',
                    'stream_id': 'GC6830377_1',
                    'hls_url': '/stream/hls/GC6830377_1/stream.m3u8'
                }
            }
        ),
        400: 'Parâmetros inválidos',
        500: 'Erro ao iniciar stream'
    }
)
@api_view(['POST'])
def start_stream(request):
    """
    Endpoint para iniciar o streaming HLS
    
    Inicia a captura do stream da câmera e converte para HLS em tempo real.
    """
    device_serial = request.data.get('device_serial')
    channel = request.data.get('channel', 1)
    verification_code = request.data.get('verification_code')
    
    if not device_serial or not verification_code:
        return Response({
            "error": "device_serial e verification_code são obrigatórios"
        }, status=400)
    
    try:
        result = start_hls_conversion(device_serial, channel, verification_code)
        
        if result.get('status') == 'error':
            return Response(result, status=500)
        
        # Garantir que a URL do HLS use o host correto do request
        if 'stream_id' in result:
            result['hls_url'] = get_hls_url(result['stream_id'], request=request)
        
        return Response(result)
    
    except Exception as e:
        return Response({
            "error": str(e),
            "status": "error"
        }, status=500)


@swagger_auto_schema(
    method='get',
    responses={
        200: openapi.Response(
            description='Lista de streams rodando',
            examples={
                'application/json': {
                    'total_streams': 2,
                    'streams': [
                        {
                            'stream_id': 'GC6830377_1',
                            'camera_id': 1,
                            'camera_nome': 'Câmera Principal',
                            'camera_serial': 'GC6830377',
                            'hls_url': '/stream/hls/GC6830377_1/stream.m3u8',
                            'hls_file_exists': True,
                            'status': 'rodando',
                            'iniciado_em': '2025-01-15T10:00:00',
                            'ultima_verificacao': '2025-01-15T10:30:00',
                            'process_id': 12345
                        }
                    ]
                }
            }
        )
    }
)
@api_view(['GET'])
def list_streams(request):
    """
    Lista os streams HLS que estão rodando
    
    Retorna informações sobre todos os streams em execução,
    buscando do banco de dados através do modelo StreamStatus.
    """
    from .models import StreamStatus
    from django.utils import timezone
    
    # Buscar apenas streamings com status "rodando"
    stream_statuses = StreamStatus.objects.filter(
        status=StreamStatus.StatusChoices.RODANDO,
        stream_id__isnull=False
    ).select_related('camera')
    
    streams_info = []
    
    for stream_status in stream_statuses:
        stream_id = stream_status.stream_id
        hls_file = os.path.join(
            settings.MEDIA_ROOT,
            'hls_streams',
            stream_id,
            'stream.m3u8'
        )
        
        # Calcular uptime se tiver data de início
        uptime_seconds = None
        if stream_status.iniciado_em:
            uptime_seconds = int((timezone.now() - stream_status.iniciado_em).total_seconds())
        
        stream_info = {
            'stream_id': stream_id,
            'camera_id': stream_status.camera.id,
            'camera_nome': stream_status.camera.nome,
            'camera_serial': stream_status.camera.serial,
            'hls_url': get_hls_url(stream_id, request=request),
            'hls_file_exists': os.path.exists(hls_file),
            'status': stream_status.status,
            'iniciado_em': stream_status.iniciado_em.isoformat() if stream_status.iniciado_em else None,
            'ultima_verificacao': stream_status.ultima_verificacao.isoformat() if stream_status.ultima_verificacao else None,
        }
        
        if stream_status.process_id:
            stream_info['process_id'] = stream_status.process_id
        
        if uptime_seconds is not None:
            stream_info['uptime_seconds'] = uptime_seconds
        
        # Tentar obter informações adicionais do active_streams se disponível
        if stream_id in active_streams:
            info = active_streams[stream_id]
            if 'frame_count' in info and info['frame_count']:
                stream_info['frames'] = info['frame_count'][0]
            if 'total_bytes' in info and info['total_bytes']:
                stream_info['size_mb'] = round(info['total_bytes'][0] / 1024 / 1024, 2)
        
        streams_info.append(stream_info)
    
    return Response({
        'total_streams': len(streams_info),
        'streams': streams_info
    })


@swagger_auto_schema(
    method='post',
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['stream_id'],
        properties={
            'stream_id': openapi.Schema(
                type=openapi.TYPE_STRING,
                description='ID do stream (ex: GC6830377_1)'
            )
        }
    ),
    responses={
        200: 'Stream parado com sucesso',
        404: 'Stream não encontrado',
        500: 'Erro ao parar stream'
    }
)
@api_view(['POST'])
def stop_stream(request):
    """
    Para um streaming HLS ativo
    
    Envia uma task para o worker encerrar a captura e conversão do stream.
    """
    stream_id = request.data.get('stream_id')
    
    if not stream_id:
        return Response({"error": "stream_id é obrigatório"}, status=400)
    
    from .models import StreamStatus
    from .tasks import parar_streaming_camera
    
    try:
        # Buscar o status do stream no banco para encontrar a câmera
        stream_status = StreamStatus.objects.get(stream_id=stream_id)
        
        print(f"🛑 Solicitando parada do stream {stream_id} (Câmera {stream_status.camera.id})...")
        
        # Enviar task para o worker parar o stream
        parar_streaming_camera.delay(stream_status.camera.id)
        
        return Response({
            "status": "stop_requested",
            "stream_id": stream_id,
            "camera_id": stream_status.camera.id
        })
        
    except StreamStatus.DoesNotExist:
        # Se não achar no banco pelo stream_id, tentar ver se é um stream ativo localmente (fallback)
        if stream_id in active_streams:
            stop_stream_by_id(stream_id)
            return Response({
                "status": "stopped_local",
                "stream_id": stream_id
            })
            
        return Response({
            "error": "Stream não encontrado",
            "stream_id": stream_id
        }, status=404)
    
    except Exception as e:
        print(f"❌ Erro ao solicitar parada do stream: {e}")
        return Response({
            "error": str(e),
            "status": "error"
        }, status=500)


@api_view(['POST'])
def convert_ps_to_hls(request):
    """
    Converte um arquivo PS salvo em HLS
    POST /stream/convert/
    {
        "ps_file": "camera_GC8628717.ps"
    }
    """
    ps_filename = request.data.get('ps_file')
    
    if not ps_filename:
        return Response({"error": "ps_file é obrigatório"}, status=400)
    
    ps_file = os.path.join(settings.MEDIA_ROOT, ps_filename)
    
    if not os.path.exists(ps_file):
        return Response({"error": f"Arquivo não encontrado: {ps_filename}"}, status=404)
    
    # Extrair serial do nome do arquivo
    device_serial = ps_filename.replace('camera_', '').replace('.ps', '')
    stream_id = f"{device_serial}_converted"
    
    # Diretório de saída
    stream_dir = os.path.join(HLS_OUTPUT_DIR, stream_id)
    os.makedirs(stream_dir, exist_ok=True)
    
    hls_playlist = os.path.join(stream_dir, 'stream.m3u8')
    
    print(f"🎬 Convertendo {ps_file} para HLS...")
    
    # Comando FFmpeg para converter arquivo PS em HLS
    ffmpeg_cmd = [
        'ffmpeg',
        '-y',
        '-i', ps_file,  # Arquivo de entrada
        '-c:v', 'copy',  # Copiar vídeo
        '-an',  # Sem áudio
        '-f', 'hls',
        '-hls_time', '4',
        '-hls_list_size', '0',  # Manter todos os segmentos
        '-hls_segment_filename', os.path.join(stream_dir, 'segment_%03d.ts'),
        hls_playlist
    ]
    
    try:
        result = subprocess.run(
            ffmpeg_cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            # Verificar se arquivo foi criado
            if os.path.exists(hls_playlist):
                files = os.listdir(stream_dir)
                return Response({
                    "status": "success",
                    "hls_url": get_hls_url(stream_id, request=request),
                    "files": files,
                    "stream_dir": stream_dir
                })
            else:
                return Response({
                    "status": "error",
                    "message": "Arquivo HLS não foi criado",
                    "ffmpeg_output": result.stderr
                }, status=500)
        else:
            return Response({
                "status": "error",
                "message": "Erro ao converter",
                "ffmpeg_output": result.stderr
            }, status=500)
    
    except subprocess.TimeoutExpired:
        return Response({
            "status": "error",
            "message": "Conversão demorou muito (timeout)"
        }, status=500)
    except Exception as e:
        return Response({
            "status": "error",
            "message": str(e)
        }, status=500)


@require_http_methods(["GET"])
def serve_hls(request, stream_id, filename):
    """
    Serve os arquivos HLS (.m3u8 e .ts) com headers CORS corretos
    
    Esta view serve tanto as playlists (.m3u8) quanto os segmentos de vídeo (.ts)
    e configura os headers necessários para o navegador reproduzir corretamente.
    """
    file_path = os.path.join(HLS_OUTPUT_DIR, stream_id, filename)
    
    if not os.path.exists(file_path):
        # Debug: listar arquivos disponíveis
        stream_dir = os.path.join(HLS_OUTPUT_DIR, stream_id)
        if os.path.exists(stream_dir):
            available_files = os.listdir(stream_dir)
            print(f"⚠️ Arquivo {filename} não encontrado. Disponíveis: {available_files}")
        else:
            print(f"⚠️ Diretório do stream {stream_id} não existe")
        
        raise Http404(f"Arquivo não encontrado: {filename}")
    
    # Determinar content type
    if filename.endswith('.m3u8'):
        content_type = 'application/vnd.apple.mpegurl'
    elif filename.endswith('.ts'):
        content_type = 'video/mp2t'
    else:
        content_type = 'application/octet-stream'
    
    # Criar response com o arquivo
    response = FileResponse(
        open(file_path, 'rb'),
        content_type=content_type
    )
    
    # ========== HEADERS CORS (CRÍTICO PARA NAVEGADOR) ==========
    # Permitir acesso de qualquer origem
    response['Access-Control-Allow-Origin'] = '*'
    response['Access-Control-Allow-Methods'] = 'GET, OPTIONS'
    response['Access-Control-Allow-Headers'] = 'Content-Type, Range'
    response['Access-Control-Expose-Headers'] = 'Content-Length, Content-Range'
    
    # ========== HEADERS ESPECÍFICOS PARA HLS ==========
    if filename.endswith('.m3u8'):
        # Playlist deve ser sempre atualizada (sem cache)
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
    else:
        # Segmentos TS podem ter cache moderado
        response['Cache-Control'] = 'public, max-age=30'
    
    # Aceitar requisições de range (importante para seeking no vídeo)
    response['Accept-Ranges'] = 'bytes'
    
    return response

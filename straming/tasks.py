import os
import psutil
from celery import shared_task
from django.utils import timezone
from cameras.models import Camera
from services.hikvision.devices import DevicesService
from .models import StreamStatus
from .utils import start_hls_conversion, active_streams, stop_stream_by_id


@shared_task(bind=True, name='straming.verificar_e_manter_streamings')
def verificar_e_manter_streamings(self):
    """
    Task periódica que verifica todas as câmeras ativas e garante que
    seus streamings estejam rodando. Inicia streamings parados ou com erro.
    """
    cameras = Camera.objects.filter(
        status=True,
        desativado_em__isnull=True
    )
    
    total_cameras = cameras.count()
    iniciados = 0
    erros = 0
    
    for camera in cameras:
        try:
            # Obter ou criar StreamStatus para a câmera
            stream_status, created = StreamStatus.objects.get_or_create(
                camera=camera,
                defaults={'status': StreamStatus.StatusChoices.PARADO}
            )
            
            # Verificar se streaming está realmente rodando
            is_running = False
            
            if stream_status.status == StreamStatus.StatusChoices.RODANDO:
                # Verificar se o processo FFmpeg está ativo
                if stream_status.process_id:
                    try:
                        process = psutil.Process(stream_status.process_id)
                        if process.is_running() and process.name() in ['ffmpeg', 'ffmpeg.exe']:
                            is_running = True
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        # Processo não existe mais
                        is_running = False
                
                # Verificar se está no dicionário active_streams
                if stream_status.stream_id and stream_status.stream_id in active_streams:
                    stream_info = active_streams[stream_status.stream_id]
                    if stream_info.get('ffmpeg') and stream_info['ffmpeg'].poll() is None:
                        is_running = True
            
            # Se não está rodando, iniciar
            if not is_running:
                # Se estava marcado como rodando, atualizar status
                if stream_status.status == StreamStatus.StatusChoices.RODANDO:
                    stream_status.parar()
                
                # Iniciar streaming via task assíncrona
                iniciar_streaming_camera.delay(camera.id)
                iniciados += 1
            else:
                # Atualizar última verificação
                stream_status.verificar_status()
        
        except Exception as e:
            erros += 1
            if stream_status:
                stream_status.marcar_erro(str(e))
    
    return {
        'total_cameras': total_cameras,
        'iniciados': iniciados,
        'erros': erros,
        'timestamp': timezone.now().isoformat()
    }


@shared_task(bind=True, name='straming.reiniciar_streamings_com_erro')
def reiniciar_streamings_com_erro(self):
    """
    Task periódica que tenta reiniciar streamings que estão em status ERRO.
    Filtra por status ERRO e tenta disparar a task de início.
    """
    streams_com_erro = StreamStatus.objects.filter(
        status=StreamStatus.StatusChoices.ERRO,
        camera__status=True,
        camera__desativado_em__isnull=True
    )
    
    reiniciados = 0
    
    for stream in streams_com_erro:
        print(f"🔄 Tentativa de recuperação: Reiniciando stream com erro da câmera {stream.camera.serial}")
        iniciar_streaming_camera.delay(stream.camera.id)
        reiniciados += 1
        
    return {
        'reiniciados': reiniciados,
        'timestamp': timezone.now().isoformat()
    }


def get_channel_camera(camera:Camera):
    response = DevicesService().get_channels(device_serial=camera.serial)
    print(response)
    if response.get("errorCode") == "0" and response.get("data"):
        return response["data"][0].get("channelNo")
    return None

@shared_task(bind=True, name='straming.iniciar_streaming_camera', queue='streaming')
def iniciar_streaming_camera(self, camera_id):
    """
    Task assíncrona para iniciar streaming de uma câmera específica.
    Roda no worker dedicado de streaming.
    """
    try:
        camera = Camera.objects.get(id=camera_id, desativado_em__isnull=True)
    except Camera.DoesNotExist:
        return {'status': 'error', 'message': f'Câmera {camera_id} não encontrada'}
    
    # Obter ou criar StreamStatus
    stream_status, created = StreamStatus.objects.get_or_create(
        camera=camera,
        defaults={'status': StreamStatus.StatusChoices.PARADO}
    )
    
    # Verificar se já está rodando
    if stream_status.status == StreamStatus.StatusChoices.RODANDO:
        # Verificar se realmente está rodando
        if stream_status.process_id:
            try:
                process = psutil.Process(stream_status.process_id)
                if process.is_running():
                    return {'status': 'already_running', 'camera_id': camera_id}
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    
    # Marcar como iniciando
    stream_status.iniciar()
    
    try:
        # Iniciar streaming (canal padrão: 1)
        # TODO  transformar em um task periodica para sempre ter um channel ativo
        channel = get_channel_camera(camera)
        if not channel:
            stream_status.marcar_erro("Channel não encontrado")
            return {'status': 'error', 'message': 'Channel não encontrado'}
        result = start_hls_conversion(
            device_serial=camera.serial,
            channel=channel,
            verification_code=camera.verification_code
        )
        
        if result.get('status') == 'error':
            stream_status.marcar_erro(result.get('message', 'Erro desconhecido'))
            return {'status': 'error', 'message': result.get('message')}
        
        if result.get('status') == 'already_running':
            stream_id = result.get('stream_id')
            # Obter process_id do active_streams
            if stream_id in active_streams:
                stream_info = active_streams[stream_id]
                ffmpeg_process = stream_info.get('ffmpeg')
                if ffmpeg_process:
                    process_id = ffmpeg_process.pid
                    stream_status.marcar_rodando(stream_id=stream_id, process_id=process_id)
            else:
                stream_status.marcar_rodando(stream_id=stream_id)
            return {'status': 'already_running', 'camera_id': camera_id}
        
        # Streaming iniciado com sucesso
        stream_id = result.get('stream_id')
        
        # Aguardar um pouco para o FFmpeg iniciar e obter o PID
        import time
        time.sleep(1)
        
        # Obter process_id do active_streams
        process_id = None
        if stream_id in active_streams:
            stream_info = active_streams[stream_id]
            ffmpeg_process = stream_info.get('ffmpeg')
            if ffmpeg_process:
                process_id = ffmpeg_process.pid
        
        stream_status.marcar_rodando(stream_id=stream_id, process_id=process_id)
        
        return {
            'status': 'started',
            'camera_id': camera_id,
            'stream_id': stream_id,
            'process_id': process_id
        }
    
    except Exception as e:
        stream_status.marcar_erro(str(e))
        return {'status': 'error', 'message': str(e)}


@shared_task(bind=True, name='straming.parar_streaming_camera', queue='streaming')
def parar_streaming_camera(self, camera_id):
    """
    Task assíncrona para parar streaming de uma câmera específica.
    Roda no worker dedicado de streaming.
    """
    try:
        camera = Camera.objects.get(id=camera_id)
    except Camera.DoesNotExist:
        return {'status': 'error', 'message': f'Câmera {camera_id} não encontrada'}
    
    try:
        stream_status = StreamStatus.objects.get(camera=camera)
    except StreamStatus.DoesNotExist:
        return {'status': 'error', 'message': 'StreamStatus não encontrado'}
    
    # Parar streaming se estiver rodando
    if stream_status.stream_id and stream_status.stream_id in active_streams:
        stop_stream_by_id(stream_status.stream_id)
    
    stream_status.parar()
    
    return {'status': 'stopped', 'camera_id': camera_id}


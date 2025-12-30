import os
import psutil
from celery import shared_task
from django.utils import timezone
from cameras.models import Camera
from services.hikvision.devices import DevicesService
from .models import StreamStatus
from .utils import start_hls_conversion, active_streams, stop_stream_by_id


@shared_task(bind=True, name='straming.verificar_streams_iniciando')
def verificar_streams_iniciando(self):
    """
    Task periódica que verifica streams presos em status 'INICIANDO' há mais de 60 segundos.
    Marca como erro e tenta reiniciar automaticamente.
    """
    timeout_segundos = 60
    streams_presos = StreamStatus.objects.filter(
        status=StreamStatus.StatusChoices.INICIANDO
    )
    
    tratados = 0
    erros = 0
    
    for stream_status in streams_presos:
        try:
            tempo_iniciando = stream_status.tempo_iniciando()
            
            if tempo_iniciando is None:
                continue
            
            if tempo_iniciando > timeout_segundos:
                # Stream preso em INICIANDO há mais de 60 segundos
                mensagem_erro = (
                    f"Stream preso em status 'INICIANDO' há {tempo_iniciando} segundos. "
                    f"Timeout configurado: {timeout_segundos}s. "
                    f"Stream ID: {stream_status.stream_id or 'N/A'}. "
                    f"Process ID: {stream_status.process_id or 'N/A'}"
                )
                
                print(f"⚠️ {mensagem_erro}")
                
                # Verificar se arquivo HLS foi criado
                info_hls = stream_status.verificar_arquivo_hls()
                if not info_hls['existe']:
                    mensagem_erro += " Arquivo HLS não foi criado."
                elif not info_hls['esta_atualizado']:
                    mensagem_erro += f" Arquivo HLS não está sendo atualizado (última modificação: {info_hls['ultima_modificacao']})."
                
                # Parar stream se estiver no active_streams
                if stream_status.stream_id and stream_status.stream_id in active_streams:
                    try:
                        stop_stream_by_id(stream_status.stream_id)
                        mensagem_erro += " Stream foi parado do active_streams."
                    except Exception as e:
                        mensagem_erro += f" Erro ao parar stream: {str(e)}"
                
                # Forçar parada por PID se ainda houver processo (zumbi)
                if stream_status.process_id:
                    try:
                        os.killpg(os.getpgid(stream_status.process_id), 9)
                        mensagem_erro += f" Processo {stream_status.process_id} e seu grupo foram mortos."
                    except:
                        try:
                            p = psutil.Process(stream_status.process_id)
                            p.kill()
                        except: pass
                
                # Marcar como erro
                stream_status.marcar_erro(mensagem_erro)
                
                # Tentar reiniciar automaticamente
                try:
                    print(f"🔄 Tentando reiniciar stream da câmera {stream_status.camera.id}...")
                    iniciar_streaming_camera.delay(stream_status.camera.id)
                except Exception as e:
                    print(f"❌ Erro ao tentar reiniciar stream: {e}")
                    erros += 1
                
                tratados += 1
        
        except Exception as e:
            erros += 1
            print(f"❌ Erro ao verificar stream {stream_status.id}: {e}")
            try:
                stream_status.marcar_erro(f"Erro na verificação: {str(e)}")
            except:
                pass
    
    return {
        'streams_tratados': tratados,
        'erros': erros,
        'timestamp': timezone.now().isoformat()
    }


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
            
            # Verificar streams presos em INICIANDO (delegar para task específica)
            if stream_status.status == StreamStatus.StatusChoices.INICIANDO:
                tempo_iniciando = stream_status.tempo_iniciando()
                if tempo_iniciando and tempo_iniciando > 60:
                    # Será tratado pela task verificar_streams_iniciando
                    continue
            
            # Verificar se streaming está realmente rodando
            is_running = False
            
            if stream_status.status == StreamStatus.StatusChoices.RODANDO:
                # PRIMEIRO: Verificar se arquivo HLS existe e está sendo atualizado
                # Esta é a verificação mais importante - se o arquivo não existe, o stream não está funcionando
                info_hls = stream_status.verificar_arquivo_hls()
                
                if not info_hls['existe']:
                    print(f"⚠️ Stream {stream_status.stream_id} marcado como rodando mas arquivo HLS não existe")
                    is_running = False
                elif not info_hls['esta_atualizado']:
                    # Arquivo existe mas não está sendo atualizado (última modificação > 10s)
                    print(f"⚠️ Stream {stream_status.stream_id} arquivo HLS não está sendo atualizado (última modificação: {info_hls['ultima_modificacao']})")
                    is_running = False
                else:
                    # Arquivo existe e está atualizado, agora verificar processo
                    # Verificar se o processo FFmpeg está ativo
                    if stream_status.process_id:
                        try:
                            process = psutil.Process(stream_status.process_id)
                            if process.is_running() and process.name() in ['ffmpeg', 'ffmpeg.exe']:
                                is_running = True
                            else:
                                print(f"⚠️ Stream {stream_status.stream_id} processo {stream_status.process_id} não está rodando ou não é FFmpeg")
                                is_running = False
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            # Processo não existe mais
                            print(f"⚠️ Stream {stream_status.stream_id} processo {stream_status.process_id} não existe mais")
                            is_running = False
                    
                    # Verificar se está no dicionário active_streams
                    if stream_status.stream_id and stream_status.stream_id in active_streams:
                        stream_info = active_streams[stream_status.stream_id]
                        if stream_info.get('ffmpeg') and stream_info['ffmpeg'].poll() is None:
                            is_running = True
                        else:
                            print(f"⚠️ Stream {stream_status.stream_id} não está no active_streams ou FFmpeg terminou")
                            is_running = False
                    elif not stream_status.process_id:
                        # Se não tem process_id e não está no active_streams, não está rodando
                        print(f"⚠️ Stream {stream_status.stream_id} não está no active_streams e não tem process_id")
                        is_running = False
            
            # Se não está rodando, iniciar
            if not is_running:
                # Se estava marcado como rodando, atualizar status com motivo específico
                if stream_status.status == StreamStatus.StatusChoices.RODANDO:
                    # Coletar informações sobre o problema
                    motivos = []
                    
                    # Verificar arquivo HLS
                    info_hls = stream_status.verificar_arquivo_hls()
                    if not info_hls['existe']:
                        motivos.append("Arquivo HLS não existe")
                    elif not info_hls['esta_atualizado']:
                        motivos.append(f"Arquivo HLS não está sendo atualizado (última modificação: {info_hls['ultima_modificacao']})")
                    
                    # Verificar processo
                    if stream_status.process_id:
                        try:
                            process = psutil.Process(stream_status.process_id)
                            if not process.is_running():
                                motivos.append(f"Processo {stream_status.process_id} não está rodando")
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            motivos.append(f"Processo {stream_status.process_id} não existe mais")
                    else:
                        motivos.append("Process ID não está definido")
                    
                    # Verificar active_streams
                    if stream_status.stream_id and stream_status.stream_id not in active_streams:
                        motivos.append("Stream não está no active_streams")
                    
                    motivo = " | ".join(motivos) if motivos else "Stream não está funcionando corretamente"
                    print(f"❌ Stream {stream_status.stream_id} parado: {motivo}")
                    
                    # Forçar limpeza de processos antes de marcar como parado
                    if stream_status.process_id:
                        try:
                            os.killpg(os.getpgid(stream_status.process_id), 9)
                        except:
                            try:
                                p = psutil.Process(stream_status.process_id)
                                p.kill()
                            except: pass

                    stream_status.marcar_erro(motivo)
                    stream_status.parar()
                
                # Iniciar streaming via task assíncrona
                print(f"🔄 Reiniciando stream da câmera {camera.id} ({camera.serial})...")
                iniciar_streaming_camera.delay(camera.id)
                iniciados += 1
            else:
                # Atualizar última verificação
                stream_status.verificar_status()
        
        except Exception as e:
            erros += 1
            if stream_status:
                stream_status.marcar_erro(f"Task Exception ({type(e).__name__}): {str(e)}")
    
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
            detalhes = result.get('message', 'Erro desconhecido')
            if 'ffmpeg_exit_code' in result:
                detalhes += f" (FFmpeg Exit Code: {result['ffmpeg_exit_code']})"
            if 'error_code' in result:
                detalhes += f" (SDK Error Code: {result['error_code']})"
            
            stream_status.marcar_erro(detalhes)
            return {'status': 'error', 'message': detalhes}
        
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


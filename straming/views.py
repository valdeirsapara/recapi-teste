# straming/views.py
import os
import subprocess
import threading
import time
from django.http import FileResponse, Http404
from django.views.decorators.http import require_http_methods
from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response
from services.hpnetsdk_complete import HPNetClient, HPNetSDKError
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema

# Diretório onde os arquivos HLS serão salvos
HLS_OUTPUT_DIR = os.path.join(settings.MEDIA_ROOT, 'hls_streams')
os.makedirs(HLS_OUTPUT_DIR, exist_ok=True)

# Controle de streams ativos
active_streams = {}


def start_hls_conversion(device_serial, channel, verification_code):
    """
    Inicia o processo de captura e conversão para HLS
    Segue o padrão do exemplo.py
    """
    stream_id = f"{device_serial}_{channel}"
    
    if stream_id in active_streams:
        return {"status": "already_running", "stream_id": stream_id}
    
    # Verificar se FFmpeg está disponível
    try:
        result = subprocess.run(['ffmpeg', '-version'], 
                              capture_output=True, 
                              timeout=2)
        if result.returncode != 0:
            return {
                "status": "error",
                "message": "FFmpeg não está instalado ou não está funcionando"
            }
    except FileNotFoundError:
        return {
            "status": "error",
            "message": "FFmpeg não encontrado. Instale com: sudo apt install ffmpeg"
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Erro ao verificar FFmpeg: {e}"
        }
    
    # Diretório para este stream específico
    stream_dir = os.path.join(HLS_OUTPUT_DIR, stream_id)
    os.makedirs(stream_dir, exist_ok=True)
    
    print(f"📁 Diretório HLS: {stream_dir}")
    print(f"📁 Permissões: {oct(os.stat(stream_dir).st_mode)[-3:]}")
    
    # Arquivos de saída
    hls_playlist = os.path.join(stream_dir, 'stream.m3u8')
    ps_file = os.path.join(settings.MEDIA_ROOT, f'camera_{device_serial}.ps')  # Arquivo PS bruto
    
    # Contadores globais para este stream
    frame_count = [0]  # Usando lista para modificar dentro do callback
    total_bytes = [0]
    ffmpeg_process = [None]
    ps_file_handle = [None]  # Handle do arquivo PS
    
    def on_stream_data(handle, dtype, subtype, data, length):
        """
        Callback chamado quando dados do stream são recebidos
        IGUAL ao exemplo.py: salva em arquivo PS E envia para FFmpeg
        """
        if dtype == 0:  # Dados de stream
            if subtype == 1:  # Cabeçalho do stream (NET_DVR_SYSHEAD)
                print(f"📡 Cabeçalho recebido ({length} bytes) - Stream {stream_id}")
                
                # Abrir arquivo PS para salvar o stream bruto (como no exemplo.py)
                if not ps_file_handle[0]:
                    ps_file_handle[0] = open(ps_file, 'wb')
                    print(f"📝 Salvando stream bruto em: {ps_file}")
                
                # Salvar cabeçalho no arquivo PS
                ps_file_handle[0].write(data)
                ps_file_handle[0].flush()
                
                # Iniciar FFmpeg agora que temos o cabeçalho
                if not ffmpeg_process[0]:
                    print(f"🎬 Iniciando FFmpeg para stream {stream_id}...")
                    
                    # O SDK envia stream no formato PS (Program Stream)
                    # Precisamos dizer ao FFmpeg para aceitar qualquer formato e detectar automaticamente
                    ffmpeg_cmd = [
                        'ffmpeg',
                        '-y',  # Sobrescrever arquivo se existir
                        '-fflags', '+genpts',  # Gerar timestamps se não existirem
                        '-thread_queue_size', '1024',  # Buffer maior para entrada
                        '-i', 'pipe:0',   # Entrada: stdin (detecta formato automaticamente)
                        '-c:v', 'copy',   # Copiar vídeo sem recodificar
                        '-an',            # Sem áudio (muitas câmeras não têm áudio)
                        '-f', 'hls',      # Formato de saída: HLS
                        '-hls_time', '2', # Duração de cada segmento (2 segundos)
                        '-hls_list_size', '10',  # Manter últimos 10 segmentos
                        '-hls_flags', 'delete_segments+append_list',  # Deletar segmentos antigos
                        '-hls_segment_filename', os.path.join(stream_dir, 'segment_%03d.ts'),
                        '-loglevel', 'info',  # Mostrar informações importantes
                        '-start_number', '0',  # Começar numeração em 0
                        hls_playlist
                    ]
                    
                    try:
                        # IMPORTANTE: stderr para STDOUT para vermos os erros do FFmpeg
                        ffmpeg_process[0] = subprocess.Popen(
                            ffmpeg_cmd,
                            stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT  # Redirecionar erros para stdout
                        )
                        print(f"✅ FFmpeg iniciado para {stream_id}")
                        print(f"📝 Comando FFmpeg: {' '.join(ffmpeg_cmd)}")
                        
                        # Thread para ler output do FFmpeg
                        def read_ffmpeg_output():
                            try:
                                for line in ffmpeg_process[0].stdout:
                                    line_str = line.decode('utf-8', errors='ignore').strip()
                                    if line_str:
                                        print(f"[FFmpeg-{stream_id}] {line_str}")
                            except:
                                pass
                        
                        output_thread = threading.Thread(target=read_ffmpeg_output, daemon=True)
                        output_thread.start()
                        
                    except Exception as e:
                        print(f"❌ Erro ao iniciar FFmpeg: {e}")
                        return
                
                # Enviar cabeçalho para FFmpeg
                if ffmpeg_process[0] and ffmpeg_process[0].stdin:
                    try:
                        ffmpeg_process[0].stdin.write(data)
                        ffmpeg_process[0].stdin.flush()
                    except (BrokenPipeError, IOError) as e:
                        print(f"⚠️ Erro ao enviar cabeçalho para FFmpeg: {e}")
            
            elif subtype == 2:  # Dados do stream (NET_DVR_STREAMDATA)
                # Salvar dados no arquivo PS (como no exemplo.py)
                if ps_file_handle[0]:
                    ps_file_handle[0].write(data)
                    # Flush a cada 100 frames para não perder dados
                    if frame_count[0] % 100 == 0:
                        ps_file_handle[0].flush()
                
                # Enviar dados para FFmpeg
                if ffmpeg_process[0] and ffmpeg_process[0].stdin:
                    try:
                        ffmpeg_process[0].stdin.write(data)
                        ffmpeg_process[0].stdin.flush()
                    except (BrokenPipeError, IOError):
                        pass  # FFmpeg foi fechado
                
                frame_count[0] += 1
                total_bytes[0] += length
                
                # Mostrar progresso a cada 100 frames
                if frame_count[0] % 100 == 0:
                    mb = total_bytes[0] / 1024 / 1024
                    ps_size_mb = os.path.getsize(ps_file) / 1024 / 1024 if os.path.exists(ps_file) else 0
                    print(f"📹 Stream {stream_id} - Frames: {frame_count[0]} | Total: {mb:.2f} MB | Arquivo PS: {ps_size_mb:.2f} MB")
        
        elif dtype == 1:  # INS_PLAY_RECONNECT
            print(f"🔄 Reconectando ao stream {stream_id}...")
        
        elif dtype == 2:  # INS_PLAY_EXCEPTION
            print(f"❌ Erro no streaming {stream_id}")
    
    # Iniciar cliente HPNet em uma thread separada
    def run_stream():
        client = None
        handle = None
        
        try:
            print(f"🔧 Inicializando cliente HPNetSDK para {device_serial}...")
            
            # Instanciar cliente (já inicializa automaticamente no __init__)
            client = HPNetClient(
                ak=settings.HIKVISION_APP_KEY,
                sk=settings.HIKVISION_SECRET_KEY
            )
            
            print(f"✅ Cliente inicializado - Versão SDK: {client.get_sdk_version()}")
            print(f"📡 Iniciando preview - Câmera: {device_serial}, Canal: {channel}")
            
            # Iniciar preview (streaming ao vivo)
            handle = client.start_preview(
                device_serial=device_serial,
                channel=channel,
                verification_code=verification_code,
                stream_type=0,  # 0 = main stream (alta qualidade)
                callback=on_stream_data
            )
            
            print(f"✅ Streaming iniciado! (handle={handle})")
            print(f"💡 Arquivos HLS serão gerados em: {stream_dir}")
            print(f"💡 Playlist: /stream/hls/{stream_id}/stream.m3u8")
            
            # Guardar informações do stream ativo
            active_streams[stream_id] = {
                'client': client,
                'handle': handle,
                'ffmpeg': ffmpeg_process[0],
                'hls_file': hls_playlist,
                'stream_dir': stream_dir,
                'frame_count': frame_count,
                'total_bytes': total_bytes,
                'start_time': time.time()
            }
            
            # Manter a thread viva enquanto o stream estiver ativo
            hls_file_created = False
            loop_count = 0
            
            while stream_id in active_streams:
                time.sleep(1)
                loop_count += 1
                
                # Verificar se arquivo HLS foi criado (a cada 5 segundos)
                if not hls_file_created and loop_count % 5 == 0:
                    if os.path.exists(hls_playlist):
                        print(f"✅ Arquivo HLS criado: {hls_playlist}")
                        hls_file_created = True
                        # Listar arquivos no diretório
                        files = os.listdir(stream_dir)
                        print(f"📁 Arquivos no diretório: {files}")
                    else:
                        print(f"⏳ Aguardando FFmpeg gerar arquivo HLS... ({loop_count}s)")
                
                # Verificar se FFmpeg ainda está rodando
                if ffmpeg_process[0] and ffmpeg_process[0].poll() is not None:
                    # FFmpeg terminou/crashou
                    print(f"❌ FFmpeg terminou inesperadamente! Exit code: {ffmpeg_process[0].returncode}")
        
        except HPNetSDKError as e:
            print(f"❌ Erro do SDK: {e}")
            print(f"   Código: {e.code}")
            if e.code == 401:
                print("   💡 Verifique suas credenciais (AK/SK) e código de verificação")
            elif e.code == 801:
                print("   💡 Câmera está offline ou inacessível")
            elif e.code == 410:
                print("   💡 Limite de streams simultâneos atingido")
        
        except Exception as e:
            print(f"❌ Erro inesperado no streaming: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            # Cleanup: fechar arquivo PS
            if ps_file_handle[0]:
                try:
                    print(f"🛑 Fechando arquivo PS do stream {stream_id}...")
                    ps_file_handle[0].close()
                    ps_size_mb = os.path.getsize(ps_file) / 1024 / 1024 if os.path.exists(ps_file) else 0
                    print(f"✅ Arquivo PS salvo: {ps_file} ({ps_size_mb:.2f} MB)")
                except Exception as e:
                    print(f"⚠️ Erro ao fechar arquivo PS: {e}")
            
            # Cleanup: fechar FFmpeg
            if ffmpeg_process[0]:
                try:
                    print(f"🛑 Fechando FFmpeg do stream {stream_id}...")
                    ffmpeg_process[0].stdin.close()
                    ffmpeg_process[0].terminate()
                    ffmpeg_process[0].wait(timeout=2)
                except:
                    try:
                        ffmpeg_process[0].kill()
                    except:
                        pass
            
            # Cleanup: parar preview e limpar cliente
            if client and handle:
                try:
                    print(f"🛑 Parando preview do stream {stream_id}...")
                    client.stop_preview(handle)
                    client.cleanup()
                except:
                    pass
            
            # Remover dos streams ativos
            if stream_id in active_streams:
                del active_streams[stream_id]
                print(f"✅ Stream {stream_id} removido dos ativos")
    
    # Iniciar thread de streaming
    thread = threading.Thread(target=run_stream, daemon=True)
    thread.start()
    
    # Aguardar um pouco para FFmpeg iniciar
    time.sleep(0.5)
    
    return {
        "status": "started",
        "stream_id": stream_id,
        "hls_url": f"/stream/hls/{stream_id}/stream.m3u8",
        "stream_dir": stream_dir,
        "ps_file": ps_file
    }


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
            description='Lista de streams ativos',
            examples={
                'application/json': {
                    'active_streams': 2,
                    'streams': [
                        {
                            'stream_id': 'GC6830377_1',
                            'hls_url': '/stream/hls/GC6830377_1/stream.m3u8',
                            'hls_file_exists': True,
                            'uptime_seconds': 120,
                            'frames': 1500,
                            'size_mb': 15.5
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
    Lista os streams HLS ativos
    
    Retorna informações sobre todos os streams em execução.
    """
    streams_info = []
    
    for stream_id, info in active_streams.items():
        uptime = int(time.time() - info.get('start_time', time.time()))
        
        streams_info.append({
            'stream_id': stream_id,
            'hls_url': f'/stream/hls/{stream_id}/stream.m3u8',
            'hls_file_exists': os.path.exists(info['hls_file']),
            'uptime_seconds': uptime,
            'frames': info['frame_count'][0],
            'size_mb': round(info['total_bytes'][0] / 1024 / 1024, 2)
        })
    
    return Response({
        'active_streams': len(active_streams),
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
    
    Encerra a captura e conversão do stream especificado.
    """
    stream_id = request.data.get('stream_id')
    
    if not stream_id or stream_id not in active_streams:
        return Response({
            "error": "Stream não encontrado",
            "active_streams": list(active_streams.keys())
        }, status=404)
    
    stream_info = active_streams[stream_id]
    
    try:
        print(f"🛑 Parando stream {stream_id}...")
        
        # Parar preview
        if stream_info.get('client') and stream_info.get('handle'):
            stream_info['client'].stop_preview(stream_info['handle'])
            stream_info['client'].cleanup()
        
        # Parar FFmpeg
        if stream_info.get('ffmpeg'):
            try:
                stream_info['ffmpeg'].stdin.close()
                stream_info['ffmpeg'].terminate()
                stream_info['ffmpeg'].wait(timeout=2)
            except:
                stream_info['ffmpeg'].kill()
        
        # Remover da lista de ativos
        del active_streams[stream_id]
        
        return Response({
            "status": "stopped",
            "stream_id": stream_id
        })
        
    except Exception as e:
        print(f"❌ Erro ao parar stream: {e}")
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
                    "hls_url": f"/stream/hls/{stream_id}/stream.m3u8",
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

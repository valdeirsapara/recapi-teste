import time
import os 
import subprocess
import threading
from services.hpnetsdk_complete import HPNetClient, HPNetSDKError
from django.conf import settings

HLS_OUTPUT_DIR = os.path.join(settings.MEDIA_ROOT, 'hls_streams')
os.makedirs(HLS_OUTPUT_DIR, exist_ok=True)

active_streams = {}


def start_hls_conversion(device_serial, channel, verification_code):
    """
    Inicia o processo de captura e conversão para HLS
    Segue o padrão do exemplo.py
    """
    stream_id = f"{device_serial}_{channel}"
    
    # Validar verification_code
    if not verification_code or not verification_code.strip():
        return {
            "status": "error",
            "message": "Código de verificação não informado. Configure o verification_code da câmera no Django Admin."
        }
    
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
    ps_file_path = os.path.join(stream_dir, 'buffer.ps')
    
    # Contadores e recursos globais para este stream
    frame_count = [0]
    total_bytes = [0]
    ffmpeg_process = [None]
    ps_file = [None]  # Arquivo buffer para o FFmpeg ler
    stream_error = [None]
    ffmpeg_errors = []
    
    def on_stream_data(handle, dtype, subtype, data, length):
        """
        Callback chamado quando dados do stream são recebidos.
        Salva o stream bruto em um arquivo .ps para o FFmpeg ler de forma desacoplada.
        """
        if dtype == 0:  # Dados de stream
            # 1. Garantir que o arquivo PS esteja aberto
            if not ps_file[0]:
                try:
                    print(f"📄 Abrindo arquivo de buffer: {ps_file_path}")
                    ps_file[0] = open(ps_file_path, 'wb')
                except Exception as e:
                    print(f"❌ Erro ao criar arquivo de buffer: {e}")
                    return

            # 2. Iniciar FFmpeg no cabeçalho ou no primeiro frame se necessário
            if subtype == 1 or (not ffmpeg_process[0] and frame_count[0] == 0):
                if not ffmpeg_process[0]:
                    print(f"🎬 Iniciando FFmpeg para stream {stream_id} (Lendo de arquivo)...")
                    
                    ffmpeg_cmd = [
                        'ffmpeg',
<<<<<<< HEAD
                        '-y',
                        '-fflags', '+genpts+discardcorrupt+nobuffer+flush_packets+igndts',
                        '-analyzeduration', '1000000',
                        '-probesize', '5000000',
                        '-max_delay', '500000',
                        '-thread_queue_size', '1024',
                        '-follow', '1',            # MUDANÇA CRÍTICA: Seguir o arquivo enquanto ele cresce
                        '-i', ps_file_path,        # Entrada: arquivo em vez de pipe
                        '-c:v', 'copy',
                        '-an',
                        '-copyts',
                        '-avoid_negative_ts', 'make_zero',
                        '-f', 'hls',
                        '-hls_time', '2',
                        '-hls_list_size', '5',
=======
                        '-y',  # Sobrescrever arquivo se existir
                        '-fflags', '+genpts+discardcorrupt+nobuffer+flush_packets',
                        # genpts: Gera timestamps se não existirem
                        # discardcorrupt: Descarta frames corrompidos
                        # nobuffer: Sem buffering extra
                        # flush_packets: Flush imediato de pacotes
                        '-analyzeduration', '500000',      # 0.5s (REDUZIDO de 1s - inicialização mais rápida)
                        '-probesize', '2000000',           # 2MB (REDUZIDO de 5MB - menos RAM por câmera)
                        '-max_delay', '100000',            # 0.1s (REDUZIDO de 0.5s - menor latência)
                        '-thread_queue_size', '256',       # 256 (REDUZIDO de 2048 - menos RAM: ~12.8MB vs ~102MB)
                        '-f', 'mpegts',                    # NOVO: Forçar formato MPEG-TS (stream PS da Hikvision)
                        '-i', 'pipe:0',                    # Entrada: stdin
                        '-c:v', 'copy',   # Copiar vídeo sem recodificar
                        '-an',            # Sem áudio (muitas câmeras não têm áudio)
                        '-copyts',                         # NOVO: Preservar timestamps originais
                        '-avoid_negative_ts', 'make_zero', # NOVO: Evitar timestamps negativos
                        '-max_interleave_delta', '0',      # NOVO: Sem delay de interleaving
                        '-f', 'hls',      # Formato de saída: HLS
                        '-hls_time', '2', # Duração de cada segmento (2 segundos)
                        '-hls_list_size', '5',  # Manter últimos 10 segmentos
>>>>>>> parent of 5fd7013 (Enhance HLS streaming support and error handling)
                        '-hls_flags', 'delete_segments+independent_segments+temp_file+omit_endlist+split_by_time',
                        '-hls_segment_type', 'mpegts',
                        '-hls_segment_filename', os.path.join(stream_dir, 'segment_%03d.ts'),
                        '-loglevel', 'info',
                        hls_playlist
                    ]
                    
                    try:
                        ffmpeg_process[0] = subprocess.Popen(
                                    ffmpeg_cmd,
                                    stdout=subprocess.DEVNULL,
                                    stderr=subprocess.PIPE,
                                    bufsize=32768,
                                    preexec_fn=os.setsid
                                )
                        
                        # Thread para ler output do FFmpeg
                        def read_ffmpeg_output():
                            try:
                                for line in ffmpeg_process[0].stderr:
                                    line_str = line.decode('utf-8', errors='ignore').strip()
                                    if line_str:
                                        print(f"[FFmpeg-{stream_id}] {line_str}")
                                        if 'error' in line_str.lower() or 'failed' in line_str.lower():
                                            ffmpeg_errors.append(line_str)
                                            if len(ffmpeg_errors) > 10:
                                                ffmpeg_errors.pop(0)
                            except: pass
                        
                        threading.Thread(target=read_ffmpeg_output, daemon=True).start()
                        print(f"✅ FFmpeg iniciado para {stream_id} (PID: {ffmpeg_process[0].pid})")
                    except Exception as e:
                        print(f"❌ Erro ao iniciar FFmpeg: {e}")
                        return
<<<<<<< HEAD

            # 3. Escrever dados no arquivo de buffer
            if ps_file[0]:
                try:
                    ps_file[0].write(data)
                    # Flush frequente para o FFmpeg ver os dados imediatamente
                    ps_file[0].flush()
                except Exception as e:
                    print(f"⚠️ Erro ao escrever no buffer PS: {e}")
            
            if subtype == 2:
=======
                
                # Enviar cabeçalho para FFmpeg
                if ffmpeg_process[0] and ffmpeg_process[0].stdin:
                    try:
                        ffmpeg_process[0].stdin.write(data)
                        if frame_count[0] % 10 == 0:  # Flush a cada 10 frames
                            ffmpeg_process[0].stdin.flush()

                    except (BrokenPipeError, IOError) as e:
                        print(f"⚠️ Erro ao enviar cabeçalho para FFmpeg: {e}")
                        stream_error[0] = {
                            "status": "error",
                            "message": f"Erro ao enviar dados para FFmpeg: {e}"
                        }
                        return
            
            elif subtype == 2:  # Dados do stream (NET_DVR_STREAMDATA)
                # Enviar dados para FFmpeg
                if ffmpeg_process[0] and ffmpeg_process[0].stdin:
                    try:
                        ffmpeg_process[0].stdin.write(data)
                        ffmpeg_process[0].stdin.flush()
                    except (BrokenPipeError, IOError):
                        pass  # FFmpeg foi fechado
                
>>>>>>> parent of 5fd7013 (Enhance HLS streaming support and error handling)
                frame_count[0] += 1
                total_bytes[0] += length
                if frame_count[0] % 100 == 0:
                    mb = total_bytes[0] / 1024 / 1024
                    print(f"📹 Stream {stream_id} - Frames: {frame_count[0]} | Buffer: {mb:.2f} MB")
        
        elif dtype == 1:
            print(f"🔄 Reconectando ao stream {stream_id}...")
        elif dtype == 2:
            print(f"❌ Erro no streaming {stream_id}")
            stream_error[0] = {"status": "error", "message": f"SDK Exception no stream {stream_id}"}
    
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
                'ps_file': ps_file[0],         # Guardar para fechar depois
                'ps_file_path': ps_file_path, # Guardar para deletar depois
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
                    exit_code = ffmpeg_process[0].returncode
                    print(f"❌ FFmpeg terminou inesperadamente! Exit code: {exit_code}")
                    # Capturar erros do FFmpeg
                    ffmpeg_error_msg = f"FFmpeg terminou com código {exit_code}"
                    if ffmpeg_errors:
                        ffmpeg_error_msg += f" | Últimos erros: {' | '.join(ffmpeg_errors[-5:])}"
                    stream_error[0] = {
                        "status": "error",
                        "message": f"FFmpeg falhou: {ffmpeg_error_msg}",
                        "ffmpeg_exit_code": exit_code,
                        "device_serial": device_serial
                    }
                    # Remover do active_streams para parar o loop
                    if stream_id in active_streams:
                        del active_streams[stream_id]
        
        except HPNetSDKError as e:
            error_message = str(e)
            print(f"❌ Erro do SDK: {e}")
            print(f"   Código: {e.code}")
            
            # Mensagens específicas para cada tipo de erro
            if e.code == 401:
                error_message = "Autenticação falhou - verifique AK/SK ou código de verificação"
                print("   💡 Verifique suas credenciais (AK/SK) e código de verificação")
            elif e.code == 200006:
                error_message = f"Chave de criptografia de vídeo incorreta (código 200006). O código de verificação '{verification_code}' está incorreto para a câmera {device_serial}. Verifique o código de verificação no Django Admin."
                print(f"   💡 Código de verificação incorreto: '{verification_code}'")
                print(f"   💡 Verifique o verification_code da câmera {device_serial} no Django Admin")
            elif e.code == 801:
                error_message = "Câmera está offline ou inacessível"
                print("   💡 Câmera está offline ou inacessível")
            elif e.code == 410:
                error_message = "Limite de streams simultâneos atingido"
                print("   💡 Limite de streams simultâneos atingido")
            
            # Armazenar erro para retornar à task
            stream_error[0] = {
                "status": "error",
                "message": error_message,
                "error_code": e.code,
                "device_serial": device_serial
            }
            raise RuntimeError(f"Erro do SDK: {e} (Código: {e.code})")
        
        except Exception as e:
            import traceback
            error_traceback = traceback.format_exc()
            error_message = f"Erro inesperado no streaming: {type(e).__name__}: {str(e)}"
            print(f"❌ {error_message}")
            print(error_traceback)
            
            # Armazenar erro para retornar à task com detalhes técnicos
            stream_error[0] = {
                "status": "error",
                "message": f"{error_message} | Traceback: {error_traceback[:500]}",
                "device_serial": device_serial,
                "error_type": type(e).__name__
            }
        
        finally:
            # Cleanup: fechar arquivo buffer
            if ps_file[0]:
                try:
                    ps_file[0].close()
                    print(f"📄 Arquivo buffer fechado: {ps_file_path}")
                except: pass
            
            # Cleanup: fechar FFmpeg
            if ffmpeg_process[0]:
                try:
                    print(f"🛑 Fechando FFmpeg do stream {stream_id}...")
                    # FFmpeg lendo arquivo com -follow pode precisar de kill se o arquivo parar
                    os.killpg(os.getpgid(ffmpeg_process[0].pid), 9)
                except:
                    try:
                        ffmpeg_process[0].kill()
                    except: pass
            
            # Cleanup: parar preview e limpar cliente
            if client and handle:
                try:
                    print(f"🛑 Parando preview do stream {stream_id}...")
                    client.stop_preview(handle)
                    client.cleanup()
                except:
                    pass
            
            # Cleanup: deletar arquivo buffer se existir
            if os.path.exists(ps_file_path):
                try:
                    os.remove(ps_file_path)
                    print(f"📄 Arquivo buffer removido: {ps_file_path}")
                except: pass
            
            # Remover dos streams ativos
            if stream_id in active_streams:
                del active_streams[stream_id]
                print(f"✅ Stream {stream_id} removido dos ativos")
    
    # Iniciar thread de streaming
    thread = threading.Thread(target=run_stream, daemon=True)
    thread.start()
    
    # Aguardar um pouco para verificar se houve erro inicial
    time.sleep(2)
    
    # Verificar se houve erro durante a inicialização
    if stream_error[0]:
        return stream_error[0]
    
    # Verificar se o stream foi iniciado com sucesso
    if stream_id in active_streams:
        return {
            "status": "started",
            "stream_id": stream_id,
            "hls_url": f"/stream/hls/{stream_id}/stream.m3u8",
            "stream_dir": stream_dir
        }
    else:
        # Se não está nos ativos e não há erro, pode ter falhado silenciosamente
        # Aguardar mais um pouco e verificar novamente
        time.sleep(1)
        if stream_error[0]:
            return stream_error[0]
        elif stream_id in active_streams:
            return {
                "status": "started",
                "stream_id": stream_id,
                "hls_url": f"/stream/hls/{stream_id}/stream.m3u8",
                "stream_dir": stream_dir
            }
        else:
            # Coletar informações técnicas para debug
            error_details = []
            error_details.append(f"Stream não iniciado após 3 segundos")
            error_details.append(f"Device Serial: {device_serial}")
            error_details.append(f"Channel: {channel}")
            error_details.append(f"Stream ID: {stream_id}")
            error_details.append(f"Stream Dir: {stream_dir}")
            
            # Verificar se FFmpeg foi iniciado
            if ffmpeg_process[0]:
                if ffmpeg_process[0].poll() is not None:
                    error_details.append(f"FFmpeg terminou com código: {ffmpeg_process[0].returncode}")
                    # Adicionar erros capturados do FFmpeg se disponíveis
                    if ffmpeg_errors:
                        error_details.append(f"FFmpeg errors: {' | '.join(ffmpeg_errors[-5:])}")
                else:
                    error_details.append("FFmpeg ainda está rodando")
            else:
                error_details.append("FFmpeg não foi iniciado")
            
            # Verificar se arquivo HLS existe
            if os.path.exists(hls_playlist):
                error_details.append(f"Arquivo HLS existe: {hls_playlist}")
            else:
                error_details.append(f"Arquivo HLS não existe: {hls_playlist}")
            
            # Verificar se diretório existe
            if os.path.exists(stream_dir):
                files = os.listdir(stream_dir)
                error_details.append(f"Arquivos no diretório: {files}")
            else:
                error_details.append(f"Diretório não existe: {stream_dir}")
            
            error_message = " | ".join(error_details)
            
            return {
                "status": "error",
                "message": error_message
            }


def stop_stream_by_id(stream_id):
    """
    Para um streaming específico pelo stream_id.
    Usado pelas tasks do Celery.
    """
    if stream_id not in active_streams:
        return {"status": "not_found", "stream_id": stream_id}
    
    stream_info = active_streams[stream_id]
    
    try:
        print(f"🛑 Parando stream {stream_id}...")
        
        # Fechar arquivo buffer
        if stream_info.get('ps_file'):
            try:
                stream_info['ps_file'].close()
            except: pass
        
        # Parar preview
        if stream_info.get('client') and stream_info.get('handle'):
            try:
                stream_info['client'].stop_preview(stream_info['handle'])
                stream_info['client'].cleanup()
            except Exception as e:
                print(f"⚠️ Erro ao parar preview: {e}")
        
        # Parar FFmpeg
        if stream_info.get('ffmpeg'):
            try:
                os.killpg(os.getpgid(stream_info['ffmpeg'].pid), 9)
            except:
                try:
                    stream_info['ffmpeg'].kill()
                except:
                    pass
        
        # Remover arquivo buffer
        if stream_info.get('ps_file_path') and os.path.exists(stream_info['ps_file_path']):
            try:
                os.remove(stream_info['ps_file_path'])
            except: pass
        
        # Remover da lista de ativos
        del active_streams[stream_id]
        
        return {"status": "stopped", "stream_id": stream_id}
        
    except Exception as e:
        print(f"❌ Erro ao parar stream: {e}")
        # Tentar remover mesmo em caso de erro
        if stream_id in active_streams:
            del active_streams[stream_id]
        return {"status": "error", "error": str(e)}


"""
Exemplo Básico de Streaming com HPNetSDK
Salva o stream em arquivo e exibe em tempo real com FFplay
"""

import time
import os
import subprocess
import sys
from services.hpnetsdk_complete import HPNetClient, HPNetSDKError

# ==============================================================================
# CONFIGURAÇÃO
# ==============================================================================

# Credenciais (ou configure via variáveis de ambiente)
ACCESS_KEY = "GwXKRRHCth"
SECRET_KEY = "ktc3T3HFZx"

# Dados da câmera
DEVICE_SERIAL = "GC6830377"  # Serial da sua câmera
CHANNEL = 1                   # Canal (geralmente 1)
VERIFICATION_CODE = "123456789"  # Código de verificação da câmera

# Configurações do streaming
DURATION = 30  # Duração em segundos
OUTPUT_FILE = "camera_stream.ps"  # Arquivo de saída

# Opções de visualização
ENABLE_LIVE_VIEW = True  # Ativa visualização em tempo real com FFplay
SAVE_TO_FILE = True      # Salva em arquivo simultaneamente


# ==============================================================================
# CALLBACK PARA PROCESSAR DADOS DO STREAM
# ==============================================================================

frame_count = 0
total_bytes = 0
ffplay_process = None

def on_stream_data(handle, dtype, subtype, data, length):
    """
    Callback chamado quando dados do stream são recebidos
    
    Parâmetros:
        handle: ID do stream
        dtype: Tipo de dado (0=stream, >0=mensagem)
        subtype: Subtipo (1=cabeçalho, 2=dados do stream)
        data: Bytes recebidos
        length: Tamanho dos dados
    """
    global frame_count, total_bytes, ffplay_process
    
    if dtype == 0:  # Dados de stream
        if subtype == 1:  # Cabeçalho do stream (NET_DVR_SYSHEAD)
            print(f"📡 Cabeçalho recebido ({length} bytes)")
            
            # Salvar cabeçalho no arquivo se habilitado
            if SAVE_TO_FILE:
                with open(OUTPUT_FILE, "wb") as f:
                    f.write(data)
            
            # Enviar para FFplay se habilitado
            if ENABLE_LIVE_VIEW and ffplay_process:
                try:
                    ffplay_process.stdin.write(data)
                    ffplay_process.stdin.flush()
                except (BrokenPipeError, IOError):
                    print("⚠️  FFplay foi fechado")
        
        elif subtype == 2:  # Dados do stream (NET_DVR_STREAMDATA)
            # Salvar dados do vídeo no arquivo se habilitado
            if SAVE_TO_FILE:
                with open(OUTPUT_FILE, "ab") as f:
                    f.write(data)
            
            # Enviar para FFplay se habilitado
            if ENABLE_LIVE_VIEW and ffplay_process:
                try:
                    ffplay_process.stdin.write(data)
                    ffplay_process.stdin.flush()
                except (BrokenPipeError, IOError):
                    pass  # FFplay foi fechado
            
            frame_count += 1
            total_bytes += length
            
            # Mostrar progresso a cada 100 frames
            if frame_count % 100 == 0:
                mb = total_bytes / 1024 / 1024
                print(f"📹 Frames: {frame_count} | Total: {mb:.2f} MB")
    
    elif dtype == 1:  # INS_PLAY_RECONNECT
        print("🔄 Reconectando ao stream...")
    
    elif dtype == 0:  # INS_PLAY_EXCEPTION
        print("❌ Erro no streaming")


# ==============================================================================
# FUNÇÃO PRINCIPAL
# ==============================================================================

def main():
    global ffplay_process
    
    print("=" * 70)
    print("🎥 STREAMING BÁSICO COM HPNETSDK")
    print("=" * 70)
    print()
    
    try:
        # Iniciar FFplay se habilitado
        if ENABLE_LIVE_VIEW:
            print("🎬 Iniciando FFplay para visualização em tempo real...")
            try:
                # Comando FFplay otimizado para streaming ao vivo
                ffplay_cmd = [
                    'ffplay',
                    '-fflags', 'nobuffer',           # Sem buffer (menos delay)
                    '-flags', 'low_delay',           # Baixa latência
                    '-framedrop',                    # Pode dropar frames para acompanhar
                    '-sync', 'ext',                  # Sincronização externa
                    '-probesize', '32',              # Análise rápida do stream
                    '-analyzeduration', '0',         # Não analisar duração
                    '-window_title', f'Câmera {DEVICE_SERIAL} - Canal {CHANNEL}',
                    '-i', 'pipe:0'                   # Ler do stdin
                ]
                
                ffplay_process = subprocess.Popen(
                    ffplay_cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                print("✅ FFplay iniciado")
                print()
            except FileNotFoundError:
                print("⚠️  FFplay não encontrado no sistema")
                print("   Instale com: sudo apt install ffmpeg (Linux)")
                print("   ou baixe de: https://ffmpeg.org/download.html")
                print("   Continuando sem visualização ao vivo...")
                ffplay_process = None
                print()
        
        # Criar cliente HPNetSDK (usando context manager para cleanup automático)
        print("🔧 Inicializando cliente HPNetSDK...")
        
        with HPNetClient(ak=ACCESS_KEY, sk=SECRET_KEY) as client:
            print(f"✅ Cliente inicializado")
            print(f"📦 Versão do SDK: {client.get_sdk_version()}")
            print()
            
            # Iniciar preview (streaming ao vivo)
            print(f"📡 Iniciando streaming da câmera {DEVICE_SERIAL}...")
            print(f"   Canal: {CHANNEL}")
            print(f"   Duração: {DURATION} segundos")
            if SAVE_TO_FILE:
                print(f"   Salvando em: {OUTPUT_FILE}")
            if ENABLE_LIVE_VIEW and ffplay_process:
                print(f"   Visualização: Ativa (FFplay)")
            print()
            
            handle = client.start_preview(
                device_serial=DEVICE_SERIAL,
                channel=CHANNEL,
                verification_code=VERIFICATION_CODE,
                stream_type=0,  # 0 = main stream (alta qualidade)
                                # 1 = sub stream (qualidade menor, menos banda)
                callback=on_stream_data
            )
            
            print(f"✅ Streaming iniciado (handle={handle})")
            print(f"⏱️  Aguardando {DURATION} segundos...")
            if ENABLE_LIVE_VIEW and ffplay_process:
                print("💡 A janela do FFplay deve abrir em alguns segundos...")
            print()
            
            # Aguardar duração especificada
            start_time = time.time()
            while time.time() - start_time < DURATION:
                time.sleep(1)
                elapsed = int(time.time() - start_time)
                remaining = DURATION - elapsed
                print(f"⏳ {elapsed}s / {DURATION}s (faltam {remaining}s)", end='\r')
            
            print()
            print()
            
            # Parar streaming
            print("🛑 Parando streaming...")
            client.stop_preview(handle)
            
            # Fechar FFplay se estiver rodando
            if ffplay_process:
                print("🎬 Fechando FFplay...")
                try:
                    ffplay_process.stdin.close()
                    ffplay_process.terminate()
                    ffplay_process.wait(timeout=2)
                except:
                    ffplay_process.kill()
            
            # Estatísticas finais
            print()
            print("=" * 70)
            print("📊 ESTATÍSTICAS FINAIS")
            print("=" * 70)
            print(f"✅ Frames recebidos: {frame_count}")
            print(f"✅ Total de dados: {total_bytes / 1024 / 1024:.2f} MB")
            if DURATION > 0:
                print(f"✅ Taxa média: {(total_bytes / DURATION) / 1024:.2f} KB/s")
            print()
            
            # Verificar se arquivo foi criado
            if SAVE_TO_FILE:
                if os.path.exists(OUTPUT_FILE):
                    file_size = os.path.getsize(OUTPUT_FILE) / 1024 / 1024
                    print(f"📁 Arquivo salvo: {OUTPUT_FILE}")
                    print(f"📁 Tamanho: {file_size:.2f} MB")
                    print()
                    print("💡 Para visualizar o arquivo gravado:")
                    print(f"   ffplay {OUTPUT_FILE}")
                    print(f"   vlc {OUTPUT_FILE}")
                else:
                    print("⚠️  Arquivo não foi criado (sem dados recebidos)")
            
            print()
            print("✅ Streaming finalizado com sucesso!")
    
    except HPNetSDKError as e:
        print()
        print(f"❌ Erro do SDK: {e}")
        print(f"   Código: {e.code}")
        if e.code == 401:
            print("   💡 Verifique suas credenciais (AK/SK) e código de verificação")
        elif e.code == 801:
            print("   💡 Câmera está offline ou inacessível")
        elif e.code == 410:
            print("   💡 Limite de streams simultâneos atingido")
    
    except KeyboardInterrupt:
        print()
        print("⚠️  Streaming interrompido pelo usuário")
    
    except Exception as e:
        print()
        print(f"❌ Erro inesperado: {e}")
    
    finally:
        # Garantir que FFplay seja fechado em qualquer caso
        if ffplay_process:
            try:
                ffplay_process.stdin.close()
                ffplay_process.terminate()
                ffplay_process.wait(timeout=2)
            except:
                try:
                    ffplay_process.kill()
                except:
                    pass


if __name__ == '__main__':
    main()
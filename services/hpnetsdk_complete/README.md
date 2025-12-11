# HPNetSDK Python Wrapper Completo

Wrapper Python profissional e completo para o **Hik-Partner Pro Network SDK (HPNetSDK)** - SDK em C para integração com câmeras IP Hikvision via nuvem.

## 📋 Índice

- [Visão Geral](#-visão-geral)
- [Características](#-características)
- [Arquitetura](#-arquitetura)
- [Instalação](#-instalação)
- [Início Rápido](#-início-rápido)
- [Funcionalidades](#-funcionalidades)
- [Exemplos Completos](#-exemplos-completos)
- [Referência da API](#-referência-da-api)
- [Tratamento de Erros](#-tratamento-de-erros)
- [Troubleshooting](#-troubleshooting)
- [Notas Técnicas](#-notas-técnicas)

## 🎯 Visão Geral

Este wrapper fornece uma interface Pythônica completa para o HPNetSDK, permitindo:

- **Preview (Live View)**: Streaming ao vivo de câmeras
- **Playback**: Reprodução de gravações com controle de velocidade
- **Download**: Download de arquivos de vídeo
- **Search**: Busca de arquivos de vídeo em período específico
- **VoiceTalk**: Comunicação de áudio bidirecional (intercom)

## ✨ Características

- ✅ **Arquitetura em 3 Camadas**: Separação clara entre bindings C, estruturas e API Python
- ✅ **Type Hints Completos**: Python 3.10+ com type hints em todos os métodos
- ✅ **Tratamento de Erros**: Conversão automática de erros C em exceções Python
- ✅ **Gerenciamento de Callbacks**: Prevenção automática de garbage collection
- ✅ **Context Manager**: Suporte a `with` statement para cleanup automático
- ✅ **Documentação Completa**: Docstrings Google-style em português BR
- ✅ **Thread-Safe**: Callbacks tratados corretamente em threads C
- ✅ **Validação de Parâmetros**: Validação automática de handles, datas, etc.

## 🏗 Arquitetura

O wrapper é organizado em 3 camadas:

```
services/hpnetsdk_complete/
├── hpnet_structs.py     # Camada 1: Estruturas C e constantes
├── hpnet_raw.py         # Camada 2: Bindings ctypes puros (1:1 com C)
├── hpnet_sdk.py         # Camada 3: API Pythônica (HPNetClient)
├── example.py           # Exemplos de uso completos
├── __init__.py          # Exports públicos
└── README.md            # Este arquivo
```

### Camada 1: hpnet_structs.py

Define todas as estruturas de dados, constantes e enumerações:
- Constantes (MAX_DOMAIN_LEN, AK_LEN, etc.)
- Enums (HPNet_LOCAL_CFG_TYPE, StreamDataType, HPMessageType)
- Structs (HPNet_PREVIEW_PARAM, HPNet_PLAYBACK_PARAM, etc.)

### Camada 2: hpnet_raw.py

Mapeamento 1:1 das funções C para Python via ctypes:
- Carregamento da biblioteca `libHPNetSDK.so`
- Definição de callbacks via `CFUNCTYPE`
- Configuração de `argtypes` e `restype` para todas as funções

### Camada 3: hpnet_sdk.py

API de alto nível com a classe `HPNetClient`:
- Métodos Pythônicos com type hints
- Conversão automática de erros
- Gerenciamento de callbacks
- Validação de parâmetros

## 🚀 Instalação

### Pré-requisitos

- **Python 3.10+**
- **libHPNetSDK.so** (incluída no SDK Linux)
- **Sistema Operacional**: Linux (testado em Ubuntu/Debian)

### Dependências

O wrapper usa apenas bibliotecas padrão do Python:
- `ctypes` (bindings C)
- `logging` (logs)
- `re` (validação de datas)

### Configuração

1. **Instalar o SDK** (se ainda não estiver instalado):

```bash
cd HPNetSDK_Linux_V1.3.0.3Build20230710
ls lib/libHPNetSDK.so  # Verificar se existe
```

2. **Configurar variável de ambiente** (opcional):

```bash
export HPNETSDK_PATH=/caminho/para/libHPNetSDK.so
```

Se não configurar, o wrapper usará o caminho padrão:
`HPNetSDK_Linux_V1.3.0.3Build20230710/lib/libHPNetSDK.so`

3. **Configurar credenciais**:

```bash
export HIKVISION_AK="seu_access_key"
export HIKVISION_SK="seu_secret_key"
```

## ⚡ Início Rápido

### Exemplo Básico

```python
from services.hpnetsdk_complete import HPNetClient

# Criar cliente
client = HPNetClient(
    ak="YOUR_ACCESS_KEY",
    sk="YOUR_SECRET_KEY",
    platform_addr="https://api.hik-partner.com"
)

# Definir callback para receber dados do stream
def my_callback(handle, dtype, subtype, data, length):
    if dtype == 0 and subtype == 2:  # Stream data
        print(f"Recebidos {length} bytes de vídeo")
        # Processar dados aqui

# Iniciar preview (streaming ao vivo)
handle = client.start_preview(
    device_serial="D57728510",
    channel=1,
    verification_code="sdk123456",
    callback=my_callback
)

# Aguardar...
import time
time.sleep(30)

# Parar preview
client.stop_preview(handle)

# Limpar recursos
client.cleanup()
```

### Usando Context Manager (Recomendado)

```python
from services.hpnetsdk_complete import HPNetClient

with HPNetClient(ak="YOUR_AK", sk="YOUR_SK") as client:
    handle = client.start_preview("D57728510", 1, callback=my_callback)
    time.sleep(30)
    client.stop_preview(handle)
# Cleanup automático ao sair do bloco with
```

## 🎬 Funcionalidades

### 1. Preview (Live View)

Streaming ao vivo de câmeras:

```python
handle = client.start_preview(
    device_serial="D57728510",
    channel=1,
    verification_code="sdk123456",
    stream_type=0,  # 0=main stream, 1=sub stream
    callback=my_callback
)

# ... processar stream ...

client.stop_preview(handle)
```

### 2. Playback (Reprodução)

Reprodução de gravações com controle completo:

```python
# Iniciar playback
handle = client.start_playback(
    device_serial="D57728510",
    channel=1,
    start_time="2024-01-01 10:00:00",
    end_time="2024-01-01 11:00:00",
    verification_code="sdk123456",
    callback=my_callback
)

# Pausar
client.pause_playback(handle)

# Resumir
client.resume_playback(handle)

# Alterar velocidade
from services.hpnetsdk_complete.hpnet_structs import PlaybackSpeed
client.set_playback_speed(handle, PlaybackSpeed.SPEED_2X)  # 2x

# Parar
client.stop_playback(handle)
```

### 3. Download

Download de arquivos de vídeo:

```python
handle = client.start_download(
    device_serial="D57728510",
    channel=1,
    start_time="2024-01-01 10:00:00",
    end_time="2024-01-01 11:00:00",
    save_path="/tmp/video.mp4",
    verification_code="sdk123456",
    callback=my_callback
)

# Aguardar conclusão...

client.stop_download(handle)
```

### 4. Search (Busca)

Busca de arquivos de vídeo:

```python
def search_callback(handle, dtype, subtype, data, length):
    if dtype == 20:  # INS_RECORD_FILE
        import json
        result = json.loads(data.decode('utf-8'))
        print(f"Arquivo encontrado: {result}")

handle = client.start_search(
    device_serial="D57728510",
    channel=1,
    start_time="2024-01-01 00:00:00",
    end_time="2024-01-01 23:59:59",
    callback=search_callback
)

# Aguardar resultados...

client.stop_search(handle)
```

### 5. VoiceTalk (Intercom)

Comunicação de áudio bidirecional:

```python
def audio_callback(handle, dtype, subtype, data, length):
    # Processar áudio recebido da câmera
    pass

# Iniciar VoiceTalk
handle, stream_type = client.start_voicetalk(
    device_serial="D57728510",
    channel=1,
    callback=audio_callback
)

# Enviar áudio para câmera
audio_data = b"..."  # Dados de áudio (PCM, Opus, etc.)
client.send_voicetalk_data(handle, audio_data)

# Parar
client.stop_voicetalk(handle)
```

## 📚 Exemplos Completos

O arquivo `example.py` contém 5 exemplos completos e funcionais:

### Executar Exemplos

```bash
# Preview (30 segundos)
python services/hpnetsdk_complete/example.py \
    --mode preview \
    --serial D57728510 \
    --channel 1 \
    --duration 30

# Playback com controle de velocidade
python services/hpnetsdk_complete/example.py \
    --mode playback \
    --serial D57728510 \
    --channel 1 \
    --start "2024-01-01 10:00:00" \
    --end "2024-01-01 11:00:00"

# Download
python services/hpnetsdk_complete/example.py \
    --mode download \
    --serial D57728510 \
    --channel 1 \
    --start "2024-01-01 10:00:00" \
    --end "2024-01-01 11:00:00" \
    --output video.mp4

# Search (busca)
python services/hpnetsdk_complete/example.py \
    --mode search \
    --serial D57728510 \
    --channel 1 \
    --start "2024-01-01 00:00:00" \
    --end "2024-01-01 23:59:59"

# VoiceTalk
python services/hpnetsdk_complete/example.py \
    --mode voicetalk \
    --serial D57728510 \
    --channel 1 \
    --duration 30
```

## 🔍 Referência da API

### Classe: HPNetClient

#### Inicialização

```python
client = HPNetClient(
    ak: str,                      # Access Key
    sk: str,                      # Secret Key
    platform_addr: str | None,    # URL da plataforma (opcional)
    lib_path: str | None          # Caminho da biblioteca (opcional)
)
```

#### Métodos de Configuração

| Método | Descrição |
|--------|-----------|
| `set_platform_addr(addr: str)` | Configura URL da plataforma |
| `set_log_config(level: int, path: str)` | Configura logs do SDK |
| `get_sdk_version() -> str` | Retorna versão do SDK |

#### Métodos de Preview

| Método | Descrição |
|--------|-----------|
| `start_preview(...)` | Inicia streaming ao vivo |
| `stop_preview(handle: int)` | Para streaming |

#### Métodos de Playback

| Método | Descrição |
|--------|-----------|
| `start_playback(...)` | Inicia reprodução |
| `stop_playback(handle: int)` | Para reprodução |
| `pause_playback(handle: int)` | Pausa reprodução |
| `resume_playback(handle: int)` | Retoma reprodução |
| `set_playback_speed(handle: int, scale: int)` | Define velocidade |

#### Métodos de Download

| Método | Descrição |
|--------|-----------|
| `start_download(...)` | Inicia download |
| `stop_download(handle: int)` | Para download |

#### Métodos de Search

| Método | Descrição |
|--------|-----------|
| `start_search(...)` | Inicia busca |
| `stop_search(handle: int)` | Para busca |

#### Métodos de VoiceTalk

| Método | Descrição |
|--------|-----------|
| `start_voicetalk(...)` | Inicia VoiceTalk |
| `send_voicetalk_data(handle: int, data: bytes)` | Envia áudio |
| `stop_voicetalk(handle: int)` | Para VoiceTalk |

### Callbacks

Todos os callbacks seguem a assinatura:

```python
def callback(
    handle: int,    # Handle da operação
    dtype: int,     # Tipo de dado/mensagem
    subtype: int,   # Subtipo (0 para search)
    data: bytes,    # Dados recebidos
    length: int     # Tamanho dos dados
):
    pass
```

#### Tipos de Mensagem (dtype)

| Valor | Constante | Descrição |
|-------|-----------|-----------|
| 0 | - | Dados de stream |
| 0 | INS_PLAY_EXCEPTION | Exceção no streaming |
| 1 | INS_PLAY_RECONNECT | Reconectando |
| 5 | INS_PLAY_ARCHIVE_END | Fim do arquivo |
| 14 | INS_DOWNLOAD_STOP | Download finalizado |
| 15 | INS_DOWNLOAD_EXCEPTION | Exceção no download |
| 20 | INS_RECORD_FILE | Arquivo encontrado (search) |
| 22 | INS_RECORD_SEARCH_FAILED | Busca falhou |

#### Subtipos de Stream (quando dtype=0)

| Valor | Constante | Descrição |
|-------|-----------|-----------|
| 1 | NET_DVR_SYSHEAD | Cabeçalho do stream |
| 2 | NET_DVR_STREAMDATA | Dados do stream |

## ⚠️ Tratamento de Erros

### Exceção: HPNetSDKError

Todas as operações que falham lançam `HPNetSDKError`:

```python
from services.hpnetsdk_complete import HPNetSDKError

try:
    handle = client.start_preview("D57728510", 1, callback=my_callback)
except HPNetSDKError as e:
    print(f"Erro: {e.message}")
    print(f"Código: {e.code}")
    print(f"Detalhes: {e.details}")
```

### Códigos de Erro Comuns

| Código | Descrição | Solução |
|--------|-----------|---------|
| 401 | Autenticação falhou | Verificar AK/SK ou código de verificação |
| 409 | Modo privacidade ativo | Desabilitar modo privacidade na câmera |
| 410 | Limite de streams atingido | Parar streams existentes |
| 801 | Dispositivo offline | Verificar conexão da câmera |
| 1001 | Parâmetros inválidos | Verificar parâmetros da função |

## 🔧 Troubleshooting

### Problema: Biblioteca não encontrada

```
FileNotFoundError: Biblioteca HPNetSDK não encontrada
```

**Solução**:
```bash
# Verificar se arquivo existe
ls HPNetSDK_Linux_V1.3.0.3Build20230710/lib/libHPNetSDK.so

# Configurar variável de ambiente
export HPNETSDK_PATH=/caminho/completo/para/libHPNetSDK.so
```

### Problema: Erro ao carregar biblioteca

```
OSError: Erro ao carregar biblioteca
```

**Solução**:
```bash
# Verificar dependências da biblioteca
ldd HPNetSDK_Linux_V1.3.0.3Build20230710/lib/libHPNetSDK.so

# Instalar dependências faltantes (Ubuntu/Debian)
sudo apt-get install libncurses5
```

### Problema: Erro 401 (Autenticação falhou)

**Causas possíveis**:
1. Access Key ou Secret Key incorretos
2. Código de verificação da câmera incorreto
3. Câmera não vinculada à conta

**Solução**:
- Verificar credenciais no portal Hik-Partner
- Verificar código de verificação na configuração da câmera
- Garantir que câmera está vinculada à sua conta

### Problema: Erro 801 (Dispositivo offline)

**Causas possíveis**:
1. Câmera desligada ou sem internet
2. Serial do dispositivo incorreto
3. Câmera não configurada para acesso na nuvem

**Solução**:
- Verificar se câmera está ligada e com internet
- Confirmar serial do dispositivo
- Verificar configurações de nuvem na câmera

### Problema: Stream vazio ou sem dados

**Causas possíveis**:
1. Callback não está sendo chamado
2. Código de verificação incorreto
3. Problemas de rede/latência

**Solução**:
- Adicionar logs no callback para verificar se está sendo chamado
- Verificar código de verificação
- Testar com sub-stream (stream_type=1) para reduzir largura de banda

## 📝 Notas Técnicas

### Formato de Dados

- **Stream Format**: PS (Program Stream) - formato MPEG-PS
- **Container**: Dados brutos do stream, requer decodificação (ex: FFmpeg)
- **Encoding**: Strings sempre em UTF-8

### Formato de Datas

Todas as datas devem seguir o formato:

```
"yyyy-MM-dd HH:mm:ss"
```

Exemplos válidos:
- `"2024-01-01 10:00:00"`
- `"2024-12-31 23:59:59"`

### Thread Safety

- **Callbacks são chamados de threads C**: Tome cuidado com operações não thread-safe
- **Gerenciamento de callbacks**: O wrapper mantém referências para evitar garbage collection
- **Múltiplos handles**: Cada operação retorna um handle único

### Velocidades de Playback

Valores válidos para `set_playback_speed()`:

| Valor | Constante | Velocidade |
|-------|-----------|------------|
| 1 | SPEED_NORMAL | 1x (normal) |
| 2 | SPEED_2X | 2x |
| 3 | SPEED_1_2X | 1/2x |
| 4 | SPEED_4X | 4x |
| 5 | SPEED_1_4X | 1/4x |
| 6 | SPEED_8X | 8x |
| 7 | SPEED_1_8X | 1/8x |
| 8 | SPEED_16X | 16x |
| 9 | SPEED_1_16X | 1/16x |

### Códigos de Verificação

- Configurado na câmera via app/web
- Padrão comum: `"sdk123456"`
- Alguns dispositivos podem deixar em branco: `""`

### Limitações

- **Máximo de streams simultâneos**: Depende do plano/conta (tipicamente 5-10)
- **Resolução**: Depende do dispositivo (main stream: 1080p+, sub stream: 720p ou menos)
- **Latência**: 1-3 segundos típico para streaming via nuvem

## 📚 Recursos Adicionais

### Documentação Oficial

- [HPNetSDK Documentation](../HPNetSDK_Linux_V1.3.0.3Build20230710/doc/)
- [Hik-Partner Portal](https://open.hikvision.com/)

### Estrutura de Arquivos

```
services/hpnetsdk_complete/
├── __init__.py              # Exports públicos
├── hpnet_structs.py         # Estruturas e constantes
├── hpnet_raw.py             # Bindings ctypes
├── hpnet_sdk.py             # API de alto nível
├── example.py               # Exemplos completos
└── README.md                # Este arquivo
```

## 🤝 Suporte

Para problemas ou dúvidas:

1. Verificar logs do SDK (configurar com `set_log_config()`)
2. Consultar seção [Troubleshooting](#-troubleshooting)
3. Verificar documentação oficial do SDK
4. Consultar exemplos em `example.py`

## 📄 Licença

Este wrapper é fornecido "como está" para uso com o HPNetSDK oficial da Hikvision.
Consulte a documentação do SDK para termos de licença do HPNetSDK.

---

**Versão**: 1.0.0  
**Data**: 2024  
**Python**: 3.10+  
**SDK**: HPNetSDK Linux v1.3.0.3


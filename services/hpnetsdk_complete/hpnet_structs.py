"""
Estruturas de Dados e Constantes do HPNetSDK

Este módulo define todas as estruturas C, constantes e enumerações
necessárias para interagir com a biblioteca HPNetSDK.

Baseado em: HPNetSDK.h v1.3.0.3
"""

import ctypes
from enum import IntEnum


# ============================================================================
# CONSTANTES
# ============================================================================

MAX_DOMAIN_LEN = 1024
ARC_ID_LEN = 64
ARC_KEY_LEN = 64
AK_LEN = 64
SK_LEN = 64
MAX_SAFEKEY_LEN = 64
MAX_TIME_LEN = 24
MAX_SERIAL_LEN = 16
STREAM_HEAD_LEN = 40
MAX_TOKEN_LEN = 256
HP_MAX_PATH = 260


# ============================================================================
# ENUMERAÇÕES
# ============================================================================

class HPNet_LOCAL_CFG_TYPE(IntEnum):
    """Tipos de configuração local do SDK"""
    PLATFORM_ADDR = 0
    ARC_AUTH = 1  # não usado
    STREAM_MODE = 2
    LOG = 3
    AK_AUTH = 4  # substitui ARC_AUTH


class StreamDataType(IntEnum):
    """Tipos de dados do stream"""
    NET_DVR_SYSHEAD = 1     # Cabeçalho do stream
    NET_DVR_STREAMDATA = 2  # Dados do stream


class HPMessageType(IntEnum):
    """Tipos de mensagem do callback"""
    INS_PLAY_EXCEPTION = 0              # Exceção no streaming
    INS_PLAY_RECONNECT = 1              # Reconexão em andamento
    INS_PLAY_RECONNECT_EXCEPTION = 2    # Falha na reconexão
    INS_PLAY_ARCHIVE_END = 5            # Fim do arquivo (playback)
    INS_DOWNLOAD_STOP = 14              # Download finalizado
    INS_DOWNLOAD_EXCEPTION = 15         # Exceção no download
    INS_VOICETALK_STOP = 17             # VoiceTalk finalizado
    INS_VOICETALK_EXCEPTION = 18        # Exceção no VoiceTalk
    INS_RECORD_FILE = 20                # Arquivo de gravação encontrado (search)
    INS_RECORD_SEARCH_FAILED = 22       # Falha na busca
    INS_PLAY_ARCHIVE_EXCEPTION = 28     # Exceção no playback


class STREAM_MODE(IntEnum):
    """Modos de stream"""
    CLIENT_MODE = 0
    SERVER_MODE = 1


class PlaybackSpeed(IntEnum):
    """Velocidades de playback"""
    SPEED_1_16X = 9    # 1/16x
    SPEED_1_8X = 7     # 1/8x
    SPEED_1_4X = 5     # 1/4x
    SPEED_1_2X = 3     # 1/2x
    SPEED_NORMAL = 1   # 1x (normal)
    SPEED_2X = 2       # 2x
    SPEED_4X = 4       # 4x
    SPEED_8X = 6       # 8x
    SPEED_16X = 8      # 16x


# ============================================================================
# ESTRUTURAS C (ctypes.Structure)
# ============================================================================

class HPNet_PLATFORM_ADDR(ctypes.Structure):
    """
    Estrutura para configurar o endereço da plataforma Hikvision
    
    Campos:
        szAddr: Endereço da plataforma (ex: "https://api.hik-partner.com")
        szRes: Reservado para uso futuro
    """
    _fields_ = [
        ("szAddr", ctypes.c_char * MAX_DOMAIN_LEN),
        ("szRes", ctypes.c_char * 1024),
    ]


class HPNet_ARC_AUTH(ctypes.Structure):
    """
    Estrutura para autenticação ARC (legado - não usado)
    
    Campos:
        szARCID: ID do ARC
        szARCKey: Chave do ARC
        szRes: Reservado
    """
    _fields_ = [
        ("szARCID", ctypes.c_char * (ARC_ID_LEN + 1)),
        ("szARCKey", ctypes.c_char * (ARC_KEY_LEN + 1)),
        ("szRes", ctypes.c_char * 512),
    ]


class HPNet_AK_AUTH(ctypes.Structure):
    """
    Estrutura para autenticação com Access Key / Secret Key
    
    Campos:
        szAK: Access Key
        szSK: Secret Key
        szRes: Reservado
    """
    _fields_ = [
        ("szAK", ctypes.c_char * (AK_LEN + 1)),
        ("szSK", ctypes.c_char * (SK_LEN + 1)),
        ("szRes", ctypes.c_char * 512),
    ]


class HPNet_STREAM_MODE(ctypes.Structure):
    """
    Estrutura para configurar modo de stream
    
    Campos:
        iMode: Modo (0=cliente, 1=servidor)
        szRes: Reservado
    """
    _fields_ = [
        ("iMode", ctypes.c_int),
        ("szRes", ctypes.c_char * 128),
    ]


class HPNet_LOG_CONFIG(ctypes.Structure):
    """
    Estrutura para configurar sistema de logs
    
    Campos:
        iLevel: Nível de log (0=desabilitado, 1=DEBUG, 2=WARN, 3=ERROR)
        szPath: Caminho para salvar arquivos de log
        szRes: Reservado
    """
    _fields_ = [
        ("iLevel", ctypes.c_int),
        ("szPath", ctypes.c_char * HP_MAX_PATH),
        ("szRes", ctypes.c_char * 256),
    ]


class HPNet_PREVIEW_PARAM(ctypes.Structure):
    """
    Estrutura de parâmetros para preview (streaming ao vivo)
    
    Campos:
        iStreamType: Tipo de stream (0=principal, 1=secundário)
        pDataCallBack: Ponteiro para função callback
        szSafeKey: Código de verificação da câmera
        szRes: Reservado
    
    Nota: No Linux, não há campo hPlayWnd (HWND do Windows)
    """
    _fields_ = [
        ("iStreamType", ctypes.c_int),
        ("pDataCallBack", ctypes.c_void_p),  # PreviewCallBack
        ("szSafeKey", ctypes.c_char * MAX_SAFEKEY_LEN),
        ("szRes", ctypes.c_char * 256),
    ]


class HPNet_PLAYBACK_PARAM(ctypes.Structure):
    """
    Estrutura de parâmetros para playback (reprodução de gravações)
    
    Campos:
        iChannelNo: Número do canal
        pDataCallBack: Ponteiro para função callback
        szStartTime: Tempo de início (formato: "yyyy-MM-dd HH:mm:ss")
        szStopTime: Tempo de fim (formato: "yyyy-MM-dd HH:mm:ss")
        szSafeKey: Código de verificação
        szRes: Reservado
    """
    _fields_ = [
        ("iChannelNo", ctypes.c_int),
        ("pDataCallBack", ctypes.c_void_p),  # PlayBackCallBack
        ("szStartTime", ctypes.c_char * MAX_TIME_LEN),
        ("szStopTime", ctypes.c_char * MAX_TIME_LEN),
        ("szSafeKey", ctypes.c_char * MAX_SAFEKEY_LEN),
        ("szRes", ctypes.c_char * 256),
    ]


class HPNet_DOWNLOAD_PARAM(ctypes.Structure):
    """
    Estrutura de parâmetros para download de arquivos de vídeo
    
    Campos:
        iChannelNo: Número do canal
        pDataCallBack: Ponteiro para função callback
        szStartTime: Tempo de início (formato: "yyyy-MM-dd HH:mm:ss")
        szStopTime: Tempo de fim (formato: "yyyy-MM-dd HH:mm:ss")
        szSafeKey: Código de verificação
        szSaveFile: Caminho completo do arquivo de destino
        szRes: Reservado
    """
    _fields_ = [
        ("iChannelNo", ctypes.c_int),
        ("pDataCallBack", ctypes.c_void_p),  # DownloadCallBack
        ("szStartTime", ctypes.c_char * MAX_TIME_LEN),
        ("szStopTime", ctypes.c_char * MAX_TIME_LEN),
        ("szSafeKey", ctypes.c_char * MAX_SAFEKEY_LEN),
        ("szSaveFile", ctypes.c_char * HP_MAX_PATH),
        ("szRes", ctypes.c_char * 256),
    ]


class HPNet_SEARCH_PARAM(ctypes.Structure):
    """
    Estrutura de parâmetros para busca de arquivos de vídeo
    
    Campos:
        iChannelNo: Número do canal
        szStartTime: Tempo de início (formato: "yyyy-MM-dd HH:mm:ss")
        szStopTime: Tempo de fim (formato: "yyyy-MM-dd HH:mm:ss")
        iRecordType: Tipo de gravação (0=vídeo local)
        pCallBack: Ponteiro para função callback
        szRes: Reservado
    """
    _fields_ = [
        ("iChannelNo", ctypes.c_int),
        ("szStartTime", ctypes.c_char * MAX_TIME_LEN),
        ("szStopTime", ctypes.c_char * MAX_TIME_LEN),
        ("iRecordType", ctypes.c_int),
        ("pCallBack", ctypes.c_void_p),  # SearchFileCallBack
        ("szRes", ctypes.c_char * 256),
    ]


class HPNet_VOICETALK_PARAM(ctypes.Structure):
    """
    Estrutura de parâmetros para VoiceTalk (comunicação bidirecional - mensagens)
    
    Campos:
        iChannelNo: Número do canal
        pMsgCallBack: Ponteiro para função callback de mensagens
        szRes: Reservado
    """
    _fields_ = [
        ("iChannelNo", ctypes.c_int),
        ("pMsgCallBack", ctypes.c_void_p),  # VoiceTalkMessageCallBack
        ("szRes", ctypes.c_char * 256),
    ]


class HPNet_VOICETALK_STREAMTRANS_PARAM(ctypes.Structure):
    """
    Estrutura de parâmetros para VoiceTalk Stream Transport (áudio bidirecional)
    
    Campos:
        iChannelNo: Número do canal
        pDataCallBack: Ponteiro para função callback de dados
        szRes: Reservado
    """
    _fields_ = [
        ("iChannelNo", ctypes.c_int),
        ("pDataCallBack", ctypes.c_void_p),  # VoiceTalkStreamTransportCallBack
        ("szRes", ctypes.c_char * 256),
    ]


class HPNet_PLAY_SYSTEM_TIME(ctypes.Structure):
    """
    Estrutura de tempo do sistema durante playback
    
    Campos:
        dwYear, dwMon, dwDay, dwHour, dwMin, dwSec, dwMs: Componentes de data/hora
        szRes: Reservado
    """
    _fields_ = [
        ("dwYear", ctypes.c_ulong),
        ("dwMon", ctypes.c_ulong),
        ("dwDay", ctypes.c_ulong),
        ("dwHour", ctypes.c_ulong),
        ("dwMin", ctypes.c_ulong),
        ("dwSec", ctypes.c_ulong),
        ("dwMs", ctypes.c_ulong),
        ("szRes", ctypes.c_char * 256),
    ]


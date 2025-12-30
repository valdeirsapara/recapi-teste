"""
API Pythônica de Alto Nível para HPNetSDK

Este módulo fornece a classe HPNetClient - interface principal para interagir
com o Hik-Partner Pro Network SDK de forma simples e Pythônica.

Exemplo:
    >>> client = HPNetClient(ak="YOUR_AK", sk="YOUR_SK")
    >>> handle = client.start_preview("D57728510", 1, callback=my_callback)
    >>> time.sleep(30)
    >>> client.stop_preview(handle)
"""

import ctypes
import logging
import re
from typing import Callable

from .hpnet_raw import (
    HPNetSDKLib,
    PreviewCallBack,
    PlayBackCallBack,
    DownloadCallBack,
    SearchFileCallBack,
    VoiceTalkStreamTransportCallBack,
)
from .hpnet_structs import (
    HPNet_PLATFORM_ADDR,
    HPNet_LOG_CONFIG,
    HPNet_PREVIEW_PARAM,
    HPNet_PLAYBACK_PARAM,
    HPNet_DOWNLOAD_PARAM,
    HPNet_SEARCH_PARAM,
    HPNet_VOICETALK_STREAMTRANS_PARAM,
    HPNet_LOCAL_CFG_TYPE,
    StreamDataType,
    HPMessageType,
    PlaybackSpeed,
)


# Configurar logger
logger = logging.getLogger(__name__)


# ============================================================================
# EXCEÇÃO CUSTOMIZADA
# ============================================================================

class HPNetSDKError(Exception):
    """
    Exceção customizada para erros do HPNetSDK
    
    Atributos:
        message: Mensagem de erro descritiva
        code: Código de erro do SDK (se disponível)
        details: Detalhes adicionais (serial, handle, etc.)
    """
    
    def __init__(self, message: str, code: int | None = None, **details):
        self.message = message
        self.code = code
        self.details = details
        
        # Construir mensagem completa
        full_message = message
        if code is not None:
            full_message += f" (Código de erro: {code})"
        if details:
            details_str = ", ".join(f"{k}={v}" for k, v in details.items())
            full_message += f" [{details_str}]"
        
        super().__init__(full_message)


# ============================================================================
# MAPEAMENTO DE CÓDIGOS DE ERRO
# ============================================================================

ERROR_MESSAGES = {
    20: "Receiving timed out.",
    401: "Autenticação falhou - verifique AK/SK ou código de verificação",
    409: "Modo privacidade ativo na câmera",
    410: "Limite de streams simultâneos atingido",
    801: "Dispositivo offline ou inacessível",
    1001: "Parâmetros inválidos",
    1002: "Recurso não disponível",
    1003: "Operação não suportada",
    34000:"No permission for the account to access the device.",
    200006: "Chave de criptografia de vídeo incorreta - verifique o código de verificação da câmera",
}


def get_error_message(code: int) -> str:
    """Retorna mensagem descritiva para um código de erro"""
    return ERROR_MESSAGES.get(code, f"Erro desconhecido: {code}")


# ============================================================================
# VALIDADORES
# ============================================================================

def validate_datetime(dt_str: str) -> bool:
    """
    Valida formato de data/hora: "yyyy-MM-dd HH:mm:ss"
    
    Args:
        dt_str: String de data/hora
    
    Returns:
        True se válido
    
    Raises:
        ValueError: Se formato inválido
    """
    pattern = r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$'
    if not re.match(pattern, dt_str):
        raise ValueError(
            f"Formato de data/hora inválido: '{dt_str}'. "
            f"Use o formato: 'yyyy-MM-dd HH:mm:ss' (ex: '2024-01-01 10:00:00')"
        )
    return True


def validate_handle(handle: int, operation: str = "operação") -> bool:
    """
    Valida se handle é válido (>= 0)
    
    Args:
        handle: Handle a validar
        operation: Nome da operação (para mensagem de erro)
    
    Returns:
        True se válido
    
    Raises:
        ValueError: Se handle inválido
    """
    if handle < 0:
        raise ValueError(f"Handle inválido para {operation}: {handle}")
    return True


# ============================================================================
# CLASSE PRINCIPAL: HPNetClient
# ============================================================================

class HPNetClient:
    """
    Cliente Python de alto nível para o HPNetSDK
    
    Esta classe fornece uma interface simples e Pythônica para todas as
    funcionalidades do SDK: preview, playback, download, search e voicetalk.
    
    Gerencia automaticamente:
    - Inicialização e finalização do SDK
    - Conversão de tipos Python <-> C
    - Tratamento de erros
    - Gerenciamento de callbacks (evita garbage collection)
    
    Exemplo:
        >>> client = HPNetClient(ak="YOUR_AK", sk="YOUR_SK")
        >>> 
        >>> def my_callback(handle, dtype, subtype, data, length):
        ...     if dtype == 0 and subtype == 2:  # Stream data
        ...         print(f"Recebidos {length} bytes")
        >>> 
        >>> handle = client.start_preview("D57728510", 1, callback=my_callback)
        >>> time.sleep(30)
        >>> client.stop_preview(handle)
    
    Atributos:
        ak: Access Key da plataforma Hikvision
        sk: Secret Key da plataforma Hikvision
        platform_addr: URL da plataforma
    """
    
    def __init__(
        self,
        ak: str,
        sk: str,
        platform_addr: str | None = None,
        lib_path: str | None = None
    ):
        """
        Inicializa o cliente HPNetSDK
        
        Args:
            ak: Access Key da plataforma Hikvision
            sk: Secret Key da plataforma Hikvision
            platform_addr: URL da plataforma (padrão: https://api.hik-partner.com)
            lib_path: Caminho customizado para libHPNetSDK.so (opcional)
        
        Raises:
            HPNetSDKError: Se falhar ao inicializar o SDK
            FileNotFoundError: Se biblioteca não for encontrada
        """
        self.ak = ak
        self.sk = sk
        self.platform_addr = platform_addr or "https://api.hik-partner.com"
        
        # Carregar biblioteca
        try:
            self._lib = HPNetSDKLib(lib_path)
        except (OSError, FileNotFoundError) as e:
            raise HPNetSDKError(f"Erro ao carregar biblioteca: {e}") from e
        
        # Dicionário para armazenar callbacks e evitar garbage collection
        # CRÍTICO: Callbacks Python precisam ser mantidos em memória enquanto
        # a biblioteca C os utiliza, senão o Python pode fazer garbage collection
        self._callbacks: dict[int, Callable] = {}
        
        # Flag de inicialização
        self._initialized = False
        
        # Inicializar SDK
        self._init_sdk()
        
        logger.info(f"HPNetClient inicializado com sucesso (plataforma: {self.platform_addr})")
    
    def _init_sdk(self):
        """Inicializa o SDK com AK/SK e configura plataforma"""
        # Inicializar SDK com AK/SK
        ak_bytes = self.ak.encode('utf-8')
        sk_bytes = self.sk.encode('utf-8')
        
        result = self._lib.HPNet_Init(ak_bytes, sk_bytes)
        if not result:
            error_code = self._lib.HPNet_GetLastError()
            raise HPNetSDKError(
                "Falha ao inicializar SDK",
                code=error_code,
                ak=self.ak[:8] + "..."  # Mostrar apenas início do AK
            )
        
        self._initialized = True
        
        # Configurar endereço da plataforma
        self.set_platform_addr(self.platform_addr)
    
    def _check_initialized(self):
        """Verifica se SDK foi inicializado"""
        if not self._initialized:
            raise HPNetSDKError("SDK não inicializado")
    
    def _get_last_error(self) -> int:
        """Retorna código do último erro"""
        return self._lib.HPNet_GetLastError()
    
    # ========================================================================
    # CONFIGURAÇÃO
    # ========================================================================
    
    def set_platform_addr(self, addr: str):
        """
        Configura o endereço da plataforma Hikvision
        
        Args:
            addr: URL da plataforma (ex: "https://api.hik-partner.com")
        
        Raises:
            HPNetSDKError: Se falhar ao configurar
        """
        self._check_initialized()
        
        platform_config = HPNet_PLATFORM_ADDR()
        platform_config.szAddr = addr.encode('utf-8')
        
        result = self._lib.HPNet_SetLocalConfig(
            HPNet_LOCAL_CFG_TYPE.PLATFORM_ADDR,
            ctypes.byref(platform_config)
        )
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao configurar endereço da plataforma",
                code=error_code,
                addr=addr
            )
        
        logger.debug(f"Endereço da plataforma configurado: {addr}")
    
    def set_log_config(self, level: int, path: str):
        """
        Configura o sistema de logs do SDK
        
        Args:
            level: Nível de log (0=desabilitado, 1=DEBUG, 2=WARN, 3=ERROR)
            path: Caminho do diretório para salvar logs
        
        Raises:
            HPNetSDKError: Se falhar ao configurar
        """
        self._check_initialized()
        
        log_config = HPNet_LOG_CONFIG()
        log_config.iLevel = level
        log_config.szPath = path.encode('utf-8')
        
        result = self._lib.HPNet_SetLocalConfig(
            HPNet_LOCAL_CFG_TYPE.LOG,
            ctypes.byref(log_config)
        )
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao configurar logs",
                code=error_code,
                level=level,
                path=path
            )
        
        logger.debug(f"Configuração de log: level={level}, path={path}")
    
    def get_sdk_version(self) -> str:
        """
        Retorna a versão do SDK
        
        Returns:
            String com versão (ex: "1.3.0.3")
        """
        version_buffer = ctypes.create_string_buffer(32)
        self._lib.HPNet_GetSDKVersion(version_buffer)
        return version_buffer.value.decode('utf-8')
    
    # ========================================================================
    # PREVIEW (Live View)
    # ========================================================================
    
    def start_preview(
        self,
        device_serial: str,
        channel: int,
        verification_code: str = "",
        stream_type: int = 0,
        callback: Callable | None = None
    ) -> int:
        """
        Inicia preview (streaming ao vivo) de uma câmera
        
        Args:
            device_serial: Número serial do dispositivo
            channel: Número do canal (geralmente 1)
            verification_code: Código de verificação da câmera (padrão: "")
            stream_type: Tipo de stream (0=principal, 1=secundário)
            callback: Função callback Python para receber dados do stream.
                     Assinatura: callback(handle: int, dtype: int, subtype: int,
                                        data: bytes, length: int)
                     - dtype=0, subtype=1: Cabeçalho do stream (NET_DVR_SYSHEAD)
                     - dtype=0, subtype=2: Dados do stream (NET_DVR_STREAMDATA)
                     - dtype>0: Mensagens de status (INS_PLAY_EXCEPTION, etc.)
        
        Returns:
            Handle do stream (inteiro >= 0)
        
        Raises:
            HPNetSDKError: Se falhar ao iniciar preview
        
        Exemplo:
            >>> def my_callback(handle, dtype, subtype, data, length):
            ...     if dtype == 0 and subtype == 2:
            ...         # Processar dados do stream
            ...         with open("stream.ps", "ab") as f:
            ...             f.write(data)
            >>> 
            >>> handle = client.start_preview("D57728510", 1, callback=my_callback)
        """
        self._check_initialized()
        
        # Criar callback wrapper para converter tipos C -> Python
        def callback_wrapper(handle, dtype, subtype, pData, length, pUser):
            """Wrapper que converte ponteiros C em bytes Python"""
            try:
                if callback is not None:
                    # Converter char* para bytes
                    data = ctypes.string_at(pData, length) if length > 0 else b""
                    callback(handle, dtype, subtype, data, length)
            except Exception as e:
                logger.error(f"Erro no callback de preview (handle={handle}): {e}", exc_info=True)
        
        # Criar callback C
        c_callback = PreviewCallBack(callback_wrapper)
        
        # Configurar parâmetros
        preview_param = HPNet_PREVIEW_PARAM()
        preview_param.iStreamType = stream_type
        preview_param.pDataCallBack = ctypes.cast(c_callback, ctypes.c_void_p)
        preview_param.szSafeKey = verification_code.encode('utf-8')
        
        # Chamar função
        serial_bytes = device_serial.encode('utf-8')
        handle = self._lib.HPNet_StartRealPlay(
            serial_bytes,
            channel,
            ctypes.byref(preview_param),
            None  # pUser
        )
        
        if handle < 0:
            error_code = self._get_last_error()
            error_msg = get_error_message(error_code)
            raise HPNetSDKError(
                f"Falha ao iniciar preview: {error_msg}",
                code=error_code,
                serial=device_serial,
                channel=channel
            )
        
        # CRÍTICO: Armazenar callback para evitar garbage collection
        self._callbacks[handle] = c_callback
        
        logger.info(f"Preview iniciado: handle={handle}, serial={device_serial}, canal={channel}")
        return handle
    
    def stop_preview(self, handle: int):
        """
        Para preview de uma câmera
        
        Args:
            handle: Handle do stream retornado por start_preview()
        
        Raises:
            HPNetSDKError: Se falhar ao parar preview
            ValueError: Se handle inválido
        """
        self._check_initialized()
        validate_handle(handle, "preview")
        
        result = self._lib.HPNet_StopRealPlay(handle)
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao parar preview",
                code=error_code,
                handle=handle
            )
        
        # Remover callback do cache
        if handle in self._callbacks:
            del self._callbacks[handle]
        
        logger.info(f"Preview parado: handle={handle}")
    
    # ========================================================================
    # PLAYBACK (Reprodução de Gravações)
    # ========================================================================
    
    def start_playback(
        self,
        device_serial: str,
        channel: int,
        start_time: str,
        end_time: str,
        verification_code: str = "",
        callback: Callable | None = None
    ) -> int:
        """
        Inicia playback (reprodução de gravação) de uma câmera
        
        Args:
            device_serial: Número serial do dispositivo
            channel: Número do canal
            start_time: Tempo de início (formato: "yyyy-MM-dd HH:mm:ss")
            end_time: Tempo de fim (formato: "yyyy-MM-dd HH:mm:ss")
            verification_code: Código de verificação da câmera
            callback: Função callback para receber dados (mesma assinatura do preview)
        
        Returns:
            Handle do playback (inteiro >= 0)
        
        Raises:
            HPNetSDKError: Se falhar ao iniciar playback
            ValueError: Se formato de data/hora inválido
        
        Exemplo:
            >>> handle = client.start_playback(
            ...     "D57728510", 1,
            ...     "2024-01-01 10:00:00",
            ...     "2024-01-01 11:00:00",
            ...     callback=my_callback
            ... )
        """
        self._check_initialized()
        validate_datetime(start_time)
        validate_datetime(end_time)
        
        # Criar callback wrapper
        def callback_wrapper(handle, dtype, subtype, pData, length, pUser):
            try:
                if callback is not None:
                    data = ctypes.string_at(pData, length) if length > 0 else b""
                    callback(handle, dtype, subtype, data, length)
            except Exception as e:
                logger.error(f"Erro no callback de playback (handle={handle}): {e}", exc_info=True)
        
        c_callback = PlayBackCallBack(callback_wrapper)
        
        # Configurar parâmetros
        playback_param = HPNet_PLAYBACK_PARAM()
        playback_param.iChannelNo = channel
        playback_param.pDataCallBack = ctypes.cast(c_callback, ctypes.c_void_p)
        playback_param.szStartTime = start_time.encode('utf-8')
        playback_param.szStopTime = end_time.encode('utf-8')
        playback_param.szSafeKey = verification_code.encode('utf-8')
        
        # Chamar função
        serial_bytes = device_serial.encode('utf-8')
        handle = self._lib.HPNet_StartPlayBack(
            serial_bytes,
            ctypes.byref(playback_param),
            None
        )
        
        if handle < 0:
            error_code = self._get_last_error()
            error_msg = get_error_message(error_code)
            raise HPNetSDKError(
                f"Falha ao iniciar playback: {error_msg}",
                code=error_code,
                serial=device_serial,
                channel=channel
            )
        
        self._callbacks[handle] = c_callback
        
        logger.info(f"Playback iniciado: handle={handle}, período={start_time} até {end_time}")
        return handle
    
    def stop_playback(self, handle: int):
        """
        Para playback de uma câmera
        
        Args:
            handle: Handle do playback
        
        Raises:
            HPNetSDKError: Se falhar ao parar
        """
        self._check_initialized()
        validate_handle(handle, "playback")
        
        result = self._lib.HPNet_StopPlayBack(handle)
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao parar playback",
                code=error_code,
                handle=handle
            )
        
        if handle in self._callbacks:
            del self._callbacks[handle]
        
        logger.info(f"Playback parado: handle={handle}")
    
    def pause_playback(self, handle: int):
        """
        Pausa playback
        
        Args:
            handle: Handle do playback
        
        Raises:
            HPNetSDKError: Se falhar ao pausar
        """
        self._check_initialized()
        validate_handle(handle, "playback")
        
        result = self._lib.HPNet_PlayBackPause(handle)
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao pausar playback",
                code=error_code,
                handle=handle
            )
        
        logger.debug(f"Playback pausado: handle={handle}")
    
    def resume_playback(self, handle: int):
        """
        Resume playback pausado
        
        Args:
            handle: Handle do playback
        
        Raises:
            HPNetSDKError: Se falhar ao resumir
        """
        self._check_initialized()
        validate_handle(handle, "playback")
        
        result = self._lib.HPNet_PlayBackResume(handle)
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao resumir playback",
                code=error_code,
                handle=handle
            )
        
        logger.debug(f"Playback resumido: handle={handle}")
    
    def set_playback_speed(self, handle: int, scale: int):
        """
        Define velocidade de playback
        
        Args:
            handle: Handle do playback
            scale: Velocidade (1=normal, 2=2x, 3=1/2x, 4=4x, 5=1/4x,
                              6=8x, 7=1/8x, 8=16x, 9=1/16x)
                   Use PlaybackSpeed enum para valores pré-definidos
        
        Raises:
            HPNetSDKError: Se falhar ao definir velocidade
            ValueError: Se scale inválido
        
        Exemplo:
            >>> from services.hpnetsdk_complete.hpnet_structs import PlaybackSpeed
            >>> client.set_playback_speed(handle, PlaybackSpeed.SPEED_2X)
        """
        self._check_initialized()
        validate_handle(handle, "playback")
        
        if scale < 1 or scale > 9:
            raise ValueError(f"Scale inválido: {scale}. Deve estar entre 1 e 9")
        
        result = self._lib.HPNet_SetPlayBackScale(handle, scale)
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao definir velocidade de playback",
                code=error_code,
                handle=handle,
                scale=scale
            )
        
        logger.debug(f"Velocidade de playback alterada: handle={handle}, scale={scale}")
    
    # ========================================================================
    # DOWNLOAD (Download de Arquivos)
    # ========================================================================
    
    def start_download(
        self,
        device_serial: str,
        channel: int,
        start_time: str,
        end_time: str,
        save_path: str,
        verification_code: str = "",
        callback: Callable | None = None
    ) -> int:
        """
        Inicia download de arquivo de vídeo
        
        Args:
            device_serial: Número serial do dispositivo
            channel: Número do canal
            start_time: Tempo de início (formato: "yyyy-MM-dd HH:mm:ss")
            end_time: Tempo de fim (formato: "yyyy-MM-dd HH:mm:ss")
            save_path: Caminho completo do arquivo de destino
            verification_code: Código de verificação
            callback: Função callback para progresso/dados
        
        Returns:
            Handle do download
        
        Raises:
            HPNetSDKError: Se falhar ao iniciar download
        
        Exemplo:
            >>> handle = client.start_download(
            ...     "D57728510", 1,
            ...     "2024-01-01 10:00:00",
            ...     "2024-01-01 11:00:00",
            ...     "/tmp/video.mp4"
            ... )
        """
        self._check_initialized()
        validate_datetime(start_time)
        validate_datetime(end_time)
        
        # Criar callback wrapper
        def callback_wrapper(handle, dtype, subtype, pData, length, pUser):
            try:
                if callback is not None:
                    data = ctypes.string_at(pData, length) if length > 0 else b""
                    callback(handle, dtype, subtype, data, length)
            except Exception as e:
                logger.error(f"Erro no callback de download (handle={handle}): {e}", exc_info=True)
        
        c_callback = DownloadCallBack(callback_wrapper)
        
        # Configurar parâmetros
        download_param = HPNet_DOWNLOAD_PARAM()
        download_param.iChannelNo = channel
        download_param.pDataCallBack = ctypes.cast(c_callback, ctypes.c_void_p)
        download_param.szStartTime = start_time.encode('utf-8')
        download_param.szStopTime = end_time.encode('utf-8')
        download_param.szSafeKey = verification_code.encode('utf-8')
        download_param.szSaveFile = save_path.encode('utf-8')
        
        # Chamar função
        serial_bytes = device_serial.encode('utf-8')
        handle = self._lib.HPNet_StartDownloadFile(
            serial_bytes,
            ctypes.byref(download_param),
            None
        )
        
        if handle < 0:
            error_code = self._get_last_error()
            error_msg = get_error_message(error_code)
            raise HPNetSDKError(
                f"Falha ao iniciar download: {error_msg}",
                code=error_code,
                serial=device_serial,
                save_path=save_path
            )
        
        self._callbacks[handle] = c_callback
        
        logger.info(f"Download iniciado: handle={handle}, destino={save_path}")
        return handle
    
    def stop_download(self, handle: int):
        """
        Para download de arquivo
        
        Args:
            handle: Handle do download
        
        Raises:
            HPNetSDKError: Se falhar ao parar
        """
        self._check_initialized()
        validate_handle(handle, "download")
        
        result = self._lib.HPNet_StopDownloadFile(handle)
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao parar download",
                code=error_code,
                handle=handle
            )
        
        if handle in self._callbacks:
            del self._callbacks[handle]
        
        logger.info(f"Download parado: handle={handle}")
    
    # ========================================================================
    # SEARCH (Busca de Arquivos)
    # ========================================================================
    
    def start_search(
        self,
        device_serial: str,
        channel: int,
        start_time: str,
        end_time: str,
        record_type: int = 0,
        callback: Callable | None = None
    ) -> int:
        """
        Inicia busca de arquivos de vídeo
        
        Args:
            device_serial: Número serial do dispositivo
            channel: Número do canal
            start_time: Tempo de início (formato: "yyyy-MM-dd HH:mm:ss")
            end_time: Tempo de fim (formato: "yyyy-MM-dd HH:mm:ss")
            record_type: Tipo de gravação (0=vídeo local)
            callback: Função callback para receber resultados
                     Assinatura: callback(handle: int, dtype: int, subtype: int,
                                        data: bytes, length: int)
                     - dtype=20 (INS_RECORD_FILE): Resultado JSON com arquivo encontrado
                     - dtype=22 (INS_RECORD_SEARCH_FAILED): Falha na busca
        
        Returns:
            Handle da busca
        
        Raises:
            HPNetSDKError: Se falhar ao iniciar busca
        
        Exemplo:
            >>> def on_result(handle, dtype, subtype, data, length):
            ...     if dtype == 20:  # INS_RECORD_FILE
            ...         result = json.loads(data.decode('utf-8'))
            ...         print(f"Arquivo: {result}")
            >>> 
            >>> handle = client.start_search(
            ...     "D57728510", 1,
            ...     "2024-01-01 00:00:00",
            ...     "2024-01-01 23:59:59",
            ...     callback=on_result
            ... )
        """
        self._check_initialized()
        validate_datetime(start_time)
        validate_datetime(end_time)
        
        # Criar callback wrapper (SearchFileCallBack tem assinatura diferente - sem iSubType)
        def callback_wrapper(handle, dtype, pData, length, pUser):
            try:
                if callback is not None:
                    data = ctypes.string_at(pData, length) if length > 0 else b""
                    # Passar 0 como subtype para manter assinatura consistente
                    callback(handle, dtype, 0, data, length)
            except Exception as e:
                logger.error(f"Erro no callback de search (handle={handle}): {e}", exc_info=True)
        
        c_callback = SearchFileCallBack(callback_wrapper)
        
        # Configurar parâmetros
        search_param = HPNet_SEARCH_PARAM()
        search_param.iChannelNo = channel
        search_param.szStartTime = start_time.encode('utf-8')
        search_param.szStopTime = end_time.encode('utf-8')
        search_param.iRecordType = record_type
        search_param.pCallBack = ctypes.cast(c_callback, ctypes.c_void_p)
        
        # Chamar função
        serial_bytes = device_serial.encode('utf-8')
        handle = self._lib.HPNet_StartSearchFile(
            serial_bytes,
            ctypes.byref(search_param),
            None
        )
        
        if handle < 0:
            error_code = self._get_last_error()
            error_msg = get_error_message(error_code)
            raise HPNetSDKError(
                f"Falha ao iniciar busca: {error_msg}",
                code=error_code,
                serial=device_serial
            )
        
        self._callbacks[handle] = c_callback
        
        logger.info(f"Busca iniciada: handle={handle}, período={start_time} até {end_time}")
        return handle
    
    def stop_search(self, handle: int):
        """
        Para busca de arquivos
        
        Args:
            handle: Handle da busca
        
        Raises:
            HPNetSDKError: Se falhar ao parar
        """
        self._check_initialized()
        validate_handle(handle, "search")
        
        result = self._lib.HPNet_StopSearchFile(handle)
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao parar busca",
                code=error_code,
                handle=handle
            )
        
        if handle in self._callbacks:
            del self._callbacks[handle]
        
        logger.info(f"Busca parada: handle={handle}")
    
    # ========================================================================
    # VOICETALK (Comunicação Bidirecional)
    # ========================================================================
    
    def start_voicetalk(
        self,
        device_serial: str,
        channel: int,
        callback: Callable | None = None
    ) -> tuple[int, int]:
        """
        Inicia VoiceTalk (comunicação de áudio bidirecional)
        
        Args:
            device_serial: Número serial do dispositivo
            channel: Número do canal
            callback: Função callback para receber áudio da câmera
        
        Returns:
            Tupla (handle, stream_data_type)
            - handle: Handle do VoiceTalk
            - stream_data_type: Tipo de dados do stream de áudio
        
        Raises:
            HPNetSDKError: Se falhar ao iniciar VoiceTalk
        
        Exemplo:
            >>> def on_audio(handle, dtype, subtype, data, length):
            ...     # Processar áudio recebido da câmera
            ...     pass
            >>> 
            >>> handle, stream_type = client.start_voicetalk(
            ...     "D57728510", 1, callback=on_audio
            ... )
            >>> # Enviar áudio para câmera
            >>> audio_data = b"..."  # PCM, Opus, etc
            >>> client.send_voicetalk_data(handle, audio_data)
        """
        self._check_initialized()
        
        # Criar callback wrapper
        def callback_wrapper(handle, dtype, subtype, pData, length, pUser):
            try:
                if callback is not None:
                    data = ctypes.string_at(pData, length) if length > 0 else b""
                    callback(handle, dtype, subtype, data, length)
            except Exception as e:
                logger.error(f"Erro no callback de voicetalk (handle={handle}): {e}", exc_info=True)
        
        c_callback = VoiceTalkStreamTransportCallBack(callback_wrapper)
        
        # Configurar parâmetros
        voicetalk_param = HPNet_VOICETALK_STREAMTRANS_PARAM()
        voicetalk_param.iChannelNo = channel
        voicetalk_param.pDataCallBack = ctypes.cast(c_callback, ctypes.c_void_p)
        
        # Variável para receber stream_data_type (out parameter)
        stream_data_type = ctypes.c_int()
        
        # Chamar função
        serial_bytes = device_serial.encode('utf-8')
        handle = self._lib.HPNet_StartVoiceTalkStreamTransport(
            serial_bytes,
            ctypes.byref(voicetalk_param),
            None,
            ctypes.byref(stream_data_type)
        )
        
        if handle < 0:
            error_code = self._get_last_error()
            error_msg = get_error_message(error_code)
            raise HPNetSDKError(
                f"Falha ao iniciar VoiceTalk: {error_msg}",
                code=error_code,
                serial=device_serial
            )
        
        self._callbacks[handle] = c_callback
        
        logger.info(f"VoiceTalk iniciado: handle={handle}, stream_type={stream_data_type.value}")
        return (handle, stream_data_type.value)
    
    def send_voicetalk_data(self, handle: int, data: bytes):
        """
        Envia dados de áudio para a câmera via VoiceTalk
        
        Args:
            handle: Handle do VoiceTalk
            data: Dados de áudio em bytes (formato depende do codec negociado)
        
        Raises:
            HPNetSDKError: Se falhar ao enviar dados
        """
        self._check_initialized()
        validate_handle(handle, "voicetalk")
        
        if not isinstance(data, bytes):
            raise ValueError("Data deve ser bytes")
        
        # Converter bytes para ponteiro
        data_ptr = ctypes.cast(data, ctypes.c_void_p)
        data_size = len(data)
        
        result = self._lib.HPNet_SendVoiceTalkStreamData(handle, data_ptr, data_size)
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao enviar dados de VoiceTalk",
                code=error_code,
                handle=handle,
                data_size=data_size
            )
        
        logger.debug(f"Dados de VoiceTalk enviados: handle={handle}, tamanho={data_size}")
    
    def stop_voicetalk(self, handle: int):
        """
        Para VoiceTalk
        
        Args:
            handle: Handle do VoiceTalk
        
        Raises:
            HPNetSDKError: Se falhar ao parar
        """
        self._check_initialized()
        validate_handle(handle, "voicetalk")
        
        result = self._lib.HPNet_StopVoiceTalkStreamTransport(handle)
        
        if not result:
            error_code = self._get_last_error()
            raise HPNetSDKError(
                "Falha ao parar VoiceTalk",
                code=error_code,
                handle=handle
            )
        
        if handle in self._callbacks:
            del self._callbacks[handle]
        
        logger.info(f"VoiceTalk parado: handle={handle}")
    
    # ========================================================================
    # FINALIZAÇÃO
    # ========================================================================
    
    def cleanup(self):
        """
        Finaliza o SDK e libera recursos
        
        IMPORTANTE: Deve ser chamado antes de encerrar a aplicação
        para garantir liberação adequada de recursos.
        """
        if self._initialized:
            result = self._lib.HPNet_Fini()
            if result:
                logger.info("HPNetSDK finalizado com sucesso")
            else:
                logger.warning("Falha ao finalizar HPNetSDK")
            
            self._initialized = False
            self._callbacks.clear()
    
    def __del__(self):
        """Destrutor - garante cleanup automático"""
        try:
            self.cleanup()
        except Exception as e:
            logger.error(f"Erro ao finalizar HPNetClient: {e}")
    
    def __enter__(self):
        """Suporte a context manager (with statement)"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Suporte a context manager - garante cleanup"""
        self.cleanup()
        return False


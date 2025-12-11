"""
Bindings CTTypes Puros para HPNetSDK

Este módulo fornece mapeamento 1:1 das funções C da biblioteca HPNetSDK
para Python usando ctypes. Não contém lógica de negócio - apenas bindings.

IMPORTANTE: Este módulo é de baixo nível. Use hpnet_sdk.py para uma API Pythônica.
"""

import ctypes
import os
from typing import Any

from .hpnet_structs import (
    HPNet_PLATFORM_ADDR,
    HPNet_AK_AUTH,
    HPNet_LOG_CONFIG,
    HPNet_PREVIEW_PARAM,
    HPNet_PLAYBACK_PARAM,
    HPNet_DOWNLOAD_PARAM,
    HPNet_SEARCH_PARAM,
    HPNet_VOICETALK_STREAMTRANS_PARAM,
)


# ============================================================================
# DEFINIÇÃO DE CALLBACKS (CFUNCTYPE)
# ============================================================================

# PreviewCallBack: void (*)(int handle, int type, int subtype, char* data, int len, void* user)
PreviewCallBack = ctypes.CFUNCTYPE(
    None,  # retorno void
    ctypes.c_int,  # iRealPlayHandle
    ctypes.c_int,  # iType
    ctypes.c_int,  # iSubType
    ctypes.POINTER(ctypes.c_char),  # pData
    ctypes.c_int,  # iLen
    ctypes.c_void_p  # pUser
)

# PlayBackCallBack: mesma assinatura do PreviewCallBack
PlayBackCallBack = ctypes.CFUNCTYPE(
    None,
    ctypes.c_int,  # iPlayBackHandle
    ctypes.c_int,  # iType
    ctypes.c_int,  # iSubType
    ctypes.POINTER(ctypes.c_char),  # pData
    ctypes.c_int,  # iLen
    ctypes.c_void_p  # pUser
)

# DownloadCallBack: mesma assinatura
DownloadCallBack = ctypes.CFUNCTYPE(
    None,
    ctypes.c_int,  # iDownloadHandle
    ctypes.c_int,  # iType
    ctypes.c_int,  # iSubType
    ctypes.POINTER(ctypes.c_char),  # pData
    ctypes.c_int,  # iLen
    ctypes.c_void_p  # pUser
)

# SearchFileCallBack: sem iSubType
SearchFileCallBack = ctypes.CFUNCTYPE(
    None,
    ctypes.c_int,  # iSearchHandle
    ctypes.c_int,  # iType
    ctypes.POINTER(ctypes.c_char),  # pData
    ctypes.c_int,  # iLen
    ctypes.c_void_p  # pUser
)

# VoiceTalkMessageCallBack: sem pData e iLen
VoiceTalkMessageCallBack = ctypes.CFUNCTYPE(
    None,
    ctypes.c_int,  # iVoiceTalkHandle
    ctypes.c_int,  # iSubType
    ctypes.c_void_p  # pUser
)

# VoiceTalkStreamTransportCallBack: assinatura completa
VoiceTalkStreamTransportCallBack = ctypes.CFUNCTYPE(
    None,
    ctypes.c_int,  # iVoiceTalkHandle
    ctypes.c_int,  # iType
    ctypes.c_int,  # iSubType
    ctypes.POINTER(ctypes.c_char),  # pData
    ctypes.c_int,  # iLen
    ctypes.c_void_p  # pUser
)


# ============================================================================
# CARREGAMENTO DA BIBLIOTECA
# ============================================================================

class HPNetSDKLib:
    """
    Wrapper para a biblioteca compartilhada libHPNetSDK.so
    
    Carrega a biblioteca e configura os argtypes/restype de todas as funções.
    Suporta override do caminho via variável de ambiente HPNETSDK_PATH.
    """
    
    def __init__(self, lib_path: str | None = None):
        """
        Carrega a biblioteca libHPNetSDK.so
        
        Args:
            lib_path: Caminho customizado para libHPNetSDK.so.
                     Se None, usa HPNETSDK_PATH ou caminho padrão.
        
        Raises:
            OSError: Se a biblioteca não puder ser carregada
            FileNotFoundError: Se a biblioteca não for encontrada
        """
        # Determinar caminho da biblioteca
        if lib_path is None:
            lib_path = os.environ.get("HPNETSDK_PATH")
        
        if lib_path is None:
            # Caminho padrão relativo ao projeto
            lib_path = os.path.join(
                os.path.dirname(__file__),
                "../../HPNetSDK_Linux_V1.3.0.3Build20230710/lib/libHPNetSDK.so"
            )
            lib_path = os.path.abspath(lib_path)
        
        if not os.path.exists(lib_path):
            raise FileNotFoundError(
                f"Biblioteca HPNetSDK não encontrada: {lib_path}\n"
                f"Configure a variável de ambiente HPNETSDK_PATH ou "
                f"certifique-se que a biblioteca está em {lib_path}"
            )
        
        # Carregar biblioteca
        try:
            self._lib = ctypes.CDLL(lib_path)
        except OSError as e:
            raise OSError(
                f"Erro ao carregar biblioteca {lib_path}: {e}\n"
                f"Verifique dependências com: ldd {lib_path}"
            ) from e
        
        # Configurar assinaturas das funções
        self._setup_function_signatures()
    
    def _setup_function_signatures(self):
        """Configura argtypes e restype de todas as funções da API"""
        
        # ====================================================================
        # FUNÇÕES BÁSICAS (Init, Config, Error)
        # ====================================================================
        
        # bool HPNet_Init(const char* szAK, const char* szSK)
        self._lib.HPNet_Init.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
        self._lib.HPNet_Init.restype = ctypes.c_bool
        
        # bool HPNet_Fini()
        self._lib.HPNet_Fini.argtypes = []
        self._lib.HPNet_Fini.restype = ctypes.c_bool
        
        # bool HPNet_SetLocalConfig(HPNet_LOCAL_CFG_TYPE enumType, void* const pInBuf)
        self._lib.HPNet_SetLocalConfig.argtypes = [ctypes.c_int, ctypes.c_void_p]
        self._lib.HPNet_SetLocalConfig.restype = ctypes.c_bool
        
        # bool HPNet_GetLocalConfig(void** pOutBuf, HPNet_LOCAL_CFG_TYPE enumType)
        self._lib.HPNet_GetLocalConfig.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_int]
        self._lib.HPNet_GetLocalConfig.restype = ctypes.c_bool
        
        # int HPNet_GetLastError()
        self._lib.HPNet_GetLastError.argtypes = []
        self._lib.HPNet_GetLastError.restype = ctypes.c_int
        
        # void HPNet_FreeBuf(void* pBuf)
        self._lib.HPNet_FreeBuf.argtypes = [ctypes.c_void_p]
        self._lib.HPNet_FreeBuf.restype = None
        
        # void HPNet_GetSDKVersion(char szSDKVersion[32])
        self._lib.HPNet_GetSDKVersion.argtypes = [ctypes.c_char_p]
        self._lib.HPNet_GetSDKVersion.restype = None
        
        # ====================================================================
        # PREVIEW (Live View)
        # ====================================================================
        
        # int HPNet_StartRealPlay(const char* szDevSerial, const int iChannelNo,
        #                         HPNet_PREVIEW_PARAM* const pPreviewParam, void* pUser)
        self._lib.HPNet_StartRealPlay.argtypes = [
            ctypes.c_char_p,  # szDevSerial
            ctypes.c_int,  # iChannelNo
            ctypes.POINTER(HPNet_PREVIEW_PARAM),  # pPreviewParam
            ctypes.c_void_p  # pUser
        ]
        self._lib.HPNet_StartRealPlay.restype = ctypes.c_int
        
        # bool HPNet_StopRealPlay(const int iRealPlayHandle)
        self._lib.HPNet_StopRealPlay.argtypes = [ctypes.c_int]
        self._lib.HPNet_StopRealPlay.restype = ctypes.c_bool
        
        # ====================================================================
        # PLAYBACK (Reprodução de Gravações)
        # ====================================================================
        
        # int HPNet_StartPlayBack(const char* szDevSerial,
        #                         HPNet_PLAYBACK_PARAM* const pPlayBackParam, void* pUser)
        self._lib.HPNet_StartPlayBack.argtypes = [
            ctypes.c_char_p,  # szDevSerial
            ctypes.POINTER(HPNet_PLAYBACK_PARAM),  # pPlayBackParam
            ctypes.c_void_p  # pUser
        ]
        self._lib.HPNet_StartPlayBack.restype = ctypes.c_int
        
        # bool HPNet_StopPlayBack(const int iPlayBackHandle)
        self._lib.HPNet_StopPlayBack.argtypes = [ctypes.c_int]
        self._lib.HPNet_StopPlayBack.restype = ctypes.c_bool
        
        # bool HPNet_PlayBackPause(const int iPlayBackHandle)
        self._lib.HPNet_PlayBackPause.argtypes = [ctypes.c_int]
        self._lib.HPNet_PlayBackPause.restype = ctypes.c_bool
        
        # bool HPNet_PlayBackResume(const int iPlayBackHandle)
        self._lib.HPNet_PlayBackResume.argtypes = [ctypes.c_int]
        self._lib.HPNet_PlayBackResume.restype = ctypes.c_bool
        
        # bool HPNet_SetPlayBackScale(const int iPlayBackHandle, int iScale)
        self._lib.HPNet_SetPlayBackScale.argtypes = [ctypes.c_int, ctypes.c_int]
        self._lib.HPNet_SetPlayBackScale.restype = ctypes.c_bool
        
        # ====================================================================
        # DOWNLOAD (Download de Arquivos de Vídeo)
        # ====================================================================
        
        # int HPNet_StartDownloadFile(const char* szDevSerial,
        #                             HPNet_DOWNLOAD_PARAM* const pDownloadParam, void* pUser)
        self._lib.HPNet_StartDownloadFile.argtypes = [
            ctypes.c_char_p,  # szDevSerial
            ctypes.POINTER(HPNet_DOWNLOAD_PARAM),  # pDownloadParam
            ctypes.c_void_p  # pUser
        ]
        self._lib.HPNet_StartDownloadFile.restype = ctypes.c_int
        
        # bool HPNet_StopDownloadFile(const int iDownloadHandle)
        self._lib.HPNet_StopDownloadFile.argtypes = [ctypes.c_int]
        self._lib.HPNet_StopDownloadFile.restype = ctypes.c_bool
        
        # ====================================================================
        # SEARCH (Busca de Arquivos de Vídeo)
        # ====================================================================
        
        # int HPNet_StartSearchFile(const char* szDevSerial,
        #                           HPNet_SEARCH_PARAM* const pSearchParam, void* pUser)
        self._lib.HPNet_StartSearchFile.argtypes = [
            ctypes.c_char_p,  # szDevSerial
            ctypes.POINTER(HPNet_SEARCH_PARAM),  # pSearchParam
            ctypes.c_void_p  # pUser
        ]
        self._lib.HPNet_StartSearchFile.restype = ctypes.c_int
        
        # bool HPNet_StopSearchFile(const int iSearchHandle)
        self._lib.HPNet_StopSearchFile.argtypes = [ctypes.c_int]
        self._lib.HPNet_StopSearchFile.restype = ctypes.c_bool
        
        # ====================================================================
        # VOICETALK (Comunicação Bidirecional)
        # ====================================================================
        
        # int HPNet_StartVoiceTalkStreamTransport(const char* szDevSerial,
        #                                         HPNet_VOICETALK_STREAMTRANS_PARAM* const pVoiceTalkParam,
        #                                         void* pUser, int* pStreamDataType)
        self._lib.HPNet_StartVoiceTalkStreamTransport.argtypes = [
            ctypes.c_char_p,  # szDevSerial
            ctypes.POINTER(HPNet_VOICETALK_STREAMTRANS_PARAM),  # pVoiceTalkParam
            ctypes.c_void_p,  # pUser
            ctypes.POINTER(ctypes.c_int)  # pStreamDataType (out)
        ]
        self._lib.HPNet_StartVoiceTalkStreamTransport.restype = ctypes.c_int
        
        # bool HPNet_StopVoiceTalkStreamTransport(const int iVoiceTalkHandle)
        self._lib.HPNet_StopVoiceTalkStreamTransport.argtypes = [ctypes.c_int]
        self._lib.HPNet_StopVoiceTalkStreamTransport.restype = ctypes.c_bool
        
        # bool HPNet_SendVoiceTalkStreamData(const int iVoiceTalkHandle,
        #                                    void* pDataBuf, unsigned int iDataSize)
        self._lib.HPNet_SendVoiceTalkStreamData.argtypes = [
            ctypes.c_int,  # iVoiceTalkHandle
            ctypes.c_void_p,  # pDataBuf
            ctypes.c_uint  # iDataSize
        ]
        self._lib.HPNet_SendVoiceTalkStreamData.restype = ctypes.c_bool
    
    def __getattr__(self, name: str) -> Any:
        """
        Permite acesso direto às funções da biblioteca
        
        Exemplo:
            lib = HPNetSDKLib()
            lib.HPNet_Init(ak, sk)
        """
        return getattr(self._lib, name)


# ============================================================================
# INSTÂNCIA GLOBAL (singleton pattern - opcional)
# ============================================================================

_lib_instance: HPNetSDKLib | None = None


def get_lib(lib_path: str | None = None) -> HPNetSDKLib:
    """
    Retorna instância singleton da biblioteca HPNetSDK
    
    Args:
        lib_path: Caminho customizado (apenas na primeira chamada)
    
    Returns:
        Instância de HPNetSDKLib
    """
    global _lib_instance
    
    if _lib_instance is None:
        _lib_instance = HPNetSDKLib(lib_path)
    
    return _lib_instance


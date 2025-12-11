"""
Wrapper Python Completo para HPNetSDK

Este módulo fornece uma interface Pythônica completa para o Hik-Partner Pro Network SDK,
permitindo streaming ao vivo, playback, download, busca de arquivos e comunicação bidirecional
com câmeras IP Hikvision através da nuvem.

Exemplo básico:
    >>> from services.hpnetsdk_complete import HPNetClient
    >>> client = HPNetClient(ak="YOUR_AK", sk="YOUR_SK")
    >>> handle = client.start_preview("D57728510", 1, callback=my_callback)
    >>> # ... processar stream ...
    >>> client.stop_preview(handle)
"""

from .hpnet_sdk import HPNetClient, HPNetSDKError

__version__ = "1.0.0"
__all__ = ["HPNetClient", "HPNetSDKError"]


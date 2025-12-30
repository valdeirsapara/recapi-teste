from rest_framework import serializers
from .models import Camera
from straming.utils import get_hls_url


class CameraSerializer(serializers.ModelSerializer):
    streaming_url = serializers.SerializerMethodField()
    streaming_status = serializers.SerializerMethodField()
    
    class Meta:
        model = Camera
        fields = '__all__'
    
    def get_streaming_url(self, obj):
        """
        Retorna a URL do streaming HLS da câmera.
        Usa o stream_id do StreamStatus se disponível, caso contrário usa o padrão.
        """
        # Tentar obter stream_id do StreamStatus se existir
        try:
            if hasattr(obj, 'stream_status') and obj.stream_status.stream_id:
                stream_id = obj.stream_status.stream_id
            else:
                # Fallback: usar canal padrão 1
                channel = 1
                stream_id = f"{obj.serial}_{channel}"
        except Exception:
            # Se houver erro, usar padrão
            channel = 1
            stream_id = f"{obj.serial}_{channel}"
        
        # Usar função get_hls_url para retornar URL do nginx ou Django
        return get_hls_url(stream_id)
    
    def get_streaming_status(self, obj):
        """
        Retorna o status do streaming da câmera.
        """
        try:
            # Usar hasattr para verificar se o relacionamento existe
            if hasattr(obj, 'stream_status'):
                stream_status = obj.stream_status
                return {
                    'status': stream_status.status,
                    'ultima_verificacao': stream_status.ultima_verificacao.isoformat() if stream_status.ultima_verificacao else None,
                    'iniciado_em': stream_status.iniciado_em.isoformat() if stream_status.iniciado_em else None,
                }
        except Exception:
            pass
        
        return {
            'status': 'parado',
            'ultima_verificacao': None,
            'iniciado_em': None,
        }
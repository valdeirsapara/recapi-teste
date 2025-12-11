from django.db import models
from django.conf import settings
import os

from contrib.models import AuditoriaMixin

# Create your models here.
class Camera(AuditoriaMixin):
    class Meta:
        verbose_name = 'Camera'
        verbose_name_plural = 'Cameras'

    uuid = models.CharField(max_length=255, null=True, blank=True)
    cliente = models.ForeignKey("clientes.Cliente", on_delete=models.CASCADE, related_name='cameras')
    serial = models.CharField(max_length=255)
    nome = models.CharField(max_length=255)
    modelo = models.CharField(max_length=255, null=True, blank=True)
    status = models.BooleanField(default=True)
    verification_code = models.CharField(
        max_length=64, 
        default='sdk123456',
        help_text='Código de verificação da câmera para streaming'
    )
    custom_fields = models.JSONField(null=True, blank=True)

    def __str__(self):
        return f"{self.nome} ({self.serial})"


class CameraStream(models.Model):
    """
    Modelo para gerenciar streams HLS das câmeras
    """
    class Status(models.TextChoices):
        STARTING = 'starting', 'Iniciando'
        ACTIVE = 'active', 'Ativo'
        STOPPING = 'stopping', 'Parando'
        STOPPED = 'stopped', 'Parado'
        ERROR = 'error', 'Erro'
    
    camera = models.OneToOneField(
        Camera, 
        on_delete=models.CASCADE, 
        related_name='stream',
        help_text='Câmera associada ao stream'
    )
    channel = models.IntegerField(
        default=1,
        help_text='Número do canal da câmera'
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.STOPPED,
        help_text='Status atual do stream'
    )
    process_id = models.IntegerField(
        null=True,
        blank=True,
        help_text='PID do processo de streaming'
    )
    stream_path = models.CharField(
        max_length=500,
        blank=True,
        help_text='Caminho relativo para os arquivos HLS'
    )
    playlist_url = models.CharField(
        max_length=500,
        blank=True,
        help_text='URL da playlist HLS'
    )
    
    # Estatísticas
    frames_processed = models.IntegerField(
        default=0,
        help_text='Total de frames processados'
    )
    segments_generated = models.IntegerField(
        default=0,
        help_text='Total de segmentos gerados'
    )
    
    # Timestamps
    started_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Quando o stream foi iniciado'
    )
    stopped_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Quando o stream foi parado'
    )
    last_activity = models.DateTimeField(
        auto_now=True,
        help_text='Última atividade no stream'
    )
    
    # Erro
    error_message = models.TextField(
        blank=True,
        help_text='Mensagem de erro se houver'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Camera Stream'
        verbose_name_plural = 'Camera Streams'
        ordering = ['-last_activity']
    
    def __str__(self):
        return f"Stream {self.camera.nome} - {self.get_status_display()}"
    
    def get_stream_directory(self):
        """Retorna o diretório onde os arquivos HLS são salvos"""
        return os.path.join(settings.MEDIA_ROOT, 'hls', f'camera_{self.camera.id}')
    
    def get_playlist_path(self):
        """Retorna o caminho completo da playlist"""
        return os.path.join(self.get_stream_directory(), 'playlist.m3u8')
    
    def get_playlist_url(self):
        """Retorna a URL pública da playlist"""
        return f"{settings.MEDIA_URL}hls/camera_{self.camera.id}/playlist.m3u8"
    
    def ensure_directory_exists(self):
        """Cria o diretório do stream se não existir"""
        directory = self.get_stream_directory()
        os.makedirs(directory, exist_ok=True)
        return directory
    
    def cleanup_files(self):
        """Remove todos os arquivos HLS do stream"""
        import shutil
        directory = self.get_stream_directory()
        if os.path.exists(directory):
            try:
                shutil.rmtree(directory)
                logger.info(f"Stream {self.camera.id}: Diretório limpo: {directory}")
            except Exception as e:
                logger.error(f"Stream {self.camera.id}: Erro ao limpar diretório: {e}")
    
    def is_active(self):
        """Verifica se o stream está ativo"""
        return self.status in [self.Status.STARTING, self.Status.ACTIVE]


import logging
logger = logging.getLogger(__name__)

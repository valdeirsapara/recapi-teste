from django.db import models
from django.utils import timezone
from contrib.models import AuditoriaMixin


class StreamStatus(AuditoriaMixin):
    """
    Modelo para gerenciar o status dos streamings de câmeras.
    Mantém controle de quais câmeras estão com streaming ativo.
    """
    
    class StatusChoices(models.TextChoices):
        RODANDO = 'rodando', 'Rodando'
        PARADO = 'parado', 'Parado'
        ERRO = 'erro', 'Erro'
        INICIANDO = 'iniciando', 'Iniciando'
    
    camera = models.OneToOneField(
        'cameras.Camera',
        on_delete=models.CASCADE,
        related_name='stream_status',
        verbose_name='Câmera'
    )
    
    status = models.CharField(
        max_length=20,
        choices=StatusChoices.choices,
        default=StatusChoices.PARADO,
        verbose_name='Status'
    )
    
    ultima_verificacao = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Última Verificação'
    )
    
    ultimo_erro = models.TextField(
        null=True,
        blank=True,
        verbose_name='Último Erro'
    )
    
    process_id = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='ID do Processo FFmpeg'
    )
    
    stream_id = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name='ID do Stream',
        help_text='ID único do stream (ex: GC6830377_1)'
    )
    
    iniciado_em = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Iniciado em'
    )
    
    class Meta:
        verbose_name = 'Status de Streaming'
        verbose_name_plural = 'Status de Streamings'
        db_table = 'stream_status'
    
    def __str__(self):
        return f"{self.camera.nome} - {self.get_status_display()}"
    
    def iniciar(self):
        """Marca o streaming como iniciando"""
        self.status = self.StatusChoices.INICIANDO
        self.ultima_verificacao = timezone.now()
        self.ultimo_erro = None
        self.save()
    
    def marcar_rodando(self, stream_id=None, process_id=None):
        """Marca o streaming como rodando"""
        self.status = self.StatusChoices.RODANDO
        self.ultima_verificacao = timezone.now()
        self.ultimo_erro = None
        if stream_id:
            self.stream_id = stream_id
        if process_id:
            self.process_id = process_id
        if not self.iniciado_em:
            self.iniciado_em = timezone.now()
        self.save()
    
    def parar(self):
        """Marca o streaming como parado"""
        self.status = self.StatusChoices.PARADO
        self.ultima_verificacao = timezone.now()
        self.process_id = None
        self.stream_id = None
        self.iniciado_em = None
        self.save()
    
    def marcar_erro(self, erro):
        """Marca o streaming com erro"""
        self.status = self.StatusChoices.ERRO
        self.ultima_verificacao = timezone.now()
        self.ultimo_erro = str(erro)
        self.save()
    
    def verificar_status(self):
        """Atualiza a última verificação"""
        self.ultima_verificacao = timezone.now()
        self.save(update_fields=['ultima_verificacao'])


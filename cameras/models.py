from django.db import models
from django.conf import settings
import os

from contrib.models import AuditoriaMixin

# Create your models here.
class Camera(AuditoriaMixin):
    class Meta:
        verbose_name = 'Camera'
        verbose_name_plural = 'Cameras'

    slug = models.CharField(max_length=255, null=True, blank=True, verbose_name='Slug')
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


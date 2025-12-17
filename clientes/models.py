from django.db import models

from contrib.models import AuditoriaMixin
from contrib.models import ServiceProvider
# Create your models here.
class Cliente(AuditoriaMixin):
    class Meta:
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'

    slug = models.CharField(max_length=36, null=True, blank=True, verbose_name='Slug')
    service_provider = models.CharField(max_length=255, choices=ServiceProvider.get_choices(), default=ServiceProvider.HIKVISION)
    nome = models.CharField(max_length=255)

    custom_fields = models.JSONField(null=True, blank=True)

    def __str__(self):
        return self.nome
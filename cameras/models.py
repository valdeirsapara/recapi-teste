from django.db import models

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
    modelo = models.CharField(max_length=255, null=True, blank=True  )
    status = models.BooleanField(default=True)

    custom_fields = models.JSONField(null=True, blank=True)



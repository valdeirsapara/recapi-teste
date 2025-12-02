from django.db import models

from contrib.models import AuditoriaMixin

# Create your models here.
class Localidade(AuditoriaMixin):
    class Meta:
        verbose_name = 'Localidade'
        verbose_name_plural = 'Localidades'
        ordering = ['siteName']

    uuid = models.CharField(primary_key=True, max_length=36)
    installerFirstName = models.CharField(max_length=255)
    installerLastName = models.CharField(max_length=255)
    installerId = models.CharField(max_length=36)
    siteName = models.CharField(max_length=255)
    siteCity = models.CharField(max_length=255, blank=True)
    siteState = models.CharField(max_length=255, blank=True)
    siteStreet = models.CharField(max_length=255, blank=True)
    siteDeliveryStatus = models.IntegerField(default=0)
    timeSync = models.BooleanField(default=False)
    timeZone = models.CharField(max_length=10)
    cloudEnable = models.BooleanField(default=False)
    location = models.CharField(max_length=255, blank=True)
    sharedInfo_shareType = models.IntegerField(default=0)

    def __str__(self):
        return self.siteName
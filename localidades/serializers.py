from rest_framework import serializers
from .models import Localidade

class LocalidadeSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source='uuid', required=False)
    
    class Meta:
        model = Localidade
        fields = ['id', 'installerFirstName', 'installerLastName', 'installerId', 'siteName', 'siteCity', 'siteState', 'siteStreet', 'siteDeliveryStatus', 'timeSync', 'timeZone', 'cloudEnable', 'location', 'sharedInfo_shareType']
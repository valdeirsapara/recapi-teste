from django.shortcuts import render
from rest_framework.views import APIView, Response
from constance import config

from contrib.services.hikvision import HikvisionService

class DebugView(APIView):
    def get(self, request, *args, **kwargs):
        hikvision_service = HikvisionService()
        return Response({
            'access_token': hikvision_service.access_token,
            'expires_in': hikvision_service.expires_in,
            'area_domain': hikvision_service.area_domain
        })
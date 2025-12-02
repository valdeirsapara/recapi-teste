from django.shortcuts import render
from rest_framework.views import APIView, Response
from constance import config

from services.hikvision.api import HikvisionService

class DebugView(APIView):
    def get(self, request, *args, **kwargs):
        hikvision_service = HikvisionService()
        locations = hikvision_service.get_locations(page=1, page_size=10, search="")
        return Response(locations.json())
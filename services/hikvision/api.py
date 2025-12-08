import requests
from http import HTTPStatus
from functools import cache
from django.conf import settings


@cache
class HikvisionService:
    token = ''
    def __init__(self, base_url: str = None,
     app_key: str = None,
     secret_key: str = None,
     timeout: int = 10
     ):
        self.base_url = base_url or settings.HIKVISION_BASE_URL
        self.headers = {"Content-Type": "application/json"}
        if self.token == '':
            self.get_token(app_key or settings.HIKVISION_APP_KEY, secret_key or settings.HIKVISION_SECRET_KEY)

    def get_token(self, app_key: str, secret_key: str):
        url = f"{self.base_url}/api/hpcgw/v1/token/get"
        
        data = {
            "appKey": app_key,
            "secretKey": secret_key
        }   
        response = requests.post(url, headers=self.headers, json=data)
        self.token = response.json()['data']["accessToken"]
        self.headers["Authorization"] = f"Bearer {self.token}"
        self.area_domain = response.json()['data']["areaDomain"]


    def fetch(self, url: str, method: str = 'GET', data: dict = None):

        response = requests.request(method, url, headers=self.headers, json=data)
        if response.status_code == HTTPStatus.UNAUTHORIZED:
            self.get_token(settings.HIKVISION_APP_KEY, settings.HIKVISION_SECRET_KEY)
            response = requests.request(method, url, headers=self.headers, json=data)
        if response.status_code == HTTPStatus.OK:
            return response.json()
        else:
            raise Exception(response.json()['message'])
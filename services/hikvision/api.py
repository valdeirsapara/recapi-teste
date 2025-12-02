import requests
from functools import cache
from constance import config as constance_configs


@cache
class HikvisionService:
    def __init__(self, base_url: str = constance_configs.HIK_BASE_URL,
     app_key: str = constance_configs.APP_KEY,
     secret_key: str = constance_configs.SECRET_KEY,
     timeout: int = 10
     ):
        self.base_url = base_url
        self.headers = {"Content-Type": "application/json"}
        response_token = self.get_token(app_key, secret_key)
        self.access_token = response_token["access_token"]
        self.expires_in = response_token["expires_in"]
        self.area_domain = response_token["area_domain"]

        self.headers["Authorization"] = f"Bearer {self.access_token}"

    def get_token(self, app_key: str, secret_key: str):
        url = f"{self.base_url}/api/hpcgw/v1/token/get"
        
        data = {
            "appKey": app_key,
            "secretKey": secret_key
        }

        response = requests.post(url, headers=self.headers, json=data)
        response.raise_for_status()
        print("response.json()", response.json())
        return {
            "access_token": response.json()['data']["accessToken"],
            "expires_in": response.json()['data']["expireTime"],
            "area_domain": response.json()['data']["areaDomain"]
        }

    def get_locations(self, page: int = None, page_size: int = None, search: str = None):
        url = f"{self.area_domain}/api/hpcgw/v1/site/search"
        payload = {}

        if page:
            payload["page"] = page
        if page_size:
            payload["pageSize"] = page_size
        if search:
            payload["search"] = search

        response = requests.post(url, headers=self.headers, json=payload)
        response.raise_for_status()
        return response
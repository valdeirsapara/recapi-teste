import requests
from functools import cache
from constance import config as constance_configs


@cache
class HikvisionService:
    def __init__(self, base_url: str = None,
     app_key: str = None,
     secret_key: str = None,
     timeout: int = 10
     ):
        self.base_url = base_url or constance_configs.HIK_BASE_URL
        self.headers = {"Content-Type": "application/json"}
        response_token = self.get_token(app_key or constance_configs.APP_KEY, secret_key or constance_configs.SECRET_KEY)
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
        if response.status_code == 200:
            return {
                "access_token": response.json()['data']["accessToken"],
                "expires_in": response.json()['data']["expireTime"],
                "area_domain": response.json()['data']["areaDomain"]
            }
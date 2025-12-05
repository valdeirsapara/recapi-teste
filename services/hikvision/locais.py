from functools import cache
import requests

from services.hikvision.api import HikvisionService


@cache
class LocalidadesService:
    def __init__(self):
        self.api = HikvisionService()
        self.base_url = self.api.area_domain + "/api/hpcgw/v1/site/"

    
    def search(self, page: int = None, page_size: int = None, search: str = None):
        url = f"{self.base_url}/search"
        payload = {}

        if page:
            payload["page"] = page
        if page_size:
            payload["pageSize"] = page_size
        if search:
            payload["search"] = search

        response = requests.post(url, headers=self.api.headers, json=payload)
        response.raise_for_status()
        return response

    def add(self,
     name: str,
     timeZone:int = 223,
     siteCity: str = None,
     siteState: str = None,
     siteStreet: str = None,
     location: str = None,
     timeSync: bool = None,
     sharedInfo_shareType: int = None
    ):
        payload = {
            "name": name,
            "timeZone": timeZone,
            "siteCity": siteCity,
            "siteState": siteState,
            "siteStreet": siteStreet,
            "location": location,
            "timeSync": timeSync,
            "sharedInfo_shareType": sharedInfo_shareType
        }
        response = requests.post(self.base_url + "/add", headers=self.api.headers, json=payload)
        response.raise_for_status()
        return response

    def update(
     self,
     id: str,
     name: str = None,
     timeZone:int = None,
     siteCity: str = None,
     siteState: str = None,
     siteStreet: str = None,
     location: str = None,
    ):
        url = f"{self.base_url}/{id}/update"
        payload = {
            "name": name, 
            "timeZone": timeZone,
            "siteCity": siteCity,
            "siteState": siteState,
            "siteStreet": siteStreet,
            "location": location
        }
        response = requests.post(
            url,
            headers=self.api.headers,
            json=payload
        )
        response.raise_for_status()
        return response

    def delete(self, id: str):
        url = f"{self.base_url}/{id}/delete"
        response = requests.post(url, headers=self.api.headers)
        response.raise_for_status()
        return response
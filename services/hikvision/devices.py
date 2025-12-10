from functools import cache

from services.hikvision.api import HikvisionService

@cache
class DevicesService:
    def __init__(self):
        self.api = HikvisionService()
        self.base_url = self.api.area_domain + "/api/hpcgw/v1/device"

    def list(
        self,
        site_id: str = None,
        device_serial: str = None,
        page: int = None,
        page_size: int = None,
    ):
        url = f"{self.base_url}/list"
        print(self.base_url)
        payload = {
            "siteId": site_id,
            "deviceSerial": device_serial,
            "page": page,
            "pageSize": page_size,
        }

        response = self.api.fetch(url, 'POST', payload)
        return response

    def add(self, device_serial: str, site_id: str, validade_code, extended_info:str = None):
        url = f"{self.base_url}/add"

        payload = {
            'deviceList':[
                {
                    'deviceSerial': device_serial,
                    'validadeCode': validade_code,
                    'extendedInfo': extended_info,
                }
            ],
            'siteId': site_id,
        }
        response = self.api.fetch(url, 'POST', payload)
        return response

    def get_channels(self, device_serial: str):
        url = f"{self.base_url}/camera/list"
        payload = {
            "deviceSerial": device_serial,
        }
        response = self.api.fetch(url, 'POST', payload)
        return response
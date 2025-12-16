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

        response = self.api.fetch(url, "POST", payload)
        return response

    def add(self, device_serial: str, site_id: str, validade_code, extended_info: str = None):
        url = f"{self.api.area_domain}/api/hpcgw/v2/device/add"
        print("url", url)
        if device_serial and validade_code and site_id:
            payload = {
                "deviceList": [
                    {
                        "deviceSerial": device_serial,
                        "validateCode": validade_code
                    }
                ],
                "siteId": site_id,
            }

            if extended_info:
                payload["deviceList"][0]["extendedInfo"] = extended_info
            print("payload", payload)
            response = self.api.fetch(url, "POST", payload)
            return response

        raise Exception("informações incompletas para cadastro")

    def get_channels(self, device_serial: str):
        url = f"{self.base_url}/camera/list"
        payload = {
            "deviceSerial": device_serial,
        }
        response = self.api.fetch(url, "POST", payload)
        response = self.api.fetch(url, 'POST', payload)
        return response

    def delete(self, id: str):
        url = f"{self.base_url}/delete"
        payload = {
            "id": id,
        }
        response = self.api.fetch(url, 'POST', payload)
        return response
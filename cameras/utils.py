from services.hikvision.devices import DevicesService
from .models import Camera
from clientes.models import Cliente


def hikvision_sync_cameras(request, site_id: str = None, device_serial: str = None, page: int = None, page_size: int = None):
    cameras = []
    
    devices = DevicesService().list(
        site_id=site_id,
        device_serial=device_serial,
        page=page,
        page_size=page_size
    )

    if devices['data']['rows']:
        for device in devices['data']['rows']:
            
            cliente = Cliente.objects.get(slug=device['siteID'])
            camera, created = Camera.objects.get_or_create(
                slug=device['id'],
                cliente = cliente,
                serial = device['deviceSerial'],
                nome = device['deviceName'],
                modelo = device['deviceType'],
                status = device['deviceOnlineStatus'] == 1,
                custom_fields = {
                    "deviceCategory": device['deviceCategory'],
                    "isSubscribed": device['isSubscribed'],
                    "deviceSubCategory": device['deviceSubCategory'],
                    "deviceShareFlag": device['deviceShareFlag'],
                    "deviceVersion": device['deviceVersion'],
                },
                criado_por=request.user,
            )
            cameras.append(camera)

    return cameras
        

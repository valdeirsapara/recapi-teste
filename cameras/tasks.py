from celery import shared_task
from django.utils import timezone
from services.hikvision.devices import DevicesService
from .models import Camera
from clientes.models import Cliente


@shared_task(bind=True, name='cameras.sincronizar_cameras_hikvision')
def sincronizar_cameras_hikvision(self, site_id: str = None, page: int = None, page_size: int = None):
    """
    Task periódica para sincronizar câmeras da Hikvision.
    Atualiza todas as câmeras ou de um cliente específico.
    """
    cameras_sincronizadas = 0
    cameras_criadas = 0
    erros = []
    
    try:
        devices_service = DevicesService()
        
        # Se site_id não foi fornecido, sincronizar para todos os clientes
        if site_id:
            clientes = Cliente.objects.filter(slug=site_id, desativado_em__isnull=True)
        else:
            clientes = Cliente.objects.filter(desativado_em__isnull=True)
        
        for cliente in clientes:
            try:
                devices = devices_service.list(
                    site_id=cliente.slug,
                    page=page,
                    page_size=page_size
                )
                
                if devices.get('data', {}).get('rows'):
                    for device in devices['data']['rows']:
                        try:
                            camera, created = Camera.objects.get_or_create(
                                slug=device['id'],
                                defaults={
                                    'cliente': cliente,
                                    'serial': device['deviceSerial'],
                                    'nome': device['deviceName'],
                                    'modelo': device['deviceType'],
                                    'status': device['deviceOnlineStatus'] == 1,
                                    'custom_fields': {
                                        "deviceCategory": device['deviceCategory'],
                                        "isSubscribed": device['isSubscribed'],
                                        "deviceSubCategory": device['deviceSubCategory'],
                                        "deviceShareFlag": device['deviceShareFlag'],
                                        "deviceVersion": device['deviceVersion'],
                                    }
                                }
                            )
                            
                            # Atualizar campos se já existir
                            if not created:
                                camera.cliente = cliente
                                camera.serial = device['deviceSerial']
                                camera.nome = device['deviceName']
                                camera.modelo = device['deviceType']
                                camera.status = device['deviceOnlineStatus'] == 1
                                camera.custom_fields = {
                                    "deviceCategory": device['deviceCategory'],
                                    "isSubscribed": device['isSubscribed'],
                                    "deviceSubCategory": device['deviceSubCategory'],
                                    "deviceShareFlag": device['deviceShareFlag'],
                                    "deviceVersion": device['deviceVersion'],
                                }
                                camera.save()
                            
                            cameras_sincronizadas += 1
                            if created:
                                cameras_criadas += 1
                        
                        except Exception as e:
                            erros.append(f"Erro ao processar câmera {device.get('deviceSerial', 'unknown')}: {str(e)}")
            
            except Exception as e:
                erros.append(f"Erro ao sincronizar cliente {cliente.nome}: {str(e)}")
    
    except Exception as e:
        erros.append(f"Erro geral na sincronização: {str(e)}")
    
    return {
        'cameras_sincronizadas': cameras_sincronizadas,
        'cameras_criadas': cameras_criadas,
        'erros': erros,
        'timestamp': timezone.now().isoformat()
    }


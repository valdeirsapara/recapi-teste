from celery import shared_task
from django.utils import timezone
from services.hikvision.locais import LocalidadesService
from .models import Cliente


@shared_task(bind=True, name='clientes.sincronizar_clientes_hikvision')
def sincronizar_clientes_hikvision(self, search: str = None, page: int = None, page_size: int = None):
    """
    Task periódica para sincronizar clientes da Hikvision.
    Atualiza todos os clientes ou busca por termo específico.
    """
    clientes_sincronizados = 0
    clientes_criados = 0
    erros = []
    
    try:
        localidades_service = LocalidadesService()
        
        # Buscar clientes na API Hikvision
        response_api = localidades_service.search(
            search=search,
            page=page,
            page_size=page_size
        )
        
        if response_api.get('data', {}).get('rows'):
            for row in response_api['data']['rows']:
                try:
                    cliente, created = Cliente.objects.get_or_create(
                        slug=row.get('id'),
                        defaults={
                            'nome': row.get('siteName'),
                            'service_provider': 'hikvision',
                            'custom_fields': {
                                'timeZone': row.get('timeZone'),
                                'siteCity': row.get('siteCity'),
                                'siteState': row.get('siteState'),
                                'siteStreet': row.get('siteStreet'),
                                'location': row.get('location'),
                                'sharedInfo': row.get('sharedInfo'),
                            }
                        }
                    )
                    
                    # Atualizar campos se já existir
                    if not created:
                        cliente.nome = row.get('siteName')
                        cliente.service_provider = 'hikvision'
                        cliente.custom_fields = {
                            'timeZone': row.get('timeZone'),
                            'siteCity': row.get('siteCity'),
                            'siteState': row.get('siteState'),
                            'siteStreet': row.get('siteStreet'),
                            'location': row.get('location'),
                            'sharedInfo': row.get('sharedInfo'),
                        }
                        cliente.save()
                    
                    clientes_sincronizados += 1
                    if created:
                        clientes_criados += 1
                
                except Exception as e:
                    erros.append(f"Erro ao processar cliente {row.get('siteName', 'unknown')}: {str(e)}")
    
    except Exception as e:
        erros.append(f"Erro geral na sincronização: {str(e)}")
    
    return {
        'clientes_sincronizados': clientes_sincronizados,
        'clientes_criados': clientes_criados,
        'erros': erros,
        'timestamp': timezone.now().isoformat()
    }


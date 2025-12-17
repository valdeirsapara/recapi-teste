from django.contrib import admin
from django_celery_beat.models import PeriodicTask, IntervalSchedule, CrontabSchedule
from django_celery_beat.admin import PeriodicTaskAdmin
from .models import StreamStatus


@admin.register(StreamStatus)
class StreamStatusAdmin(admin.ModelAdmin):
    list_display = [
        'camera',
        'status',
        'ultima_verificacao',
        'iniciado_em',
        'stream_id',
        'process_id'
    ]
    list_filter = [
        'status',
        'ultima_verificacao',
        'camera__cliente'
    ]
    search_fields = [
        'camera__nome',
        'camera__serial',
        'stream_id'
    ]
    readonly_fields = [
        'ultima_verificacao',
        'iniciado_em',
        'criado_em',
        'modificado_em'
    ]
    
    fieldsets = (
        ('Informações da Câmera', {
            'fields': ('camera',)
        }),
        ('Status do Streaming', {
            'fields': (
                'status',
                'stream_id',
                'process_id',
                'iniciado_em',
            )
        }),
        ('Monitoramento', {
            'fields': (
                'ultima_verificacao',
                'ultimo_erro',
            )
        }),
        ('Auditoria', {
            'fields': (
                'criado_em',
                'modificado_em',
            ),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['reiniciar_streamings', 'parar_streamings']
    
    def reiniciar_streamings(self, request, queryset):
        """Ação para reiniciar streamings selecionados"""
        from .tasks import parar_streaming_camera, iniciar_streaming_camera
        
        count = 0
        for stream_status in queryset:
            if stream_status.camera:
                # Parar primeiro
                parar_streaming_camera.delay(stream_status.camera.id)
                # Aguardar um pouco e iniciar
                import time
                time.sleep(1)
                iniciar_streaming_camera.delay(stream_status.camera.id)
                count += 1
        
        self.message_user(request, f'{count} streamings marcados para reiniciar.')
    reiniciar_streamings.short_description = 'Reiniciar streamings selecionados'
    
    def parar_streamings(self, request, queryset):
        """Ação para parar streamings selecionados"""
        from .tasks import parar_streaming_camera
        
        count = 0
        for stream_status in queryset:
            if stream_status.camera:
                parar_streaming_camera.delay(stream_status.camera.id)
                count += 1
        
        self.message_user(request, f'{count} streamings marcados para parar.')
    parar_streamings.short_description = 'Parar streamings selecionados'


# Personalizar admin do PeriodicTask para facilitar configuração
class CustomPeriodicTaskAdmin(PeriodicTaskAdmin):
    """Admin customizado para PeriodicTask com configurações pré-definidas"""
    
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        
        # Adicionar help text para tasks comuns
        if 'task' in form.base_fields:
            form.base_fields['task'].help_text = (
                'Tasks disponíveis:<br>'
                '- straming.verificar_e_manter_streamings: Verifica e mantém streamings ativos<br>'
                '- cameras.sincronizar_cameras_hikvision: Sincroniza câmeras da Hikvision<br>'
                '- clientes.sincronizar_clientes_hikvision: Sincroniza clientes da Hikvision'
            )
        
        return form


# Desregistrar o admin padrão e registrar o customizado
admin.site.unregister(PeriodicTask)
admin.site.register(PeriodicTask, CustomPeriodicTaskAdmin)

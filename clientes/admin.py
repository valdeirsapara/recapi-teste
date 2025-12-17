from django.contrib import admin

from contrib.admin import AbstractAdmin

# Register your models here.
from .models import Cliente

@admin.register(Cliente)
class ClienteAdmin(AbstractAdmin):
    list_display = ('nome', 'service_provider', 'slug')
    search_fields = ('nome', 'slug')
    list_filter = ('service_provider',)
    fields = ('nome', 'service_provider', 'slug', 'custom_fields')
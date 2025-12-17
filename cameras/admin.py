from django.contrib import admin
from contrib.admin import AbstractAdmin

from .models import Camera


# Register your models here.
@admin.register(Camera)
class CameraAdmin(AbstractAdmin):
    list_display = ('nome', 'serial', 'modelo', 'status')
    search_fields = ('nome', 'serial', 'modelo')
    list_filter = ('status',)
    fields = ('nome', 'serial', 'slug', 'modelo', 'status', 'custom_fields', 'verification_code')
    readonly_fields = ('slug', 'cliente', 'serial', 'modelo', 'status', 'custom_fields')
    list_editable = ('status',)
    list_display_links = ('nome', 'serial', 'modelo')
    list_per_page = 10
    list_max_show_all = 100
    list_select_related = ('cliente',)
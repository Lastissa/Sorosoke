from django.contrib import admin

from agencies.models import Agency, LocalGovernmentArea, State


@admin.register(Agency)
class AgencyAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'status', 'official_email')
    list_filter = ('status', 'areas')
    search_fields = ('name', 'slug', 'description')
    autocomplete_fields = ('parent',)
    filter_horizontal = ('areas',)


@admin.register(LocalGovernmentArea)
class LocalGovernmentAreaAdmin(admin.ModelAdmin):
    list_display = ('name', 'state')
    list_filter = ('state',)
    search_fields = ('name',)


@admin.register(State)
class StateAdmin(admin.ModelAdmin):
    search_fields = ('name',)

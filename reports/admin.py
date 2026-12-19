from django.contrib import admin

from reports.models import Category, CategoryAgencyMapping


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'slug')
    list_filter = ('parent',)
    search_fields = ('name', 'slug')
    autocomplete_fields = ('parent',)


@admin.register(CategoryAgencyMapping)
class CategoryAgencyMappingAdmin(admin.ModelAdmin):
    list_display = ('category', 'agency', 'coverage')
    list_filter = ('category', 'agency', 'states')
    search_fields = (
        'category__name',
        'agency__name',
        'states__name',
        'areas__name',
    )
    autocomplete_fields = ('category', 'agency', 'states', 'areas')

    @admin.display(description='Coverage')
    def coverage(self, obj):
        state_names = list(obj.states.order_by('name').values_list('name', flat=True))
        area_names = [
            f'{area.name}, {area.state.name}'
            for area in obj.areas.select_related('state').order_by('state__name', 'name')
        ]
        locations = state_names + area_names
        return ', '.join(locations) if locations else 'All Nigeria'

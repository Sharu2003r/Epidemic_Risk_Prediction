from django.contrib import admin
from .models import Ward, EpidemicData, EnvironmentalData, WardDailyStats


@admin.register(Ward)
class WardAdmin(admin.ModelAdmin):
    list_display = ['name', 'ward_code', 'ward_type', 'total_beds', 'occupied_beds', 
                   'infection_count', 'ventilation_level', 'is_active']
    list_filter = ['ward_type', 'ventilation_level', 'is_active']
    search_fields = ['name', 'ward_code']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'ward_code', 'ward_type', 'floor', 'building')
        }),
        ('Capacity', {
            'fields': ('total_beds', 'occupied_beds')
        }),
        ('Infection Data', {
            'fields': ('infection_count', 'suspected_cases', 'confirmed_cases', 'recovered_cases')
        }),
        ('Environmental Factors', {
            'fields': ('ventilation_level', 'has_negative_pressure', 'has_hepa_filter')
        }),
        ('Staff Information', {
            'fields': ('staff_count', 'staff_exposed')
        }),
        ('System', {
            'fields': ('is_active',)
        }),
    )


@admin.register(EpidemicData)
class EpidemicDataAdmin(admin.ModelAdmin):
    list_display = ['date', 'region', 'disease_name', 'daily_cases', 'total_cases', 
                   'reproduction_rate', 'severity_level', 'source']
    list_filter = ['source', 'disease_name', 'region']
    search_fields = ['disease_name', 'region']
    date_hierarchy = 'date'


@admin.register(EnvironmentalData)
class EnvironmentalDataAdmin(admin.ModelAdmin):
    list_display = ['date', 'location', 'temperature', 'humidity', 'air_quality_index', 'season']
    list_filter = ['season', 'location']
    date_hierarchy = 'date'


@admin.register(WardDailyStats)
class WardDailyStatsAdmin(admin.ModelAdmin):
    list_display = ['ward', 'date', 'patient_count', 'new_infections', 'total_infections',
                   'high_risk_patients', 'medium_risk_patients', 'low_risk_patients']
    list_filter = ['ward', 'date']
    date_hierarchy = 'date'

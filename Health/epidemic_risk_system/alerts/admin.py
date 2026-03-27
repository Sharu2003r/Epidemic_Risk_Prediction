from django.contrib import admin
from .models import Alert, Notification


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['title', 'alert_type', 'priority', 'patient', 'is_acknowledged', 
                   'is_resolved', 'created_at']
    list_filter = ['alert_type', 'priority', 'is_acknowledged', 'is_resolved', 'created_at']
    search_fields = ['title', 'message', 'patient__patient_id']
    readonly_fields = ['created_at', 'acknowledged_at', 'resolved_at']
    
    fieldsets = (
        ('Alert Information', {
            'fields': ('alert_type', 'priority', 'title', 'message', 'recommendation')
        }),
        ('Related Objects', {
            'fields': ('patient', 'prediction', 'ward')
        }),
        ('Status', {
            'fields': ('is_read', 'is_acknowledged', 'is_resolved')
        }),
        ('Resolution', {
            'fields': ('acknowledged_by', 'acknowledged_at', 'resolved_by', 
                      'resolved_at', 'resolution_notes'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['title', 'user__username']

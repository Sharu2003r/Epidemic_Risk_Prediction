from django.urls import path
from . import views

urlpatterns = [
    path('', views.alert_list, name='alert_list'),
    path('critical/', views.critical_alerts, name='critical_alerts'),
    path('<int:alert_id>/', views.alert_detail, name='alert_detail'),
    path('<int:alert_id>/acknowledge/', views.acknowledge_alert, name='acknowledge_alert'),
    path('<int:alert_id>/resolve/', views.resolve_alert, name='resolve_alert'),
    
    # Notifications
    path('notifications/', views.notification_list, name='notification_list'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/read-all/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
    
    # API
    path('api/count/', views.api_unread_alerts_count, name='api_unread_alerts_count'),
    path('api/recent/', views.api_recent_alerts, name='api_recent_alerts'),
]

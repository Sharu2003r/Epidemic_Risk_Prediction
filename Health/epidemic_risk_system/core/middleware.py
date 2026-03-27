from django.contrib import messages
from django.shortcuts import redirect

from core.decorators import get_user_role


class RoleAccessMiddleware:
    """Enforce route-level role permissions for authenticated users."""

    PUBLIC_URL_NAMES = {
        'home',
        'about',
        'login',
        'logout',
    }

    ROLE_ALLOWED_URLS = {
        'admin': {'*'},
        'doctor': {
            'dashboard', 'profile', 'profile_edit',
            'patient_list', 'patient_create', 'patient_detail', 'patient_update', 'patient_discharge',
            'ward_list', 'ward_detail',
            'epidemic_data_list', 'environmental_data_list',
            'prediction_list', 'risk_dashboard', 'predict_patient_risk', 'predict_all_patients', 'prediction_detail', 'model_info',
            'alert_list', 'critical_alerts', 'alert_detail', 'acknowledge_alert', 'resolve_alert',
            'notification_list', 'mark_notification_read', 'mark_all_notifications_read',
            'daily_summary', 'analytics_dashboard', 'report_list', 'report_detail',
            'api_unread_alerts_count', 'api_recent_alerts', 'api_risk_stats', 'api_predict',
            'ward_heatmap_data',
        },
        'infection_control': {
            'dashboard', 'profile', 'profile_edit',
            'patient_list', 'patient_create', 'patient_detail', 'patient_update', 'patient_discharge', 'patient_bulk_upload',
            'ward_list', 'ward_detail', 'ward_create', 'ward_update', 'data_upload',
            'epidemic_data_list', 'epidemic_data_create',
            'environmental_data_list', 'environmental_data_create',
            'prediction_list', 'risk_dashboard', 'predict_patient_risk', 'predict_all_patients', 'prediction_detail', 'model_info',
            'alert_list', 'critical_alerts', 'alert_detail', 'acknowledge_alert', 'resolve_alert',
            'notification_list', 'mark_notification_read', 'mark_all_notifications_read',
            'daily_summary', 'analytics_dashboard', 'report_list', 'report_detail', 'generate_report', 'export_data',
            'api_unread_alerts_count', 'api_recent_alerts', 'api_risk_stats', 'api_predict',
            'ward_heatmap_data',
        },
        'nurse': {
            'dashboard', 'profile', 'profile_edit',
            'patient_list', 'patient_detail',
            'ward_list', 'ward_detail',
            'epidemic_data_list', 'environmental_data_list',
            'prediction_list', 'risk_dashboard', 'prediction_detail', 'model_info',
            'alert_list', 'critical_alerts', 'alert_detail',
            'notification_list', 'mark_notification_read', 'mark_all_notifications_read',
            'daily_summary', 'analytics_dashboard', 'report_list', 'report_detail',
            'api_unread_alerts_count', 'api_recent_alerts', 'api_risk_stats',
            'ward_heatmap_data',
        },
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not request.user.is_authenticated:
            return None

        if request.path.startswith('/admin/') and not request.user.is_superuser:
            messages.error(request, 'You are not authorized to access the admin site.')
            return redirect('dashboard')

        resolver_match = request.resolver_match
        if resolver_match is None:
            return None

        url_name = resolver_match.url_name
        if not url_name or url_name in self.PUBLIC_URL_NAMES:
            return None

        role = self._get_user_role(request.user)
        allowed_urls = self.ROLE_ALLOWED_URLS.get(role, set())

        if '*' in allowed_urls or url_name in allowed_urls:
            return None

        messages.error(request, 'You are not authorized to access this page.')
        return redirect('dashboard')

    @staticmethod
    def _get_user_role(user):
        return get_user_role(user)

from django.urls import path
from . import views

urlpatterns = [
    path('', views.report_list, name='report_list'),
    path('generate/', views.generate_report, name='generate_report'),
    path('daily-summary/', views.daily_summary, name='daily_summary'),
    path('analytics/', views.analytics_dashboard, name='analytics_dashboard'),
    path('detail/<int:report_id>/', views.report_detail, name='report_detail'),
    path('export/<str:data_type>/', views.export_data, name='export_data'),
]

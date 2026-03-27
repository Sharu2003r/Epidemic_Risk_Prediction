from django.urls import path
from . import views

urlpatterns = [
    path('', views.patient_list, name='patient_list'),
    path('create/', views.patient_create, name='patient_create'),
    path('bulk-upload/', views.patient_bulk_upload, name='patient_bulk_upload'),
    path('<str:patient_id>/', views.patient_detail, name='patient_detail'),
    path('<str:patient_id>/update/', views.patient_update, name='patient_update'),
    path('<str:patient_id>/discharge/', views.patient_discharge, name='patient_discharge'),
]

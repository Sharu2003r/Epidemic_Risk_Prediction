from django.urls import path
from . import views

urlpatterns = [
    # Ward URLs
    path('', views.ward_list, name='ward_list'),
    path('create/', views.ward_create, name='ward_create'),
    path('<int:ward_id>/', views.ward_detail, name='ward_detail'),
    path('<int:ward_id>/update/', views.ward_update, name='ward_update'),
    
    # Epidemic Data URLs
    path('epidemic-data/', views.epidemic_data_list, name='epidemic_data_list'),
    path('epidemic-data/create/', views.epidemic_data_create, name='epidemic_data_create'),
    
    # Environmental Data URLs
    path('environmental-data/', views.environmental_data_list, name='environmental_data_list'),
    path('environmental-data/create/', views.environmental_data_create, name='environmental_data_create'),
    
    # Data Upload
    path('data-upload/', views.data_upload, name='data_upload'),
    
    # API Endpoints
    path('api/heatmap/', views.ward_heatmap_data, name='ward_heatmap_data'),
]

from django.urls import path
from . import views

urlpatterns = [
    path('', views.prediction_list, name='prediction_list'),
    path('dashboard/', views.risk_dashboard, name='risk_dashboard'),
    path('predict/<str:patient_id>/', views.predict_patient_risk, name='predict_patient_risk'),
    path('predict-all/', views.predict_all_patients, name='predict_all_patients'),
    path('detail/<int:prediction_id>/', views.prediction_detail, name='prediction_detail'),
    path('model-info/', views.model_info, name='model_info'),
    path('retrain/', views.retrain_model, name='retrain_model'),
    
    # API Endpoints
    path('api/predict/<str:patient_id>/', views.api_predict, name='api_predict'),
    path('api/stats/', views.api_risk_stats, name='api_risk_stats'),
]

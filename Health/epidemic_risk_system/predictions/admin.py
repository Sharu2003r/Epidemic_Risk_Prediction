from django.contrib import admin
from .models import RiskPrediction, MLModelMetrics


@admin.register(RiskPrediction)
class RiskPredictionAdmin(admin.ModelAdmin):
    list_display = ['patient', 'ward', 'risk_percentage', 'risk_category', 'prediction_date']
    list_filter = ['risk_category', 'ward', 'prediction_date']
    search_fields = ['patient__patient_id', 'patient__first_name']
    readonly_fields = ['risk_percentage', 'risk_category', 'recommendation']
    date_hierarchy = 'prediction_date'


@admin.register(MLModelMetrics)
class MLModelMetricsAdmin(admin.ModelAdmin):
    list_display = ['model_name', 'model_version', 'accuracy', 'precision', 'recall', 'f1_score', 'is_active']
    list_filter = ['model_name', 'is_active']
    readonly_fields = ['feature_importance']

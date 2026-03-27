from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Count, Avg, Q, OuterRef, Subquery
from django.utils import timezone
import json
from core.live_data import (
    active_prediction_history_queryset,
    admitted_patients_queryset,
    latest_predictions_queryset,
    patient_metrics,
)
from .models import RiskPrediction, MLModelMetrics
from .ml_model import get_predictor
from .services import get_or_fetch_environmental_data, get_or_fetch_epidemic_data, create_prediction_for_patient
from patients.models import Patient
from wards.models import Ward
from core.models import SystemLog
from core.decorators import admin_only, doctor_access_required
from datetime import datetime, timedelta


@login_required
def prediction_list(request):
    """List all predictions with toggle for latest-per-patient or all history"""
    # View mode: 'latest' (default) shows one prediction per patient, 'all' shows full history
    view_mode = request.GET.get('view', 'latest')
    date_filter = request.GET.get('date')
    
    if view_mode == 'all':
        predictions_qs = active_prediction_history_queryset()
    else:
        predictions_qs = latest_predictions_queryset()

    # Apply filters (support both 'risk' and 'risk_level' param names for compatibility)
    risk_filter = request.GET.get('risk') or request.GET.get('risk_level')
    if risk_filter:
        predictions_qs = predictions_qs.filter(risk_category=risk_filter)

    ward_filter = request.GET.get('ward')
    if ward_filter:
        predictions_qs = predictions_qs.filter(ward_id=ward_filter)

    if date_filter:
        predictions_qs = predictions_qs.filter(prediction_date__date=date_filter)

    # Pagination
    paginator = Paginator(predictions_qs.order_by('-prediction_date'), 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Statistics computed over current queryset
    stats = predictions_qs.aggregate(
        high_count=Count('id', filter=Q(risk_category='high')),
        medium_count=Count('id', filter=Q(risk_category='medium')),
        low_count=Count('id', filter=Q(risk_category='low')),
        avg_score=Avg('risk_score')
    )

    wards = Ward.objects.filter(is_active=True)
    metrics = patient_metrics()

    high_risk_count = stats.get('high_count', 0) or 0
    medium_risk_count = stats.get('medium_count', 0) or 0
    low_risk_count = stats.get('low_count', 0) or 0
    total_predictions = predictions_qs.count()
    
    context = {
        'page_obj': page_obj,
        'predictions': page_obj.object_list,
        'stats': stats,
        'wards': wards,
        'risk_filter': risk_filter,
        'ward_filter': ward_filter,
        'high_risk_count': high_risk_count,
        'medium_risk_count': medium_risk_count,
        'low_risk_count': low_risk_count,
        'total_predictions': total_predictions,
        'view_mode': view_mode,
        'missing_predictions_count': metrics['patients_without_predictions'],
        'total_active_patients': metrics['total_patients'],
        'date_filter': date_filter,
    }
    return render(request, 'predictions/prediction_list.html', context)


@login_required
@doctor_access_required
def predict_patient_risk(request, patient_id):
    """Predict risk for a specific patient"""
    patient = get_object_or_404(Patient, patient_id=patient_id)
    prediction = create_prediction_for_patient(patient)
    if prediction is None:
        messages.warning(request, 'Prediction skipped. Patient must be active, admitted, and assigned to a ward.')
        return redirect('patient_detail', patient_id=patient.patient_id)
    
    # Log the prediction
    SystemLog.objects.create(
        user=request.user,
        action='prediction',
        description=f'Risk prediction for patient {patient.patient_id}: {prediction.risk_category}'
    )
    
    messages.success(request, f'Risk prediction completed for {patient.full_name}. Risk: {prediction.risk_category.upper()}')
    return redirect('patient_detail', patient_id=patient.patient_id)


@login_required
@doctor_access_required
def predict_all_patients(request):
    """Predict risk for all active patients"""
    if request.method == 'POST':
        patients = admitted_patients_queryset()
        success_count = 0
        high_risk_count = 0
        medium_risk_count = 0
        
        for patient in patients:
            try:
                prediction = create_prediction_for_patient(patient)
                if prediction is None:
                    continue

                if prediction.risk_category == 'high':
                    high_risk_count += 1
                elif prediction.risk_category == 'medium':
                    medium_risk_count += 1
                
                success_count += 1
            except Exception as e:
                print(f"Error predicting for patient {patient.patient_id}: {e}")
        
        messages.success(
            request, 
            f'Predictions completed for {success_count} patients. '
            f'High Risk: {high_risk_count}, Medium Risk: {medium_risk_count}'
        )
        return redirect('prediction_list')
    
    # Show confirmation page
    patient_count = admitted_patients_queryset().count()
    return render(request, 'predictions/predict_all_confirm.html', {'patient_count': patient_count})


@login_required
def prediction_detail(request, prediction_id):
    """View prediction details"""
    prediction = get_object_or_404(RiskPrediction, id=prediction_id)
    
    # Get prediction history for this patient
    history = RiskPrediction.objects.filter(
        patient=prediction.patient
    ).order_by('-prediction_date')[:10]
    
    context = {
        'prediction': prediction,
        'history': history,
    }
    return render(request, 'predictions/prediction_detail.html', context)


@login_required
def risk_dashboard(request):
    """Risk analysis dashboard"""
    current_predictions = latest_predictions_queryset().select_related('patient', 'ward')
    total_predictions = current_predictions.count()
    today = timezone.now().date()
    
    # Today's predictions
    today_predictions = RiskPrediction.objects.filter(
        prediction_date__date=today
    ).count()
    
    high_prediction_qs = current_predictions.filter(risk_category='high')
    medium_prediction_qs = current_predictions.filter(risk_category='medium')
    low_prediction_qs = current_predictions.filter(risk_category='low')

    high_risk_patients = Patient.objects.filter(
        id__in=high_prediction_qs.values('patient_id'),
        is_active=True,
    ).select_related('ward').order_by('-admission_date')

    medium_risk_patients = Patient.objects.filter(
        id__in=medium_prediction_qs.values('patient_id'),
        is_active=True,
    )

    low_risk_patients = Patient.objects.filter(
        id__in=low_prediction_qs.values('patient_id'),
        is_active=True,
    )

    ward_counts = {
        'high': {},
        'medium': {},
        'low': {},
    }
    for row in current_predictions.values('ward_id', 'risk_category').annotate(total=Count('id')):
        ward_counts[row['risk_category']][row['ward_id']] = row['total']

    ward_stats = []
    ward_names = []
    ward_high = []
    ward_medium = []
    ward_low = []

    for ward in Ward.objects.filter(is_active=True).order_by('name'):
        total_patients = Patient.objects.filter(ward=ward, is_active=True).count()
        high_risk = ward_counts['high'].get(ward.id, 0)
        medium_risk = ward_counts['medium'].get(ward.id, 0)
        low_risk = ward_counts['low'].get(ward.id, 0)

        ward_stats.append({
            'id': ward.id,
            'name': ward.name,
            'total_patients': total_patients,
            'high_risk': high_risk,
            'medium_risk': medium_risk,
            'low_risk': low_risk,
            'infection_rate': ward.infection_rate,
        })

        ward_names.append(ward.name)
        ward_high.append(high_risk)
        ward_medium.append(medium_risk)
        ward_low.append(low_risk)
    
    # Trend data (last 7 days)
    trend_data = []
    for i in range(7):
        date = today - timedelta(days=i)
        day_stats = RiskPrediction.objects.filter(
            prediction_date__date=date,
            patient__is_active=True,
        ).aggregate(
            total=Count('id'),
            high=Count('id', filter=Q(risk_category='high')),
            medium=Count('id', filter=Q(risk_category='medium')),
            low=Count('id', filter=Q(risk_category='low'))
        )
        trend_data.append({
            'date': date.strftime('%Y-%m-%d'),
            **day_stats
        })

    trend_data = list(reversed(trend_data))
    trend_dates = [item['date'] for item in trend_data]
    trend_high = [item['high'] or 0 for item in trend_data]
    trend_medium = [item['medium'] or 0 for item in trend_data]
    trend_low = [item['low'] or 0 for item in trend_data]
    
    context = {
        'total_predictions': total_predictions,
        'today_predictions': today_predictions,
        'high_risk_patients': high_risk_patients,
        'medium_risk_patients': medium_risk_patients,
        'low_risk_patients': low_risk_patients,
        'ward_stats': ward_stats,
        'ward_names': json.dumps(ward_names),
        'ward_high': json.dumps(ward_high),
        'ward_medium': json.dumps(ward_medium),
        'ward_low': json.dumps(ward_low),
        'trend_data': trend_data,
        'trend_dates': json.dumps(trend_dates),
        'trend_high': json.dumps(trend_high),
        'trend_medium': json.dumps(trend_medium),
        'trend_low': json.dumps(trend_low),
    }
    return render(request, 'predictions/risk_dashboard.html', context)


@login_required
def model_info(request):
    """View ML model information"""
    metrics = MLModelMetrics.objects.filter(is_active=True).first()
    all_models = MLModelMetrics.objects.order_by('-created_at')[:10]
    
    context = {
        'active_model': metrics,
        'all_models': all_models,
    }
    return render(request, 'predictions/model_info.html', context)


@login_required
@admin_only
def retrain_model(request):
    """Retrain the ML model"""
    if request.method == 'POST':
        predictor = get_predictor()
        metrics = predictor.train_with_synthetic_data()
        
        # Save metrics
        MLModelMetrics.objects.filter(is_active=True).update(is_active=False)
        MLModelMetrics.objects.create(
            model_name='Random Forest Epidemic Risk Predictor',
            model_version=predictor.model_version,
            accuracy=metrics['accuracy'],
            precision=metrics['precision'],
            recall=metrics['recall'],
            f1_score=metrics['f1_score'],
            training_samples=metrics['training_samples'],
            test_samples=metrics['test_samples'],
            feature_importance=metrics['feature_importance'],
            model_path=predictor.model_path,
            training_date=timezone.now(),
            is_active=True
        )
        
        messages.success(
            request, 
            f'Model retrained successfully! Accuracy: {metrics["accuracy"]:.2%}'
        )
        return redirect('model_info')
    
    return render(request, 'predictions/retrain_confirm.html')


# API Endpoints
@login_required
@doctor_access_required
def api_predict(request, patient_id):
    """API endpoint for single patient prediction"""
    patient = get_object_or_404(Patient, patient_id=patient_id)
    ward = patient.ward
    
    env_data = get_or_fetch_environmental_data()
    epidemic_data = get_or_fetch_epidemic_data()
    
    predictor = get_predictor()
    result = predictor.predict_for_patient(patient, ward, env_data, epidemic_data)
    
    return JsonResponse({
        'patient_id': patient.patient_id,
        'patient_name': patient.full_name,
        'risk_score': result['risk_score'],
        'risk_percentage': round(result['risk_score'] * 100, 2),
        'risk_category': result['risk_category'],
        'probabilities': result['probabilities'],
        'features': result['features']
    })


@login_required  
def api_risk_stats(request):
    """API endpoint for risk statistics"""
    stats = latest_predictions_queryset().aggregate(
        total=Count('id'),
        high=Count('id', filter=Q(risk_category='high')),
        medium=Count('id', filter=Q(risk_category='medium')),
        low=Count('id', filter=Q(risk_category='low')),
        avg_score=Avg('risk_score')
    )
    
    return JsonResponse(stats)

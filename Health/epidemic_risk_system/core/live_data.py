from django.db.models import Avg, Count, Q

from alerts.models import Alert
from patients.models import Patient
from predictions.models import RiskPrediction
from wards.models import Ward


def active_patients_queryset():
    return Patient.objects.filter(is_active=True)


def admitted_patients_queryset():
    return active_patients_queryset().filter(status='admitted')


def latest_predictions_queryset():
    return RiskPrediction.objects.filter(
        is_latest=True,
        patient__is_active=True,
    ).select_related('patient', 'ward')


def active_prediction_history_queryset():
    return RiskPrediction.objects.filter(patient__is_active=True).select_related('patient', 'ward')


def patient_metrics():
    active_patients = active_patients_queryset()
    latest_predictions = latest_predictions_queryset()
    prediction_counts = latest_predictions.aggregate(
        high_risk_count=Count('id', filter=Q(risk_category='high')),
        medium_risk_count=Count('id', filter=Q(risk_category='medium')),
        low_risk_count=Count('id', filter=Q(risk_category='low')),
        average_risk_score=Avg('risk_score'),
    )

    total_patients = active_patients.count()
    patients_with_predictions = latest_predictions.values('patient_id').distinct().count()

    return {
        'total_patients': total_patients,
        'patients_with_predictions': patients_with_predictions,
        'patients_without_predictions': max(total_patients - patients_with_predictions, 0),
        'high_risk_count': prediction_counts['high_risk_count'] or 0,
        'medium_risk_count': prediction_counts['medium_risk_count'] or 0,
        'low_risk_count': prediction_counts['low_risk_count'] or 0,
        'average_risk_score': prediction_counts['average_risk_score'] or 0,
        'total_latest_predictions': patients_with_predictions,
    }


def unresolved_alerts_queryset():
    return Alert.objects.filter(is_resolved=False).select_related('patient', 'ward')


def ward_summary_queryset():
    return Ward.objects.filter(is_active=True).annotate(
        patient_count=Count('patients', filter=Q(patients__is_active=True), distinct=True)
    )
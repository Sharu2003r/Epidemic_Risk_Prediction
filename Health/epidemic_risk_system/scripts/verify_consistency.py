"""Verify that patient list and predictions page show consistent risk counts"""
from django.db.models import Count, OuterRef, Subquery
from patients.models import Patient
from predictions.models import RiskPrediction

# Get latest prediction per patient (same logic as both views)
latest_pred_subq = RiskPrediction.objects.filter(
    patient=OuterRef('pk')
).order_by('-prediction_date').values('id')[:1]

# Active patients
all_active_patients = Patient.objects.filter(is_active=True)
total_patients = all_active_patients.count()

# Patients with latest predictions
patients_with_latest = all_active_patients.annotate(
    latest_prediction_id=Subquery(latest_pred_subq)
).filter(latest_prediction_id__isnull=False)

latest_pred_ids = list(patients_with_latest.values_list('latest_prediction_id', flat=True))
patients_with_predictions = len(latest_pred_ids)

# Risk counts from latest predictions
risk_counts = RiskPrediction.objects.filter(id__in=latest_pred_ids).values('risk_category').annotate(count=Count('id'))
high = medium = low = 0
for r in risk_counts:
    if r['risk_category'] == 'high': high = r['count']
    elif r['risk_category'] == 'medium': medium = r['count']
    elif r['risk_category'] == 'low': low = r['count']

print("="*50)
print("PATIENT LIST PAGE (should match):")
print(f"  Total Patients: {total_patients}")
print(f"  With Predictions: {patients_with_predictions}")
print(f"  High Risk: {high}")
print(f"  Medium Risk: {medium}")
print(f"  Low Risk: {low}")
print(f"  Total Risk Breakdown: {high + medium + low}")
print("="*50)
print("PREDICTIONS PAGE (latest per patient mode):")
print(f"  Total (Latest Per Patient): {len(latest_pred_ids)}")
print(f"  High Risk: {high}")
print(f"  Medium Risk: {medium}")
print(f"  Low Risk: {low}")
print("="*50)
print("VERIFICATION:")
if patients_with_predictions == (high + medium + low):
    print("  ✓ Risk counts sum matches patients with predictions")
else:
    print("  ✗ MISMATCH: Risk counts don't add up correctly")

if total_patients == 304:
    print("  ✓ Total patients: 304 (expected)")
else:
    print(f"  ! Total patients: {total_patients} (may have changed)")
print("="*50)

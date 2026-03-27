from django.db.models import Exists, OuterRef
from patients.models import Patient
from predictions.models import RiskPrediction

# Count active patients
active_patients = Patient.objects.filter(is_active=True).count()
admitted_patients = Patient.objects.filter(is_active=True, status='admitted').count()

# Patients with any prediction
patients_with_predictions = RiskPrediction.objects.values('patient').distinct().count()

# Patients without predictions using Exists
patients_with_preds_subq = RiskPrediction.objects.filter(patient=OuterRef('pk'))

without_preds_active = Patient.objects.filter(is_active=True).exclude(Exists(patients_with_preds_subq)).count()
without_preds_admitted = Patient.objects.filter(is_active=True, status='admitted').exclude(Exists(patients_with_preds_subq)).count()

print(f"Active patients: {active_patients}")
print(f"Admitted patients (active + admitted status): {admitted_patients}")
print(f"Distinct patients with at least one prediction: {patients_with_predictions}")
print(f"Active patients without any predictions: {without_preds_active}")
print(f"Admitted patients without any predictions: {without_preds_admitted}")

# Show status distribution
from django.db.models import Count
status_dist = Patient.objects.filter(is_active=True).values('status').annotate(c=Count('id'))
print("Status distribution of active patients:")
for s in status_dist:
    print(f"  {s['status']}: {s['c']}")

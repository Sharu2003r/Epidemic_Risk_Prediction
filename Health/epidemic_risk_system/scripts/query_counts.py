from django.db.models import Count
from patients.models import Patient
from predictions.models import RiskPrediction
import json

print("active_patients:", Patient.objects.filter(is_active=True).count())
print("total_predictions:", RiskPrediction.objects.count())
print("distinct_patients_with_predictions:", RiskPrediction.objects.values('patient').distinct().count())
print("predictions_for_inactive_patients:", RiskPrediction.objects.filter(patient__is_active=False).count())
qs=list(RiskPrediction.objects.values('patient__patient_id').annotate(c=Count('id')).order_by('-c')[:10])
print("top10_by_predictions:")
print(json.dumps(qs, indent=2))

from django.db.models import Count, OuterRef, Subquery, Q
from patients.models import Patient
from predictions.models import RiskPrediction
import json

latest_pred_subq = RiskPrediction.objects.filter(patient=OuterRef('pk')).order_by('-prediction_date').values('id')[:1]
latest_patient_qs = Patient.objects.annotate(latest_prediction_id=Subquery(latest_pred_subq)).filter(latest_prediction_id__isnull=False)
latest_pred_ids = list(latest_patient_qs.values_list('latest_prediction_id', flat=True))
print('latest_prediction_count (distinct patients with latest):', len(latest_pred_ids))
from django.db.models import Count, Avg
pred_qs = RiskPrediction.objects.filter(id__in=latest_pred_ids)
print('predictions_qs.count():', pred_qs.count())
print('high:', pred_qs.filter(risk_category='high').count())
print('medium:', pred_qs.filter(risk_category='medium').count())
print('low:', pred_qs.filter(risk_category='low').count())
print('avg_score:', pred_qs.aggregate(avg=Avg('risk_score')))

# sample top 10 by risk score
qs = list(pred_qs.order_by('-risk_score')[:10].values('patient__patient_id','risk_score','risk_category'))
print('top10 by risk_score:')
print(json.dumps(qs, indent=2))

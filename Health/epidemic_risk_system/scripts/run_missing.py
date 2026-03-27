from django.db.models import Exists, OuterRef
from patients.models import Patient
from predictions.models import RiskPrediction
from predictions.ml_model import get_predictor
from wards.models import EnvironmentalData, EpidemicData
from alerts.models import Alert

# Get patients without any predictions
preds_exist = RiskPrediction.objects.filter(patient=OuterRef('pk'))
patients = list(Patient.objects.filter(is_active=True).exclude(Exists(preds_exist)))

print(f"Found {len(patients)} patients without predictions")

if len(patients) > 0:
    predictor = get_predictor()
    env_data = EnvironmentalData.objects.order_by('-date').first()
    epidemic_data = EpidemicData.objects.order_by('-date').first()
    
    success = 0
    high = 0
    medium = 0
    
    for p in patients:
        try:
            result = predictor.predict_for_patient(p, p.ward, env_data, epidemic_data)
            pred = RiskPrediction.objects.create(
                patient=p,
                ward=p.ward,
                risk_score=result['risk_score'],
                patient_vulnerability=result['features']['patient_vulnerability'],
                ward_infection_rate=result['features']['ward_infection_rate'],
                length_of_stay=result['features']['length_of_stay'],
                environmental_factor=result['features']['environmental_factor'],
                epidemic_factor=result['features']['epidemic_factor']
            )
            if pred.risk_category == 'high':
                high += 1
                Alert.objects.create(patient=p, prediction=pred, alert_type='critical', title='High Risk Alert', message=f'Patient {p.full_name} identified as high risk.', recommendation=pred.recommendation)
            elif pred.risk_category == 'medium':
                medium += 1
                Alert.objects.create(patient=p, prediction=pred, alert_type='warning', title='Medium Risk Alert', message=f'Patient {p.full_name} identified as medium risk.', recommendation=pred.recommendation)
            success += 1
        except Exception as e:
            print(f"ERR {p.patient_id}: {e}")
    
    print(f"Done: {success} predictions. High: {high}, Medium: {medium}, Low: {success-high-medium}")
else:
    print("All patients already have predictions.")

# Final count
print(f"Final total predictions: {RiskPrediction.objects.count()}")
print(f"Final distinct patients: {RiskPrediction.objects.values('patient').distinct().count()}")

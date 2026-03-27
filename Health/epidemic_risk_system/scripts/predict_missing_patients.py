"""
Script to run predictions for all active patients who don't have any predictions yet.
Run via: python manage.py shell < scripts/predict_missing_patients.py
"""
from django.db.models import Exists, OuterRef
from patients.models import Patient
from predictions.models import RiskPrediction
from predictions.ml_model import get_predictor
from wards.models import EnvironmentalData, EpidemicData
from alerts.models import Alert

# Get patients without any predictions (all active patients, any status)
patients_with_predictions = RiskPrediction.objects.filter(patient=OuterRef('pk'))
patients_without_predictions = Patient.objects.filter(
    is_active=True
).exclude(
    Exists(patients_with_predictions)
)

count = patients_without_predictions.count()
print(f"Found {count} patients without predictions")

if count > 0:
    # Get predictor and environmental data
    predictor = get_predictor()
    env_data = EnvironmentalData.objects.order_by('-date').first()
    epidemic_data = EpidemicData.objects.order_by('-date').first()
    
    success_count = 0
    high_risk_count = 0
    medium_risk_count = 0
    
    for patient in patients_without_predictions:
        try:
            ward = patient.ward
            result = predictor.predict_for_patient(patient, ward, env_data, epidemic_data)
            
            prediction = RiskPrediction.objects.create(
                patient=patient,
                ward=ward,
                risk_score=result['risk_score'],
                patient_vulnerability=result['features']['patient_vulnerability'],
                ward_infection_rate=result['features']['ward_infection_rate'],
                length_of_stay=result['features']['length_of_stay'],
                environmental_factor=result['features']['environmental_factor'],
                epidemic_factor=result['features']['epidemic_factor']
            )
            
            # Create alert if needed
            if prediction.risk_category == 'high':
                high_risk_count += 1
                Alert.objects.create(
                    patient=patient,
                    prediction=prediction,
                    alert_type='critical',
                    title='High Risk Alert',
                    message=f'Patient {patient.full_name} identified as high risk.',
                    recommendation=prediction.recommendation
                )
            elif prediction.risk_category == 'medium':
                medium_risk_count += 1
                Alert.objects.create(
                    patient=patient,
                    prediction=prediction,
                    alert_type='warning',
                    title='Medium Risk Alert',
                    message=f'Patient {patient.full_name} identified as medium risk.',
                    recommendation=prediction.recommendation
                )
            
            success_count += 1
        except Exception as e:
            print(f"Error predicting for patient {patient.patient_id}: {e}")
    
    print(f"Predictions completed for {success_count} patients.")
    print(f"High Risk: {high_risk_count}, Medium Risk: {medium_risk_count}, Low Risk: {success_count - high_risk_count - medium_risk_count}")
else:
    print("All patients already have predictions.")

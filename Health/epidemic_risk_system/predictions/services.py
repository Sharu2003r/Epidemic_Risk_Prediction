from django.utils import timezone

from alerts.models import Alert
from wards.models import EnvironmentalData, EpidemicData
from wards.epidemic_service import EpidemicDataService
from wards.weather_service import WeatherService

from .ml_model import get_predictor
from .models import RiskPrediction


def get_or_fetch_environmental_data():
    """Get latest environmental data, auto-fetch from API if unavailable or stale."""
    env_data = EnvironmentalData.objects.order_by('-date').first()

    if env_data is None or env_data.date < timezone.now().date():
        try:
            env_data, _ = WeatherService.fetch_and_save_environmental_data()
        except Exception:
            pass

    return env_data


def get_or_fetch_epidemic_data():
    """Get latest epidemic data, fetching live data if missing or stale."""
    epidemic_data = EpidemicData.objects.order_by('-date').first()

    if epidemic_data is None or epidemic_data.date < timezone.now().date():
        try:
            EpidemicDataService.refresh_dataset()
            epidemic_data = EpidemicData.objects.order_by('-date').first()
        except Exception:
            pass

    return epidemic_data


def create_prediction_for_patient(patient):
    """Create and persist a prediction for a single active admitted patient.

    Returns:
        RiskPrediction instance or None when prediction is not applicable.
    """
    if not patient or not patient.is_active or patient.status != 'admitted' or not patient.ward:
        return None

    env_data = get_or_fetch_environmental_data()
    epidemic_data = get_or_fetch_epidemic_data()
    predictor = get_predictor()

    result = predictor.predict_for_patient(patient, patient.ward, env_data, epidemic_data)

    prediction = RiskPrediction.objects.create(
        patient=patient,
        ward=patient.ward,
        risk_score=result['risk_score'],
        patient_vulnerability=result['features']['patient_vulnerability'],
        ward_infection_rate=result['features']['ward_infection_rate'],
        length_of_stay=result['features']['length_of_stay'],
        environmental_factor=result['features']['environmental_factor'],
        epidemic_factor=result['features']['epidemic_factor']
    )

    if prediction.risk_category == 'low':
        Alert.auto_resolve_for_patient(patient)
    else:
        Alert.create_or_update_for_prediction(patient, prediction, patient.ward)

    return prediction
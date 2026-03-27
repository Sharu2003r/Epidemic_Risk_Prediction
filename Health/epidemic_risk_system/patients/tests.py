"""
Test Cases for Patients Module
===============================
Tests for Patient model and vulnerability calculations
"""

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from unittest.mock import MagicMock, patch
from datetime import date, timedelta
from django.utils import timezone
from wards.models import Ward
from .models import Patient, PatientHistory
from alerts.models import Alert
from predictions.models import RiskPrediction


class PatientModelTests(TestCase):
    """Test cases for Patient model - 10 tests"""
    
    def setUp(self):
        """Set up test data"""
        self.ward = Ward.objects.create(name="General", ward_code="G001")
        self.patient = Patient.objects.create(
            first_name="John",
            last_name="Doe",
            date_of_birth=date(1960, 1, 15),  # 66 years old
            gender="M",
            ward=self.ward,
            has_diabetes=True,
            has_respiratory_condition=True
        )
    
    # TC-P01: Test patient creation with auto-generated ID
    def test_patient_id_generation(self):
        """TC-P01: Test automatic patient ID generation"""
        self.assertTrue(self.patient.patient_id.startswith("PT"))
        self.assertGreaterEqual(len(self.patient.patient_id), 14)  # PT + date(8) + hex(4-6)
    
    # TC-P02: Test age calculation from DOB
    def test_age_calculation(self):
        """TC-P02: Test age is calculated from date of birth"""
        # Born 1960, current year 2026 = 66 years
        self.assertEqual(self.patient.age, 66)
    
    # TC-P03: Test vulnerability score for elderly
    def test_vulnerability_elderly(self):
        """TC-P03: Test high vulnerability for elderly patients (65+)"""
        # Age 66 (>=65) -> +0.25
        # Diabetes -> +0.10
        # Respiratory -> +0.15
        # Total = 0.50
        self.assertAlmostEqual(self.patient.vulnerability_score, 0.50, places=2)
    
    # TC-P04: Test vulnerability score for child
    def test_vulnerability_child(self):
        """TC-P04: Test vulnerability for young children (<5)"""
        child = Patient.objects.create(
            first_name="Baby",
            last_name="Test",
            date_of_birth=date(2024, 1, 1),  # ~2 years old
            gender="F",
            ward=self.ward
        )
        # Age <5 -> +0.20
        self.assertGreaterEqual(child.vulnerability_score, 0.20)
    
    # TC-P05: Test vulnerability with all conditions
    def test_vulnerability_max_conditions(self):
        """TC-P05: Test vulnerability with multiple chronic conditions"""
        high_risk = Patient.objects.create(
            first_name="High",
            last_name="Risk",
            date_of_birth=date(1950, 1, 1),  # 76 years
            gender="M",
            ward=self.ward,
            has_chronic_disease=True,
            has_respiratory_condition=True,
            has_cardiovascular_condition=True,
            has_diabetes=True,
            has_immunodeficiency=True,
            is_smoker=True,
            previous_hospitalization=True
        )
        # All factors combined = capped at 1.0
        self.assertLessEqual(high_risk.vulnerability_score, 1.0)
    
    # TC-P06: Test vulnerability for healthy adult
    def test_vulnerability_healthy_adult(self):
        """TC-P06: Test low vulnerability for healthy middle-aged adult"""
        healthy = Patient.objects.create(
            first_name="Healthy",
            last_name="Adult",
            date_of_birth=date(1990, 1, 1),  # 36 years
            gender="F",
            ward=self.ward
        )
        # No risk factors = 0.0
        self.assertEqual(healthy.vulnerability_score, 0.0)
    
    # TC-P07: Test length of stay calculation
    def test_length_of_stay(self):
        """TC-P07: Test hospital stay duration calculation"""
        # Admitted 7 days ago
        self.patient.admission_date = timezone.now() - timedelta(days=7)
        self.patient.save()
        self.assertEqual(self.patient.get_length_of_stay(), 7)
    
    # TC-P08: Test full name property
    def test_full_name(self):
        """TC-P08: Test full name concatenation"""
        self.assertEqual(self.patient.full_name, "John Doe")
    
    # TC-P09: Test default status is admitted
    def test_default_status(self):
        """TC-P09: Test default status is 'admitted'"""
        self.assertEqual(self.patient.status, 'admitted')
    
    # TC-P10: Test ward relationship
    def test_ward_assignment(self):
        """TC-P10: Test patient-ward foreign key"""
        self.assertEqual(self.patient.ward.name, "General")


class PatientHistoryTests(TestCase):
    """Test cases for PatientHistory model - 2 tests"""
    
    def setUp(self):
        self.ward1 = Ward.objects.create(name="Ward A", ward_code="A001")
        self.ward2 = Ward.objects.create(name="Ward B", ward_code="B001")
        self.patient = Patient.objects.create(
            first_name="Test",
            last_name="Patient",
            date_of_birth=date(1980, 1, 1),
            gender="M",
            ward=self.ward1
        )
    
    # TC-PH01: Test history record creation
    def test_history_creation(self):
        """TC-PH01: Test transfer history record creation"""
        history = PatientHistory.objects.create(
            patient=self.patient,
            previous_ward=self.ward1,
            new_ward=self.ward2,
            previous_status="admitted",
            new_status="transferred"
        )
        self.assertEqual(history.new_ward.name, "Ward B")
    
    # TC-PH02: Test patient history relationship
    def test_patient_history_relationship(self):
        """TC-PH02: Test patient has access to history records"""
        PatientHistory.objects.create(
            patient=self.patient,
            previous_ward=self.ward1,
            new_ward=self.ward2,
            previous_status="admitted",
            new_status="transferred"
        )
        self.assertEqual(self.patient.history.count(), 1)


class PatientCreateAutoPredictionTests(TestCase):
    """Patient creation should auto-create prediction when data is sufficient."""

    def setUp(self):
        self.user = User.objects.create_user(username='creator', password='testpass123')
        self.ward = Ward.objects.create(name='Auto Ward', ward_code='AUTO01', ward_type='general')

    @patch('predictions.services.get_predictor')
    def test_patient_create_generates_prediction(self, mock_get_predictor):
        predictor = MagicMock()
        predictor.predict_for_patient.return_value = {
            'risk_score': 0.72,
            'features': {
                'patient_vulnerability': 0.40,
                'ward_infection_rate': 2.0,
                'length_of_stay': 0,
                'environmental_factor': 0.20,
                'epidemic_factor': 0.30,
            }
        }
        mock_get_predictor.return_value = predictor

        self.client.login(username='creator', password='testpass123')
        response = self.client.post(reverse('patient_create'), {
            'first_name': 'Auto',
            'last_name': 'Predict',
            'date_of_birth': '1992-05-10',
            'gender': 'M',
            'ward': self.ward.id,
            'bed_number': 'A-01',
            'admission_date': '2026-03-16T10:00',
            'status': 'admitted',
        })

        self.assertEqual(response.status_code, 302)
        patient = Patient.objects.get(first_name='Auto', last_name='Predict')
        self.assertEqual(RiskPrediction.objects.filter(patient=patient).count(), 1)
        self.assertEqual(patient.risk_level, 'high')


class PatientUpdateAutoPredictionTests(TestCase):
    """Patient updates should refresh predictions when risk inputs change."""

    def setUp(self):
        self.user = User.objects.create_user(username='updater', password='testpass123')
        self.ward = Ward.objects.create(name='Update Ward', ward_code='UPD01', ward_type='general')
        self.patient = Patient.objects.create(
            first_name='Refresh',
            last_name='Risk',
            date_of_birth=date(1990, 1, 1),
            gender='M',
            ward=self.ward,
            status='admitted',
            is_active=True,
        )
        RiskPrediction.objects.create(patient=self.patient, ward=self.ward, risk_score=0.25)

    @patch('patients.views.create_prediction_for_patient')
    def test_patient_update_refreshes_prediction_on_risk_change(self, mock_create_prediction):
        refreshed_prediction = RiskPrediction.objects.create(
            patient=self.patient,
            ward=self.ward,
            risk_score=0.82
        )
        mock_create_prediction.return_value = refreshed_prediction

        self.client.login(username='updater', password='testpass123')
        response = self.client.post(reverse('patient_update', args=[self.patient.patient_id]), {
            'first_name': self.patient.first_name,
            'last_name': self.patient.last_name,
            'date_of_birth': self.patient.date_of_birth.strftime('%Y-%m-%d'),
            'gender': self.patient.gender,
            'blood_group': self.patient.blood_group,
            'phone': self.patient.phone,
            'email': self.patient.email,
            'address': self.patient.address,
            'emergency_contact': self.patient.emergency_contact,
            'emergency_phone': self.patient.emergency_phone,
            'ward': self.ward.id,
            'bed_number': self.patient.bed_number,
            'admission_date': self.patient.admission_date.strftime('%Y-%m-%dT%H:%M'),
            'status': 'admitted',
            'has_chronic_disease': 'on',
            'has_respiratory_condition': 'on' if self.patient.has_respiratory_condition else '',
            'has_cardiovascular_condition': 'on' if self.patient.has_cardiovascular_condition else '',
            'has_diabetes': 'on' if self.patient.has_diabetes else '',
            'has_immunodeficiency': 'on' if self.patient.has_immunodeficiency else '',
            'is_smoker': 'on' if self.patient.is_smoker else '',
            'previous_hospitalization': 'on' if self.patient.previous_hospitalization else '',
        })

        self.assertEqual(response.status_code, 302)
        mock_create_prediction.assert_called_once()

    @patch('patients.views.Alert.auto_resolve_for_patient')
    @patch('patients.views.create_prediction_for_patient')
    def test_patient_update_resolves_alerts_when_status_not_admitted(self, mock_create_prediction, mock_auto_resolve):
        mock_create_prediction.return_value = None
        self.client.login(username='updater', password='testpass123')
        response = self.client.post(reverse('patient_update', args=[self.patient.patient_id]), {
            'first_name': self.patient.first_name,
            'last_name': self.patient.last_name,
            'date_of_birth': self.patient.date_of_birth.strftime('%Y-%m-%d'),
            'gender': self.patient.gender,
            'blood_group': self.patient.blood_group,
            'phone': self.patient.phone,
            'email': self.patient.email,
            'address': self.patient.address,
            'emergency_contact': self.patient.emergency_contact,
            'emergency_phone': self.patient.emergency_phone,
            'ward': self.ward.id,
            'bed_number': self.patient.bed_number,
            'admission_date': self.patient.admission_date.strftime('%Y-%m-%dT%H:%M'),
            'status': 'discharged',
            'has_chronic_disease': 'on' if self.patient.has_chronic_disease else '',
            'has_respiratory_condition': 'on' if self.patient.has_respiratory_condition else '',
            'has_cardiovascular_condition': 'on' if self.patient.has_cardiovascular_condition else '',
            'has_diabetes': 'on' if self.patient.has_diabetes else '',
            'has_immunodeficiency': 'on' if self.patient.has_immunodeficiency else '',
            'is_smoker': 'on' if self.patient.is_smoker else '',
            'previous_hospitalization': 'on' if self.patient.previous_hospitalization else '',
        })

        self.assertEqual(response.status_code, 302)
        mock_auto_resolve.assert_called_once_with(self.patient)
        mock_create_prediction.assert_not_called()

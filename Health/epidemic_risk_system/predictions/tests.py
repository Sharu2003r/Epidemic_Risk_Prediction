"""
Test Cases for Predictions Module
==================================
Tests for RiskPrediction model and ML classification
"""

from django.test import TestCase
from datetime import date
from unittest.mock import MagicMock, patch

import numpy as np

from wards.models import Ward
from patients.models import Patient
from .ml_model import EpidemicRiskPredictor
from .models import RiskPrediction, MLModelMetrics


class RiskPredictionTests(TestCase):
    """Test cases for RiskPrediction model - 10 tests"""
    
    def setUp(self):
        """Set up test data"""
        self.ward = Ward.objects.create(name="Test Ward", ward_code="TW001")
        self.patient = Patient.objects.create(
            first_name="Test",
            last_name="Patient",
            date_of_birth=date(1980, 1, 1),
            gender="M",
            ward=self.ward
        )
    
    # TC-PR01: Test prediction creation
    def test_prediction_creation(self):
        """TC-PR01: Test risk prediction record creation"""
        prediction = RiskPrediction.objects.create(
            patient=self.patient,
            ward=self.ward,
            risk_score=0.75
        )
        self.assertEqual(prediction.patient.first_name, "Test")
    
    # TC-PR02: Test high risk category assignment
    def test_high_risk_category(self):
        """TC-PR02: Test 'high' category for score >= 0.6"""
        prediction = RiskPrediction.objects.create(
            patient=self.patient,
            risk_score=0.85
        )
        self.assertEqual(prediction.risk_category, 'high')
    
    # TC-PR03: Test medium risk category assignment
    def test_medium_risk_category(self):
        """TC-PR03: Test 'medium' category for score 0.3-0.6"""
        prediction = RiskPrediction.objects.create(
            patient=self.patient,
            risk_score=0.45
        )
        self.assertEqual(prediction.risk_category, 'medium')
    
    # TC-PR04: Test low risk category assignment
    def test_low_risk_category(self):
        """TC-PR04: Test 'low' category for score < 0.3"""
        prediction = RiskPrediction.objects.create(
            patient=self.patient,
            risk_score=0.15
        )
        self.assertEqual(prediction.risk_category, 'low')
    
    # TC-PR05: Test percentage calculation
    def test_percentage_calculation(self):
        """TC-PR05: Test risk_percentage = risk_score * 100"""
        prediction = RiskPrediction.objects.create(
            patient=self.patient,
            risk_score=0.75
        )
        self.assertEqual(prediction.risk_percentage, 75.0)
    
    # TC-PR06: Test recommendation generation for high risk
    def test_high_risk_recommendation(self):
        """TC-PR06: Test recommendations generated for high risk"""
        prediction = RiskPrediction.objects.create(
            patient=self.patient,
            risk_score=0.90
        )
        self.assertIn("Immediate attention", prediction.recommendation)
        self.assertIn("isolation", prediction.recommendation.lower())
    
    # TC-PR07: Test recommendation for medium risk
    def test_medium_risk_recommendation(self):
        """TC-PR07: Test recommendations for medium risk"""
        prediction = RiskPrediction.objects.create(
            patient=self.patient,
            risk_score=0.50
        )
        self.assertIn("monitoring", prediction.recommendation.lower())
    
    # TC-PR08: Test boundary condition at 0.6
    def test_boundary_high_risk(self):
        """TC-PR08: Test boundary: score exactly 0.6 is 'high'"""
        prediction = RiskPrediction.objects.create(
            patient=self.patient,
            risk_score=0.60
        )
        self.assertEqual(prediction.risk_category, 'high')
    
    # TC-PR09: Test boundary condition at 0.3
    def test_boundary_medium_risk(self):
        """TC-PR09: Test boundary: score exactly 0.3 is 'medium'"""
        prediction = RiskPrediction.objects.create(
            patient=self.patient,
            risk_score=0.30
        )
        self.assertEqual(prediction.risk_category, 'medium')
    
    # TC-PR10: Test special recommendation for high infection ward
    def test_ward_infection_recommendation(self):
        """TC-PR10: Test special recommendation for high ward infection"""
        prediction = RiskPrediction.objects.create(
            patient=self.patient,
            risk_score=0.70,
            ward_infection_rate=0.35
        )
        self.assertIn("Ward has high infection rate", prediction.recommendation)


class MLModelMetricsTests(TestCase):
    """Test cases for MLModelMetrics model - 2 tests"""
    
    # TC-ML01: Test metrics storage
    def test_metrics_creation(self):
        """TC-ML01: Test ML metrics record creation"""
        from django.utils import timezone
        metrics = MLModelMetrics.objects.create(
            model_name="Random Forest",
            model_version="v1.0",
            accuracy=0.92,
            precision=0.89,
            recall=0.91,
            f1_score=0.90,
            training_samples=1000,
            test_samples=200,
            training_date=timezone.now(),
            model_path="/models/rf.pkl"
        )
        self.assertEqual(metrics.accuracy, 0.92)
    
    # TC-ML02: Test string representation
    def test_metrics_str(self):
        """TC-ML02: Test metrics string format"""
        from django.utils import timezone
        metrics = MLModelMetrics.objects.create(
            model_name="Random Forest",
            model_version="v1.0",
            accuracy=0.92,
            precision=0.89,
            recall=0.91,
            f1_score=0.90,
            training_samples=1000,
            test_samples=200,
            training_date=timezone.now(),
            model_path="/models/rf.pkl"
        )
        self.assertIn("Random Forest", str(metrics))
        self.assertIn("92", str(metrics))


class PredictorCompatibilityTests(TestCase):
    """Regression tests for sklearn pickle compatibility fallbacks."""

    @patch.object(EpidemicRiskPredictor, 'train_with_synthetic_data')
    @patch('predictions.ml_model.joblib.load')
    @patch('predictions.ml_model.os.path.exists')
    def test_load_model_retrains_when_persisted_model_incompatible(self, mock_exists, mock_joblib_load, mock_train):
        predictor = EpidemicRiskPredictor()
        predictor.model_path = 'mock_model.pkl'
        predictor.scaler_path = 'mock_scaler.pkl'

        mock_exists.return_value = True
        mock_model = MagicMock()
        mock_scaler = MagicMock()
        mock_scaler.transform.side_effect = AttributeError('incompatible model/scaler')
        mock_joblib_load.side_effect = [mock_model, mock_scaler]

        predictor.load_model()

        mock_train.assert_called_once()

    @patch.object(EpidemicRiskPredictor, 'train_with_synthetic_data')
    def test_predict_retrains_when_inference_fails(self, mock_train):
        predictor = EpidemicRiskPredictor()
        predictor.model = MagicMock()
        predictor.scaler = MagicMock()

        predictor.scaler.transform.return_value = np.zeros((1, len(predictor.feature_names)))
        predictor.model.predict.side_effect = [AttributeError('missing attribute'), np.array([2])]
        predictor.model.predict_proba.return_value = np.array([[0.1, 0.2, 0.7]])

        result = predictor.predict(np.zeros((1, len(predictor.feature_names))))

        mock_train.assert_called_once()
        self.assertEqual(result['risk_category'], 'high')

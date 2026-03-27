"""
Machine Learning Module for Epidemic Risk Prediction
Uses Random Forest Classifier for patient-specific risk assessment
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report
import joblib
import os
from django.conf import settings
from datetime import datetime


class EpidemicRiskPredictor:
    """
    Random Forest-based epidemic risk prediction model
    
    Features:
    - Patient vulnerability score
    - Ward infection rate
    - Length of hospital stay
    - Environmental risk factor
    - Epidemic severity factor
    - Age group
    - Ward type risk
    """
    
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.model_version = 'v1.0'
        self.feature_names = [
            'patient_vulnerability',
            'ward_infection_rate',
            'length_of_stay',
            'environmental_factor',
            'epidemic_factor',
            'age_normalized',
            'ward_type_risk',
            'occupancy_rate',
            'ventilation_score'
        ]
        self.model_path = os.path.join(settings.BASE_DIR, 'ml_models', 'risk_predictor.pkl')
        self.scaler_path = os.path.join(settings.BASE_DIR, 'ml_models', 'scaler.pkl')
        
    def prepare_features(self, patient_data, ward_data, environmental_data=None, epidemic_data=None):
        """
        Prepare feature vector for prediction
        
        Args:
            patient_data: dict with patient information
            ward_data: dict with ward information
            environmental_data: dict with environmental factors (optional)
            epidemic_data: dict with epidemic trends (optional)
        
        Returns:
            numpy array of features
        """
        # Patient features
        patient_vulnerability = patient_data.get('vulnerability_score', 0)
        age = patient_data.get('age', 30)
        length_of_stay = patient_data.get('length_of_stay', 1)
        
        # Normalize age (0-1 scale)
        age_normalized = min(age / 100, 1.0)
        
        # Ward features
        ward_infection_rate = ward_data.get('infection_rate', 0) / 100  # Convert to 0-1
        occupancy_rate = ward_data.get('occupancy_rate', 0) / 100
        ventilation_score = ward_data.get('ventilation_score', 0.5)
        
        # Ward type risk
        ward_type = ward_data.get('ward_type', 'general')
        ward_type_risks = {
            'icu': 0.8,
            'emergency': 0.7,
            'covid': 0.9,
            'isolation': 0.75,
            'surgical': 0.5,
            'general': 0.3,
            'pediatric': 0.4,
            'maternity': 0.35
        }
        ward_type_risk = ward_type_risks.get(ward_type, 0.3)
        
        # Environmental factors
        if environmental_data:
            environmental_factor = environmental_data.get('risk_factor', 0)
        else:
            environmental_factor = 0.2  # Default moderate risk
        
        # Epidemic factors
        if epidemic_data:
            epidemic_factor = min(epidemic_data.get('reproduction_rate', 1) / 3, 1.0)
        else:
            epidemic_factor = 0.3  # Default moderate epidemic
        
        # Normalize length of stay (cap at 30 days)
        length_of_stay_normalized = min(length_of_stay / 30, 1.0)
        
        features = np.array([
            patient_vulnerability,
            ward_infection_rate,
            length_of_stay_normalized,
            environmental_factor,
            epidemic_factor,
            age_normalized,
            ward_type_risk,
            occupancy_rate,
            ventilation_score
        ]).reshape(1, -1)
        
        return features
    
    def train(self, X, y):
        """
        Train the Random Forest model
        
        Args:
            X: Feature matrix
            y: Target labels (0=low, 1=medium, 2=high)
        
        Returns:
            dict with training metrics
        """
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Initialize and train Random Forest
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            n_jobs=-1,
            class_weight='balanced'
        )
        
        self.model.fit(X_train_scaled, y_train)
        
        # Evaluate
        y_pred = self.model.predict(X_test_scaled)
        
        metrics = {
            'accuracy': accuracy_score(y_test, y_pred),
            'precision': precision_score(y_test, y_pred, average='weighted'),
            'recall': recall_score(y_test, y_pred, average='weighted'),
            'f1_score': f1_score(y_test, y_pred, average='weighted'),
            'training_samples': len(X_train),
            'test_samples': len(X_test),
            'feature_importance': dict(zip(self.feature_names, self.model.feature_importances_.tolist())),
            'classification_report': classification_report(y_test, y_pred, target_names=['Low', 'Medium', 'High'])
        }
        
        # Save model
        self.save_model()
        
        return metrics
    
    def predict(self, features):
        """
        Predict risk for given features
        
        Args:
            features: numpy array of features
        
        Returns:
            dict with risk_score, risk_category, and probabilities
        """
        if self.model is None:
            self.load_model()

        try:
            # Scale features
            features_scaled = self.scaler.transform(features)

            # Get prediction and probabilities
            prediction = self.model.predict(features_scaled)[0]
            probabilities = self.model.predict_proba(features_scaled)[0]
        except Exception:
            # Persisted model/scaler can be incompatible across sklearn versions.
            # Recover by retraining with synthetic bootstrap data.
            self.train_with_synthetic_data()
            features_scaled = self.scaler.transform(features)
            prediction = self.model.predict(features_scaled)[0]
            probabilities = self.model.predict_proba(features_scaled)[0]
        
        # Map prediction to category
        categories = ['low', 'medium', 'high']
        risk_category = categories[prediction]
        
        # Calculate overall risk score (weighted sum of probabilities)
        risk_score = probabilities[1] * 0.5 + probabilities[2] * 1.0
        risk_score = min(max(risk_score, 0), 1)  # Clamp to 0-1
        
        return {
            'risk_score': float(risk_score),
            'risk_category': risk_category,
            'probabilities': {
                'low': float(probabilities[0]),
                'medium': float(probabilities[1]),
                'high': float(probabilities[2])
            }
        }
    
    def predict_for_patient(self, patient, ward, env_data=None, epidemic_data=None):
        """
        Predict risk for a specific patient
        
        Args:
            patient: Patient model instance
            ward: Ward model instance
            env_data: EnvironmentalData instance (optional)
            epidemic_data: EpidemicData instance (optional)
        
        Returns:
            dict with prediction results
        """
        patient_data = {
            'vulnerability_score': patient.vulnerability_score,
            'age': patient.age,
            'length_of_stay': patient.get_length_of_stay()
        }
        
        ward_data = {
            'infection_rate': ward.infection_rate if ward else 0,
            'occupancy_rate': ward.occupancy_rate if ward else 0,
            'ventilation_score': ward.get_ventilation_score() if ward else 0.5,
            'ward_type': ward.ward_type if ward else 'general'
        }
        
        environmental_data = None
        if env_data:
            environmental_data = {
                'risk_factor': env_data.environmental_risk_factor
            }
        
        epidemic_info = None
        if epidemic_data:
            epidemic_info = {
                'reproduction_rate': epidemic_data.reproduction_rate
            }
        
        features = self.prepare_features(patient_data, ward_data, environmental_data, epidemic_info)
        
        result = self.predict(features)
        result['features'] = {
            'patient_vulnerability': patient_data['vulnerability_score'],
            'ward_infection_rate': ward_data['infection_rate'],
            'length_of_stay': patient_data['length_of_stay'],
            'environmental_factor': environmental_data['risk_factor'] if environmental_data else 0.2,
            'epidemic_factor': epidemic_info['reproduction_rate'] / 3 if epidemic_info else 0.3
        }
        
        return result
    
    def save_model(self):
        """Save trained model and scaler"""
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)
        joblib.dump(self.model, self.model_path)
        joblib.dump(self.scaler, self.scaler_path)
    
    def load_model(self):
        """Load trained model and scaler"""
        if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
            try:
                self.model = joblib.load(self.model_path)
                self.scaler = joblib.load(self.scaler_path)
                self._validate_loaded_artifacts()
                return
            except Exception:
                # Fall back to bootstrap retraining when persisted artifacts are incompatible.
                pass

        # Train with synthetic data if no model exists or persisted model is invalid
        self.train_with_synthetic_data()

    def _validate_loaded_artifacts(self):
        """Run a lightweight inference smoke test to verify loaded model/scaler compatibility."""
        sample = np.zeros((1, len(self.feature_names)))
        transformed = self.scaler.transform(sample)
        self.model.predict(transformed)
        self.model.predict_proba(transformed)
    
    def train_with_synthetic_data(self):
        """Train model with synthetic data for initial deployment"""
        np.random.seed(42)
        n_samples = 1000
        
        # Generate synthetic features
        X = np.random.rand(n_samples, 9)
        
        # Generate labels based on a rule (simulating real-world patterns)
        y = []
        for row in X:
            score = (
                row[0] * 0.25 +  # vulnerability
                row[1] * 0.20 +  # ward infection
                row[2] * 0.10 +  # length of stay
                row[3] * 0.15 +  # environmental
                row[4] * 0.10 +  # epidemic
                row[5] * 0.05 +  # age
                row[6] * 0.10 +  # ward type
                row[7] * 0.03 +  # occupancy
                (1 - row[8]) * 0.02  # ventilation (inverse)
            )
            
            if score > 0.6:
                y.append(2)  # High
            elif score > 0.35:
                y.append(1)  # Medium
            else:
                y.append(0)  # Low
        
        y = np.array(y)
        
        return self.train(X, y)


def get_predictor():
    """Get singleton predictor instance"""
    if not hasattr(get_predictor, 'instance'):
        get_predictor.instance = EpidemicRiskPredictor()
    return get_predictor.instance
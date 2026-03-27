#!/usr/bin/env python
"""Script to create high-risk predictions for the newly added patients"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'epidemic_risk_system.settings')
django.setup()

from patients.models import Patient
from predictions.models import RiskPrediction

# Get the two patients we just created
patients = Patient.objects.filter(last_name__in=['Johnson', 'Garcia']).order_by('-created_at')

print(f"Found {patients.count()} patients to create predictions for:")

for patient in patients:
    print(f"\nCreating high-risk prediction for {patient.full_name}...")
    
    # Create high-risk prediction
    prediction = RiskPrediction(
        patient=patient,
        ward=patient.ward,
        patient_vulnerability=patient.vulnerability_score,
        ward_infection_rate=0.45,
        length_of_stay=patient.get_length_of_stay(),
        environmental_factor=0.35,
        epidemic_factor=0.40,
        risk_score=0.75,  # High risk score
        model_version='v1.0'
    )
    prediction.save()
    
    print(f"✓ Created prediction: {prediction.risk_category.upper()} ({prediction.risk_percentage}%)")
    print(f"  Risk Score: {prediction.risk_score}")
    print(f"  Recommendation: {prediction.recommendation[:80]}...")

print("\n✓ Successfully created high-risk predictions for both patients!")

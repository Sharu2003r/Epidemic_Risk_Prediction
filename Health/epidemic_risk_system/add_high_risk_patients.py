#!/usr/bin/env python
"""Script to add two high-risk patients to the system"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'epidemic_risk_system.settings')
django.setup()

from patients.models import Patient
from django.utils import timezone

def create_high_risk_patient(first_name, last_name, date_of_birth, conditions):
    """Create a high-risk patient with specified conditions"""
    patient = Patient(
        first_name=first_name,
        last_name=last_name,
        date_of_birth=date_of_birth,
        gender='M',
        blood_group='O+',
        phone='555-' + str(hash(first_name + last_name))[-4:],
        email=f"{first_name.lower()}.{last_name.lower()}@hospital.com",
        address="123 Medical Center Drive",
        emergency_contact="Emergency Contact",
        emergency_phone="911",
        admission_date=timezone.now(),
        status='admitted',
        has_chronic_disease=conditions.get('chronic_disease', False),
        has_respiratory_condition=conditions.get('respiratory', False),
        has_cardiovascular_condition=conditions.get('cardiovascular', False),
        has_diabetes=conditions.get('diabetes', False),
        has_immunodeficiency=conditions.get('immunodeficiency', False),
        is_smoker=conditions.get('smoker', False),
        previous_hospitalization=conditions.get('prev_hosp', False),
    )
    patient.save()
    return patient

# Patient 1: Elderly patient with multiple conditions
print("Creating Patient 1: Elderly patient with high-risk conditions...")
dob1 = datetime(1955, 3, 15).date()  # 70 years old
conditions1 = {
    'chronic_disease': True,
    'respiratory': True,
    'cardiovascular': True,
    'diabetes': True,
    'immunodeficiency': False,
    'smoker': True,
    'prev_hosp': True,
}
patient1 = create_high_risk_patient('Robert', 'Johnson', dob1, conditions1)
print(f"✓ Created: {patient1.patient_id} - {patient1.full_name}")
print(f"  Age: {patient1.age}, Vulnerability Score: {patient1.vulnerability_score:.2f}")
print(f"  Conditions: Chronic Disease, Respiratory, Cardiovascular, Diabetes, Smoker, Prev Hospitalization\n")

# Patient 2: Immunocompromised patient
print("Creating Patient 2: Immunocompromised patient with high-risk conditions...")
dob2 = datetime(1975, 7, 22).date()  # 50 years old
conditions2 = {
    'chronic_disease': True,
    'respiratory': False,
    'cardiovascular': True,
    'diabetes': True,
    'immunodeficiency': True,
    'smoker': False,
    'prev_hosp': True,
}
patient2 = create_high_risk_patient('Maria', 'Garcia', dob2, conditions2)
print(f"✓ Created: {patient2.patient_id} - {patient2.full_name}")
print(f"  Age: {patient2.age}, Vulnerability Score: {patient2.vulnerability_score:.2f}")
print(f"  Conditions: Chronic Disease, Cardiovascular, Diabetes, Immunodeficiency, Prev Hospitalization\n")

print("✓ Successfully added 2 high-risk patients to the system!")

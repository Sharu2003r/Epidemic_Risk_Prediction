"""
Synthetic Data Generation Script for Hospital Epidemic Risk Prediction System
This script generates realistic synthetic data for testing and training the ML model.
"""

import os
import sys
import django
import random
from datetime import datetime, timedelta
from decimal import Decimal

# Setup Django environment
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'epidemic_risk_system.settings')
django.setup()

from django.contrib.auth.models import User
from django.utils import timezone
from core.models import UserProfile
from patients.models import Patient
from wards.models import Ward, EpidemicData, EnvironmentalData, WardDailyStats
from predictions.models import RiskPrediction
from alerts.models import Alert


# Constants
WARD_TYPES = ['general', 'icu', 'pediatric', 'maternity', 'surgical', 'emergency']
WARD_NAMES = {
    'general': ['General Ward A', 'General Ward B', 'General Ward C'],
    'icu': ['ICU-1', 'ICU-2', 'Cardiac ICU'],
    'pediatric': ['Pediatric Ward', 'NICU'],
    'maternity': ['Maternity Ward', 'Labor & Delivery'],
    'surgical': ['Surgical Ward A', 'Surgical Ward B'],
    'emergency': ['Emergency Room', 'Trauma Center']
}
FIRST_NAMES = ['John', 'Jane', 'Michael', 'Emily', 'David', 'Sarah', 'Robert', 'Lisa', 
               'William', 'Maria', 'James', 'Jennifer', 'Charles', 'Amanda', 'Thomas',
               'Elizabeth', 'Daniel', 'Jessica', 'Matthew', 'Ashley', 'Anthony', 'Nicole']
LAST_NAMES = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 
              'Davis', 'Rodriguez', 'Martinez', 'Hernandez', 'Lopez', 'Wilson', 'Anderson',
              'Thomas', 'Taylor', 'Moore', 'Jackson', 'Martin', 'Lee', 'Perez', 'Thompson']
PATHOGENS = ['Influenza A', 'Influenza B', 'COVID-19', 'RSV', 'MRSA', 'C. diff', 'Norovirus']


def create_admin_user():
    """Create admin superuser"""
    print("Creating admin user...")
    if not User.objects.filter(username='admin').exists():
        admin = User.objects.create_superuser(
            username='admin',
            email='admin@hospital.com',
            password='admin123',
            first_name='System',
            last_name='Administrator'
        )
        UserProfile.objects.create(user=admin, role='admin')
        print("  ✓ Admin user created (username: admin, password: admin123)")
    else:
        print("  - Admin user already exists")


def create_staff_users():
    """Create sample staff users"""
    print("Creating staff users...")
    staff_data = [
        ('doctor1', 'Dr. John', 'Smith', 'doctor'),
        ('doctor2', 'Dr. Sarah', 'Johnson', 'doctor'),
        ('nurse1', 'Nurse Mary', 'Williams', 'nursing'),
        ('ic_officer', 'Officer James', 'Brown', 'infection_control'),
    ]
    
    for username, first, last, role in staff_data:
        if not User.objects.filter(username=username).exists():
            user = User.objects.create_user(
                username=username,
                email=f'{username}@hospital.com',
                password='staff123',
                first_name=first,
                last_name=last
            )
            UserProfile.objects.create(user=user, role=role)
            print(f"  ✓ Created {role}: {username}")


def create_wards():
    """Create hospital wards"""
    print("Creating hospital wards...")
    wards = []
    floor = 1
    ward_num = 1
    
    for ward_type, names in WARD_NAMES.items():
        for name in names:
            ward_code = f"W{ward_num:03d}"
            if not Ward.objects.filter(name=name).exists():
                total_beds = random.randint(15, 40) if ward_type != 'icu' else random.randint(8, 15)
                occupied = random.randint(int(total_beds * 0.4), int(total_beds * 0.9))
                ward = Ward.objects.create(
                    name=name,
                    ward_code=ward_code,
                    ward_type=ward_type,
                    floor=floor,
                    total_beds=total_beds,
                    occupied_beds=occupied,
                    is_active=True
                )
                wards.append(ward)
                print(f"  ✓ Created ward: {name} (Beds: {total_beds})")
            else:
                wards.append(Ward.objects.get(name=name))
            ward_num += 1
        floor += 1
    
    return wards


def create_patients(wards, count=100):
    """Create synthetic patients"""
    print(f"Creating {count} patients...")
    patients = []
    
    for i in range(count):
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        
        # Age distribution: skewed towards elderly for hospital setting
        age_group = random.choices([1, 2, 3, 4, 5], weights=[5, 15, 20, 25, 35])[0]
        if age_group == 1:
            age = random.randint(0, 18)
        elif age_group == 2:
            age = random.randint(19, 35)
        elif age_group == 3:
            age = random.randint(36, 50)
        elif age_group == 4:
            age = random.randint(51, 65)
        else:
            age = random.randint(66, 95)
        
        dob = datetime.now() - timedelta(days=age*365 + random.randint(0, 365))
        
        # Assign ward based on age
        if age < 18:
            ward = random.choice([w for w in wards if w.ward_type == 'pediatric'] or wards)
        else:
            ward = random.choice(wards)
        
        # Admission date (within last 30 days)
        admission_days_ago = random.randint(0, 30)
        admission_date = datetime.now() - timedelta(days=admission_days_ago)
        
        # Status based on length of stay
        if admission_days_ago > 20:
            status = random.choices(['admitted', 'discharged', 'critical'], weights=[40, 40, 20])[0]
        else:
            status = random.choices(['admitted', 'critical'], weights=[85, 15])[0]
        
        # Vulnerability factors (higher for elderly)
        has_chronic = random.random() < (0.3 + age/200)
        has_respiratory = random.random() < (0.2 + age/250)
        has_cardiovascular = random.random() < (0.15 + age/200)
        has_diabetes = random.random() < (0.15 + age/300)
        has_immunodeficiency = random.random() < 0.1
        is_smoker = random.random() < 0.2 if age > 18 else False
        previous_hospitalization = random.random() < 0.3
        
        patient = Patient.objects.create(
            first_name=first_name,
            last_name=last_name,
            date_of_birth=dob.date(),
            gender=random.choice(['M', 'F']),
            blood_group=random.choice(['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']),
            phone=f"+1{random.randint(1000000000, 9999999999)}",
            email=f"{first_name.lower()}.{last_name.lower()}{random.randint(1,99)}@email.com",
            address=f"{random.randint(100, 9999)} {random.choice(['Main', 'Oak', 'Maple', 'Cedar', 'Pine'])} Street",
            emergency_contact=f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}",
            emergency_phone=f"+1{random.randint(1000000000, 9999999999)}",
            ward=ward if status != 'discharged' else None,
            bed_number=f"{ward.name[0]}{random.randint(1, ward.total_beds)}" if status != 'discharged' else '',
            admission_date=timezone.now() - timedelta(days=admission_days_ago),
            discharge_date=timezone.now() if status == 'discharged' else None,
            status=status,
            has_chronic_disease=has_chronic,
            has_respiratory_condition=has_respiratory,
            has_cardiovascular_condition=has_cardiovascular,
            has_diabetes=has_diabetes,
            has_immunodeficiency=has_immunodeficiency,
            is_smoker=is_smoker,
            previous_hospitalization=previous_hospitalization
        )
        patients.append(patient)
        
        if (i + 1) % 20 == 0:
            print(f"  ✓ Created {i + 1} patients...")
    
    print(f"  ✓ Created {len(patients)} patients total")
    return patients


def create_epidemic_data(wards, days=30):
    """Create regional epidemic data (for external data from WHO/CDC etc.)"""
    print(f"Creating epidemic data for last {days} days...")
    
    regions = ['Local City', 'Surrounding Area', 'State', 'Country']
    diseases = ['COVID-19', 'Influenza', 'RSV', 'Norovirus']
    
    for region in regions:
        for disease in diseases:
            base_cases = random.randint(100, 5000)
            total_cases = 0
            total_deaths = 0
            total_recovered = 0
            
            for day in range(days, 0, -1):
                date = datetime.now().date() - timedelta(days=day)
                
                daily_cases = random.randint(10, max(20, base_cases // 30))
                daily_deaths = random.randint(0, max(1, daily_cases // 20))
                daily_recovered = random.randint(0, max(1, daily_cases // 2))
                
                total_cases += daily_cases
                total_deaths += daily_deaths
                total_recovered += daily_recovered
                
                EpidemicData.objects.get_or_create(
                    date=date,
                    region=region,
                    disease_name=disease,
                    defaults={
                        'daily_cases': daily_cases,
                        'total_cases': total_cases,
                        'daily_deaths': daily_deaths,
                        'total_deaths': total_deaths,
                        'daily_recovered': daily_recovered,
                        'total_recovered': total_recovered,
                        'positivity_rate': random.uniform(1.0, 15.0),
                        'reproduction_rate': random.uniform(0.8, 2.5),
                        'source': random.choice(['who', 'cdc', 'gov', 'synthetic'])
                    }
                )
    
    print(f"  ✓ Created epidemic data for {len(regions)} regions x {len(diseases)} diseases")


def create_environmental_data(wards, days=7):
    """Create environmental data for the hospital area"""
    print(f"Creating environmental data...")
    
    locations = ['Hospital Main', 'ICU Wing', 'Emergency Dept', 'General Wards']
    seasons = ['summer', 'monsoon', 'autumn', 'winter', 'spring']
    current_season = random.choice(seasons)
    
    for location in locations:
        for day in range(days):
            date = datetime.now().date() - timedelta(days=day)
            
            EnvironmentalData.objects.get_or_create(
                date=date,
                location=location,
                defaults={
                    'temperature': round(random.uniform(15, 35), 1),
                    'humidity': round(random.uniform(30, 80), 1),
                    'air_quality_index': random.randint(30, 150),
                    'season': current_season,
                    'indoor_temperature': round(random.uniform(20, 26), 1),
                    'indoor_humidity': round(random.uniform(40, 60), 1)
                }
            )
    
    print(f"  ✓ Created environmental data for {len(locations)} locations")


def create_ward_daily_stats(wards, days=14):
    """Create daily statistics for each ward"""
    print(f"Creating ward daily stats...")
    
    for ward in wards:
        for day in range(days):
            date = datetime.now().date() - timedelta(days=day)
            
            patient_count = random.randint(int(ward.total_beds * 0.5), ward.total_beds)
            new_infections = random.randint(0, max(1, patient_count // 10))
            
            WardDailyStats.objects.get_or_create(
                ward=ward,
                date=date,
                defaults={
                    'patient_count': patient_count,
                    'new_admissions': random.randint(0, 5),
                    'discharges': random.randint(0, 4),
                    'new_infections': new_infections,
                    'total_infections': random.randint(new_infections, new_infections + 5),
                    'recoveries': random.randint(0, new_infections),
                    'high_risk_patients': random.randint(0, max(1, patient_count // 5)),
                    'medium_risk_patients': random.randint(0, max(1, patient_count // 3)),
                    'low_risk_patients': random.randint(0, max(1, patient_count // 2))
                }
            )
    
    print(f"  ✓ Created daily stats for {len(wards)} wards")


def calculate_risk_and_create_predictions(patients, wards):
    """Calculate risk scores and create predictions"""
    print("Generating risk predictions...")
    
    # Get admitted patients
    admitted_patients = [p for p in patients if p.status in ['admitted', 'critical']]
    
    for patient in admitted_patients:
        if not patient.ward:
            continue
            
        # Use ward's infection_rate property instead of epidemic data
        infection_rate = patient.ward.infection_rate if patient.ward.infection_rate > 0 else random.uniform(1, 5)
        
        # Calculate vulnerability
        vulnerability = patient.calculate_vulnerability_score()
        
        # Calculate stay duration factor
        stay_days = patient.get_length_of_stay()
        stay_factor = min(stay_days / 30, 1.0)
        
        # Calculate occupancy
        occupancy = patient.ward.occupancy_rate / 100
        
        # Combined risk calculation
        risk_score = (
            vulnerability * 0.35 +
            (infection_rate / 10) * 0.30 +
            stay_factor * 0.20 +
            occupancy * 0.15
        )
        risk_score = min(max(risk_score, 0), 1)
        
        # Determine category
        if risk_score > 0.6:
            category = 'high'
        elif risk_score > 0.3:
            category = 'medium'
        else:
            category = 'low'
        
        # Update patient vulnerability
        patient.vulnerability_score = round(vulnerability, 4)
        patient.save()
        
        # Create prediction record
        RiskPrediction.objects.create(
            patient=patient,
            ward=patient.ward,
            risk_score=round(risk_score, 4),
            risk_category=category,
            patient_vulnerability=round(vulnerability, 4),
            ward_infection_rate=round(infection_rate, 2),
            length_of_stay=stay_days,
            prediction_date=timezone.now()
        )
    
    print(f"  ✓ Created predictions for {len(admitted_patients)} patients")


def create_alerts(patients):
    """Create alerts for high-risk patients"""
    print("Creating alerts...")
    
    # Get patients with high risk predictions
    from django.db.models import Subquery, OuterRef
    high_risk_predictions = RiskPrediction.objects.filter(
        risk_category='high'
    ).values_list('patient_id', flat=True).distinct()
    
    high_risk = Patient.objects.filter(
        id__in=high_risk_predictions,
        status__in=['admitted', 'critical']
    )[:10]
    
    for patient in high_risk:
        # alert_type choices: 'critical', 'warning', 'info'
        # priority choices: 1 (Low), 2 (Medium), 3 (High), 4 (Critical)
        Alert.objects.create(
            alert_type='critical' if patient.status == 'critical' else 'warning',
            priority=4 if patient.status == 'critical' else 3,
            title=f'High Risk Alert: {patient.full_name}',
            message=f'Patient {patient.full_name} (ID: {patient.patient_id}) has been identified as HIGH RISK for epidemic exposure. Ward: {patient.ward.name if patient.ward else "Unknown"}. Vulnerability Score: {patient.vulnerability_score}. Immediate attention recommended.',
            recommendation='Recommend isolation and enhanced monitoring. Review infection control protocols.',
            patient=patient,
            ward=patient.ward
        )
    
    print(f"  ✓ Created {len(high_risk)} alerts")


def main():
    """Main function to generate all synthetic data"""
    print("=" * 60)
    print("Hospital Epidemic Risk Prediction System")
    print("Synthetic Data Generation")
    print("=" * 60)
    print()
    
    # Create users
    create_admin_user()
    create_staff_users()
    print()
    
    # Create wards
    wards = create_wards()
    print()
    
    # Create patients
    patients = create_patients(wards, count=100)
    print()
    
    # Create epidemic data
    create_epidemic_data(wards, days=30)
    print()
    
    # Create environmental data
    create_environmental_data(wards, days=7)
    print()
    
    # Create ward daily stats
    create_ward_daily_stats(wards, days=14)
    print()
    
    # Calculate risks and create predictions
    calculate_risk_and_create_predictions(patients, wards)
    print()
    
    # Create alerts
    create_alerts(patients)
    print()
    
    print("=" * 60)
    print("Data generation complete!")
    print("=" * 60)
    print()
    print("Summary:")
    print(f"  - Users: {User.objects.count()}")
    print(f"  - Wards: {Ward.objects.count()}")
    print(f"  - Patients: {Patient.objects.count()}")
    print(f"  - Epidemic Data Records: {EpidemicData.objects.count()}")
    print(f"  - Environmental Data Records: {EnvironmentalData.objects.count()}")
    print(f"  - Ward Daily Stats: {WardDailyStats.objects.count()}")
    print(f"  - Predictions: {RiskPrediction.objects.count()}")
    print(f"  - Alerts: {Alert.objects.count()}")
    print()
    print("Login credentials:")
    print("  Admin: username='admin', password='admin123'")
    print("  Staff: username='doctor1/doctor2/nurse1/ic_officer', password='staff123'")


if __name__ == '__main__':
    main()

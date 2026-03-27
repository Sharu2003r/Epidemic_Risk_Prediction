# Web-Based AI System for Patient-Specific Epidemic Risk Prediction
## Complete Data Pipeline Documentation

---

## Table of Contents
1. [System Overview](#1-system-overview)
2. [Unified Data Flow](#2-unified-data-flow)
3. [Centralized Database Design](#3-centralized-database-design)
4. [Continuous Data Lifecycle](#4-continuous-data-lifecycle)
5. [Example Scenario](#5-example-scenario)
6. [Integration Between Pages](#6-integration-between-pages)
7. [Machine Learning Integration](#7-machine-learning-integration)
8. [Data Consistency Strategy](#8-data-consistency-strategy)
9. [Final Continuous Workflow](#9-final-continuous-workflow)

---

## 1. System Overview

This system is a **Django-based web application** that predicts epidemic exposure risk for individual patients inside a hospital environment using **Machine Learning (Random Forest Algorithm)**. The entire system operates on a **single centralized SQLite database** that ensures all modules share and reuse the same dataset.

### Core Components
```
┌─────────────────────────────────────────────────────────────────────────┐
│                    CENTRALIZED DATABASE (db.sqlite3)                     │
├─────────────────────────────────────────────────────────────────────────┤
│  Users │ Patients │ Wards │ Environmental │ Risk Predictions │ Alerts  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        │                           │                           │
        ▼                           ▼                           ▼
  ┌───────────┐             ┌───────────────┐            ┌───────────┐
  │   Core    │             │  Predictions  │            │  Reports  │
  │   Module  │             │    Module     │            │  Module   │
  │(Auth/Dash)│             │ (ML Engine)   │            │(Analytics)│
  └───────────┘             └───────────────┘            └───────────┘
```

---

## 2. Unified Data Flow

The data flows through the system in a **continuous logical sequence** where the output of one module becomes the input of the next:

```
┌──────────────────────────────────────────────────────────────────────────────────┐
│                           UNIFIED DATA FLOW DIAGRAM                               │
└──────────────────────────────────────────────────────────────────────────────────┘

Step 1          Step 2              Step 3              Step 4
┌─────────┐    ┌──────────────┐    ┌─────────────┐    ┌──────────────────┐
│  User   │───▶│   Patient    │───▶│    Data     │───▶│  Environmental   │
│  Login  │    │ Registration │    │   Storage   │    │ Data Integration │
└─────────┘    └──────────────┘    └─────────────┘    └──────────────────┘
     │               │                    │                    │
     │               │                    │                    │
     ▼               ▼                    ▼                    ▼
 ┌────────┐    ┌───────────┐        ┌──────────┐        ┌────────────┐
 │Session │    │ Patient   │        │ Central  │        │Weather API │
 │Created │    │ Record    │        │ Database │        │Integration │
 │(UserID)│    │ (PatientID)│        │(SQLite)  │        │            │
 └────────┘    └───────────┘        └──────────┘        └────────────┘

Step 5              Step 6              Step 7              Step 8
┌──────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│     Data     │───▶│  ML Risk     │───▶│    Risk      │───▶│    Alert     │
│Preprocessing │    │ Prediction   │    │Classification│    │ Generation   │
└──────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
     │                    │                    │                    │
     ▼                    ▼                    ▼                    ▼
┌────────────┐      ┌────────────┐      ┌────────────┐      ┌────────────┐
│ Feature    │      │ Random     │      │ Low/Medium │      │ Create     │
│ Vector     │      │ Forest     │      │ /High Risk │      │ Alerts     │
│ Creation   │      │ Classifier │      │ Categories │      │ in DB      │
└────────────┘      └────────────┘      └────────────┘      └────────────┘

Step 9              Step 10
┌──────────────┐    ┌──────────────┐
│  Dashboard   │───▶│   Report     │
│Visualization │    │ Generation   │
└──────────────┘    └──────────────┘
     │                    │
     ▼                    ▼
┌────────────┐      ┌────────────┐
│ Charts &   │      │ PDF/CSV    │
│ Statistics │      │ Export     │
└────────────┘      └────────────┘
```

### Data Flow Description

| Step | Module | Input From | Output To | Description |
|------|--------|------------|-----------|-------------|
| 1 | User Login | User credentials | Session/Database | Authenticates user, creates session, logs activity |
| 2 | Patient Registration | User input form | Patient table | Creates patient record with unique Patient ID |
| 3 | Data Storage | Patient data | Central DB | Stores in `patients_patient` table with foreign keys |
| 4 | Environmental Data | Weather API/Manual | Environmental table | Integrates temperature, humidity, air quality |
| 5 | Data Preprocessing | Patient + Ward + Environment | Feature vector | Normalizes and combines all data for ML |
| 6 | ML Risk Prediction | Feature vector | Risk score (0-1) | Random Forest predicts probability |
| 7 | Risk Classification | Risk score | Low/Medium/High | Categorizes based on thresholds |
| 8 | Alert Generation | High/Medium risk | Alert table | Creates alerts for medical staff |
| 9 | Dashboard | All stored data | Visual charts | Displays statistics and trends |
| 10 | Report Generation | Aggregated data | PDF/CSV files | Generates exportable reports |

---

## 3. Centralized Database Design

All pages interact with a **single centralized SQLite database** (`db.sqlite3`). This ensures data consistency across all modules.

### Database Schema Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              CENTRALIZED DATABASE SCHEMA                             │
└─────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
│   auth_user     │         │   UserProfile   │         │   SystemLog     │
│─────────────────│         │─────────────────│         │─────────────────│
│ id (PK)         │◄───┐    │ id (PK)         │         │ id (PK)         │
│ username        │    │    │ user_id (FK)────│────────▶│ user_id (FK)    │
│ password        │    │    │ role            │         │ action          │
│ email           │    │    │ department      │         │ description     │
│ first_name      │    │    │ phone           │         │ timestamp       │
│ last_name       │    │    │ employee_id     │         └─────────────────┘
└─────────────────┘    │    └─────────────────┘
                       │
                       │
┌─────────────────┐    │    ┌─────────────────┐         ┌─────────────────┐
│     Ward        │◄───┼────│    Patient      │────────▶│  RiskPrediction │
│─────────────────│    │    │─────────────────│         │─────────────────│
│ id (PK)         │    │    │ id (PK)         │◄────────│ id (PK)         │
│ ward_code       │    │    │ patient_id (UK) │         │ patient_id (FK) │
│ name            │    │    │ first_name      │         │ ward_id (FK)    │
│ ward_type       │    │    │ last_name       │         │ risk_score      │
│ total_beds      │    │    │ date_of_birth   │         │ risk_percentage │
│ occupied_beds   │    │    │ gender          │         │ risk_category   │
│ infection_count │    │    │ ward_id (FK)────│─────────│ patient_vuln    │
│ infection_rate  │    │    │ admission_date  │         │ ward_infection  │
│ ventilation     │    │    │ status          │         │ length_of_stay  │
└─────────────────┘    │    │ vulnerability   │         │ env_factor      │
        │              │    │ created_by (FK)─│────┐    │ epidemic_factor │
        │              │    └─────────────────┘    │    │ prediction_date │
        │              │                           │    │ recommendation  │
        ▼              │                           │    └─────────────────┘
┌─────────────────┐    │                           │            │
│ EnvironmentalData│   │                           │            │
│─────────────────│    │                           │            ▼
│ id (PK)         │    │                           │    ┌─────────────────┐
│ date            │    │                           │    │     Alert       │
│ temperature     │    │                           │    │─────────────────│
│ humidity        │    │                           └───▶│ id (PK)         │
│ air_quality     │    │                                │ patient_id (FK) │
│ season          │    │                                │ prediction_id   │
│ env_risk_factor │    │                                │ ward_id (FK)    │
└─────────────────┘    │                                │ alert_type      │
                       │                                │ priority        │
┌─────────────────┐    │                                │ message         │
│  EpidemicData   │    │                                │ is_resolved     │
│─────────────────│    │                                │ resolved_by (FK)│
│ id (PK)         │    │                                └─────────────────┘
│ date            │    │
│ daily_cases     │    │                                ┌─────────────────┐
│ total_cases     │    │                                │     Report      │
│ reproduction_R0 │    │                                │─────────────────│
│ positivity_rate │    │                                │ id (PK)         │
│ severity_level  │    └───────────────────────────────▶│ generated_by(FK)│
└─────────────────┘                                     │ report_type     │
                                                        │ content         │
                                                        │ generated_at    │
                                                        └─────────────────┘
```

### Table Relationships Explained

| Table | Relationships | Purpose |
|-------|---------------|---------|
| **auth_user** | One-to-One → UserProfile | Django's built-in user authentication |
| **UserProfile** | FK → auth_user | Extended user data with roles (admin, doctor, nurse) |
| **Patient** | FK → Ward, FK → auth_user (created_by) | Core patient data |
| **Ward** | Has Many → Patients, Has Many → Predictions | Ward/department information |
| **RiskPrediction** | FK → Patient, FK → Ward | ML prediction results |
| **Alert** | FK → Patient, FK → Prediction, FK → Ward | System alerts |
| **EnvironmentalData** | Standalone (date-based lookup) | Weather and environmental factors |
| **EpidemicData** | Standalone (date-based lookup) | Regional epidemic statistics |
| **Report** | FK → auth_user (generated_by) | Generated reports |
| **SystemLog** | FK → auth_user | Activity logging |

### How Each Page Retrieves Data from the Same Database

```python
# Example: All views use Django ORM to query the SAME database

# patients/views.py - Patient List
patients = Patient.objects.filter(is_active=True).select_related('ward')

# predictions/views.py - Prediction List  
predictions = RiskPrediction.objects.select_related('patient', 'ward').all()

# alerts/views.py - Alert List
alerts = Alert.objects.select_related('patient', 'ward').filter(is_resolved=False)

# reports/views.py - Analytics Dashboard
ward_comparison = Ward.objects.annotate(
    avg_risk=Avg('predictions__risk_score'),
    patient_count=Count('patients')
)

# All queries go to: db.sqlite3
```

---

## 4. Continuous Data Lifecycle

The data lifecycle shows how the same patient record flows through all stages of the system:

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                           DATA LIFECYCLE DIAGRAM                                     │
└─────────────────────────────────────────────────────────────────────────────────────┘

     ┌────────────────────────────────────────────────────────────────────────────┐
     │                                                                            │
     │   STAGE 1: DATA COLLECTION                                                 │
     │   ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐         │
     │   │ Patient Form     │  │ Ward Selection   │  │ Medical History  │         │
     │   │ - Name, DOB      │  │ - Ward assignment│  │ - Chronic disease│         │
     │   │ - Gender, Contact│  │ - Bed number     │  │ - Conditions     │         │
     │   └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘         │
     │            │                     │                     │                    │
     │            └─────────────────────┴─────────────────────┘                    │
     │                                  │                                          │
     └──────────────────────────────────┼──────────────────────────────────────────┘
                                        ▼
     ┌────────────────────────────────────────────────────────────────────────────┐
     │                                                                            │
     │   STAGE 2: DATA STORAGE                                                    │
     │   ┌──────────────────────────────────────────────────────────────────┐     │
     │   │                    patients_patient Table                         │     │
     │   │  patient_id: PT20260307ABC123  │  first_name: John               │     │
     │   │  last_name: Doe                │  age: 65                        │     │
     │   │  ward_id: 3 (FK to wards)      │  vulnerability_score: 0.72      │     │
     │   │  admission_date: 2026-03-01    │  has_chronic_disease: True      │     │
     │   └──────────────────────────────────────────────────────────────────┘     │
     │                                                                            │
     └──────────────────────────────────┬─────────────────────────────────────────┘
                                        │
                                        ▼
     ┌────────────────────────────────────────────────────────────────────────────┐
     │                                                                            │
     │   STAGE 3: DATA PREPROCESSING (ml_model.py)                                │
     │   ┌──────────────────────────────────────────────────────────────────┐     │
     │   │  def prepare_features(patient_data, ward_data, env_data):        │     │
     │   │                                                                  │     │
     │   │  Patient Features:           Ward Features:                      │     │
     │   │  - vulnerability_score: 0.72 - infection_rate: 0.15              │     │
     │   │  - age_normalized: 0.65      - occupancy_rate: 0.85              │     │
     │   │  - length_of_stay: 0.20      - ventilation_score: 0.75           │     │
     │   │                              - ward_type_risk: 0.50              │     │
     │   │                                                                  │     │
     │   │  Environmental Features:     Epidemic Features:                  │     │
     │   │  - env_risk_factor: 0.25     - reproduction_rate/3: 0.40         │     │
     │   │                                                                  │     │
     │   │  Output: Feature Vector [0.72, 0.15, 0.20, 0.25, 0.40, ...]     │     │
     │   └──────────────────────────────────────────────────────────────────┘     │
     │                                                                            │
     └──────────────────────────────────┬─────────────────────────────────────────┘
                                        │
                                        ▼
     ┌────────────────────────────────────────────────────────────────────────────┐
     │                                                                            │
     │   STAGE 4: AI MODEL PROCESSING                                             │
     │   ┌──────────────────────────────────────────────────────────────────┐     │
     │   │              Random Forest Classifier                            │     │
     │   │                                                                  │     │
     │   │  Input: Feature Vector (9 features)                              │     │
     │   │         [0.72, 0.15, 0.20, 0.25, 0.40, 0.65, 0.50, 0.85, 0.75]  │     │
     │   │                                                                  │     │
     │   │  Process: 100 Decision Trees vote on classification              │     │
     │   │                                                                  │     │
     │   │  Output:                                                         │     │
     │   │    - Probabilities: [Low: 0.12, Medium: 0.28, High: 0.60]       │     │
     │   │    - Risk Score: 0.74                                           │     │
     │   │    - Classification: "high"                                     │     │
     │   └──────────────────────────────────────────────────────────────────┘     │
     │                                                                            │
     └──────────────────────────────────┬─────────────────────────────────────────┘
                                        │
                                        ▼
     ┌────────────────────────────────────────────────────────────────────────────┐
     │                                                                            │
     │   STAGE 5: RISK CALCULATION & CATEGORIZATION                               │
     │   ┌──────────────────────────────────────────────────────────────────┐     │
     │   │  risk_score = 0.74                                               │     │
     │   │                                                                  │     │
     │   │  Threshold Logic:                                                │     │
     │   │  ├── if risk_score >= 0.6 → "HIGH RISK"    ← Selected           │     │
     │   │  ├── elif risk_score >= 0.3 → "MEDIUM RISK"                      │     │
     │   │  └── else → "LOW RISK"                                           │     │
     │   │                                                                  │     │
     │   │  risk_percentage = 74.0%                                         │     │
     │   │  risk_category = "high"                                          │     │
     │   └──────────────────────────────────────────────────────────────────┘     │
     │                                                                            │
     └──────────────────────────────────┬─────────────────────────────────────────┘
                                        │
                                        ▼
     ┌────────────────────────────────────────────────────────────────────────────┐
     │                                                                            │
     │   STAGE 6: RESULT STORAGE                                                  │
     │   ┌──────────────────────────────────────────────────────────────────┐     │
     │   │                 predictions_riskprediction Table                  │     │
     │   │  id: 156                                                         │     │
     │   │  patient_id: 45 (FK → Patient PT20260307ABC123)                  │     │
     │   │  ward_id: 3 (FK → Ward ICU)                                      │     │
     │   │  risk_score: 0.74                                                │     │
     │   │  risk_percentage: 74.0                                           │     │
     │   │  risk_category: "high"                                           │     │
     │   │  patient_vulnerability: 0.72                                     │     │
     │   │  ward_infection_rate: 0.15                                       │     │
     │   │  length_of_stay: 6                                               │     │
     │   │  environmental_factor: 0.25                                      │     │
     │   │  epidemic_factor: 0.40                                           │     │
     │   │  prediction_date: 2026-03-07 10:30:00                            │     │
     │   │  recommendation: "Immediate attention required..."               │     │
     │   └──────────────────────────────────────────────────────────────────┘     │
     │                                                                            │
     │   ┌──────────────────────────────────────────────────────────────────┐     │
     │   │                     alerts_alert Table                           │     │
     │   │  id: 89                                                          │     │
     │   │  patient_id: 45                                                  │     │
     │   │  prediction_id: 156                                              │     │
     │   │  alert_type: "critical"                                          │     │
     │   │  title: "High Risk Alert"                                        │     │
     │   │  message: "Patient John Doe identified as high risk..."          │     │
     │   │  is_resolved: False                                              │     │
     │   │  created_at: 2026-03-07 10:30:01                                 │     │
     │   └──────────────────────────────────────────────────────────────────┘     │
     │                                                                            │
     └──────────────────────────────────┬─────────────────────────────────────────┘
                                        │
                                        ▼
     ┌────────────────────────────────────────────────────────────────────────────┐
     │                                                                            │
     │   STAGE 7: RESULT VISUALIZATION                                            │
     │   ┌──────────────────────────────────────────────────────────────────┐     │
     │   │                      ALL DASHBOARDS ACCESS                       │     │
     │   │                                                                  │     │
     │   │  Doctor Dashboard:                                               │     │
     │   │  ┌────────────────────────────────────────────────────────────┐ │     │
     │   │  │ HIGH RISK: 12 │ MEDIUM: 34 │ LOW: 89 │ Total: 135         │ │     │
     │   │  │ Recent: PT20260307ABC123 - John Doe - HIGH (74%)          │ │     │
     │   │  └────────────────────────────────────────────────────────────┘ │     │
     │   │                                                                  │     │
     │   │  Alert Panel:                                                    │     │
     │   │  ┌────────────────────────────────────────────────────────────┐ │     │
     │   │  │ ⚠️ CRITICAL: High Risk Alert - John Doe (ICU)              │ │     │
     │   │  │ ⚠️ WARNING: Medium Risk Alert - Jane Smith (General)       │ │     │
     │   │  └────────────────────────────────────────────────────────────┘ │     │
     │   │                                                                  │     │
     │   │  Analytics Charts:                                               │     │
     │   │  ┌────────────────────────────────────────────────────────────┐ │     │
     │   │  │ Risk Distribution Pie Chart │ Trend Line Graph             │ │     │
     │   │  │ Ward Comparison Bar Chart   │ Epidemic Trend               │ │     │
     │   │  └────────────────────────────────────────────────────────────┘ │     │
     │   └──────────────────────────────────────────────────────────────────┘     │
     │                                                                            │
     └────────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Example Scenario

### Step-by-Step: Single Patient Record Journey

Let's trace how **Patient "John Doe"** flows through the entire system:

---

#### **Step 1: User Authentication**

```
Action: Doctor "Dr. Smith" logs into the system
URL: /login/

Database Activity:
├── Query: auth_user table (verify credentials)
├── Create: Session record in django_session
└── Insert: SystemLog (action='login', user='drsmith')

Result: Session created with user_id=5 (Dr. Smith)
```

---

#### **Step 2: Patient Registration**

```
Action: Dr. Smith registers new patient John Doe
URL: /patients/create/

Form Data Submitted:
├── first_name: "John"
├── last_name: "Doe"
├── date_of_birth: "1961-05-15"
├── gender: "M"
├── ward: 3 (ICU)
├── has_chronic_disease: True
├── has_cardiovascular_condition: True
└── has_diabetes: True

Database Activity:
├── Auto-generate: patient_id = "PT20260307ABC123"
├── Auto-calculate: age = 65 (from DOB)
├── Auto-calculate: vulnerability_score = 0.72
└── Insert into: patients_patient table

Created Record:
{
    "patient_id": "PT20260307ABC123",
    "first_name": "John",
    "last_name": "Doe",
    "age": 65,
    "ward_id": 3,
    "vulnerability_score": 0.72,
    "created_by_id": 5,
    "admission_date": "2026-03-01 08:30:00"
}
```

---

#### **Step 3: Environmental Data Integration**

```
Action: System auto-fetches environmental data
URL: Weather API (OpenWeatherMap)

Database Query:
├── Check: EnvironmentalData.objects.filter(date=today).first()
├── If outdated: Call WeatherService.fetch_and_save_environmental_data()
└── Store in: wards_environmentaldata table

Environmental Data Retrieved:
{
    "date": "2026-03-07",
    "temperature": 8.5,        // Cold weather
    "humidity": 85,            // High humidity
    "air_quality_index": 120,  // Moderate pollution
    "season": "winter",
    "environmental_risk_factor": 0.55  // Calculated
}

Epidemic Data Query:
├── EpidemicData.objects.order_by('-date').first()

Epidemic Data:
{
    "date": "2026-03-07",
    "daily_cases": 450,
    "reproduction_rate": 1.8,
    "severity_level": "medium"
}
```

---

#### **Step 4: Data Preprocessing**

```
Action: System combines all data for ML
Function: ml_model.py → prepare_features()

Input Data Sources:
├── Patient Record: patients_patient (id=45)
├── Ward Data: wards_ward (id=3)
├── Environmental: wards_environmentaldata (date=today)
└── Epidemic: wards_epidemicdata (date=today)

Feature Extraction:
patient_data = {
    'vulnerability_score': 0.72,  # From patient record
    'age': 65,
    'length_of_stay': 6  # Days since admission
}

ward_data = {
    'infection_rate': 15.0,      # From ward.infection_rate
    'occupancy_rate': 85.0,      # From ward.occupancy_rate
    'ventilation_score': 0.75,   # From ward.get_ventilation_score()
    'ward_type': 'icu'           # From ward.ward_type → risk=0.8
}

environmental_data = {
    'risk_factor': 0.55  # From env_data.environmental_risk_factor
}

epidemic_data = {
    'reproduction_rate': 1.8  # R0 value
}

Feature Vector Created:
[0.72, 0.15, 0.20, 0.55, 0.60, 0.65, 0.80, 0.85, 0.75]
 │     │     │     │     │     │     │     │     │
 │     │     │     │     │     │     │     │     └─ ventilation_score
 │     │     │     │     │     │     │     └─ occupancy_rate
 │     │     │     │     │     │     └─ ward_type_risk (ICU=0.8)
 │     │     │     │     │     └─ age_normalized (65/100)
 │     │     │     │     └─ epidemic_factor (1.8/3)
 │     │     │     └─ environmental_factor
 │     │     └─ length_of_stay_normalized (6/30)
 │     └─ ward_infection_rate (15/100)
 └─ patient_vulnerability
```

---

#### **Step 5: ML Risk Prediction**

```
Action: Random Forest makes prediction
Function: ml_model.py → predict()

Process:
├── Load model: ml_models/risk_predictor.pkl
├── Scale features: StandardScaler.transform(features)
├── Predict: RandomForestClassifier.predict(features_scaled)
└── Get probabilities: predict_proba(features_scaled)

ML Output:
{
    "raw_prediction": 2,  // Class index (high)
    "probabilities": {
        "low": 0.08,
        "medium": 0.18,
        "high": 0.74
    },
    "risk_score": 0.74  // Weighted calculation
}
```

---

#### **Step 6: Risk Classification**

```
Action: System categorizes risk level
Function: RiskPrediction.save() method

Classification Logic:
if risk_score >= 0.6:
    risk_category = 'high'     ← SELECTED (0.74 >= 0.6)
elif risk_score >= 0.3:
    risk_category = 'medium'
else:
    risk_category = 'low'

Result:
{
    "risk_score": 0.74,
    "risk_percentage": 74.0,
    "risk_category": "high"
}

Auto-Generated Recommendation:
"• Immediate attention required
 • Consider isolation or ward transfer
 • Enhanced monitoring every 2 hours
 • Strict infection control protocols
 • Notify infection control team
 • Review patient condition with senior doctor
 • High vulnerability patient - prioritize preventive measures"
```

---

#### **Step 7: Database Storage (Prediction + Alert)**

```
Action: Save prediction and create alert
Function: predictions/views.py → predict_patient_risk()

Transaction 1 - Save Prediction:
INSERT INTO predictions_riskprediction (
    patient_id, ward_id, risk_score, risk_percentage,
    risk_category, patient_vulnerability, ward_infection_rate,
    length_of_stay, environmental_factor, epidemic_factor,
    model_version, prediction_date, recommendation
) VALUES (
    45, 3, 0.74, 74.0, 'high', 0.72, 0.15,
    6, 0.55, 0.60, 'v1.0', '2026-03-07 10:30:00',
    '• Immediate attention required...'
);

Transaction 2 - Create Alert (for high risk):
INSERT INTO alerts_alert (
    patient_id, prediction_id, ward_id, alert_type, priority,
    title, message, recommendation, is_resolved, created_at
) VALUES (
    45, 156, 3, 'critical', 4,
    'High Risk Alert',
    'Patient John Doe has been identified as high risk with a risk score of 74%.',
    '• Immediate attention required...',
    False, '2026-03-07 10:30:01'
);

Transaction 3 - Log Activity:
INSERT INTO core_systemlog (
    user_id, action, description, timestamp
) VALUES (
    5, 'prediction', 'Risk prediction for patient PT20260307ABC123: high',
    '2026-03-07 10:30:01'
);
```

---

#### **Step 8: Dashboard Visualization**

```
Action: All dashboards now display updated data
Pages Accessing This Data:

1. Patient Detail Page (/patients/PT20260307ABC123/):
   Query: patient.predictions.order_by('-prediction_date')[:10]
   Shows: Prediction history, latest risk = HIGH (74%)

2. Doctor Dashboard (/dashboard/):
   Query: RiskPrediction.objects.filter(risk_category='high').count()
   Shows: High Risk Count increased by 1

3. Alert List (/alerts/):
   Query: Alert.objects.filter(is_resolved=False)
   Shows: New critical alert for John Doe

4. Prediction List (/predictions/):
   Query: RiskPrediction.objects.select_related('patient', 'ward')
   Shows: Latest prediction PT20260307ABC123 - HIGH (74%)

5. Analytics Dashboard (/reports/analytics/):
   Query: Multiple aggregation queries
   Shows: Updated charts and statistics
```

---

#### **Step 9: Alert Resolution**

```
Action: Infection Control Officer resolves alert
URL: /alerts/89/resolve/
User: ic_officer

Form Submitted:
{
    "resolution_notes": "Patient moved to isolation ward. Enhanced monitoring initiated."
}

Database Update:
UPDATE alerts_alert SET
    is_resolved = True,
    resolved_by_id = 7,  // ic_officer user ID
    resolved_at = '2026-03-07 14:45:00',
    resolution_notes = 'Patient moved to isolation ward...'
WHERE id = 89;
```

---

#### **Step 10: Report Generation**

```
Action: Generate daily summary report
URL: /reports/generate/

Data Aggregated:
├── Patient stats: Total admitted, new admissions, discharges
├── Risk stats: Count by category, average risk score
├── Alert stats: New alerts, resolved alerts
└── Ward stats: Infection rates, occupancy

Report Stored:
INSERT INTO reports_report (
    title, report_type, content, generated_by_id, generated_at
) VALUES (
    'Daily Summary - March 7, 2026', 'daily',
    '{"patients_admitted": 135, "high_risk": 12, ...}',
    5, '2026-03-07 23:00:00'
);
```

---

## 6. Integration Between Pages

All pages in the system are connected through the **centralized database** and share the same data records:

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                         PAGE INTEGRATION DIAGRAM                                     │
└─────────────────────────────────────────────────────────────────────────────────────┘

                              ┌─────────────────┐
                              │   LOGIN PAGE    │
                              │   /login/       │
                              └────────┬────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    │                  │                  │
                    ▼                  ▼                  ▼
           ┌────────────────┐ ┌────────────────┐ ┌────────────────┐
           │ ADMIN DASHBOARD│ │DOCTOR DASHBOARD│ │ NURSE DASHBOARD│
           │ /admin-dash/   │ │ /dashboard/    │ │ /dashboard/    │
           └───────┬────────┘ └───────┬────────┘ └───────┬────────┘
                   │                  │                  │
                   └──────────────────┼──────────────────┘
                                      │
        ┌─────────────────────────────┼─────────────────────────────┐
        │                             │                             │
        ▼                             ▼                             ▼
┌───────────────────┐       ┌───────────────────┐       ┌───────────────────┐
│  PATIENT PAGES    │       │  PREDICTION PAGES │       │   ALERT PAGES     │
│                   │       │                   │       │                   │
│ • Patient List    │──────▶│ • Prediction List │◀──────│ • Alert List      │
│ • Patient Create  │       │ • Risk Dashboard  │       │ • Critical Alerts │
│ • Patient Detail  │◀──────│ • Predict Patient │──────▶│ • Resolve Alert   │
│ • Patient Update  │       │ • Predict All     │       │                   │
└───────────────────┘       └───────────────────┘       └───────────────────┘
        │                             │                             │
        │                             │                             │
        ▼                             ▼                             ▼
┌───────────────────┐       ┌───────────────────┐       ┌───────────────────┐
│   WARD PAGES      │       │ ENVIRONMENTAL DATA│       │   REPORT PAGES    │
│                   │       │                   │       │                   │
│ • Ward List       │──────▶│ • Auto-fetched    │──────▶│ • Daily Summary   │
│ • Ward Detail     │       │ • Weather API     │       │ • Analytics       │
│ • Ward Update     │       │ • Epidemic Data   │       │ • Export Data     │
└───────────────────┘       └───────────────────┘       └───────────────────┘
        │                             │                             │
        └─────────────────────────────┼─────────────────────────────┘
                                      │
                                      ▼
                          ┌───────────────────────┐
                          │  CENTRALIZED DATABASE │
                          │     (db.sqlite3)      │
                          └───────────────────────┘
```

### Page-by-Page Data Access

| Page | URL | Data Read | Data Written |
|------|-----|-----------|--------------|
| **Login Page** | `/login/` | auth_user | django_session, SystemLog |
| **Patient Registration** | `/patients/create/` | Ward (dropdown) | Patient, SystemLog |
| **Patient List** | `/patients/` | Patient, Ward, RiskPrediction | - |
| **Patient Detail** | `/patients/<id>/` | Patient, RiskPrediction, PatientHistory | - |
| **Prediction List** | `/predictions/` | RiskPrediction, Patient, Ward | - |
| **Predict Patient** | `/predictions/predict/<id>/` | Patient, Ward, EnvironmentalData, EpidemicData | RiskPrediction, Alert, SystemLog |
| **Alert List** | `/alerts/` | Alert, Patient, Ward | - |
| **Resolve Alert** | `/alerts/<id>/resolve/` | Alert | Alert (update) |
| **Doctor Dashboard** | `/dashboard/` | Patient, RiskPrediction, Alert, Ward | - |
| **Admin Dashboard** | `/admin-dashboard/` | All tables (aggregated) | - |
| **Analytics Dashboard** | `/reports/analytics/` | All tables (aggregated) | - |
| **Daily Summary** | `/reports/daily/` | Patient, RiskPrediction, Alert, Ward | Report |

---

## 7. Machine Learning Integration

### How ML Receives and Processes Data

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                         ML INTEGRATION ARCHITECTURE                                  │
└─────────────────────────────────────────────────────────────────────────────────────┘

                    ┌────────────────────────────────────────┐
                    │           DATABASE QUERIES             │
                    │                                        │
                    │  Patient.objects.get(patient_id=...)   │
                    │  Ward.objects.get(id=patient.ward_id)  │
                    │  EnvironmentalData.objects.latest()    │
                    │  EpidemicData.objects.latest()         │
                    └────────────────────┬───────────────────┘
                                         │
                                         ▼
┌────────────────────────────────────────────────────────────────────────────────────┐
│                          PREDICTION VIEW (predictions/views.py)                     │
│                                                                                     │
│  @login_required                                                                    │
│  def predict_patient_risk(request, patient_id):                                     │
│      patient = get_object_or_404(Patient, patient_id=patient_id)                   │
│      ward = patient.ward                                                           │
│      env_data = get_or_fetch_environmental_data()  # Auto-fetch if needed          │
│      epidemic_data = EpidemicData.objects.order_by('-date').first()                │
│                                                                                     │
│      predictor = get_predictor()  # Get singleton ML model instance                │
│      result = predictor.predict_for_patient(patient, ward, env_data, epidemic_data)│
│                                         │                                          │
└─────────────────────────────────────────┼──────────────────────────────────────────┘
                                          │
                                          ▼
┌────────────────────────────────────────────────────────────────────────────────────┐
│                       ML MODEL (predictions/ml_model.py)                            │
│                                                                                     │
│  class EpidemicRiskPredictor:                                                       │
│                                                                                     │
│      def predict_for_patient(self, patient, ward, env_data, epidemic_data):        │
│          # 1. Extract features from Django model instances                         │
│          patient_data = {                                                          │
│              'vulnerability_score': patient.vulnerability_score,                   │
│              'age': patient.age,                                                   │
│              'length_of_stay': patient.get_length_of_stay()                        │
│          }                                                                         │
│          ward_data = {                                                             │
│              'infection_rate': ward.infection_rate,                                │
│              'occupancy_rate': ward.occupancy_rate,                                │
│              'ventilation_score': ward.get_ventilation_score(),                    │
│              'ward_type': ward.ward_type                                           │
│          }                                                                         │
│                                                                                     │
│          # 2. Prepare feature vector                                               │
│          features = self.prepare_features(patient_data, ward_data, ...)            │
│                                                                                     │
│          # 3. Run Random Forest prediction                                         │
│          result = self.predict(features)                                           │
│                                                                                     │
│          return result                                                             │
│                                                                                     │
│      def predict(self, features):                                                  │
│          features_scaled = self.scaler.transform(features)                         │
│          prediction = self.model.predict(features_scaled)                          │
│          probabilities = self.model.predict_proba(features_scaled)                 │
│          return {                                                                  │
│              'risk_score': calculated_score,                                       │
│              'risk_category': categories[prediction],                              │
│              'probabilities': {...}                                                │
│          }                                                                         │
└────────────────────────────────────────┬───────────────────────────────────────────┘
                                         │
                                         ▼
┌────────────────────────────────────────────────────────────────────────────────────┐
│                         RESULT STORAGE (Back in views.py)                           │
│                                                                                     │
│      # Save prediction to database                                                 │
│      prediction = RiskPrediction.objects.create(                                   │
│          patient=patient,                                                          │
│          ward=ward,                                                                │
│          risk_score=result['risk_score'],                                          │
│          patient_vulnerability=result['features']['patient_vulnerability'],        │
│          ward_infection_rate=result['features']['ward_infection_rate'],            │
│          length_of_stay=result['features']['length_of_stay'],                      │
│          environmental_factor=result['features']['environmental_factor'],          │
│          epidemic_factor=result['features']['epidemic_factor']                     │
│      )                                                                             │
│                                                                                     │
│      # Auto-categorization happens in model save() method                          │
│      # risk_category and recommendation auto-generated                             │
│                                                                                     │
│      # Create alert if high/medium risk                                            │
│      if prediction.risk_category in ['high', 'medium']:                            │
│          Alert.objects.create(                                                     │
│              patient=patient,                                                      │
│              prediction=prediction,                                                │
│              alert_type='critical' if prediction.risk_category == 'high' else ...,│
│              message=f'Patient {patient.full_name} identified as...'               │
│          )                                                                         │
│                                                                                     │
│      # All pages can now access this prediction via database queries               │
└────────────────────────────────────────────────────────────────────────────────────┘
```

### ML Feature Mapping

| Feature Name | Source Table | Source Field | Normalization |
|-------------|--------------|--------------|---------------|
| patient_vulnerability | patients_patient | vulnerability_score | Already 0-1 |
| ward_infection_rate | wards_ward | infection_rate | Divide by 100 |
| length_of_stay | Calculated | (today - admission_date).days | Divide by 30, cap at 1 |
| environmental_factor | wards_environmentaldata | environmental_risk_factor | Already 0-1 |
| epidemic_factor | wards_epidemicdata | reproduction_rate | Divide by 3, cap at 1 |
| age_normalized | patients_patient | age | Divide by 100, cap at 1 |
| ward_type_risk | wards_ward | ward_type | Lookup table (ICU=0.8, etc.) |
| occupancy_rate | wards_ward | occupancy_rate | Divide by 100 |
| ventilation_score | wards_ward | ventilation_level | Lookup (excellent=1.0, good=0.75, etc.) |

---

## 8. Data Consistency Strategy

### Ensuring Data Continuity

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                        DATA CONSISTENCY MECHANISMS                                   │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

### 8.1 Unique Patient IDs

```python
# patients/models.py
class Patient(models.Model):
    patient_id = models.CharField(max_length=20, unique=True, editable=False)
    
    def generate_patient_id(self):
        """Generate unique patient ID"""
        return f"PT{timezone.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"
    
    def save(self, *args, **kwargs):
        if not self.patient_id:
            self.patient_id = self.generate_patient_id()
        super().save(*args, **kwargs)

# Format: PT20260307ABC123
#         ││││││││││└─────── 6-char random hex
#         │└────────── Date (YYYYMMDD)
#         └─────────── Prefix "PT"
```

### 8.2 Foreign Key Relationships

```python
# Enforced relationships in models

# Patient → Ward (Many-to-One)
class Patient(models.Model):
    ward = models.ForeignKey('wards.Ward', on_delete=models.SET_NULL, 
                             null=True, related_name='patients')

# RiskPrediction → Patient (Many-to-One)
class RiskPrediction(models.Model):
    patient = models.ForeignKey('patients.Patient', on_delete=models.CASCADE, 
                                related_name='predictions')
    ward = models.ForeignKey('wards.Ward', on_delete=models.SET_NULL, null=True)

# Alert → Patient, Prediction (Many-to-One)
class Alert(models.Model):
    patient = models.ForeignKey('patients.Patient', on_delete=models.CASCADE)
    prediction = models.ForeignKey('predictions.RiskPrediction', on_delete=models.SET_NULL)
```

### 8.3 Cascade Deletion Rules

| Relationship | on_delete | Effect |
|-------------|-----------|--------|
| Patient → Ward | SET_NULL | If ward deleted, patient.ward becomes NULL |
| RiskPrediction → Patient | CASCADE | If patient deleted, all predictions deleted |
| Alert → Patient | CASCADE | If patient deleted, all alerts deleted |
| Alert → Prediction | SET_NULL | If prediction deleted, alert remains |

### 8.4 Centralized Database Queries

```python
# All views use Django ORM with select_related for efficiency

# Example: Get patient with ward data (single query with JOIN)
patient = Patient.objects.select_related('ward').get(patient_id='PT20260307ABC123')

# Example: Get predictions with related objects
predictions = RiskPrediction.objects.select_related('patient', 'ward').all()

# Example: Aggregate queries across related tables
ward_stats = Ward.objects.annotate(
    patient_count=Count('patients'),
    avg_risk=Avg('predictions__risk_score'),
    high_risk_count=Count('predictions', filter=Q(predictions__risk_category='high'))
)
```

### 8.5 Session Management

```python
# core/views.py
def user_login(request):
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)  # Creates session
                
                # Log the activity with user reference
                SystemLog.objects.create(
                    user=user,
                    action='login',
                    description=f'User {username} logged in',
                    ip_address=get_client_ip(request)
                )
                
# Session stored in django_session table
# User ID stored in session for all authenticated requests
# request.user available in all views

# All actions tracked with user reference
class SystemLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=20)
    timestamp = models.DateTimeField(auto_now_add=True)
```

### 8.6 Data Validation

```python
# Automatic calculations on save ensure consistency

class Patient(models.Model):
    def save(self, *args, **kwargs):
        if not self.patient_id:
            self.patient_id = self.generate_patient_id()
        self.age = self.calculate_age()  # Auto-update age
        self.vulnerability_score = self.calculate_vulnerability_score()  # Auto-calculate
        super().save(*args, **kwargs)

class RiskPrediction(models.Model):
    def save(self, *args, **kwargs):
        self.risk_percentage = round(self.risk_score * 100, 2)  # Auto-calculate
        
        # Auto-categorize
        if self.risk_score >= 0.6:
            self.risk_category = 'high'
        elif self.risk_score >= 0.3:
            self.risk_category = 'medium'
        else:
            self.risk_category = 'low'
        
        self.recommendation = self.generate_recommendation()  # Auto-generate
        super().save(*args, **kwargs)
```

---

## 9. Final Continuous Workflow

### Complete System Workflow Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                      COMPLETE CONTINUOUS SYSTEM WORKFLOW                             │
└─────────────────────────────────────────────────────────────────────────────────────┘

START
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 1: USER AUTHENTICATION                                                         │
│                                                                                      │
│   User → Login Form → auth_user table → Session Created → SystemLog Entry           │
│                                                                                      │
│   Database: auth_user, django_session, core_systemlog                               │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 2: PATIENT REGISTRATION                                                        │
│                                                                                      │
│   User → Patient Form → Validation → Generate Patient ID → Calculate Vulnerability  │
│        → Store in patients_patient → SystemLog Entry                                │
│                                                                                      │
│   Database: patients_patient, core_systemlog                                        │
│   Output: Patient Record with unique patient_id (e.g., PT20260307ABC123)            │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 3: WARD ASSIGNMENT                                                             │
│                                                                                      │
│   Patient → Assigned to Ward via Foreign Key → Ward.occupied_beds++                 │
│                                                                                      │
│   Database: patients_patient.ward_id → wards_ward                                   │
│   Relationship: Patient.ward_id references Ward.id                                  │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 4: ENVIRONMENTAL DATA INTEGRATION                                              │
│                                                                                      │
│   System → Check EnvironmentalData.date → If outdated → Fetch from Weather API      │
│          → Store in wards_environmentaldata → Calculate environmental_risk_factor   │
│                                                                                      │
│   System → Fetch EpidemicData from sources → Store in wards_epidemicdata            │
│                                                                                      │
│   Database: wards_environmentaldata, wards_epidemicdata                             │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 5: TRIGGER RISK PREDICTION                                                     │
│                                                                                      │
│   User clicks "Predict Risk" OR System runs batch prediction for all patients       │
│                                                                                      │
│   Input: patient_id → Query Patient → Query Ward → Query Environmental → Query Epi  │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 6: DATA PREPROCESSING                                                          │
│                                                                                      │
│   ml_model.py → prepare_features()                                                  │
│                                                                                      │
│   Patient Data:                Environmental Data:                                  │
│   • vulnerability_score        • temperature, humidity                              │
│   • age (normalized)           • air_quality_index                                  │
│   • length_of_stay             • environmental_risk_factor                          │
│                                                                                      │
│   Ward Data:                   Epidemic Data:                                       │
│   • infection_rate             • reproduction_rate (R0)                             │
│   • occupancy_rate             • daily_cases                                        │
│   • ventilation_score                                                               │
│   • ward_type_risk                                                                  │
│                                                                                      │
│   Output: Feature Vector [9 normalized values between 0-1]                          │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 7: ML MODEL PREDICTION                                                         │
│                                                                                      │
│   ml_model.py → predict()                                                           │
│                                                                                      │
│   Feature Vector → StandardScaler → Random Forest Classifier (100 trees)            │
│                 → Class Probabilities [Low, Medium, High]                           │
│                 → Risk Score (0.0 - 1.0)                                            │
│                                                                                      │
│   Model Files: ml_models/risk_predictor.pkl, ml_models/scaler.pkl                   │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 8: RISK CLASSIFICATION                                                         │
│                                                                                      │
│   risk_score >= 0.6  →  HIGH RISK    (immediate attention)                          │
│   risk_score >= 0.3  →  MEDIUM RISK  (increased monitoring)                         │
│   risk_score < 0.3   →  LOW RISK     (standard care)                                │
│                                                                                      │
│   Auto-generate: risk_percentage, risk_category, recommendation                     │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 9: RESULT STORAGE                                                              │
│                                                                                      │
│   RiskPrediction.objects.create() → predictions_riskprediction table                │
│                                                                                      │
│   Stored: patient_id (FK), ward_id (FK), risk_score, risk_percentage,               │
│           risk_category, all input features, recommendation, timestamp              │
│                                                                                      │
│   Database: predictions_riskprediction                                              │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 10: ALERT GENERATION (Conditional)                                             │
│                                                                                      │
│   IF risk_category == 'high' OR risk_category == 'medium':                          │
│       Alert.objects.create() → alerts_alert table                                   │
│                                                                                      │
│   Alert Type: 'critical' for high risk, 'warning' for medium risk                   │
│   Links: patient_id (FK), prediction_id (FK), ward_id (FK)                          │
│                                                                                      │
│   Database: alerts_alert                                                            │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 11: ACTIVITY LOGGING                                                           │
│                                                                                      │
│   SystemLog.objects.create() → core_systemlog table                                 │
│                                                                                      │
│   Logged: user_id, action='prediction', description, timestamp                      │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 12: DASHBOARD VISUALIZATION                                                    │
│                                                                                      │
│   ALL DASHBOARDS pull from the SAME database:                                       │
│                                                                                      │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐                     │
│   │ Doctor Dashboard│  │ Admin Dashboard │  │Analytics Dashbd │                     │
│   │                 │  │                 │  │                 │                     │
│   │ • Patient Count │  │ • System Stats  │  │ • Trend Charts  │                     │
│   │ • Risk Summary  │  │ • User Activity │  │ • Ward Compare  │                     │
│   │ • Recent Alerts │  │ • Ward Overview │  │ • Risk Distrib  │                     │
│   │ • High Risk List│  │ • Report Access │  │ • Epidemic Trend│                     │
│   └─────────────────┘  └─────────────────┘  └─────────────────┘                     │
│           │                    │                    │                               │
│           └────────────────────┴────────────────────┘                               │
│                                │                                                    │
│                       ┌────────▼────────┐                                           │
│                       │    DATABASE     │                                           │
│                       │  (db.sqlite3)   │                                           │
│                       └─────────────────┘                                           │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 13: ALERT MANAGEMENT                                                           │
│                                                                                      │
│   Medical Staff → View Alert → Acknowledge → Take Action → Resolve                  │
│                                                                                      │
│   Database Updates: is_acknowledged, acknowledged_by, is_resolved, resolved_by,     │
│                     resolution_notes, resolved_at                                   │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ STEP 14: REPORT GENERATION                                                          │
│                                                                                      │
│   Admin → Select Report Type → System aggregates data from all tables               │
│         → Generate Report → Store in reports_report → Export (PDF/CSV)              │
│                                                                                      │
│   Report Types: Daily Summary, Weekly Summary, Risk Analysis, Ward Analysis,        │
│                 Epidemic Trend, Patient Report                                      │
│                                                                                      │
│   Database: reports_report                                                          │
└─────────────────────────────────────────────────────────────────────────────────────┘
  │
  ▼
 END (Cycle continues with new patients/predictions)
```

---

## Summary

This documentation demonstrates that your **Web-Based AI System for Patient-Specific Epidemic Risk Prediction** is designed with:

1. **Unified Data Flow**: Data moves continuously from user login → patient entry → environmental integration → ML prediction → alert generation → visualization → reporting.

2. **Centralized Database**: All modules (core, patients, wards, predictions, alerts, reports) share the single `db.sqlite3` database with proper foreign key relationships.

3. **ML Integration**: The Random Forest model receives preprocessed features from the database, makes predictions, and stores results back for all pages to access.

4. **Data Consistency**: Unique patient IDs, foreign keys, cascade rules, and session management ensure data integrity across the system.

5. **Continuous Workflow**: The system operates as a single integrated pipeline where each component's output feeds into the next, creating a seamless hospital epidemic risk management solution.

---

**Document Version**: 1.0  
**Last Updated**: March 7, 2026  
**System**: Hospital Epidemic Risk Prediction System

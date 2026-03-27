# Web-Based AI System for Patient-Specific Epidemic Risk Prediction
## Complete System Architecture & Data Design Document

---

## Executive Summary

This document provides a comprehensive redesign of the data architecture and workflow for the Hospital Epidemic Risk Prediction System. It addresses current inconsistencies, establishes proper data relationships, defines synchronized data flows, and ensures medical validity across all modules.

---

## Table of Contents

1. [Current State Analysis](#1-current-state-analysis)
2. [Unified Dataset Design](#2-unified-dataset-design)
3. [Data Relationships & Synchronization Logic](#3-data-relationships--synchronization-logic)
4. [Page-Wise Data Mapping](#4-page-wise-data-mapping)
5. [Realistic Healthcare Data Logic](#5-realistic-healthcare-data-logic)
6. [Machine Learning Input Alignment](#6-machine-learning-input-alignment)
7. [End-to-End Workflow](#7-end-to-end-workflow)
8. [Dashboard Data Consistency](#8-dashboard-data-consistency)
9. [Final Database Schema](#9-final-database-schema)
10. [Implementation Recommendations](#10-implementation-recommendations)

---

## 1. Current State Analysis

### 1.1 Identified Issues

| Issue Category | Current Problem | Impact |
|---------------|-----------------|--------|
| **Data Inconsistency** | `EpidemicData` is region-based but not linked to specific wards | Ward-specific epidemic exposure cannot be calculated |
| **Missing Relationships** | `EnvironmentalData` uses generic "Hospital" location | All wards share identical environmental conditions unrealistically |
| **Bed Count Sync** | `Ward.occupied_beds` is manually set, not derived from actual patient assignments | Dashboard shows incorrect occupancy vs. actual patients |
| **Ward Stats** | `WardDailyStats` exists but is not consistently populated | Historical trends are unavailable or use fallback demo data |
| **Dashboard Metrics** | Multiple pages compute counts differently | Inconsistent numbers across dashboard, patient list, predictions |
| **Prediction Drift** | Multiple predictions per patient without "current" flag | Duplicate counting in risk summaries |
| **Alert Duplication** | Alerts created on every prediction without checking existing unresolved | Alert flooding for same patient |
| **ML Feature Opacity** | Feature sources not explicitly documented in schema | Difficult to audit or explain predictions |

### 1.2 Current Schema Relationships

```
UserProfile (1) ──── (1) User
Patient (N) ──── (1) Ward
Patient (1) ──── (N) RiskPrediction
Patient (1) ──── (N) PatientHistory
Patient (1) ──── (N) Alert
RiskPrediction (1) ──── (0..N) Alert
Ward (1) ──── (N) WardDailyStats
Ward (1) ──── (N) RiskPrediction
EpidemicData (standalone by region/date) ── no FK to Ward
EnvironmentalData (standalone by location/date) ── no FK to Ward
```

**Problem**: `EpidemicData` and `EnvironmentalData` float independently without proper ward linkage.

---

## 2. Unified Dataset Design

### 2.1 Core Entity Definitions

#### A. Patients Dataset

| Field | Type | Source | Variability | Medical Meaning |
|-------|------|--------|-------------|-----------------|
| `patient_id` | String | Auto-generated | Unique per patient | Hospital identifier |
| `first_name`, `last_name` | String | User input | Static | Demographics |
| `date_of_birth` | Date | User input | Static | Age calculation source |
| `age` | Integer | Derived from DOB | Dynamic (recalculated) | Risk factor: elderly/pediatric vulnerability |
| `gender` | Enum | User input | Static | Epidemiological stratification |
| `blood_group` | Enum | User input | Static | Medical record |
| `ward` | FK → Ward | User assignment | Dynamic (transfers) | Current exposure environment |
| `bed_number` | String | User input | Dynamic | Physical location tracking |
| `admission_date` | DateTime | Auto on create | Static | Length-of-stay calculation |
| `discharge_date` | DateTime | On discharge | Static once set | Episode boundary |
| `status` | Enum | User/system | Dynamic | Active population filter |
| `has_chronic_disease` | Boolean | User input | Static per episode | Vulnerability factor |
| `has_respiratory_condition` | Boolean | User input | Static per episode | High-weight vulnerability |
| `has_cardiovascular_condition` | Boolean | User input | Static per episode | Vulnerability factor |
| `has_diabetes` | Boolean | User input | Static per episode | Vulnerability factor |
| `has_immunodeficiency` | Boolean | User input | Static per episode | High-weight vulnerability |
| `is_smoker` | Boolean | User input | Static per episode | Vulnerability factor |
| `previous_hospitalization` | Boolean | User input | Static per episode | Nosocomial risk |
| `vulnerability_score` | Float 0-1 | Derived | Recalculated on save | Composite patient risk |

**Variability Logic**: Patients differ by age distribution (pediatric < 5, adult 18-64, elderly ≥ 65), comorbidity combinations, and ward assignments. No two patients should have identical vulnerability scores unless medically identical.

#### B. Wards Dataset

| Field | Type | Source | Variability | Medical Meaning |
|-------|------|--------|-------------|-----------------|
| `ward_code` | String | Admin input | Static | Unique identifier |
| `name` | String | Admin input | Static | Display name |
| `ward_type` | Enum | Admin input | Static | Risk tier (ICU > Emergency > COVID/Isolation > Surgical > General) |
| `floor`, `building` | String/Int | Admin input | Static | Physical location for outbreak tracing |
| `total_beds` | Integer | Admin input | Rarely changes | Capacity planning |
| `occupied_beds` | Integer | **Derived** | Dynamic (calculated from patients) | Must equal `Patient.filter(ward=this, status=admitted).count()` |
| `ventilation_level` | Enum | Admin input | Can be updated | Infection control factor |
| `has_negative_pressure` | Boolean | Admin input | Rarely changes | Isolation capability |
| `has_hepa_filter` | Boolean | Admin input | Rarely changes | Air filtration quality |
| `infection_count` | Integer | **Derived** | Daily recalculation | Should sum from `WardDailyStats.total_infections` |
| `suspected_cases` | Integer | Manual/derived | Dynamic | Current suspected infections |
| `confirmed_cases` | Integer | Manual/derived | Dynamic | Current confirmed infections |
| `recovered_cases` | Integer | Manual/derived | Dynamic | Total recoveries |
| `staff_count`, `staff_exposed` | Integer | Admin input | Weekly update | Staff-based transmission risk |

**Key Change**: `occupied_beds` and `infection_count` should be **computed properties**, not manually entered fields.

#### C. Environmental Data (Per-Ward, Per-Date)

| Field | Type | Source | Variability | Medical Meaning |
|-------|------|--------|-------------|-----------------|
| `ward` | FK → Ward | System | **NEW: Links to specific ward** | Ward-specific environment |
| `date` | Date | System/API | Daily | Temporal tracking |
| `temperature` | Float | Weather API / sensor | Varies daily | Cold/heat stress |
| `humidity` | Float | Weather API / sensor | Varies daily | Respiratory pathogen survival |
| `air_quality_index` | Integer | API | Varies daily | Pollution stress |
| `season` | Enum | Derived from date | Quarterly | Seasonal disease patterns |
| `indoor_temperature` | Float | Ward sensors / manual | Ward-specific | **Can differ from outdoor** |
| `indoor_humidity` | Float | Ward sensors / manual | Ward-specific | **Varies by ventilation** |
| `environmental_risk_factor` | Float 0-1 | Derived | Calculated | Composite environmental risk |

**Change**: Add `ward` FK to allow ward-specific indoor conditions. Outdoor conditions (temp, humidity, AQI) shared hospital-wide; indoor conditions vary by ward.

#### D. Epidemic Data (Regional + Hospital-Level)

| Field | Type | Source | Variability | Medical Meaning |
|-------|------|--------|-------------|-----------------|
| `date` | Date | External/manual | Daily updates | Temporal tracking |
| `region` | String | Admin config | Per hospital | Geographic scope |
| `disease_name` | String | Manual | Per outbreak | Pathogen identification |
| `daily_cases` | Integer | External API / manual | Daily | Regional community spread |
| `total_cases` | Integer | Cumulative | Daily | Outbreak magnitude |
| `daily_deaths` | Integer | External | Daily | Severity indicator |
| `positivity_rate` | Float % | External | Daily | Testing prevalence |
| `reproduction_rate` (R₀) | Float | External/calculated | Weekly estimate | Transmission potential |
| `source` | Enum | System | Static | Data provenance |

**Relationship**: Regional epidemic data applies to ALL wards uniformly but influences risk calculation differently based on ward type (COVID ward vs. general ward exposure).

#### E. Ward Daily Stats (Snapshot Per Ward Per Day)

| Field | Type | Source | Variability | Medical Meaning |
|-------|------|--------|-------------|-----------------|
| `ward` | FK → Ward | System | N/A | Ward reference |
| `date` | Date | System | Daily | Snapshot date |
| `patient_count` | Integer | **Computed** | Daily snapshot | `Patient.filter(ward=ward, status=admitted, date).count()` |
| `new_admissions` | Integer | Computed | Daily | Patients admitted that day |
| `discharges` | Integer | Computed | Daily | Patients discharged that day |
| `new_infections` | Integer | Manual input | Daily | Nosocomial infections detected |
| `total_infections` | Integer | Cumulative | Running total | Active infections in ward |
| `recoveries` | Integer | Manual input | Daily | Patients cleared |
| `high_risk_patients` | Integer | **Computed** | Daily | From latest predictions |
| `medium_risk_patients` | Integer | Computed | Daily | From latest predictions |
| `low_risk_patients` | Integer | Computed | Daily | From latest predictions |

**Critical**: This table must be **auto-populated daily** via a scheduled job or signal.

#### F. Risk Predictions

| Field | Type | Source | Variability | Medical Meaning |
|-------|------|--------|-------------|-----------------|
| `patient` | FK → Patient | System | N/A | Subject of prediction |
| `ward` | FK → Ward | System | Captured at prediction time | Ward at time of assessment |
| `risk_score` | Float 0-1 | ML model | Varies by inputs | Probability of infection |
| `risk_percentage` | Float 0-100 | Derived | `risk_score * 100` | Display format |
| `risk_category` | Enum | Derived | Low/Medium/High | Clinical decision support |
| `patient_vulnerability` | Float | Snapshot | Captured at prediction | Patient factor at assessment |
| `ward_infection_rate` | Float | Snapshot | Captured at prediction | Ward factor at assessment |
| `length_of_stay` | Integer | Snapshot | Days from admission | Nosocomial exposure duration |
| `environmental_factor` | Float | Snapshot | From EnvironmentalData | Environmental contribution |
| `epidemic_factor` | Float | Snapshot | From EpidemicData | Community transmission factor |
| `is_latest` | Boolean | **NEW** | System-managed | Flags current prediction per patient |
| `prediction_date` | DateTime | Auto | Static | Timestamp |
| `model_version` | String | System | Per model release | Audit trail |
| `recommendation` | Text | Derived | Generated | Clinical guidance |

**New Field**: `is_latest` boolean to mark the most recent prediction per patient. Updated atomically when new prediction created.

#### G. Alerts

| Field | Type | Source | Variability | Medical Meaning |
|-------|------|--------|-------------|-----------------|
| `patient` | FK → Patient | System | N/A | Alert subject |
| `prediction` | FK → RiskPrediction | System | Links to triggering prediction | Audit trail |
| `ward` | FK → Ward | System | Captured at alert time | Location context |
| `alert_type` | Enum | Derived | Critical/Warning/Info | Urgency level |
| `priority` | Integer | Derived | 1-4 scale | Sorting/escalation |
| `title` | String | Generated | Static | Summary |
| `message` | Text | Generated | Static | Details |
| `recommendation` | Text | From prediction | Static | Action guidance |
| `is_read` | Boolean | User action | Dynamic | UI state |
| `is_acknowledged` | Boolean | User action | Dynamic | Workflow state |
| `is_resolved` | Boolean | User action | Dynamic | Closure state |
| `created_by` | FK → User | System | Static | Creator (system or user) |
| `acknowledged_by`, `resolved_by` | FK → User | User action | Static once set | Audit |
| `created_at`, `acknowledged_at`, `resolved_at` | DateTime | System | Static once set | Timestamps |
| `resolution_notes` | Text | User input | Static once set | Closure documentation |

**Deduplication Rule**: Before creating alert, check for existing unresolved alert for same patient + same risk category.

---

## 3. Data Relationships & Synchronization Logic

### 3.1 Entity Relationship Diagram

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              SYSTEM ENTITIES                                  │
└──────────────────────────────────────────────────────────────────────────────┘

    ┌─────────┐       ┌─────────────┐       ┌──────────────────┐
    │  User   │───1:1─│ UserProfile │       │    SystemLog     │
    └─────────┘       └─────────────┘       └──────────────────┘
         │                                          │
         │ created_by                              │ user
         ▼                                          ▼
    ┌─────────────────────────────────────────────────────────────────────────┐
    │                              CORE ENTITIES                               │
    └─────────────────────────────────────────────────────────────────────────┘

                              ┌────────────┐
                              │   Ward     │
                              └─────┬──────┘
                                    │
              ┌─────────────────────┼─────────────────────┐
              │                     │                     │
              ▼                     ▼                     ▼
    ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
    │ EnvironmentalData│  │  WardDailyStats  │  │     Patient      │
    │  (per ward/date) │  │  (per ward/date) │  │  (assigned to)   │
    └──────────────────┘  └──────────────────┘  └────────┬─────────┘
                                                          │
                                    ┌─────────────────────┼─────────────────┐
                                    │                     │                 │
                                    ▼                     ▼                 ▼
                          ┌──────────────────┐  ┌──────────────┐   ┌──────────────┐
                          │ RiskPrediction   │  │PatientHistory│   │   Alert      │
                          │                  │──│              │   │              │
                          └──────────────────┘  └──────────────┘   └──────────────┘
                                    │
                                    ▼
                          ┌──────────────────┐
                          │   Notification   │
                          └──────────────────┘

    ┌─────────────────────────────────────────────────────────────────────────┐
    │                          EXTERNAL DATA                                   │
    └─────────────────────────────────────────────────────────────────────────┘

                          ┌──────────────────┐
                          │   EpidemicData   │ ← Hospital-wide (regional)
                          │  (per date)      │
                          └──────────────────┘

                          ┌──────────────────┐
                          │     Report       │
                          └──────────────────┘
```

### 3.2 Data Flow Matrix

| Source Entity | Target Entity | Relationship | Sync Trigger | Data Transferred |
|--------------|---------------|--------------|--------------|------------------|
| Patient | Ward | N:1 FK | Patient save | Ward assignment |
| Patient | Ward.occupied_beds | Derived | Patient save/discharge | Count recalculation |
| Patient | RiskPrediction | 1:N | Prediction action | Vulnerability, LOS, demographics |
| Ward | RiskPrediction | 1:N | Prediction action | Infection rate, occupancy, ventilation |
| Ward | WardDailyStats | 1:N | Daily job | Snapshot of ward state |
| Ward | EnvironmentalData | 1:N | Daily job / API | Ward-specific indoor conditions |
| EnvironmentalData | RiskPrediction | Read | Prediction action | Environmental risk factor |
| EpidemicData | RiskPrediction | Read | Prediction action | R₀, positivity rate |
| RiskPrediction | Alert | 1:N | Prediction save | Risk category triggers alert |
| RiskPrediction | WardDailyStats | Derived | Daily job | High/medium/low counts |
| Alert | Notification | 1:N | Alert create | User notification |

### 3.3 Data Classification

| Category | Entities | Characteristics |
|----------|----------|-----------------|
| **Static/Reference** | Ward (type, capacity), UserProfile | Rarely changes; admin-configured |
| **Transactional** | Patient, PatientHistory, Report | Created through user actions |
| **Time-Series** | WardDailyStats, EpidemicData, EnvironmentalData | Daily snapshots; append-only |
| **Computed/Derived** | RiskPrediction, Alert, Dashboard metrics | Calculated from other data |
| **External** | EpidemicData (from API), EnvironmentalData (weather API) | Fetched from external sources |

### 3.4 Synchronization Rules

#### Rule 1: Ward Bed Count Sync
```
TRIGGER: Patient.save() or Patient.delete()
ACTION: 
  ward.occupied_beds = Patient.objects.filter(
      ward=ward, 
      status='admitted', 
      is_active=True
  ).count()
  ward.save()
```

#### Rule 2: Daily Stats Generation
```
TRIGGER: Scheduled job at 00:05 daily
ACTION:
  For each active Ward:
    Create/Update WardDailyStats(
        ward=ward,
        date=yesterday,
        patient_count=admitted_patients_count,
        new_admissions=patients_admitted_yesterday,
        discharges=patients_discharged_yesterday,
        high_risk_patients=latest_predictions_high_count,
        medium_risk_patients=latest_predictions_medium_count,
        low_risk_patients=latest_predictions_low_count
    )
```

#### Rule 3: Latest Prediction Flag
```
TRIGGER: RiskPrediction.save()
ACTION:
  RiskPrediction.objects.filter(patient=self.patient, is_latest=True).update(is_latest=False)
  self.is_latest = True
```

#### Rule 4: Alert Deduplication
```
TRIGGER: Before Alert.create()
CHECK:
  existing = Alert.objects.filter(
      patient=patient,
      alert_type=new_alert_type,
      is_resolved=False
  ).exists()
  
  IF existing:
    // Update existing alert timestamp instead of creating new
  ELSE:
    // Create new alert
```

#### Rule 5: Environmental Data Auto-Fetch
```
TRIGGER: Prediction request OR daily at 06:00
CHECK: EnvironmentalData.filter(date=today).exists()
IF NOT:
  Fetch from Weather API
  Create EnvironmentalData with outdoor conditions
  For each Ward:
    Create/Update indoor conditions (derive from outdoor + ward attributes)
```

---

## 4. Page-Wise Data Mapping

### 4.1 Authentication Module

#### Login Page (`/login/`)

| Operation | Data Source | Data Written | Role Access |
|-----------|-------------|--------------|-------------|
| Read | User, UserProfile | - | Public |
| Write | - | SystemLog (login event) | All authenticated |
| Redirect | UserProfile.role | - | Determines dashboard |

#### Register Page (`/register/`)

| Operation | Data Source | Data Written | Role Access |
|-----------|-------------|--------------|-------------|
| Read | - | - | Admin only (or public for demo) |
| Write | - | User, UserProfile | Admin |

### 4.2 Dashboard Module

#### Main Dashboard (`/dashboard/`)

| Metric | Source Query | Update Frequency |
|--------|--------------|------------------|
| Total Patients | `Patient.filter(is_active=True, status='admitted').count()` | Real-time |
| Total Wards | `Ward.filter(is_active=True).count()` | Real-time |
| High Risk Count | `RiskPrediction.filter(is_latest=True, risk_category='high').count()` | Real-time |
| Medium Risk Count | `RiskPrediction.filter(is_latest=True, risk_category='medium').count()` | Real-time |
| Low Risk Count | `RiskPrediction.filter(is_latest=True, risk_category='low').count()` | Real-time |
| Active Alerts | `Alert.filter(is_resolved=False).count()` | Real-time |
| Recent Predictions | `RiskPrediction.order_by('-prediction_date')[:10]` | Real-time |
| Ward Stats | `Ward.annotate(patient_count=Count('patients'))` | Real-time |

| Data Written | Trigger |
|--------------|---------|
| SystemLog | Page view logged |

| Role | View Template |
|------|---------------|
| Admin | `admin_dashboard.html` |
| Doctor/Infection Control | `doctor_dashboard.html` |
| Nurse | `dashboard.html` |

### 4.3 Patient Module

#### Patient List (`/patients/`)

| Operation | Data Read | Filters Applied |
|-----------|-----------|-----------------|
| List | Patient, Ward, RiskPrediction (latest) | search, ward, status, risk_level |

| Metric | Source |
|--------|--------|
| Risk counts | `RiskPrediction.filter(is_latest=True).values('risk_category').annotate(count=Count('id'))` |
| Missing predictions | `total_patients - patients_with_predictions` |

| Role Access | Permissions |
|-------------|-------------|
| Admin | Full CRUD |
| Doctor | View, Edit assigned |
| Nurse | View only |

#### Patient Create (`/patients/create/`)

| Field Source | Validation |
|--------------|------------|
| User form input | PatientForm validation |
| Ward dropdown | Active wards only |
| Auto-generated | patient_id, age, vulnerability_score |

| Data Written | Side Effects |
|--------------|--------------|
| Patient | Ward.occupied_beds recalculated |
| SystemLog | patient_add logged |

#### Patient Detail (`/patients/{patient_id}/`)

| Data Read | Source |
|-----------|--------|
| Patient | Primary lookup |
| Predictions | `patient.predictions.order_by('-prediction_date')[:10]` |
| History | `patient.history.order_by('-changed_at')[:10]` |
| Current Risk | `patient.predictions.filter(is_latest=True).first()` |

#### Patient Update (`/patients/{patient_id}/update/`)

| Data Written | Triggers |
|--------------|----------|
| Patient | vulnerability_score recalculated |
| PatientHistory | If ward or status changed |
| Ward.occupied_beds | If ward changed (both old and new wards) |
| SystemLog | patient_update logged |

#### Patient Discharge (`/patients/{patient_id}/discharge/`)

| Data Written | Values |
|--------------|--------|
| Patient.status | 'discharged' |
| Patient.discharge_date | now() |
| Patient.is_active | False |
| PatientHistory | Discharge record |
| Ward.occupied_beds | Decremented |

### 4.4 Ward Module

#### Ward List (`/wards/`)

| Metric | Source Query |
|--------|--------------|
| Total Beds | `Ward.aggregate(Sum('total_beds'))` |
| Occupied Beds | `Ward.aggregate(Sum('occupied_beds'))` — **must match actual patient counts** |
| Total Infections | `Ward.aggregate(Sum('infection_count'))` |
| Occupancy Rate | `(occupied / total) * 100` |

#### Ward Detail (`/wards/{ward_id}/`)

| Data Read | Source |
|-----------|--------|
| Ward | Primary lookup |
| Patients | `ward.patients.filter(is_active=True)` |
| Daily Stats | `ward.daily_stats.order_by('-date')[:30]` |
| Trend Data | WardDailyStats or EpidemicData fallback |
| Environmental | `EnvironmentalData.filter(ward=ward).order_by('-date').first()` |

#### Ward Create/Update (`/wards/create/`, `/wards/{id}/update/`)

| Data Written | Validation |
|--------------|------------|
| Ward | WardForm validation |
| ward_code | Must be unique |

### 4.5 Environmental Data Module

#### Environmental Data List (`/wards/environmental-data/`)

| Data Read | Source |
|-----------|--------|
| Historical | `EnvironmentalData.all().order_by('-date')` |
| Current Weather | `WeatherService.get_complete_environmental_data()` |

| Refresh Action | Effect |
|----------------|--------|
| `?refresh=1` | Fetches from Weather API, saves to DB |

#### Environmental Data Create (`/wards/environmental-data/create/`)

| Options | Action |
|---------|--------|
| Manual entry | Save form data |
| Fetch API | Call WeatherService, save automatically |

### 4.6 Epidemic Data Module

#### Epidemic Data List (`/wards/epidemic-data/`)

| Data Read | Source |
|-----------|--------|
| Historical | `EpidemicData.filter(date__range=[start, end])` |
| Demo data | Generated if DB empty (14 days synthetic) |

| Actions | Effect |
|---------|--------|
| Populate Demo | Creates 14 days of synthetic EpidemicData |

### 4.7 Prediction Module

#### Prediction List (`/predictions/`)

| View Mode | Query |
|-----------|-------|
| Latest (default) | `RiskPrediction.filter(is_latest=True)` |
| All history | `RiskPrediction.all()` |

| Filters | Effect |
|---------|--------|
| risk_level | Filter by risk_category |
| ward | Filter by ward FK |

| Metrics | Source |
|---------|--------|
| Counts | Aggregated from filtered queryset |
| Missing predictions | `total_active_patients - patients_with_predictions` |

#### Predict Patient Risk (`/predictions/predict/{patient_id}/`)

| Data Read | Purpose |
|-----------|---------|
| Patient | Subject |
| Patient.ward | Ward context |
| EnvironmentalData (latest or fetch) | Environmental factor |
| EpidemicData (latest) | Epidemic factor |

| Data Written | Values |
|--------------|--------|
| RiskPrediction | New prediction with all features |
| Previous predictions | `is_latest = False` |
| Alert | If high or medium risk (with deduplication) |
| SystemLog | prediction logged |

#### Predict All Patients (`/predictions/predict-all/`)

| Scope | `Patient.filter(is_active=True, status='admitted')` |
|-------|------|
| Batch | Iterates all, creates prediction for each |
| Transaction | Should be wrapped in atomic block |

#### Risk Dashboard (`/predictions/dashboard/`)

| Data | Source |
|------|--------|
| Total predictions | `RiskPrediction.count()` |
| Today's predictions | `RiskPrediction.filter(prediction_date__date=today)` |
| Risk distribution | Aggregated by risk_category |
| High risk patients | Latest 10 high-risk predictions |
| Ward risk | `Ward.annotate(avg_risk=Avg('predictions__risk_score'))` |
| 7-day trend | Daily aggregation loop |

### 4.8 Alert Module

#### Alert List (`/alerts/`)

| Filters | Effect |
|---------|--------|
| type | critical/warning/info |
| status | unresolved/resolved/unacknowledged |

| Stats | Source |
|-------|--------|
| Total, Critical, Warning | Aggregated counts |
| Unresolved, Unacknowledged | Filtered counts |

#### Critical Alerts (`/alerts/critical/`)

| Query | `Alert.filter(alert_type='critical', is_resolved=False)` |
|-------|---|

#### Resolve Alert (`/alerts/{id}/resolve/`)

| Data Written | Values |
|--------------|--------|
| Alert.is_resolved | True |
| Alert.resolved_by | request.user |
| Alert.resolved_at | now() |
| Alert.resolution_notes | User input |

### 4.9 Reports Module

#### Daily Summary (`/reports/daily-summary/`)

| Section | Source |
|---------|--------|
| Patient Stats | `Patient.filter(admission_date__date=today)` etc. |
| Risk Stats | `RiskPrediction.filter(prediction_date__date=today).aggregate()` |
| Alert Stats | `Alert.filter(created_at__date=today)` etc. |
| Top Wards | `Ward.order_by('-infection_count')[:5]` |
| High Risk Patients | `RiskPrediction.filter(risk_category='high', prediction_date__date=today)` |

#### Analytics Dashboard (`/reports/analytics/`)

| Data | Source |
|------|--------|
| 30-day trend | Daily loop aggregation |
| Ward comparison | Ward annotations |
| Risk distribution | Prediction aggregation |
| Epidemic trend | `EpidemicData.order_by('-date')[:30]` |

#### Export Data (`/reports/export/{type}/`)

| Type | Data Exported |
|------|---------------|
| patients | Active patients to CSV |
| predictions | All predictions to CSV |
| alerts | All alerts to CSV |
| wards | Ward data to CSV |

---

## 5. Realistic Healthcare Data Logic

### 5.1 Patient Variability Rules

| Factor | Realistic Distribution | Medical Rationale |
|--------|----------------------|-------------------|
| Age | Normal distribution: mean=45, std=20, bounded [0, 100] | Hospital patients span all ages |
| Gender | ~50% M / ~50% F | Population distribution |
| Chronic conditions | ~30% of patients ≥50 | Age-related comorbidities |
| Respiratory conditions | ~15% overall, ~25% if smoker | Smoking correlation |
| Diabetes | ~20% of patients ≥40 | Age correlation |
| Immunodeficiency | ~5% overall | Rare condition |
| Previous hospitalization | ~40% for elderly, ~10% for others | Recurrent admissions |

**Rule**: Vulnerability scores should range from 0.0 to 0.95 with realistic clustering:
- Low vulnerability (0.0-0.2): Young healthy patients (~30%)
- Moderate vulnerability (0.2-0.5): Middle-aged or single comorbidity (~45%)
- High vulnerability (0.5-1.0): Elderly or multiple comorbidities (~25%)

### 5.2 Ward Environment Sharing

| Principle | Implementation |
|-----------|----------------|
| Same ward = same environment | All patients in Ward X share Ward X's environmental data |
| Environment varies by date | EnvironmentalData keyed by (ward, date) |
| Indoor differs from outdoor | Indoor temp/humidity derived from outdoor + ventilation |
| Ventilation affects spread | Poor ventilation → higher infection rate |

**Derivation Rules**:
```
indoor_temp = outdoor_temp + adjustment_by_season  # HVAC effect
indoor_humidity = outdoor_humidity * (1 - hepa_filter_factor)
ward_environmental_risk = f(indoor_temp, indoor_humidity, AQI, season)
```

### 5.3 Epidemic Risk by Region/Time

| Factor | Variation | Medical Meaning |
|--------|-----------|-----------------|
| Daily cases | Daily fluctuation ±20% | Testing variability |
| R₀ | Weekly smoothed average | Transmission trend |
| Positivity rate | Correlates with daily cases | Testing saturation |
| Severity | High if R₀ > 2.0 or cases > 1000/day | Outbreak threshold |

**Hospital Impact**:
- Regional epidemic affects ALL wards equally (community exposure)
- COVID/Isolation wards have ADDITIONAL internal infection risk
- Epidemic factor normalized: `min(R₀ / 3, 1.0)`

### 5.4 Patient Susceptibility Variation

| Patient Type | Vulnerability Range | Risk Modifier |
|--------------|---------------------|---------------|
| Young healthy | 0.0 - 0.15 | ×0.5 on epidemic factor |
| Middle-aged | 0.15 - 0.35 | ×1.0 baseline |
| Elderly (≥65) | 0.25 - 0.55 | ×1.5 on all factors |
| Immunocompromised | 0.40 - 0.80 | ×2.0 on infection rate |
| Multiple comorbidities | 0.50 - 0.95 | ×1.5 on all factors |

### 5.5 Alert Generation Rules

| Risk Level | Alert Type | Priority | Trigger Condition |
|------------|------------|----------|-------------------|
| High (≥60%) | Critical | 4 | Always create/update alert |
| Medium (30-60%) | Warning | 2-3 | Create alert if new or escalated |
| Low (<30%) | None | - | Resolve existing alerts |

**Deduplication**:
- Only ONE unresolved alert per patient per risk level
- If patient risk escalates (medium → high), update existing alert
- If patient risk de-escalates (high → medium), create new lower alert, keep high until resolved

---

## 6. Machine Learning Input Alignment

### 6.1 Feature Vector Specification

| Index | Feature Name | Source Field | Normalization | Weight |
|-------|--------------|--------------|---------------|--------|
| 0 | `patient_vulnerability` | `Patient.vulnerability_score` | Already 0-1 | 0.25 |
| 1 | `ward_infection_rate` | `Ward.infection_rate / 100` | Percent to decimal | 0.20 |
| 2 | `length_of_stay` | `Patient.get_length_of_stay() / 30` | Cap at 30 days | 0.10 |
| 3 | `environmental_factor` | `EnvironmentalData.environmental_risk_factor` | Already 0-1 | 0.15 |
| 4 | `epidemic_factor` | `EpidemicData.reproduction_rate / 3` | R₀ normalized | 0.10 |
| 5 | `age_normalized` | `Patient.age / 100` | Age to decimal | 0.05 |
| 6 | `ward_type_risk` | Lookup table by `Ward.ward_type` | ICU=0.9, COVID=0.85, etc. | 0.10 |
| 7 | `occupancy_rate` | `Ward.occupancy_rate / 100` | Percent to decimal | 0.03 |
| 8 | `ventilation_score` | `Ward.get_ventilation_score()` | Already 0-1, inverted for risk | 0.02 |

### 6.2 Feature Source Mapping

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           ML INPUT FEATURES                                  │
└─────────────────────────────────────────────────────────────────────────────┘

    ┌──────────────────┐
    │     Patient      │───► patient_vulnerability (composite of comorbidities)
    │                  │───► age_normalized
    │                  │───► length_of_stay
    └──────────────────┘
            │
            ▼
    ┌──────────────────┐
    │      Ward        │───► ward_infection_rate
    │                  │───► ward_type_risk (lookup by type)
    │                  │───► occupancy_rate
    │                  │───► ventilation_score
    └──────────────────┘
            │
            ▼
    ┌──────────────────┐
    │ EnvironmentalData│───► environmental_factor (composite of temp/humidity/AQI)
    └──────────────────┘
            │
            ▼
    ┌──────────────────┐
    │   EpidemicData   │───► epidemic_factor (R₀ normalized)
    └──────────────────┘
            │
            ▼
    ┌──────────────────┐
    │   ML Model       │───► risk_score (0-1)
    │ (Random Forest)  │───► risk_category (low/medium/high)
    │                  │───► probabilities (per class)
    └──────────────────┘
```

### 6.3 Prediction Output Mapping

| ML Output | Derived Fields | Storage |
|-----------|----------------|---------|
| `risk_score` (0-1) | - | `RiskPrediction.risk_score` |
| `risk_score * 100` | `risk_percentage` | `RiskPrediction.risk_percentage` |
| Threshold classification | `risk_category` | `RiskPrediction.risk_category` |
| - | `<30% → low` | |
| - | `30-60% → medium` | |
| - | `≥60% → high` | |
| Class probabilities | `probabilities` | Not stored, returned in API |

### 6.4 Feature Snapshot Storage

Each `RiskPrediction` stores a **snapshot** of input features at prediction time:

| Field | Purpose |
|-------|---------|
| `patient_vulnerability` | Audit: patient state at prediction |
| `ward_infection_rate` | Audit: ward state at prediction |
| `length_of_stay` | Audit: days since admission |
| `environmental_factor` | Audit: environment at prediction |
| `epidemic_factor` | Audit: epidemic state at prediction |

**Why snapshots?**: Patient transfers, ward condition changes, and epidemic trends evolve. Snapshots enable:
1. Prediction explanation ("At time of prediction, ward infection rate was X%")
2. Model debugging
3. Historical analysis

---

## 7. End-to-End Workflow

### 7.1 Complete System Workflow

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                               SYSTEM WORKFLOW                                        │
└─────────────────────────────────────────────────────────────────────────────────────┘

                                    START
                                      │
                                      ▼
                              ┌───────────────┐
                              │  User Login   │
                              └───────┬───────┘
                                      │
                                      ▼
                              ┌───────────────┐
                              │  Dashboard    │◄──────────────────────┐
                              └───────┬───────┘                       │
                                      │                               │
          ┌───────────────────────────┼───────────────────────────┐   │
          │                           │                           │   │
          ▼                           ▼                           ▼   │
   ┌──────────────┐          ┌───────────────┐          ┌──────────────┐
   │ Ward Setup   │          │ Patient Entry │          │ Data Entry   │
   │ (if needed)  │          │               │          │              │
   └──────┬───────┘          └───────┬───────┘          └──────┬───────┘
          │                          │                         │
          ▼                          ▼                         ▼
   ┌──────────────┐          ┌───────────────┐          ┌──────────────┐
   │ Create/Edit  │          │ Register New  │          │ Add Epidemic/│
   │ Ward         │          │ Patient       │          │ Environmental│
   └──────┬───────┘          └───────┬───────┘          └──────┬───────┘
          │                          │                         │
          │                          ▼                         │
          │                  ┌───────────────┐                 │
          │                  │ Assign to Ward│◄────────────────┤
          │                  └───────┬───────┘                 │
          │                          │                         │
          │                          ▼                         │
          │                  ┌───────────────┐                 │
          └─────────────────►│ Fetch Latest  │◄────────────────┘
                             │ Env/Epidemic  │
                             │ Data          │
                             └───────┬───────┘
                                     │
                                     ▼
                             ┌───────────────┐
                             │ Run ML        │
                             │ Prediction    │
                             └───────┬───────┘
                                     │
                    ┌────────────────┼────────────────┐
                    │                │                │
                    ▼                ▼                ▼
             ┌──────────┐     ┌──────────┐     ┌──────────┐
             │ Low Risk │     │ Med Risk │     │High Risk │
             └──────────┘     └─────┬────┘     └────┬─────┘
                                    │               │
                                    ▼               ▼
                             ┌──────────────────────────┐
                             │  Store Prediction        │
                             │  (mark as is_latest)      │
                             └────────────┬─────────────┘
                                          │
                                          ▼
                             ┌──────────────────────────┐
                             │  Generate Alert          │
                             │  (if medium/high +       │
                             │   deduplication check)   │
                             └────────────┬─────────────┘
                                          │
                                          ▼
                             ┌──────────────────────────┐
                             │  Update Dashboard        │
                             │  Metrics (real-time)     │
                             └────────────┬─────────────┘
                                          │
                                          ▼
                             ┌──────────────────────────┐
                             │  Notify Users            │
                             │  (Notification records)  │
                             └────────────┬─────────────┘
                                          │
                                          ▼
                             ┌──────────────────────────┐
                             │  View/Export Reports     │
                             └────────────┬─────────────┘
                                          │
                                          ▼
                                    ◄─────┘
                             (Return to Dashboard)
```

### 7.2 Workflow Steps Detail

| Step | Actor | Action | Pre-requisites | Post-conditions |
|------|-------|--------|----------------|-----------------|
| 1 | User | Login | Valid credentials | Session created, SystemLog entry |
| 2 | System | Load Dashboard | Authenticated | Display real-time metrics |
| 3 | Admin | Create Ward | Admin role | Ward exists, ready for patients |
| 4 | Admin | Configure Ward | Ward exists | Environmental factors set |
| 5 | Doctor/Nurse | Register Patient | At least one ward exists | Patient created, assigned to ward |
| 6 | System | Calculate vulnerability | Patient saved | `vulnerability_score` computed |
| 7 | System | Update ward occupancy | Patient assigned | `Ward.occupied_beds` incremented |
| 8 | System | Fetch environmental data | Prediction requested | Latest or API-fetched data available |
| 9 | System | Fetch epidemic data | Prediction requested | Latest regional data available |
| 10 | Doctor | Trigger prediction | Patient exists | ML model invoked |
| 11 | System | Compute features | All data available | 9-feature vector prepared |
| 12 | System | ML inference | Model loaded | risk_score, risk_category returned |
| 13 | System | Store prediction | Inference complete | RiskPrediction created, previous `is_latest=False` |
| 14 | System | Generate alert | Risk ≥ medium | Alert created (with dedup check) |
| 15 | System | Create notification | Alert created | Notification for relevant users |
| 16 | Infection Control | Review alerts | Alerts exist | Alert acknowledged/resolved |
| 17 | Admin/Doctor | Generate reports | Data exists | Report saved, exportable |
| 18 | User | Logout | Authenticated | Session destroyed, SystemLog entry |

### 7.3 Page Redirection Flow

```
home ──► login ──► dashboard
                      │
    ┌─────────────────┼─────────────────┬─────────────────┐
    │                 │                 │                 │
    ▼                 ▼                 ▼                 ▼
patient_list    ward_list        prediction_list      alert_list
    │                 │                 │                 │
    ▼                 ▼                 ▼                 ▼
patient_create  ward_create      predict_patient   alert_detail
    │                 │                 │                 │
    ▼                 ▼                 ▼                 ▼
patient_detail  ward_detail      prediction_detail  resolve_alert
    │                 │                 │                 │
    └────────────────►├─────────────────┤◄────────────────┘
                      │                 │
                      ▼                 ▼
                  reports           analytics
```

---

## 8. Dashboard Data Consistency

### 8.1 Metric Definitions with Exact Queries

| Metric | Display Location | Exact Query | Notes |
|--------|------------------|-------------|-------|
| **Total Patients** | Dashboard, Patient List | `Patient.objects.filter(is_active=True, status='admitted').count()` | Only active admitted |
| **Total Wards** | Dashboard | `Ward.objects.filter(is_active=True).count()` | Active wards only |
| **High Risk Count** | Dashboard, Prediction List | `RiskPrediction.objects.filter(is_latest=True, risk_category='high').count()` | **ONLY latest per patient** |
| **Medium Risk Count** | Dashboard, Prediction List | `RiskPrediction.objects.filter(is_latest=True, risk_category='medium').count()` | ONLY latest per patient |
| **Low Risk Count** | Dashboard, Prediction List | `RiskPrediction.objects.filter(is_latest=True, risk_category='low').count()` | ONLY latest per patient |
| **Patients Without Predictions** | Prediction List | `total_patients - patients_with_latest_predictions` | Identifies coverage gaps |
| **Unresolved Alerts** | Dashboard, Alert List | `Alert.objects.filter(is_resolved=False).count()` | All pending alerts |
| **Critical Alerts** | Dashboard | `Alert.objects.filter(alert_type='critical', is_resolved=False).count()` | Urgent subset |
| **Occupancy Rate** | Ward List | `(Sum(occupied_beds) / Sum(total_beds)) * 100` | Hospital-wide |
| **Ward Infection Rate** | Ward Detail | `(ward.infection_count / ward.occupied_beds) * 100` | Per-ward |

### 8.2 Consistency Rules

| Rule | Enforcement |
|------|-------------|
| Risk counts must use `is_latest=True` filter | All dashboard/list views must apply this filter |
| Occupied beds must equal patient count | Signal on Patient save/delete updates Ward |
| Daily stats must reflect actual predictions | Daily job recalculates from `is_latest` predictions |
| Alert counts exclude resolved | All alert queries include `is_resolved=False` for active counts |

### 8.3 Dashboard Data Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         DASHBOARD DATA ASSEMBLY                              │
└─────────────────────────────────────────────────────────────────────────────┘

                    ┌─────────────────────────────────┐
                    │        Dashboard View           │
                    └─────────────────────────────────┘
                                   │
         ┌─────────────────────────┼─────────────────────────┐
         │                         │                         │
         ▼                         ▼                         ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│ Patient Module  │     │Prediction Module│     │  Alert Module   │
│                 │     │                 │     │                 │
│ total_patients  │     │ high_risk_count │     │ active_alerts   │
│ (admitted +     │     │ (is_latest=True │     │ (is_resolved=   │
│  is_active)     │     │  + high)        │     │  False)         │
└─────────────────┘     └─────────────────┘     └─────────────────┘
         │                         │                         │
         │                         │                         │
         └─────────────────────────┼─────────────────────────┘
                                   │
                                   ▼
                    ┌─────────────────────────────────┐
                    │      Dashboard Context          │
                    │  {                              │
                    │    total_patients: N,           │
                    │    high_risk_count: X,          │
                    │    medium_risk_count: Y,        │
                    │    low_risk_count: Z,           │
                    │    active_alerts: A,            │
                    │    critical_alerts: C,          │
                    │    ...                          │
                    │  }                              │
                    └─────────────────────────────────┘
```

### 8.4 Cross-Page Consistency Check

All pages displaying risk counts must use identical logic:

```python
# Canonical risk count calculation (should be in a shared utility)
def get_risk_counts():
    from predictions.models import RiskPrediction
    from django.db.models import Count, Q
    
    return RiskPrediction.objects.filter(is_latest=True).aggregate(
        high=Count('id', filter=Q(risk_category='high')),
        medium=Count('id', filter=Q(risk_category='medium')),
        low=Count('id', filter=Q(risk_category='low'))
    )
```

---

## 9. Final Database Schema

### 9.1 Normalized Schema Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              DATABASE SCHEMA                                         │
└─────────────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────┐       ┌────────────────────────┐
│       auth_user        │       │      core_userprofile   │
├────────────────────────┤       ├────────────────────────┤
│ PK  id                 │◄──────│ FK  user_id            │
│     username           │       │     role               │
│     email              │       │     department         │
│     first_name         │       │     phone              │
│     last_name          │       │     employee_id        │
│     password           │       │     created_at         │
│     is_active          │       │     updated_at         │
└────────────────────────┘       └────────────────────────┘

┌────────────────────────┐       ┌────────────────────────┐
│     core_systemlog     │       │      wards_ward        │
├────────────────────────┤       ├────────────────────────┤
│ PK  id                 │       │ PK  id                 │
│ FK  user_id            │       │     ward_code (UNIQUE) │
│     action             │       │     name               │
│     description        │       │     ward_type          │
│     ip_address         │       │     floor              │
│     timestamp          │       │     building           │
└────────────────────────┘       │     total_beds         │
                                 │     occupied_beds *    │
                                 │     infection_count *  │
                                 │     suspected_cases    │
                                 │     confirmed_cases    │
                                 │     recovered_cases    │
                                 │     ventilation_level  │
                                 │     has_negative_pressure │
                                 │     has_hepa_filter    │
                                 │     staff_count        │
                                 │     staff_exposed      │
                                 │     is_active          │
                                 │     last_updated       │
                                 │     created_at         │
                                 └───────────┬────────────┘
                                             │
              ┌──────────────────────────────┼──────────────────────────────┐
              │                              │                              │
              ▼                              ▼                              ▼
┌────────────────────────┐    ┌────────────────────────┐    ┌────────────────────────┐
│  patients_patient      │    │ wards_environmentaldata│    │  wards_warddailystats  │
├────────────────────────┤    ├────────────────────────┤    ├────────────────────────┤
│ PK  id                 │    │ PK  id                 │    │ PK  id                 │
│     patient_id (UNIQUE)│    │ FK  ward_id (NEW)      │    │ FK  ward_id            │
│     first_name         │    │     date               │    │     date               │
│     last_name          │    │     location           │    │     patient_count      │
│     date_of_birth      │    │     temperature        │    │     new_admissions     │
│     gender             │    │     humidity           │    │     discharges         │
│     blood_group        │    │     air_quality_index  │    │     new_infections     │
│     phone              │    │     season             │    │     total_infections   │
│     email              │    │     indoor_temperature │    │     recoveries         │
│     address            │    │     indoor_humidity    │    │     high_risk_patients │
│     emergency_contact  │    │     created_at         │    │     medium_risk_patients│
│     emergency_phone    │    │                        │    │     low_risk_patients  │
│ FK  ward_id            │    │ UNIQUE(ward, date)     │    │                        │
│     bed_number         │    └────────────────────────┘    │ UNIQUE(ward, date)     │
│     admission_date     │                                  └────────────────────────┘
│     discharge_date     │
│     status             │    ┌────────────────────────┐
│     age                │    │  wards_epidemicdata    │
│     has_chronic_disease│    ├────────────────────────┤
│     has_respiratory_   │    │ PK  id                 │
│       condition        │    │     date               │
│     has_cardiovascular_│    │     region             │
│       condition        │    │     disease_name       │
│     has_diabetes       │    │     daily_cases        │
│     has_immunodeficiency│   │     total_cases        │
│     is_smoker          │    │     daily_deaths       │
│     previous_          │    │     total_deaths       │
│       hospitalization  │    │     daily_recovered    │
│     vulnerability_score│    │     total_recovered    │
│     is_active          │    │     positivity_rate    │
│     created_at         │    │     reproduction_rate  │
│     updated_at         │    │     source             │
│ FK  created_by_id      │    │     created_at         │
└───────────┬────────────┘    │                        │
            │                 │ UNIQUE(date, region,   │
            │                 │        disease_name)   │
            │                 └────────────────────────┘
            │
            ├──────────────────────────────┐
            │                              │
            ▼                              ▼
┌────────────────────────┐    ┌────────────────────────┐
│ patients_patienthistory│    │predictions_riskprediction│
├────────────────────────┤    ├────────────────────────┤
│ PK  id                 │    │ PK  id                 │
│ FK  patient_id         │    │ FK  patient_id         │
│ FK  previous_ward_id   │    │ FK  ward_id            │
│ FK  new_ward_id        │    │     risk_score         │
│     previous_status    │    │     risk_percentage    │
│     new_status         │    │     risk_category      │
│     notes              │    │     patient_vulnerability│
│ FK  changed_by_id      │    │     ward_infection_rate │
│     changed_at         │    │     length_of_stay     │
└────────────────────────┘    │     environmental_factor│
                              │     epidemic_factor    │
                              │     is_latest (NEW)    │
                              │     model_version      │
                              │     prediction_date    │
                              │     recommendation     │
                              └───────────┬────────────┘
                                          │
                                          ▼
                              ┌────────────────────────┐
                              │     alerts_alert       │
                              ├────────────────────────┤
                              │ PK  id                 │
                              │ FK  patient_id         │
                              │ FK  prediction_id      │
                              │ FK  ward_id            │
                              │     alert_type         │
                              │     priority           │
                              │     title              │
                              │     message            │
                              │     recommendation     │
                              │     is_read            │
                              │     is_acknowledged    │
                              │     is_resolved        │
                              │ FK  created_by_id      │
                              │ FK  acknowledged_by_id │
                              │ FK  resolved_by_id     │
                              │     created_at         │
                              │     acknowledged_at    │
                              │     resolved_at        │
                              │     resolution_notes   │
                              └───────────┬────────────┘
                                          │
                                          ▼
                              ┌────────────────────────┐
                              │  alerts_notification   │
                              ├────────────────────────┤
                              │ PK  id                 │
                              │ FK  user_id            │
                              │ FK  alert_id           │
                              │     title              │
                              │     message            │
                              │     is_read            │
                              │     created_at         │
                              └────────────────────────┘

┌────────────────────────┐    ┌────────────────────────┐
│    reports_report      │    │predictions_mlmodelmetrics│
├────────────────────────┤    ├────────────────────────┤
│ PK  id                 │    │ PK  id                 │
│     title              │    │     model_name         │
│     report_type        │    │     model_version      │
│     description        │    │     accuracy           │
│     start_date         │    │     precision          │
│     end_date           │    │     recall             │
│     parameters (JSON)  │    │     f1_score           │
│     content            │    │     training_samples   │
│     file_path          │    │     test_samples       │
│     format             │    │     training_date      │
│ FK  generated_by_id    │    │     feature_importance │
│     generated_at       │    │     model_path         │
└────────────────────────┘    │     is_active          │
                              │     created_at         │
                              └────────────────────────┘

* = Should be computed/derived, not manually set
```

### 9.2 New Fields Required

| Table | New Field | Type | Purpose |
|-------|-----------|------|---------|
| `wards_environmentaldata` | `ward_id` | FK → Ward, nullable | Link environment to specific ward |
| `predictions_riskprediction` | `is_latest` | Boolean, default=False | Mark current prediction per patient |

### 9.3 Index Recommendations

| Table | Index | Columns | Purpose |
|-------|-------|---------|---------|
| `patients_patient` | `idx_patient_active_ward` | `(is_active, ward_id)` | Dashboard patient counts |
| `predictions_riskprediction` | `idx_prediction_latest` | `(patient_id, is_latest)` | Fast latest lookup |
| `predictions_riskprediction` | `idx_prediction_risk_latest` | `(is_latest, risk_category)` | Dashboard risk counts |
| `alerts_alert` | `idx_alert_unresolved` | `(is_resolved, alert_type)` | Alert list filtering |
| `wards_warddailystats` | `idx_wardstats_date` | `(ward_id, date)` | Trend queries |

---

## 10. Implementation Recommendations

### 10.1 Priority 1: Data Consistency Fixes

1. **Add `is_latest` field to RiskPrediction**
   - Add field with default=False
   - Migration to set `is_latest=True` for most recent prediction per patient
   - Update prediction save logic to manage flag

2. **Implement Ward bed count sync**
   - Add Django signal on Patient save/delete
   - Recalculate `ward.occupied_beds` from actual patients

3. **Standardize risk count queries**
   - Create shared utility function `get_risk_counts()`
   - Update all views to use this function

### 10.2 Priority 2: Alert Deduplication

1. **Check before creating alerts**
   - Query for existing unresolved alert for same patient + type
   - Update timestamp if exists, create only if not

2. **Auto-resolve stale alerts**
   - When patient risk drops to low, resolve medium/high alerts

### 10.3 Priority 3: Daily Stats Automation

1. **Create management command**: `python manage.py generate_daily_stats`
2. **Schedule via cron or Celery** to run at 00:05 daily
3. **Populate historical data** for demo/testing

### 10.4 Priority 4: Environmental Data Enhancement

1. **Add optional `ward_id` FK** to EnvironmentalData
2. **Implement ward-specific indoor conditions** derived from outdoor + ward attributes
3. **Auto-fetch daily** via WeatherService

### 10.5 Priority 5: UI/UX Workflow Alignment

1. **After patient create** → prompt to run prediction
2. **After prediction (high/medium)** → redirect to alert detail
3. **Dashboard quick actions** → direct links to predict all, view alerts

### 10.6 Validation Checklist

Before deployment, verify:

- [ ] Dashboard total patients = Patient list count
- [ ] Dashboard risk counts = Prediction list counts (with `is_latest` filter)
- [ ] Ward occupied beds = actual patients in ward
- [ ] No duplicate unresolved alerts for same patient
- [ ] ML features correctly extracted from database
- [ ] Environmental data fetches successfully from API
- [ ] Daily stats job runs without errors

---

## Appendix A: Data Sync Signals (Pseudo-code)

```python
# signals.py
@receiver(post_save, sender=Patient)
def sync_ward_occupancy_on_save(sender, instance, **kwargs):
    if instance.ward:
        instance.ward.occupied_beds = Patient.objects.filter(
            ward=instance.ward,
            status='admitted',
            is_active=True
        ).count()
        instance.ward.save(update_fields=['occupied_beds'])

@receiver(post_delete, sender=Patient)
def sync_ward_occupancy_on_delete(sender, instance, **kwargs):
    if instance.ward:
        instance.ward.occupied_beds = Patient.objects.filter(
            ward=instance.ward,
            status='admitted',
            is_active=True
        ).count()
        instance.ward.save(update_fields=['occupied_beds'])

@receiver(pre_save, sender=RiskPrediction)
def manage_latest_prediction(sender, instance, **kwargs):
    if not instance.pk:  # New prediction
        RiskPrediction.objects.filter(
            patient=instance.patient,
            is_latest=True
        ).update(is_latest=False)
        instance.is_latest = True
```

---

## Appendix B: Daily Stats Management Command (Pseudo-code)

```python
# management/commands/generate_daily_stats.py
class Command(BaseCommand):
    def handle(self, *args, **options):
        yesterday = timezone.now().date() - timedelta(days=1)
        
        for ward in Ward.objects.filter(is_active=True):
            patients = Patient.objects.filter(
                ward=ward,
                is_active=True,
                status='admitted'
            )
            
            # Get latest predictions for these patients
            latest_preds = RiskPrediction.objects.filter(
                patient__in=patients,
                is_latest=True
            )
            
            WardDailyStats.objects.update_or_create(
                ward=ward,
                date=yesterday,
                defaults={
                    'patient_count': patients.count(),
                    'new_admissions': patients.filter(admission_date__date=yesterday).count(),
                    'discharges': Patient.objects.filter(
                        ward=ward, discharge_date__date=yesterday
                    ).count(),
                    'high_risk_patients': latest_preds.filter(risk_category='high').count(),
                    'medium_risk_patients': latest_preds.filter(risk_category='medium').count(),
                    'low_risk_patients': latest_preds.filter(risk_category='low').count(),
                }
            )
```

---

## Appendix C: Shared Risk Count Utility

```python
# utils/metrics.py
def get_canonical_risk_counts():
    """
    Single source of truth for risk counts.
    Use this function across ALL views displaying risk metrics.
    """
    from predictions.models import RiskPrediction
    from django.db.models import Count, Q
    
    return RiskPrediction.objects.filter(is_latest=True).aggregate(
        high=Count('id', filter=Q(risk_category='high')),
        medium=Count('id', filter=Q(risk_category='medium')),
        low=Count('id', filter=Q(risk_category='low')),
        total=Count('id')
    )

def get_patients_without_predictions():
    """Count active patients missing predictions."""
    from patients.models import Patient
    from predictions.models import RiskPrediction
    
    total = Patient.objects.filter(is_active=True, status='admitted').count()
    with_preds = RiskPrediction.objects.filter(is_latest=True).values('patient').distinct().count()
    return total - with_preds
```

---

*Document Version: 1.0*  
*Last Updated: February 2026*  
*Author: System Architect*

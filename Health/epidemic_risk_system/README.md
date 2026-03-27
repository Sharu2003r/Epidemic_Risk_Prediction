# Hospital Epidemic Risk Prediction System

A web-based AI system that predicts epidemic exposure risk for individual patients inside a hospital environment using Machine Learning (Random Forest Algorithm).

## Features

- **Patient Management**: Register, update, and track patient records
- **Ward Management**: Monitor ward occupancy and infection rates
- **ML Risk Prediction**: Random Forest-based risk assessment (Low/Medium/High)
- **Real-time Alerts**: Automatic alerts for high-risk patients
- **Role-based Access**: Admin, Doctor, Infection Control, Nursing Staff
- **Analytics Dashboard**: Comprehensive data visualization
- **Report Generation**: Daily summaries and custom reports

## Technology Stack

- **Backend**: Django 4.x (Python)
- **Frontend**: Bootstrap 5, Chart.js
- **Database**: PostgreSQL (default)
- **ML Library**: Scikit-learn
- **Data Processing**: Pandas, NumPy

## Project Structure

```
epidemic_risk_system/
├── core/                   # Core app (authentication, dashboards)
├── patients/               # Patient management
├── wards/                  # Ward management
├── predictions/            # ML predictions
│   └── ml_model.py        # Random Forest implementation
├── alerts/                 # Alert system
├── reports/                # Report generation
├── templates/              # HTML templates
├── static/                 # CSS, JS files
├── scripts/                # Utility scripts
│   └── generate_synthetic_data.py
└── manage.py
```

## Installation

### 1. Clone or navigate to project directory
```bash
cd "c:\Users\Dell\Documents\SEM 4\Health\epidemic_risk_system"
```

### 2. Create virtual environment
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Database setup
```bash
python manage.py makemigrations core patients wards predictions alerts reports
python manage.py migrate
```

### 5. Load curated operational data (optional but recommended)
```bash
python manage.py load_curated_hospital_data
```

To also export ready-to-use CSV datasets for bulk workflows:
```bash
python manage.py load_curated_hospital_data --export-csv
```

### 6. Run development server
```bash
python manage.py runserver
```

### 7. Access the application
Open browser: http://127.0.0.1:8000

## Default Login Credentials

After loading the curated operational dataset:

| Role | Username | Password |
|------|----------|----------|
| Admin | admin | admin123 |
| Doctor | doctor1 | staff123 |
| Doctor | doctor2 | staff123 |
| Nurse | nurse1 | staff123 |
| Infection Control | ic_officer | staff123 |

## ML Model Details

### Algorithm: Random Forest Classifier

**Features used for prediction:**
- Patient vulnerability score
- Ward infection rate
- Length of hospital stay
- Ward occupancy rate
- Patient age
- Chronic disease status
- Environmental factors

**Risk Categories:**
- **High Risk (>60%)**: Immediate attention required
- **Medium Risk (30-60%)**: Enhanced monitoring
- **Low Risk (<30%)**: Standard care protocols

### Model Training
The model auto-trains with synthetic data on first prediction if no trained model exists. Manual retraining available through the admin interface.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/patients/` | GET | List all patients |
| `/patients/<id>/` | GET | Patient details |
| `/wards/` | GET | List all wards |
| `/predictions/` | GET | List predictions |
| `/predictions/predict-all/` | POST | Run predictions for all patients |
| `/alerts/` | GET | List alerts |
| `/reports/` | GET | List reports |

## User Roles & Permissions

- **Admin**: Full system access, user management, ML model configuration
- **Doctor**: Patient management, view predictions, acknowledge alerts
- **Infection Control**: All data access, report generation, alert management
- **Nursing Staff**: Patient data entry, view assigned ward data

## Screenshots

The system includes:
- Dashboard with risk overview
- Patient registration form
- Ward management interface
- Risk prediction results
- Alert management
- Analytics dashboard

## Configuration

### Database (PostgreSQL - Default)
Edit `settings.py`:
```python
DATABASES = {
    'default': {
      'ENGINE': 'django.db.backends.postgresql',
      'NAME': 'epidemic_risk_db',
      'USER': 'postgres',
      'PASSWORD': 'postgres',
        'HOST': 'localhost',
      'PORT': '5432',
    }
}
```

### ML Model Path
```python
ML_MODEL_PATH = BASE_DIR / 'ml_models' / 'epidemic_risk_model.joblib'
```

## Troubleshooting

### Common Issues

1. **Module not found error**
   ```bash
   pip install -r requirements.txt
   ```

2. **Database migration errors**
   ```bash
   python manage.py makemigrations --empty core
   python manage.py migrate
   ```

3. **Static files not loading**
   ```bash
   python manage.py collectstatic
   ```

## License

This project is developed for educational purposes.

## Contributors

Hospital Epidemic Risk Prediction System - SEM 4 Project

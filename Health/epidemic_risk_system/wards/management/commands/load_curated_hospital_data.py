import csv
from datetime import datetime
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from alerts.models import Alert
from patients.models import Patient
from predictions.ml_model import get_predictor
from predictions.models import RiskPrediction
from wards.epidemic_service import EpidemicDataService
from wards.models import EpidemicData, Ward, WardDailyStats
from wards.weather_service import WeatherService


WARD_DEFINITIONS = [
    {
        'ward_code': 'ER-01',
        'name': 'Emergency Ward',
        'ward_type': 'emergency',
        'floor': 1,
        'building': 'Block A',
        'total_beds': 20,
        'infection_count': 1,
        'suspected_cases': 1,
        'confirmed_cases': 1,
        'recovered_cases': 3,
        'ventilation_level': 'moderate',
        'has_negative_pressure': False,
        'has_hepa_filter': True,
        'staff_count': 18,
        'staff_exposed': 1,
        'new_admissions': 2,
        'discharges': 1,
        'new_infections': 0,
        'recoveries': 1,
    },
    {
        'ward_code': 'GM-01',
        'name': 'General Medicine Ward',
        'ward_type': 'general',
        'floor': 2,
        'building': 'Block B',
        'total_beds': 30,
        'infection_count': 1,
        'suspected_cases': 1,
        'confirmed_cases': 1,
        'recovered_cases': 4,
        'ventilation_level': 'good',
        'has_negative_pressure': False,
        'has_hepa_filter': True,
        'staff_count': 24,
        'staff_exposed': 1,
        'new_admissions': 1,
        'discharges': 0,
        'new_infections': 0,
        'recoveries': 1,
    },
    {
        'ward_code': 'ICU-01',
        'name': 'ICU Adult',
        'ward_type': 'icu',
        'floor': 3,
        'building': 'Critical Care Tower',
        'total_beds': 12,
        'infection_count': 2,
        'suspected_cases': 0,
        'confirmed_cases': 2,
        'recovered_cases': 2,
        'ventilation_level': 'good',
        'has_negative_pressure': True,
        'has_hepa_filter': True,
        'staff_count': 22,
        'staff_exposed': 2,
        'new_admissions': 1,
        'discharges': 0,
        'new_infections': 0,
        'recoveries': 0,
    },
    {
        'ward_code': 'ISO-01',
        'name': 'Isolation Ward',
        'ward_type': 'isolation',
        'floor': 2,
        'building': 'Infectious Disease Wing',
        'total_beds': 10,
        'infection_count': 2,
        'suspected_cases': 1,
        'confirmed_cases': 2,
        'recovered_cases': 5,
        'ventilation_level': 'excellent',
        'has_negative_pressure': True,
        'has_hepa_filter': True,
        'staff_count': 14,
        'staff_exposed': 0,
        'new_admissions': 1,
        'discharges': 0,
        'new_infections': 0,
        'recoveries': 1,
    },
    {
        'ward_code': 'PED-01',
        'name': 'Pediatric Ward',
        'ward_type': 'pediatric',
        'floor': 2,
        'building': 'Children Block',
        'total_beds': 18,
        'infection_count': 0,
        'suspected_cases': 0,
        'confirmed_cases': 0,
        'recovered_cases': 2,
        'ventilation_level': 'good',
        'has_negative_pressure': False,
        'has_hepa_filter': True,
        'staff_count': 16,
        'staff_exposed': 0,
        'new_admissions': 1,
        'discharges': 0,
        'new_infections': 0,
        'recoveries': 0,
    },
    {
        'ward_code': 'SUR-01',
        'name': 'Surgical Recovery Ward',
        'ward_type': 'surgical',
        'floor': 4,
        'building': 'Block C',
        'total_beds': 24,
        'infection_count': 0,
        'suspected_cases': 0,
        'confirmed_cases': 0,
        'recovered_cases': 3,
        'ventilation_level': 'good',
        'has_negative_pressure': False,
        'has_hepa_filter': True,
        'staff_count': 20,
        'staff_exposed': 0,
        'new_admissions': 1,
        'discharges': 1,
        'new_infections': 0,
        'recoveries': 1,
    },
    {
        'ward_code': 'CVD-01',
        'name': 'Respiratory Care Unit',
        'ward_type': 'covid',
        'floor': 3,
        'building': 'Infectious Disease Wing',
        'total_beds': 16,
        'infection_count': 3,
        'suspected_cases': 1,
        'confirmed_cases': 3,
        'recovered_cases': 6,
        'ventilation_level': 'excellent',
        'has_negative_pressure': True,
        'has_hepa_filter': True,
        'staff_count': 19,
        'staff_exposed': 1,
        'new_admissions': 1,
        'discharges': 0,
        'new_infections': 1,
        'recoveries': 1,
    },
]


PATIENT_DEFINITIONS = [
    {
        'patient_id': 'PTCUR0001',
        'first_name': 'Asha',
        'last_name': 'Nair',
        'date_of_birth': '1958-08-14',
        'gender': 'F',
        'blood_group': 'O+',
        'phone': '9876501001',
        'email': 'ptcur0001@hospital.local',
        'address': 'Dadar East, Mumbai',
        'emergency_contact': 'Ravi Nair',
        'emergency_phone': '9876509001',
        'ward_code': 'GM-01',
        'bed_number': 'G12',
        'admission_date': '2026-03-09T08:30:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': False,
        'has_diabetes': True,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': True,
    },
    {
        'patient_id': 'PTCUR0002',
        'first_name': 'Rakesh',
        'last_name': 'Menon',
        'date_of_birth': '1949-01-05',
        'gender': 'M',
        'blood_group': 'A+',
        'phone': '9876501002',
        'email': 'ptcur0002@hospital.local',
        'address': 'Chembur, Mumbai',
        'emergency_contact': 'Neeta Menon',
        'emergency_phone': '9876509002',
        'ward_code': 'ICU-01',
        'bed_number': 'I03',
        'admission_date': '2026-03-05T19:10:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': True,
        'has_diabetes': False,
        'has_immunodeficiency': False,
        'is_smoker': True,
        'previous_hospitalization': True,
    },
    {
        'patient_id': 'PTCUR0003',
        'first_name': 'Meera',
        'last_name': 'Joshi',
        'date_of_birth': '1982-11-22',
        'gender': 'F',
        'blood_group': 'B+',
        'phone': '9876501003',
        'email': 'ptcur0003@hospital.local',
        'address': 'Powai, Mumbai',
        'emergency_contact': 'Anil Joshi',
        'emergency_phone': '9876509003',
        'ward_code': 'ER-01',
        'bed_number': 'E07',
        'admission_date': '2026-03-15T06:45:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': True,
        'has_cardiovascular_condition': False,
        'has_diabetes': False,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': False,
    },
    {
        'patient_id': 'PTCUR0004',
        'first_name': 'Imran',
        'last_name': 'Ali',
        'date_of_birth': '1971-06-17',
        'gender': 'M',
        'blood_group': 'AB+',
        'phone': '9876501004',
        'email': 'ptcur0004@hospital.local',
        'address': 'Byculla, Mumbai',
        'emergency_contact': 'Saira Ali',
        'emergency_phone': '9876509004',
        'ward_code': 'ISO-01',
        'bed_number': 'IS02',
        'admission_date': '2026-03-12T10:20:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': True,
        'has_cardiovascular_condition': False,
        'has_diabetes': False,
        'has_immunodeficiency': True,
        'is_smoker': False,
        'previous_hospitalization': True,
    },
    {
        'patient_id': 'PTCUR0005',
        'first_name': 'Kavya',
        'last_name': 'Rao',
        'date_of_birth': '2019-02-10',
        'gender': 'F',
        'blood_group': 'O-',
        'phone': '9876501005',
        'email': 'ptcur0005@hospital.local',
        'address': 'Mulund West, Mumbai',
        'emergency_contact': 'Sandeep Rao',
        'emergency_phone': '9876509005',
        'ward_code': 'PED-01',
        'bed_number': 'P04',
        'admission_date': '2026-03-14T11:00:00',
        'status': 'admitted',
        'has_chronic_disease': False,
        'has_respiratory_condition': True,
        'has_cardiovascular_condition': False,
        'has_diabetes': False,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': False,
    },
    {
        'patient_id': 'PTCUR0006',
        'first_name': 'Sanjay',
        'last_name': 'Patel',
        'date_of_birth': '1963-10-29',
        'gender': 'M',
        'blood_group': 'B+',
        'phone': '9876501006',
        'email': 'ptcur0006@hospital.local',
        'address': 'Andheri East, Mumbai',
        'emergency_contact': 'Bhavna Patel',
        'emergency_phone': '9876509006',
        'ward_code': 'CVD-01',
        'bed_number': 'C05',
        'admission_date': '2026-03-08T09:40:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': True,
        'has_cardiovascular_condition': False,
        'has_diabetes': True,
        'has_immunodeficiency': False,
        'is_smoker': True,
        'previous_hospitalization': True,
    },
    {
        'patient_id': 'PTCUR0007',
        'first_name': 'Nisha',
        'last_name': 'Verma',
        'date_of_birth': '1993-07-12',
        'gender': 'F',
        'blood_group': 'A-',
        'phone': '9876501007',
        'email': 'ptcur0007@hospital.local',
        'address': 'Ghatkopar East, Mumbai',
        'emergency_contact': 'Pooja Verma',
        'emergency_phone': '9876509007',
        'ward_code': 'SUR-01',
        'bed_number': 'S08',
        'admission_date': '2026-03-13T07:50:00',
        'status': 'admitted',
        'has_chronic_disease': False,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': False,
        'has_diabetes': False,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': True,
    },
    {
        'patient_id': 'PTCUR0008',
        'first_name': 'Farhan',
        'last_name': 'Sheikh',
        'date_of_birth': '2001-04-02',
        'gender': 'M',
        'blood_group': 'O+',
        'phone': '9876501008',
        'email': 'ptcur0008@hospital.local',
        'address': 'Kurla, Mumbai',
        'emergency_contact': 'Sameer Sheikh',
        'emergency_phone': '9876509008',
        'ward_code': 'GM-01',
        'bed_number': 'G15',
        'admission_date': '2026-03-11T12:15:00',
        'status': 'admitted',
        'has_chronic_disease': False,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': False,
        'has_diabetes': False,
        'has_immunodeficiency': False,
        'is_smoker': True,
        'previous_hospitalization': False,
    },
    {
        'patient_id': 'PTCUR0009',
        'first_name': 'Latha',
        'last_name': 'Iyer',
        'date_of_birth': '1956-12-03',
        'gender': 'F',
        'blood_group': 'AB-',
        'phone': '9876501009',
        'email': 'ptcur0009@hospital.local',
        'address': 'Thane West, Mumbai',
        'emergency_contact': 'Vivek Iyer',
        'emergency_phone': '9876509009',
        'ward_code': 'ICU-01',
        'bed_number': 'I06',
        'admission_date': '2026-03-06T04:25:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': True,
        'has_diabetes': True,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': True,
    },
    {
        'patient_id': 'PTCUR0010',
        'first_name': 'Rahul',
        'last_name': 'Das',
        'date_of_birth': '1988-09-28',
        'gender': 'M',
        'blood_group': 'B-',
        'phone': '9876501010',
        'email': 'ptcur0010@hospital.local',
        'address': 'Vashi, Navi Mumbai',
        'emergency_contact': 'Kiran Das',
        'emergency_phone': '9876509010',
        'ward_code': 'CVD-01',
        'bed_number': 'C09',
        'admission_date': '2026-03-10T14:35:00',
        'status': 'admitted',
        'has_chronic_disease': False,
        'has_respiratory_condition': True,
        'has_cardiovascular_condition': False,
        'has_diabetes': False,
        'has_immunodeficiency': False,
        'is_smoker': True,
        'previous_hospitalization': False,
    },
    {
        'patient_id': 'PTCUR0011',
        'first_name': 'Priya',
        'last_name': 'Sen',
        'date_of_birth': '1978-03-03',
        'gender': 'F',
        'blood_group': 'A+',
        'phone': '9876501011',
        'email': 'ptcur0011@hospital.local',
        'address': 'Sion, Mumbai',
        'emergency_contact': 'Arindam Sen',
        'emergency_phone': '9876509011',
        'ward_code': 'ISO-01',
        'bed_number': 'IS05',
        'admission_date': '2026-03-13T16:30:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': False,
        'has_diabetes': False,
        'has_immunodeficiency': True,
        'is_smoker': False,
        'previous_hospitalization': True,
    },
    {
        'patient_id': 'PTCUR0012',
        'first_name': 'Arjun',
        'last_name': 'Kapoor',
        'date_of_birth': '1968-05-25',
        'gender': 'M',
        'blood_group': 'O+',
        'phone': '9876501012',
        'email': 'ptcur0012@hospital.local',
        'address': 'Wadala, Mumbai',
        'emergency_contact': 'Mina Kapoor',
        'emergency_phone': '9876509012',
        'ward_code': 'GM-01',
        'bed_number': 'G18',
        'admission_date': '2026-03-07T13:05:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': True,
        'has_diabetes': True,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': True,
    },
    {
        'patient_id': 'PTCUR0013',
        'first_name': 'Zoya',
        'last_name': 'Khan',
        'date_of_birth': '2017-12-11',
        'gender': 'F',
        'blood_group': 'A+',
        'phone': '9876501013',
        'email': 'ptcur0013@hospital.local',
        'address': 'Bandra East, Mumbai',
        'emergency_contact': 'Sadia Khan',
        'emergency_phone': '9876509013',
        'ward_code': 'PED-01',
        'bed_number': 'P08',
        'admission_date': '2026-03-16T08:10:00',
        'status': 'admitted',
        'has_chronic_disease': False,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': False,
        'has_diabetes': False,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': True,
    },
    {
        'patient_id': 'PTCUR0014',
        'first_name': 'Dev',
        'last_name': 'Malhotra',
        'date_of_birth': '1990-01-19',
        'gender': 'M',
        'blood_group': 'O-',
        'phone': '9876501014',
        'email': 'ptcur0014@hospital.local',
        'address': 'Borivali West, Mumbai',
        'emergency_contact': 'Aarav Malhotra',
        'emergency_phone': '9876509014',
        'ward_code': 'SUR-01',
        'bed_number': 'S10',
        'admission_date': '2026-03-14T15:20:00',
        'status': 'admitted',
        'has_chronic_disease': False,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': False,
        'has_diabetes': False,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': False,
    },
    {
        'patient_id': 'PTCUR0015',
        'first_name': 'Noor',
        'last_name': 'Hassan',
        'date_of_birth': '1985-08-30',
        'gender': 'F',
        'blood_group': 'B+',
        'phone': '9876501015',
        'email': 'ptcur0015@hospital.local',
        'address': 'Mira Road, Mumbai',
        'emergency_contact': 'Faizan Hassan',
        'emergency_phone': '9876509015',
        'ward_code': 'CVD-01',
        'bed_number': 'C11',
        'admission_date': '2026-03-09T18:25:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': True,
        'has_cardiovascular_condition': False,
        'has_diabetes': False,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': True,
    },
    {
        'patient_id': 'PTCUR0016',
        'first_name': 'Anita',
        'last_name': 'Paul',
        'date_of_birth': '1969-04-07',
        'gender': 'F',
        'blood_group': 'A-',
        'phone': '9876501016',
        'email': 'ptcur0016@hospital.local',
        'address': 'Mahim, Mumbai',
        'emergency_contact': 'Joseph Paul',
        'emergency_phone': '9876509016',
        'ward_code': 'ER-01',
        'bed_number': 'E11',
        'admission_date': '2026-03-16T21:00:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': True,
        'has_diabetes': False,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': False,
    },
    {
        'patient_id': 'PTCUR0017',
        'first_name': 'Leena',
        'last_name': 'DSouza',
        'date_of_birth': '1959-09-09',
        'gender': 'F',
        'blood_group': 'AB+',
        'phone': '9876501017',
        'email': 'ptcur0017@hospital.local',
        'address': 'Colaba, Mumbai',
        'emergency_contact': 'Mark DSouza',
        'emergency_phone': '9876509017',
        'ward_code': 'GM-01',
        'bed_number': 'G21',
        'admission_date': '2026-03-10T09:15:00',
        'status': 'admitted',
        'has_chronic_disease': True,
        'has_respiratory_condition': False,
        'has_cardiovascular_condition': False,
        'has_diabetes': True,
        'has_immunodeficiency': False,
        'is_smoker': False,
        'previous_hospitalization': True,
    },
]


class Command(BaseCommand):
    help = 'Load curated ward and patient data, then refresh live epidemic data and predictions.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--country',
            type=str,
            help='Country name for live epidemic data refresh (defaults to settings value).',
        )
        parser.add_argument(
            '--history-days',
            type=int,
            default=21,
            help='Number of historical epidemic days to refresh.',
        )
        parser.add_argument(
            '--skip-epidemic',
            action='store_true',
            help='Skip live epidemic refresh and keep existing epidemic rows.',
        )
        parser.add_argument(
            '--skip-environment',
            action='store_true',
            help='Skip environmental data refresh.',
        )
        parser.add_argument(
            '--export-csv',
            action='store_true',
            help='Export curated patient, ward, and epidemic datasets to CSV files.',
        )
        parser.add_argument(
            '--export-dir',
            type=str,
            default='scripts/data',
            help='Directory for CSV exports when --export-csv is used.',
        )

    def handle(self, *args, **options):
        country = options.get('country')
        history_days = options.get('history_days')
        skip_epidemic = options.get('skip_epidemic')
        skip_environment = options.get('skip_environment')
        export_csv = options.get('export_csv')
        export_dir = options.get('export_dir')

        epidemic_rows_written = 0
        if not skip_epidemic:
            try:
                epidemic_rows_written = EpidemicDataService.refresh_dataset(
                    country=country,
                    history_days=history_days,
                )
                self.stdout.write(self.style.SUCCESS(
                    f'Refreshed live epidemic data ({epidemic_rows_written} historical rows written).'
                ))
            except Exception as exc:
                self.stdout.write(self.style.WARNING(
                    f'Live epidemic refresh failed; existing epidemic data will be used. {exc}'
                ))

        if not skip_environment:
            try:
                env_data, created = WeatherService.fetch_and_save_environmental_data(location='Hospital')
                verb = 'Created' if created else 'Updated'
                self.stdout.write(self.style.SUCCESS(
                    f'{verb} environmental data for {env_data.date}.'
                ))
            except Exception as exc:
                self.stdout.write(self.style.WARNING(
                    f'Environmental refresh failed; existing environmental data will be used. {exc}'
                ))

        with transaction.atomic():
            user = self._get_seed_user()
            wards = self._upsert_wards()
            patients = self._upsert_patients(wards, user)
            self._reset_seed_predictions_and_alerts(patients)
            self._sync_ward_occupancy(wards)
            prediction_counts = self._create_predictions(patients)
            stats_count = self._upsert_daily_stats(wards)

        total_active_patients = Patient.objects.filter(is_active=True).count()
        total_active_wards = Ward.objects.filter(is_active=True).count()
        self.stdout.write(self.style.SUCCESS('Curated hospital dataset loaded successfully.'))
        self.stdout.write(
            f'Wards active: {total_active_wards} | Active patients: {total_active_patients} | '
            f'Predictions created: {prediction_counts} | Ward daily stats updated: {stats_count} | '
            f'Epidemic history rows refreshed: {epidemic_rows_written}'
        )

        if export_csv:
            exported_paths = self._export_curated_csv(Path(export_dir))
            self.stdout.write(self.style.SUCCESS('CSV export completed.'))
            for path in exported_paths:
                self.stdout.write(f' - {path}')

    def _get_seed_user(self):
        user_model = get_user_model()
        return user_model.objects.filter(is_superuser=True).order_by('id').first() or user_model.objects.order_by('id').first()

    def _upsert_wards(self):
        wards = {}

        for ward_definition in WARD_DEFINITIONS:
            defaults = {
                'name': ward_definition['name'],
                'ward_type': ward_definition['ward_type'],
                'floor': ward_definition['floor'],
                'building': ward_definition['building'],
                'total_beds': ward_definition['total_beds'],
                'occupied_beds': 0,
                'infection_count': ward_definition['infection_count'],
                'suspected_cases': ward_definition['suspected_cases'],
                'confirmed_cases': ward_definition['confirmed_cases'],
                'recovered_cases': ward_definition['recovered_cases'],
                'ventilation_level': ward_definition['ventilation_level'],
                'has_negative_pressure': ward_definition['has_negative_pressure'],
                'has_hepa_filter': ward_definition['has_hepa_filter'],
                'staff_count': ward_definition['staff_count'],
                'staff_exposed': ward_definition['staff_exposed'],
                'is_active': True,
            }
            ward, _ = Ward.objects.update_or_create(
                ward_code=ward_definition['ward_code'],
                defaults=defaults,
            )
            wards[ward.ward_code] = ward

        return wards

    def _upsert_patients(self, wards, user):
        patients = []

        for patient_definition in PATIENT_DEFINITIONS:
            admission_date = self._parse_datetime(patient_definition['admission_date'])
            date_of_birth = datetime.strptime(patient_definition['date_of_birth'], '%Y-%m-%d').date()
            ward = wards[patient_definition['ward_code']]

            defaults = {
                'first_name': patient_definition['first_name'],
                'last_name': patient_definition['last_name'],
                'date_of_birth': date_of_birth,
                'gender': patient_definition['gender'],
                'blood_group': patient_definition['blood_group'],
                'phone': patient_definition['phone'],
                'email': patient_definition['email'],
                'address': patient_definition['address'],
                'emergency_contact': patient_definition['emergency_contact'],
                'emergency_phone': patient_definition['emergency_phone'],
                'ward': ward,
                'bed_number': patient_definition['bed_number'],
                'admission_date': admission_date,
                'discharge_date': None,
                'status': patient_definition['status'],
                'has_chronic_disease': patient_definition['has_chronic_disease'],
                'has_respiratory_condition': patient_definition['has_respiratory_condition'],
                'has_cardiovascular_condition': patient_definition['has_cardiovascular_condition'],
                'has_diabetes': patient_definition['has_diabetes'],
                'has_immunodeficiency': patient_definition['has_immunodeficiency'],
                'is_smoker': patient_definition['is_smoker'],
                'previous_hospitalization': patient_definition['previous_hospitalization'],
                'is_active': True,
                'created_by': user,
            }

            patient, _ = Patient.objects.update_or_create(
                patient_id=patient_definition['patient_id'],
                defaults=defaults,
            )
            patients.append(patient)

        return patients

    def _reset_seed_predictions_and_alerts(self, patients):
        patient_ids = [patient.id for patient in patients]
        Alert.objects.filter(patient_id__in=patient_ids).delete()
        RiskPrediction.objects.filter(patient_id__in=patient_ids).delete()

    def _sync_ward_occupancy(self, wards):
        for ward_definition in WARD_DEFINITIONS:
            ward = wards[ward_definition['ward_code']]
            occupancy = Patient.objects.filter(ward=ward, is_active=True).count()
            if occupancy > ward.total_beds:
                raise ValueError(f'Ward {ward.ward_code} has more active patients than beds.')
            ward.occupied_beds = occupancy
            ward.save(update_fields=['occupied_beds', 'last_updated'])

    def _create_predictions(self, seed_patients):
        from predictions.services import create_prediction_for_patient

        created_count = 0
        seeded_ids = {patient.id for patient in seed_patients}
        active_patients = Patient.objects.filter(is_active=True, status='admitted').select_related('ward')

        predictor = get_predictor()
        predictor.load_model()

        for patient in active_patients:
            if patient.id not in seeded_ids and patient.predictions.filter(is_latest=True).exists():
                continue
            prediction = create_prediction_for_patient(patient)
            if prediction:
                created_count += 1

        return created_count

    def _upsert_daily_stats(self, wards):
        today = timezone.localdate()
        total_updated = 0

        for ward_definition in WARD_DEFINITIONS:
            ward = wards[ward_definition['ward_code']]
            active_patients = Patient.objects.filter(ward=ward, is_active=True)
            latest_predictions = RiskPrediction.objects.filter(
                ward=ward,
                patient__is_active=True,
                is_latest=True,
            )

            WardDailyStats.objects.update_or_create(
                ward=ward,
                date=today,
                defaults={
                    'patient_count': active_patients.count(),
                    'new_admissions': ward_definition['new_admissions'],
                    'discharges': ward_definition['discharges'],
                    'new_infections': ward_definition['new_infections'],
                    'total_infections': ward.infection_count,
                    'recoveries': ward_definition['recoveries'],
                    'high_risk_patients': latest_predictions.filter(risk_category='high').count(),
                    'medium_risk_patients': latest_predictions.filter(risk_category='medium').count(),
                    'low_risk_patients': latest_predictions.filter(risk_category='low').count(),
                },
            )
            total_updated += 1

        return total_updated

    def _parse_datetime(self, value):
        parsed = datetime.fromisoformat(value)
        if timezone.is_naive(parsed):
            return timezone.make_aware(parsed, timezone.get_current_timezone())
        return parsed

    def _export_curated_csv(self, export_dir):
        export_dir.mkdir(parents=True, exist_ok=True)
        patient_csv = export_dir / 'curated_patients_bulk_upload.csv'
        ward_csv = export_dir / 'curated_wards_dataset.csv'
        epidemic_csv = export_dir / 'curated_epidemic_dataset.csv'

        self._write_patient_csv(patient_csv)
        self._write_ward_csv(ward_csv)
        self._write_epidemic_csv(epidemic_csv)
        return [str(patient_csv), str(ward_csv), str(epidemic_csv)]

    def _write_patient_csv(self, csv_path):
        fieldnames = [
            'first_name',
            'last_name',
            'date_of_birth',
            'gender',
            'phone',
            'ward',
            'has_chronic_disease',
            'has_respiratory_condition',
            'has_diabetes',
        ]

        ward_name_by_code = {ward['ward_code']: ward['name'] for ward in WARD_DEFINITIONS}

        with csv_path.open('w', newline='', encoding='utf-8') as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
            writer.writeheader()
            for patient in PATIENT_DEFINITIONS:
                writer.writerow({
                    'first_name': patient['first_name'],
                    'last_name': patient['last_name'],
                    'date_of_birth': patient['date_of_birth'],
                    'gender': patient['gender'],
                    'phone': patient['phone'],
                    'ward': ward_name_by_code[patient['ward_code']],
                    'has_chronic_disease': str(patient['has_chronic_disease']).lower(),
                    'has_respiratory_condition': str(patient['has_respiratory_condition']).lower(),
                    'has_diabetes': str(patient['has_diabetes']).lower(),
                })

    def _write_ward_csv(self, csv_path):
        fieldnames = [
            'ward_code',
            'name',
            'ward_type',
            'floor',
            'building',
            'total_beds',
            'infection_count',
            'suspected_cases',
            'confirmed_cases',
            'recovered_cases',
            'ventilation_level',
            'has_negative_pressure',
            'has_hepa_filter',
            'staff_count',
            'staff_exposed',
        ]

        with csv_path.open('w', newline='', encoding='utf-8') as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
            writer.writeheader()
            for ward in WARD_DEFINITIONS:
                writer.writerow({
                    'ward_code': ward['ward_code'],
                    'name': ward['name'],
                    'ward_type': ward['ward_type'],
                    'floor': ward['floor'],
                    'building': ward['building'],
                    'total_beds': ward['total_beds'],
                    'infection_count': ward['infection_count'],
                    'suspected_cases': ward['suspected_cases'],
                    'confirmed_cases': ward['confirmed_cases'],
                    'recovered_cases': ward['recovered_cases'],
                    'ventilation_level': ward['ventilation_level'],
                    'has_negative_pressure': str(ward['has_negative_pressure']).lower(),
                    'has_hepa_filter': str(ward['has_hepa_filter']).lower(),
                    'staff_count': ward['staff_count'],
                    'staff_exposed': ward['staff_exposed'],
                })

    def _write_epidemic_csv(self, csv_path):
        fieldnames = [
            'date',
            'region',
            'disease_name',
            'daily_cases',
            'total_cases',
            'daily_deaths',
            'total_deaths',
            'daily_recovered',
            'total_recovered',
            'positivity_rate',
            'reproduction_rate',
            'source',
        ]

        epidemic_rows = EpidemicData.objects.order_by('-date').values(*fieldnames)[:30]

        with csv_path.open('w', newline='', encoding='utf-8') as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
            writer.writeheader()
            for row in epidemic_rows:
                writer.writerow(row)
"""
Test Cases for Wards Module
============================
Tests for Ward, EpidemicData, EnvironmentalData models
"""

from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse
from datetime import date, timedelta
from .models import Ward, EpidemicData, EnvironmentalData, WardDailyStats


class WardModelTests(TestCase):
    """Test cases for Ward model - 8 tests"""
    
    def setUp(self):
        """Set up test data"""
        self.ward = Ward.objects.create(
            name="Test ICU",
            ward_code="ICU-001",
            ward_type="icu",
            total_beds=10,
            occupied_beds=5,
            infection_count=1,
            ventilation_level="good"
        )
    
    # TC-W01: Test ward creation
    def test_ward_creation(self):
        """TC-W01: Test if ward is created successfully"""
        self.assertEqual(self.ward.name, "Test ICU")
        self.assertEqual(self.ward.ward_code, "ICU-001")
        self.assertTrue(self.ward.is_active)
    
    # TC-W02: Test occupancy rate calculation
    def test_occupancy_rate_calculation(self):
        """TC-W02: Test occupancy rate = (occupied/total) * 100"""
        # 5 occupied / 10 total = 50%
        self.assertEqual(self.ward.occupancy_rate, 50.0)
    
    # TC-W03: Test occupancy rate with zero beds
    def test_occupancy_rate_zero_beds(self):
        """TC-W03: Test occupancy rate when total beds is 0"""
        ward = Ward.objects.create(name="Empty", ward_code="E001", total_beds=0)
        self.assertEqual(ward.occupancy_rate, 0)
    
    # TC-W04: Test infection rate calculation
    def test_infection_rate_calculation(self):
        """TC-W04: Test infection rate = (infections/occupied) * 100"""
        # 1 infection / 5 occupied = 20%
        self.assertEqual(self.ward.infection_rate, 20.0)
    
    # TC-W05: Test infection rate with zero occupied
    def test_infection_rate_zero_occupied(self):
        """TC-W05: Test infection rate when no beds occupied"""
        ward = Ward.objects.create(name="Empty", ward_code="E002", occupied_beds=0)
        self.assertEqual(ward.infection_rate, 0)
    
    # TC-W06: Test risk score calculation
    def test_risk_score_calculation(self):
        """TC-W06: Test combined risk score calculation"""
        # Expected:
        # Infection rate 20% (>15%) -> +0.25
        # Occupancy 50% (<75%) -> +0.0
        # Ventilation 'good' -> +0.05
        # Ward type 'icu' -> +0.15
        # Total = 0.45
        self.assertAlmostEqual(self.ward.risk_score, 0.45, places=2)
    
    # TC-W07: Test ventilation score mapping
    def test_ventilation_score(self):
        """TC-W07: Test ventilation level to numeric score"""
        self.assertEqual(self.ward.get_ventilation_score(), 0.75)  # 'good'
        
        ward_poor = Ward.objects.create(
            name="Poor Vent", ward_code="PV001", 
            ventilation_level="poor"
        )
        self.assertEqual(ward_poor.get_ventilation_score(), 0.25)
    
    # TC-W08: Test risk score capped at 1.0
    def test_risk_score_max_cap(self):
        """TC-W08: Test that risk score never exceeds 1.0"""
        high_risk_ward = Ward.objects.create(
            name="High Risk",
            ward_code="HR001",
            ward_type="covid",
            total_beds=10,
            occupied_beds=10,
            infection_count=5,
            ventilation_level="poor"
        )
        self.assertLessEqual(high_risk_ward.risk_score, 1.0)


class EpidemicDataTests(TestCase):
    """Test cases for EpidemicData model - 5 tests"""
    
    # TC-E01: Test epidemic data creation
    def test_epidemic_data_creation(self):
        """TC-E01: Test epidemic data record creation"""
        epidemic = EpidemicData.objects.create(
            date=date.today(),
            disease_name="COVID-19",
            daily_cases=500,
            reproduction_rate=1.5
        )
        self.assertEqual(epidemic.disease_name, "COVID-19")
    
    # TC-E02: Test high severity level
    def test_severity_high(self):
        """TC-E02: Test high severity when R0 > 2.0"""
        epidemic = EpidemicData(
            date=date.today(),
            daily_cases=1200,
            reproduction_rate=2.5
        )
        self.assertEqual(epidemic.severity_level, 'high')
    
    # TC-E03: Test medium severity level
    def test_severity_medium(self):
        """TC-E03: Test medium severity when R0 between 1.5-2.0"""
        epidemic = EpidemicData(
            date=date.today(),
            daily_cases=150,
            reproduction_rate=1.6
        )
        self.assertEqual(epidemic.severity_level, 'medium')
    
    # TC-E04: Test low severity level
    def test_severity_low(self):
        """TC-E04: Test low severity when R0 < 1.5"""
        epidemic = EpidemicData(
            date=date.today(),
            daily_cases=50,
            reproduction_rate=0.8
        )
        self.assertEqual(epidemic.severity_level, 'low')
    
    # TC-E05: Test unique constraint
    def test_unique_together_constraint(self):
        """TC-E05: Test date-region-disease uniqueness"""
        EpidemicData.objects.create(
            date=date.today(),
            region="Local",
            disease_name="Flu"
        )
        # Should raise IntegrityError for duplicate
        with self.assertRaises(Exception):
            EpidemicData.objects.create(
                date=date.today(),
                region="Local",
                disease_name="Flu"
            )


class EnvironmentalDataTests(TestCase):
    """Test cases for EnvironmentalData model - 6 tests"""
    
    # TC-EN01: Test environmental data creation
    def test_environmental_data_creation(self):
        """TC-EN01: Test environmental data record creation"""
        env = EnvironmentalData.objects.create(
            date=date.today(),
            temperature=25.0,
            humidity=60.0,
            season="summer"
        )
        self.assertEqual(env.season, "summer")
    
    # TC-EN02: Test cold weather risk
    def test_cold_weather_risk(self):
        """TC-EN02: Test high risk factor for cold temperature"""
        env = EnvironmentalData(
            date=date.today(),
            temperature=5.0,  # Cold
            humidity=50.0,
            season="winter"
        )
        # Cold (<10) -> 0.2, Winter -> 0.15 = 0.35
        self.assertGreaterEqual(env.environmental_risk_factor, 0.35)
    
    # TC-EN03: Test humidity extremes
    def test_humidity_extremes_risk(self):
        """TC-EN03: Test risk factor for extreme humidity"""
        env_high = EnvironmentalData(
            date=date.today(),
            temperature=25.0,
            humidity=90.0,  # High humidity
            season="monsoon"
        )
        # Humidity >80 -> 0.15, Monsoon -> 0.15 = 0.30
        self.assertGreaterEqual(env_high.environmental_risk_factor, 0.30)
    
    # TC-EN04: Test poor air quality
    def test_poor_air_quality_risk(self):
        """TC-EN04: Test risk factor for poor AQI"""
        env = EnvironmentalData(
            date=date.today(),
            temperature=25.0,
            humidity=50.0,
            air_quality_index=200,
            season="summer"
        )
        # AQI >150 -> 0.2
        self.assertGreaterEqual(env.environmental_risk_factor, 0.2)
    
    # TC-EN05: Test risk factor cap
    def test_environmental_risk_cap(self):
        """TC-EN05: Test risk factor capped at 1.0"""
        env = EnvironmentalData(
            date=date.today(),
            temperature=5.0,
            humidity=90.0,
            air_quality_index=300,
            season="winter"
        )
        self.assertLessEqual(env.environmental_risk_factor, 1.0)
    
    def test_ideal_conditions_low_risk(self):
        """TC-EN06: Test low risk for ideal conditions"""
        env = EnvironmentalData(
            date=date.today(),
            temperature=22.0,
            humidity=50.0,
            air_quality_index=30,
            season="spring"
        )
        self.assertEqual(env.environmental_risk_factor, 0.0)


class EpidemicDataViewTests(TestCase):
    """Views should not fabricate epidemic rows when the database is empty."""

    def setUp(self):
        self.user = User.objects.create_user(username='wardviewer', password='testpass123')

    def test_epidemic_data_list_shows_empty_state_without_demo_rows(self):
        self.client.login(username='wardviewer', password='testpass123')
        response = self.client.get(reverse('epidemic_data_list'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['epidemic_data'], [])


class WardDailyStatsTests(TestCase):
    """Test cases for WardDailyStats model - 2 tests"""
    
    def setUp(self):
        self.ward = Ward.objects.create(name="Gen", ward_code="G001")
    
    # TC-WS01: Test daily stats creation
    def test_daily_stats_creation(self):
        """TC-WS01: Test daily statistics record creation"""
        stats = WardDailyStats.objects.create(
            ward=self.ward,
            date=date.today(),
            patient_count=15,
            high_risk_patients=3
        )
        self.assertEqual(stats.high_risk_patients, 3)
    
    # TC-WS02: Test ward relationship
    def test_ward_relationship(self):
        """TC-WS02: Test foreign key relationship to ward"""
        stats = WardDailyStats.objects.create(
            ward=self.ward,
            date=date.today()
        )
        self.assertEqual(stats.ward.name, "Gen")

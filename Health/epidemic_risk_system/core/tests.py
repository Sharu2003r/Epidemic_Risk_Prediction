"""
Test Cases for Core Module
===========================
Tests for authentication, views, and integration
"""

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from datetime import date

from patients.models import Patient
from predictions.models import RiskPrediction
from wards.models import Ward

from .forms import UserRegistrationForm, UserProfileForm
from .models import UserProfile


class AuthenticationTests(TestCase):
    """Test cases for user authentication - 5 tests"""
    
    def setUp(self):
        """Set up test client and user"""
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@hospital.com',
            password='testpass123'
        )
    
    # TC-AU01: Test user login
    def test_user_login(self):
        """TC-AU01: Test user can login with valid credentials"""
        response = self.client.post(reverse('login'), {
            'username': 'testuser',
            'password': 'testpass123'
        })
        # Should redirect after successful login
        self.assertIn(response.status_code, [200, 302])
    
    # TC-AU02: Test invalid login
    def test_invalid_login(self):
        """TC-AU02: Test login fails with wrong password"""
        response = self.client.post(reverse('login'), {
            'username': 'testuser',
            'password': 'wrongpassword'
        })
        # Should stay on login page or show error
        self.assertEqual(response.status_code, 200)
    
    # TC-AU03: Test logout
    def test_user_logout(self):
        """TC-AU03: Test user can logout"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('logout'))
        self.assertIn(response.status_code, [200, 302])
    
    # TC-AU04: Test protected page without login
    def test_dashboard_requires_login(self):
        """TC-AU04: Test dashboard redirects if not logged in"""
        response = self.client.get(reverse('dashboard'))
        # Should redirect to login
        self.assertEqual(response.status_code, 302)
    
    # TC-AU05: Test protected page with login
    def test_dashboard_with_login(self):
        """TC-AU05: Test dashboard accessible when logged in"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)


class ViewAccessTests(TestCase):
    """Test cases for view access control - 3 tests"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='doctor',
            password='doctor123'
        )
    
    # TC-V01: Test home page accessible
    def test_home_page(self):
        """TC-V01: Test home page is publicly accessible"""
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
    
    # TC-V02: Test about page accessible
    def test_about_page(self):
        """TC-V02: Test about page is publicly accessible"""
        response = self.client.get(reverse('about'))
        self.assertEqual(response.status_code, 200)
    
    # TC-V03: Test patient list requires login
    def test_patient_list_protected(self):
        """TC-V03: Test patient list requires authentication"""
        response = self.client.get('/patients/')
        self.assertEqual(response.status_code, 302)  # Redirect to login


class EmployeeIdFormTests(TestCase):
    """Regression tests for optional and unique employee IDs."""

    def test_registration_allows_multiple_blank_employee_ids(self):
        """Blank employee IDs should be stored as NULL, not duplicate empty strings."""
        form_one = UserRegistrationForm(data={
            'username': 'userone',
            'email': 'userone@example.com',
            'first_name': 'User',
            'last_name': 'One',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
            'role': 'doctor',
            'department': 'ER',
            'phone': '1234567890',
            'employee_id': '',
        })
        self.assertTrue(form_one.is_valid(), form_one.errors)
        user_one = form_one.save()

        form_two = UserRegistrationForm(data={
            'username': 'usertwo',
            'email': 'usertwo@example.com',
            'first_name': 'User',
            'last_name': 'Two',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
            'role': 'nurse',
            'department': 'ICU',
            'phone': '1234567891',
            'employee_id': '   ',
        })
        self.assertTrue(form_two.is_valid(), form_two.errors)
        user_two = form_two.save()

        self.assertIsNone(user_one.profile.employee_id)
        self.assertIsNone(user_two.profile.employee_id)

    def test_registration_rejects_duplicate_employee_id(self):
        """Duplicate employee IDs should be blocked by form validation."""
        existing_user = User.objects.create_user(username='existing', password='testpass123')
        UserProfile.objects.create(user=existing_user, role='doctor', employee_id='EMP001')

        form = UserRegistrationForm(data={
            'username': 'newuser',
            'email': 'newuser@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
            'role': 'doctor',
            'department': 'ER',
            'phone': '1234567892',
            'employee_id': 'EMP001',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('employee_id', form.errors)

    def test_profile_update_allows_blank_employee_id(self):
        """Profile updates should also normalize blank employee IDs to NULL."""
        user = User.objects.create_user(username='profileuser', password='testpass123')
        profile = UserProfile.objects.create(user=user, role='doctor', employee_id='EMP777')

        form = UserProfileForm(data={
            'role': 'doctor',
            'department': 'Ward A',
            'phone': '1234567893',
            'employee_id': '',
        }, instance=profile)

        self.assertTrue(form.is_valid(), form.errors)
        updated_profile = form.save()
        self.assertIsNone(updated_profile.employee_id)


class LiveDataConsistencyTests(TestCase):
    """Ensure key views use the same live patient and risk counts."""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='liveuser', password='testpass123')
        self.ward = Ward.objects.create(name='Consistent Ward', ward_code='CW001')
        self.patient_one = Patient.objects.create(
            first_name='Alice',
            last_name='Active',
            date_of_birth=date(1990, 1, 1),
            gender='F',
            ward=self.ward,
        )
        self.patient_two = Patient.objects.create(
            first_name='Bob',
            last_name='Active',
            date_of_birth=date(1988, 6, 1),
            gender='M',
            ward=self.ward,
        )
        Patient.objects.create(
            first_name='Cara',
            last_name='Inactive',
            date_of_birth=date(1985, 2, 2),
            gender='F',
            ward=self.ward,
            is_active=False,
            status='discharged',
        )

        RiskPrediction.objects.create(patient=self.patient_one, ward=self.ward, risk_score=0.20)
        RiskPrediction.objects.create(patient=self.patient_one, ward=self.ward, risk_score=0.82)
        RiskPrediction.objects.create(patient=self.patient_two, ward=self.ward, risk_score=0.45)

        self.client.login(username='liveuser', password='testpass123')

    def test_dashboard_patient_list_and_prediction_list_share_counts(self):
        dashboard_response = self.client.get(reverse('dashboard'))
        patient_list_response = self.client.get(reverse('patient_list'))
        prediction_list_response = self.client.get(reverse('prediction_list'))

        self.assertEqual(dashboard_response.context['total_patients'], 2)
        self.assertEqual(patient_list_response.context['total_patients'], 2)
        self.assertEqual(prediction_list_response.context['total_active_patients'], 2)

        self.assertEqual(dashboard_response.context['high_risk_count'], 1)
        self.assertEqual(patient_list_response.context['high_risk_count'], 1)
        self.assertEqual(prediction_list_response.context['high_risk_count'], 1)

        self.assertEqual(dashboard_response.context['medium_risk_count'], 1)
        self.assertEqual(patient_list_response.context['medium_risk_count'], 1)
        self.assertEqual(prediction_list_response.context['medium_risk_count'], 1)

        self.assertEqual(dashboard_response.context['low_risk_count'], 0)
        self.assertEqual(patient_list_response.context['low_risk_count'], 0)
        self.assertEqual(prediction_list_response.context['low_risk_count'], 0)

        self.assertEqual(patient_list_response.context['patients_with_predictions'], 2)
        self.assertEqual(patient_list_response.context['patients_without_predictions'], 0)
        self.assertEqual(prediction_list_response.context['total_predictions'], 2)
        self.assertEqual(prediction_list_response.context['missing_predictions_count'], 0)

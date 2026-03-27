"""
Test Cases for Alerts Module
=============================
Tests for Alert and Notification models
"""

from django.test import TestCase
from django.contrib.auth.models import User
from datetime import date
from django.utils import timezone
from wards.models import Ward
from patients.models import Patient
from predictions.models import RiskPrediction
from .models import Alert, Notification


class AlertModelTests(TestCase):
    """Test cases for Alert model - 10 tests"""
    
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testdoctor',
            password='test123'
        )
        self.ward = Ward.objects.create(name="ICU", ward_code="ICU001")
        self.patient = Patient.objects.create(
            first_name="Alert",
            last_name="Test",
            date_of_birth=date(1970, 5, 15),
            gender="M",
            ward=self.ward
        )
        self.alert = Alert.objects.create(
            patient=self.patient,
            ward=self.ward,
            alert_type='critical',
            priority=4,
            title="High Risk Patient",
            message="Patient requires immediate attention"
        )
    
    # TC-A01: Test alert creation
    def test_alert_creation(self):
        """TC-A01: Test alert record creation"""
        self.assertEqual(self.alert.title, "High Risk Patient")
        self.assertEqual(self.alert.alert_type, 'critical')
    
    # TC-A02: Test default status values
    def test_default_status(self):
        """TC-A02: Test alerts are unread/unresolved by default"""
        self.assertFalse(self.alert.is_read)
        self.assertFalse(self.alert.is_resolved)
        self.assertFalse(self.alert.is_acknowledged)
    
    # TC-A03: Test mark as read
    def test_mark_as_read(self):
        """TC-A03: Test mark_as_read() method"""
        self.alert.mark_as_read()
        self.assertTrue(self.alert.is_read)
    
    # TC-A04: Test acknowledge alert
    def test_acknowledge_alert(self):
        """TC-A04: Test acknowledge() method with user"""
        self.alert.acknowledge(self.user)
        self.assertTrue(self.alert.is_acknowledged)
        self.assertEqual(self.alert.acknowledged_by, self.user)
        self.assertIsNotNone(self.alert.acknowledged_at)
    
    # TC-A05: Test resolve alert
    def test_resolve_alert(self):
        """TC-A05: Test resolve() method with notes"""
        self.alert.resolve(self.user, notes="Issue addressed")
        self.assertTrue(self.alert.is_resolved)
        self.assertEqual(self.alert.resolved_by, self.user)
        self.assertEqual(self.alert.resolution_notes, "Issue addressed")
    
    # TC-A06: Test CSS class property
    def test_css_class_critical(self):
        """TC-A06: Test Bootstrap CSS class for critical"""
        self.assertEqual(self.alert.css_class, 'danger')
    
    # TC-A07: Test CSS class for warning
    def test_css_class_warning(self):
        """TC-A07: Test Bootstrap CSS class for warning"""
        warning_alert = Alert.objects.create(
            title="Warning",
            message="Test",
            alert_type='warning'
        )
        self.assertEqual(warning_alert.css_class, 'warning')
    
    # TC-A08: Test icon property
    def test_icon_critical(self):
        """TC-A08: Test icon class for critical alert"""
        self.assertIn('exclamation-triangle', self.alert.icon)
    
    # TC-A09: Test patient relationship
    def test_patient_alert_relationship(self):
        """TC-A09: Test patient can access their alerts"""
        self.assertEqual(self.patient.alerts.count(), 1)
    
    # TC-A10: Test priority levels
    def test_priority_levels(self):
        """TC-A10: Test all priority levels are valid"""
        for priority in [1, 2, 3, 4]:
            alert = Alert.objects.create(
                title=f"Priority {priority}",
                message="Test",
                priority=priority
            )
            self.assertEqual(alert.priority, priority)


class NotificationTests(TestCase):
    """Test cases for Notification model - 3 tests"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='test123'
        )
    
    # TC-N01: Test notification creation
    def test_notification_creation(self):
        """TC-N01: Test notification record creation"""
        notification = Notification.objects.create(
            user=self.user,
            title="New Alert",
            message="You have a new critical alert"
        )
        self.assertEqual(notification.title, "New Alert")
    
    # TC-N02: Test notification default unread
    def test_notification_default_unread(self):
        """TC-N02: Test notifications are unread by default"""
        notification = Notification.objects.create(
            user=self.user,
            title="Test",
            message="Test message"
        )
        self.assertFalse(notification.is_read)
    
    # TC-N03: Test user notification relationship
    def test_user_notifications(self):
        """TC-N03: Test user can access their notifications"""
        Notification.objects.create(user=self.user, title="N1", message="M1")
        Notification.objects.create(user=self.user, title="N2", message="M2")
        self.assertEqual(self.user.notifications.count(), 2)

from django.db import models
from django.utils import timezone


class Alert(models.Model):
    """Alert model for epidemic risk notifications"""
    
    ALERT_TYPE_CHOICES = [
        ('critical', 'Critical Alert'),
        ('warning', 'Warning'),
        ('info', 'Information'),
    ]
    
    PRIORITY_CHOICES = [
        (1, 'Low'),
        (2, 'Medium'),
        (3, 'High'),
        (4, 'Critical'),
    ]
    
    # Related objects
    patient = models.ForeignKey('patients.Patient', on_delete=models.CASCADE, 
                               related_name='alerts', null=True, blank=True)
    prediction = models.ForeignKey('predictions.RiskPrediction', on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name='alerts')
    ward = models.ForeignKey('wards.Ward', on_delete=models.SET_NULL,
                            null=True, blank=True, related_name='alerts')
    
    # Alert details
    alert_type = models.CharField(max_length=10, choices=ALERT_TYPE_CHOICES, default='warning')
    priority = models.PositiveSmallIntegerField(choices=PRIORITY_CHOICES, default=2)
    title = models.CharField(max_length=200)
    message = models.TextField()
    recommendation = models.TextField(blank=True)
    
    # Status tracking
    is_read = models.BooleanField(default=False)
    is_resolved = models.BooleanField(default=False)
    is_acknowledged = models.BooleanField(default=False)
    
    # User tracking
    created_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL, 
                                   null=True, related_name='alerts_created')
    acknowledged_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL,
                                        null=True, blank=True, related_name='alerts_acknowledged')
    resolved_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='alerts_resolved')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Resolution notes
    resolution_notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Alert'
        verbose_name_plural = 'Alerts'
    
    def __str__(self):
        return f"{self.get_alert_type_display()}: {self.title}"
    
    def mark_as_read(self):
        self.is_read = True
        self.save()
    
    def acknowledge(self, user):
        self.is_acknowledged = True
        self.acknowledged_by = user
        self.acknowledged_at = timezone.now()
        self.save()
    
    def resolve(self, user, notes=''):
        self.is_resolved = True
        self.resolved_by = user
        self.resolved_at = timezone.now()
        self.resolution_notes = notes
        self.save()
    
    @property
    def css_class(self):
        """Get Bootstrap CSS class for alert type"""
        classes = {
            'critical': 'danger',
            'warning': 'warning',
            'info': 'info'
        }
        return classes.get(self.alert_type, 'secondary')
    
    @property
    def icon(self):
        """Get icon class for alert type"""
        icons = {
            'critical': 'bi-exclamation-triangle-fill',
            'warning': 'bi-exclamation-circle-fill',
            'info': 'bi-info-circle-fill'
        }
        return icons.get(self.alert_type, 'bi-bell-fill')

    @property
    def status(self):
        """Derived status used by templates."""
        if self.is_resolved:
            return 'resolved'
        if self.is_acknowledged:
            return 'acknowledged'
        return 'active'

    def get_status_display(self):
        """Human-readable status label."""
        status_map = {
            'active': 'Active',
            'acknowledged': 'Acknowledged',
            'resolved': 'Resolved',
        }
        return status_map.get(self.status, 'Active')
    
    @classmethod
    def create_or_update_for_prediction(cls, patient, prediction, ward=None):
        """
        Create or update alert for a prediction with deduplication.
        Only creates new alert if no unresolved alert exists for same patient + risk category.
        Returns tuple: (alert, created)
        """
        risk_category = prediction.risk_category
        
        # Low risk doesn't generate alerts
        if risk_category == 'low':
            return None, False
        
        alert_type = 'critical' if risk_category == 'high' else 'warning'
        priority = 4 if risk_category == 'high' else 3
        
        # Check for existing unresolved alert for same patient and alert type
        existing_alert = cls.objects.filter(
            patient=patient,
            alert_type=alert_type,
            is_resolved=False
        ).first()
        
        if existing_alert:
            # Update existing alert with new prediction reference
            existing_alert.prediction = prediction
            existing_alert.ward = ward or patient.ward
            existing_alert.message = (
                f'Patient {patient.full_name} has been identified as {risk_category} risk '
                f'with a risk score of {prediction.risk_percentage}%. (Updated)'
            )
            existing_alert.recommendation = prediction.recommendation
            existing_alert.is_read = False  # Mark unread since it's updated
            existing_alert.save()
            return existing_alert, False
        
        # Create new alert
        new_alert = cls.objects.create(
            patient=patient,
            prediction=prediction,
            ward=ward or patient.ward,
            alert_type=alert_type,
            priority=priority,
            title=f'{"High" if risk_category == "high" else "Medium"} Risk Alert',
            message=(
                f'Patient {patient.full_name} has been identified as {risk_category} risk '
                f'with a risk score of {prediction.risk_percentage}%.'
            ),
            recommendation=prediction.recommendation
        )
        return new_alert, True
    
    @classmethod
    def auto_resolve_for_patient(cls, patient):
        """
        Auto-resolve alerts when patient risk drops to low.
        Called when a new low-risk prediction is made.
        """
        unresolved = cls.objects.filter(
            patient=patient,
            is_resolved=False
        )
        count = unresolved.update(
            is_resolved=True,
            resolved_at=timezone.now(),
            resolution_notes='Auto-resolved: Patient risk level has decreased to low.'
        )
        return count


class Notification(models.Model):
    """User notifications for dashboard"""
    
    user = models.ForeignKey('auth.User', on_delete=models.CASCADE, related_name='notifications')
    alert = models.ForeignKey(Alert, on_delete=models.CASCADE, null=True, blank=True)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username}: {self.title}"

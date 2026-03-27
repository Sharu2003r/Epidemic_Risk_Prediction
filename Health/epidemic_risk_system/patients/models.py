from django.db import models
from django.utils import timezone
import uuid


class Patient(models.Model):
    """Patient model for storing patient information"""
    
    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    ]
    
    BLOOD_GROUP_CHOICES = [
        ('A+', 'A Positive'),
        ('A-', 'A Negative'),
        ('B+', 'B Positive'),
        ('B-', 'B Negative'),
        ('AB+', 'AB Positive'),
        ('AB-', 'AB Negative'),
        ('O+', 'O Positive'),
        ('O-', 'O Negative'),
    ]
    
    STATUS_CHOICES = [
        ('admitted', 'Admitted'),
        ('discharged', 'Discharged'),
        ('transferred', 'Transferred'),
        ('critical', 'Critical'),
    ]
    
    # Basic Information
    patient_id = models.CharField(max_length=20, unique=True, editable=False)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUP_CHOICES, blank=True)
    
    # Contact Information
    phone = models.CharField(max_length=15, blank=True)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    emergency_contact = models.CharField(max_length=100, blank=True)
    emergency_phone = models.CharField(max_length=15, blank=True)
    
    # Hospital Information
    ward = models.ForeignKey('wards.Ward', on_delete=models.SET_NULL, null=True, related_name='patients')
    bed_number = models.CharField(max_length=10, blank=True)
    admission_date = models.DateTimeField(default=timezone.now)
    discharge_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='admitted')
    
    # Vulnerability Factors (for ML prediction)
    age = models.PositiveIntegerField(default=0)  # Calculated from DOB
    has_chronic_disease = models.BooleanField(default=False)
    has_respiratory_condition = models.BooleanField(default=False)
    has_cardiovascular_condition = models.BooleanField(default=False)
    has_diabetes = models.BooleanField(default=False)
    has_immunodeficiency = models.BooleanField(default=False)
    is_smoker = models.BooleanField(default=False)
    previous_hospitalization = models.BooleanField(default=False)
    
    # Vulnerability Score (calculated)
    vulnerability_score = models.FloatField(default=0.0)
    
    # System Fields
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, related_name='patients_created')
    
    class Meta:
        ordering = ['-admission_date']
        verbose_name = 'Patient'
        verbose_name_plural = 'Patients'
    
    def __str__(self):
        return f"{self.patient_id} - {self.first_name} {self.last_name}"
    
    def save(self, *args, **kwargs):
        if not self.patient_id:
            self.patient_id = self.generate_patient_id()
        self.age = self.calculate_age()
        self.vulnerability_score = self.calculate_vulnerability_score()
        super().save(*args, **kwargs)
    
    def generate_patient_id(self):
        """Generate unique patient ID"""
        return f"PT{timezone.now().strftime('%Y%m%d')}{uuid.uuid4().hex[:6].upper()}"
    
    def calculate_age(self):
        """Calculate age from date of birth"""
        today = timezone.now().date()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )
    
    def calculate_vulnerability_score(self):
        """Calculate vulnerability score based on patient factors"""
        score = 0.0
        
        # Age factor (elderly patients more vulnerable)
        if self.age >= 65:
            score += 0.25
        elif self.age >= 50:
            score += 0.15
        elif self.age < 5:
            score += 0.20
        
        # Chronic conditions
        if self.has_chronic_disease:
            score += 0.15
        if self.has_respiratory_condition:
            score += 0.15
        if self.has_cardiovascular_condition:
            score += 0.10
        if self.has_diabetes:
            score += 0.10
        if self.has_immunodeficiency:
            score += 0.20
        if self.is_smoker:
            score += 0.05
        if self.previous_hospitalization:
            score += 0.05
        
        return min(score, 1.0)  # Cap at 1.0
    
    def get_length_of_stay(self):
        """Calculate length of stay in days"""
        end_date = self.discharge_date or timezone.now()
        return (end_date - self.admission_date).days
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def risk_level(self):
        """Get current risk level from latest prediction"""
        latest_prediction = self.predictions.order_by('-prediction_date').first()
        if latest_prediction:
            return latest_prediction.risk_category
        return 'unknown'


class PatientHistory(models.Model):
    """Track patient ward transfers and status changes"""
    
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='history')
    previous_ward = models.ForeignKey('wards.Ward', on_delete=models.SET_NULL, null=True, related_name='patient_transfers_out')
    new_ward = models.ForeignKey('wards.Ward', on_delete=models.SET_NULL, null=True, related_name='patient_transfers_in')
    previous_status = models.CharField(max_length=15)
    new_status = models.CharField(max_length=15)
    notes = models.TextField(blank=True)
    changed_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True)
    changed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-changed_at']
        verbose_name = 'Patient History'
        verbose_name_plural = 'Patient Histories'
    
    def __str__(self):
        return f"{self.patient.patient_id} - {self.changed_at}"

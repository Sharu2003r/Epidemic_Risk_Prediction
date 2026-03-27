from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    """Extended user profile with role-based access"""
    
    ROLE_CHOICES = [
        ('admin', 'Hospital Administrator'),
        ('doctor', 'Doctor'),
        ('infection_control', 'Infection Control Team'),
        ('nurse', 'Nursing Staff'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='doctor')
    department = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    employee_id = models.CharField(max_length=20, unique=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
    
    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"
    
    def is_admin(self):
        return self.role == 'admin'
    
    def is_doctor(self):
        return self.role == 'doctor'
    
    def is_infection_control(self):
        return self.role == 'infection_control'

    def is_nurse(self):
        return self.role == 'nurse'


class SystemLog(models.Model):
    """System activity logging"""
    
    ACTION_CHOICES = [
        ('login', 'User Login'),
        ('logout', 'User Logout'),
        ('patient_add', 'Patient Added'),
        ('patient_update', 'Patient Updated'),
        ('prediction', 'Risk Prediction'),
        ('alert', 'Alert Generated'),
        ('data_upload', 'Data Uploaded'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    description = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'System Log'
        verbose_name_plural = 'System Logs'
    
    def __str__(self):
        return f"{self.user} - {self.action} - {self.timestamp}"


@receiver(post_save, sender=User)
def ensure_user_profile(sender, instance, created, **kwargs):
    if created:
        default_role = 'admin' if instance.is_superuser else 'nurse'
        UserProfile.objects.get_or_create(
            user=instance,
            defaults={'role': default_role},
        )

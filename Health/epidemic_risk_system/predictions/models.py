from django.db import models
from django.utils import timezone


class RiskPrediction(models.Model):
    """Risk prediction results for patients"""
    
    RISK_CATEGORIES = [
        ('low', 'Low Risk'),
        ('medium', 'Medium Risk'),
        ('high', 'High Risk'),
    ]
    
    patient = models.ForeignKey('patients.Patient', on_delete=models.CASCADE, related_name='predictions')
    ward = models.ForeignKey('wards.Ward', on_delete=models.SET_NULL, null=True, related_name='predictions')
    
    # Prediction Results
    risk_score = models.FloatField(help_text='Risk probability (0-1)')
    risk_percentage = models.FloatField(help_text='Risk percentage (0-100)')
    risk_category = models.CharField(max_length=10, choices=RISK_CATEGORIES)
    
    # Input Features (for transparency)
    patient_vulnerability = models.FloatField(default=0)
    ward_infection_rate = models.FloatField(default=0)
    length_of_stay = models.PositiveIntegerField(default=0)
    environmental_factor = models.FloatField(default=0)
    epidemic_factor = models.FloatField(default=0)
    
    # Model Information
    model_version = models.CharField(max_length=20, default='v1.0')
    prediction_date = models.DateTimeField(default=timezone.now)
    is_latest = models.BooleanField(default=True, help_text='Flags the most recent prediction per patient')
    
    # Recommendation
    recommendation = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-prediction_date']
        verbose_name = 'Risk Prediction'
        verbose_name_plural = 'Risk Predictions'
    
    def __str__(self):
        return f"{self.patient.patient_id} - {self.risk_category} ({self.risk_percentage}%)"
    
    def save(self, *args, **kwargs):
        # Calculate percentage
        self.risk_percentage = round(self.risk_score * 100, 2)
        
        # Determine category
        if self.risk_score >= 0.6:
            self.risk_category = 'high'
        elif self.risk_score >= 0.3:
            self.risk_category = 'medium'
        else:
            self.risk_category = 'low'
        
        # Generate recommendation
        self.recommendation = self.generate_recommendation()
        
        # Mark previous predictions for this patient as not latest
        if self.is_latest and self.patient_id:
            RiskPrediction.objects.filter(
                patient_id=self.patient_id,
                is_latest=True
            ).exclude(pk=self.pk).update(is_latest=False)
        
        super().save(*args, **kwargs)
    
    def generate_recommendation(self):
        """Generate preventive recommendations based on risk"""
        recommendations = []
        
        if self.risk_category == 'high':
            recommendations = [
                "Immediate attention required",
                "Consider isolation or ward transfer",
                "Enhanced monitoring every 2 hours",
                "Strict infection control protocols",
                "Notify infection control team",
                "Review patient condition with senior doctor"
            ]
        elif self.risk_category == 'medium':
            recommendations = [
                "Increased monitoring recommended",
                "Regular vital sign checks every 4 hours",
                "Enhanced hygiene protocols",
                "Limit visitor contact",
                "Watch for any symptom changes"
            ]
        else:
            recommendations = [
                "Standard care protocols",
                "Regular monitoring as scheduled",
                "Continue standard hygiene practices"
            ]
        
        # Add specific recommendations based on factors
        if self.ward_infection_rate > 0.2:
            recommendations.append("Ward has high infection rate - consider transfer if possible")
        
        if self.patient_vulnerability > 0.5:
            recommendations.append("High vulnerability patient - prioritize preventive measures")
        
        if self.length_of_stay > 14:
            recommendations.append("Extended stay - monitor for hospital-acquired infections")
        
        return "\n".join([f"• {r}" for r in recommendations])


class MLModelMetrics(models.Model):
    """Store ML model performance metrics"""
    
    model_name = models.CharField(max_length=100)
    model_version = models.CharField(max_length=20)
    
    # Performance Metrics
    accuracy = models.FloatField()
    precision = models.FloatField()
    recall = models.FloatField()
    f1_score = models.FloatField()
    
    # Training Information
    training_samples = models.PositiveIntegerField()
    test_samples = models.PositiveIntegerField()
    training_date = models.DateTimeField()
    
    # Feature Importance
    feature_importance = models.TextField(default='{}')  # JSON stored as text
    
    # Model file path
    model_path = models.CharField(max_length=255)
    
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'ML Model Metrics'
        verbose_name_plural = 'ML Model Metrics'
    
    def __str__(self):
        return f"{self.model_name} {self.model_version} - Accuracy: {self.accuracy:.2%}"

from django.db import models
from django.utils import timezone


class Ward(models.Model):
    """Hospital ward model"""
    
    WARD_TYPE_CHOICES = [
        ('general', 'General Ward'),
        ('icu', 'Intensive Care Unit'),
        ('emergency', 'Emergency'),
        ('pediatric', 'Pediatric'),
        ('maternity', 'Maternity'),
        ('surgical', 'Surgical'),
        ('isolation', 'Isolation Ward'),
        ('covid', 'COVID Ward'),
    ]
    
    VENTILATION_CHOICES = [
        ('excellent', 'Excellent'),
        ('good', 'Good'),
        ('moderate', 'Moderate'),
        ('poor', 'Poor'),
    ]
    
    name = models.CharField(max_length=100)
    ward_code = models.CharField(max_length=20, unique=True)
    ward_type = models.CharField(max_length=20, choices=WARD_TYPE_CHOICES, default='general')
    floor = models.PositiveIntegerField(default=1)
    building = models.CharField(max_length=50, blank=True)
    
    # Capacity
    total_beds = models.PositiveIntegerField(default=20)
    occupied_beds = models.PositiveIntegerField(default=0)
    
    # Infection Data
    infection_count = models.PositiveIntegerField(default=0)
    suspected_cases = models.PositiveIntegerField(default=0)
    confirmed_cases = models.PositiveIntegerField(default=0)
    recovered_cases = models.PositiveIntegerField(default=0)
    
    # Environmental Factors
    ventilation_level = models.CharField(max_length=15, choices=VENTILATION_CHOICES, default='good')
    has_negative_pressure = models.BooleanField(default=False)
    has_hepa_filter = models.BooleanField(default=False)
    
    # Staff Information
    staff_count = models.PositiveIntegerField(default=0)
    staff_exposed = models.PositiveIntegerField(default=0)
    
    # System Fields
    is_active = models.BooleanField(default=True)
    last_updated = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Ward'
        verbose_name_plural = 'Wards'
    
    def __str__(self):
        return f"{self.name} ({self.ward_code})"
    
    @property
    def occupancy_rate(self):
        """Calculate bed occupancy rate"""
        if self.total_beds == 0:
            return 0
        return round((self.current_patients / self.total_beds) * 100, 2)
    
    @property
    def infection_rate(self):
        """Calculate infection rate in ward"""
        if self.current_patients == 0:
            return 0
        return round((self.infection_count / self.current_patients) * 100, 2)
    
    @property
    def risk_score(self):
        """Calculate ward-level risk score"""
        score = 0.0
        
        # Infection rate factor
        if self.infection_rate > 30:
            score += 0.35
        elif self.infection_rate > 15:
            score += 0.25
        elif self.infection_rate > 5:
            score += 0.15
        
        # Occupancy factor
        if self.occupancy_rate > 90:
            score += 0.20
        elif self.occupancy_rate > 75:
            score += 0.10
        
        # Ventilation factor
        ventilation_scores = {'excellent': 0, 'good': 0.05, 'moderate': 0.15, 'poor': 0.25}
        score += ventilation_scores.get(self.ventilation_level, 0)
        
        # Ward type factor
        high_risk_types = ['icu', 'emergency', 'covid', 'isolation']
        if self.ward_type in high_risk_types:
            score += 0.15
        
        return min(score, 1.0)
    
    def get_ventilation_score(self):
        """Get numeric ventilation score for ML"""
        scores = {'excellent': 1.0, 'good': 0.75, 'moderate': 0.5, 'poor': 0.25}
        return scores.get(self.ventilation_level, 0.5)

    @property
    def current_patients(self):
        """Return count of active patients currently assigned to this ward"""
        try:
            return self.patients.filter(is_active=True).count()
        except Exception:
            return 0

    @property
    def capacity(self):
        """Alias for total beds to match template naming"""
        return self.total_beds

    @property
    def latest_infection_rate(self):
        """Return the most recent daily infection rate for this ward if available,
        otherwise fall back to ward-level infection_rate property."""
        try:
            latest_stats = self.daily_stats.order_by('-date').first()
            if latest_stats and latest_stats.patient_count > 0:
                return round((latest_stats.total_infections / latest_stats.patient_count) * 100, 2)
        except Exception:
            pass
        # Fallback to ward-level infection_rate
        return self.infection_rate


class EpidemicData(models.Model):
    """External epidemic data from public sources"""
    
    SOURCE_CHOICES = [
        ('who', 'WHO'),
        ('cdc', 'CDC'),
        ('kaggle', 'Kaggle'),
        ('gov', 'Government'),
        ('synthetic', 'Synthetic'),
    ]
    
    date = models.DateField()
    region = models.CharField(max_length=100, default='Local')
    disease_name = models.CharField(max_length=100, default='Respiratory Infection')
    
    # Case Data
    daily_cases = models.PositiveIntegerField(default=0)
    total_cases = models.PositiveIntegerField(default=0)
    daily_deaths = models.PositiveIntegerField(default=0)
    total_deaths = models.PositiveIntegerField(default=0)
    daily_recovered = models.PositiveIntegerField(default=0)
    total_recovered = models.PositiveIntegerField(default=0)
    
    # Rates
    positivity_rate = models.FloatField(default=0.0)
    reproduction_rate = models.FloatField(default=1.0)  # R0
    
    # Data Source
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='synthetic')
    
    # System Fields
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']
        verbose_name = 'Epidemic Data'
        verbose_name_plural = 'Epidemic Data'
        unique_together = ['date', 'region', 'disease_name']
    
    def __str__(self):
        return f"{self.disease_name} - {self.region} - {self.date}"
    
    @property
    def severity_level(self):
        """Determine epidemic severity"""
        if self.daily_cases > 1000 or self.reproduction_rate > 2.0:
            return 'high'
        elif self.daily_cases > 100 or self.reproduction_rate > 1.5:
            return 'medium'
        return 'low'


class EnvironmentalData(models.Model):
    """Environmental data affecting epidemic spread"""
    
    SEASON_CHOICES = [
        ('summer', 'Summer'),
        ('monsoon', 'Monsoon'),
        ('autumn', 'Autumn'),
        ('winter', 'Winter'),
        ('spring', 'Spring'),
    ]
    
    date = models.DateField()
    location = models.CharField(max_length=100, default='Hospital')
    
    # Weather Data
    temperature = models.FloatField(help_text='Temperature in Celsius')
    humidity = models.FloatField(help_text='Humidity percentage')
    air_quality_index = models.PositiveIntegerField(default=50)
    season = models.CharField(max_length=10, choices=SEASON_CHOICES, default='summer')
    
    # Indoor Factors
    indoor_temperature = models.FloatField(null=True, blank=True)
    indoor_humidity = models.FloatField(null=True, blank=True)
    
    # System Fields
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']
        verbose_name = 'Environmental Data'
        verbose_name_plural = 'Environmental Data'
        unique_together = ['date', 'location']
    
    def __str__(self):
        return f"{self.location} - {self.date}"
    
    @property
    def environmental_risk_factor(self):
        """Calculate environmental risk factor"""
        risk = 0.0
        
        # Temperature factor (cold weather increases respiratory infections)
        if self.temperature < 10:
            risk += 0.2
        elif self.temperature > 35:
            risk += 0.1
        
        # Humidity factor
        if self.humidity > 80 or self.humidity < 30:
            risk += 0.15
        
        # Air quality factor
        if self.air_quality_index > 150:
            risk += 0.2
        elif self.air_quality_index > 100:
            risk += 0.1
        
        # Seasonal factor
        high_risk_seasons = ['winter', 'monsoon']
        if self.season in high_risk_seasons:
            risk += 0.15
        
        return min(risk, 1.0)


class WardDailyStats(models.Model):
    """Daily statistics for each ward"""
    
    ward = models.ForeignKey(Ward, on_delete=models.CASCADE, related_name='daily_stats')
    date = models.DateField()
    
    # Patient Stats
    patient_count = models.PositiveIntegerField(default=0)
    new_admissions = models.PositiveIntegerField(default=0)
    discharges = models.PositiveIntegerField(default=0)
    
    # Infection Stats
    new_infections = models.PositiveIntegerField(default=0)
    total_infections = models.PositiveIntegerField(default=0)
    recoveries = models.PositiveIntegerField(default=0)
    
    # Risk Stats
    high_risk_patients = models.PositiveIntegerField(default=0)
    medium_risk_patients = models.PositiveIntegerField(default=0)
    low_risk_patients = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-date']
        verbose_name = 'Ward Daily Stats'
        verbose_name_plural = 'Ward Daily Stats'
        unique_together = ['ward', 'date']
    
    def __str__(self):
        return f"{self.ward.name} - {self.date}"

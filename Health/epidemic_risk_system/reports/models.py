from django.db import models
from django.utils import timezone


class Report(models.Model):
    """Generated reports"""
    
    REPORT_TYPE_CHOICES = [
        ('daily', 'Daily Summary'),
        ('weekly', 'Weekly Summary'),
        ('monthly', 'Monthly Summary'),
        ('risk', 'Risk Analysis'),
        ('ward', 'Ward Analysis'),
        ('patient', 'Patient Report'),
        ('epidemic', 'Epidemic Trend'),
        ('custom', 'Custom Report'),
    ]
    
    FORMAT_CHOICES = [
        ('html', 'HTML'),
        ('pdf', 'PDF'),
        ('csv', 'CSV'),
        ('json', 'JSON'),
    ]
    
    title = models.CharField(max_length=200)
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES)
    description = models.TextField(blank=True)
    
    # Report parameters
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    parameters = models.TextField(default='{}', blank=True)  # JSON stored as text
    
    # Report content
    content = models.TextField(blank=True)
    file_path = models.CharField(max_length=255, blank=True)
    format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default='html')
    
    # Metadata
    generated_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True)
    generated_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-generated_at']
        verbose_name = 'Report'
        verbose_name_plural = 'Reports'
    
    def __str__(self):
        return f"{self.title} - {self.generated_at.strftime('%Y-%m-%d')}"

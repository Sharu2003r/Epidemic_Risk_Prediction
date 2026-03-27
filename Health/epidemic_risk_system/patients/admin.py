from django.contrib import admin
from .models import Patient, PatientHistory


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ['patient_id', 'full_name', 'age', 'gender', 'ward', 'status', 'vulnerability_score', 'admission_date']
    list_filter = ['status', 'gender', 'ward', 'has_chronic_disease', 'is_active']
    search_fields = ['patient_id', 'first_name', 'last_name', 'phone']
    readonly_fields = ['patient_id', 'age', 'vulnerability_score', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('patient_id', 'first_name', 'last_name', 'date_of_birth', 'age', 'gender', 'blood_group')
        }),
        ('Contact Information', {
            'fields': ('phone', 'email', 'address', 'emergency_contact', 'emergency_phone')
        }),
        ('Hospital Information', {
            'fields': ('ward', 'bed_number', 'admission_date', 'discharge_date', 'status')
        }),
        ('Vulnerability Factors', {
            'fields': ('has_chronic_disease', 'has_respiratory_condition', 'has_cardiovascular_condition',
                      'has_diabetes', 'has_immunodeficiency', 'is_smoker', 'previous_hospitalization',
                      'vulnerability_score')
        }),
        ('System Information', {
            'fields': ('is_active', 'created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(PatientHistory)
class PatientHistoryAdmin(admin.ModelAdmin):
    list_display = ['patient', 'previous_ward', 'new_ward', 'previous_status', 'new_status', 'changed_at']
    list_filter = ['new_status', 'changed_at']
    search_fields = ['patient__patient_id', 'patient__first_name']

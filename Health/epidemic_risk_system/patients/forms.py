from django import forms
from .models import Patient


class PatientForm(forms.ModelForm):
    """Form for patient registration"""
    
    class Meta:
        model = Patient
        fields = [
            'first_name', 'last_name', 'date_of_birth', 'gender', 'blood_group',
            'phone', 'email', 'address', 'emergency_contact', 'emergency_phone',
            'ward', 'bed_number', 'admission_date', 'status',
            'has_chronic_disease', 'has_respiratory_condition', 'has_cardiovascular_condition',
            'has_diabetes', 'has_immunodeficiency', 'is_smoker', 'previous_hospitalization'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'gender': forms.Select(attrs={'class': 'form-control'}),
            'blood_group': forms.Select(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Address'}),
            'emergency_contact': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Emergency Contact Name'}),
            'emergency_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Emergency Phone'}),
            'ward': forms.Select(attrs={'class': 'form-control'}),
            'bed_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Bed Number'}),
            'admission_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'has_chronic_disease': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'has_respiratory_condition': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'has_cardiovascular_condition': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'has_diabetes': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'has_immunodeficiency': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_smoker': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'previous_hospitalization': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class PatientSearchForm(forms.Form):
    """Form for searching patients"""
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by ID, Name, or Phone'
        })
    )
    ward = forms.ChoiceField(
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    status = forms.ChoiceField(
        required=False,
        choices=[('', 'All Status')] + list(Patient.STATUS_CHOICES),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    risk_level = forms.ChoiceField(
        required=False,
        choices=[('', 'All Risk Levels'), ('high', 'High'), ('medium', 'Medium'), ('low', 'Low')],
        widget=forms.Select(attrs={'class': 'form-control'})
    )

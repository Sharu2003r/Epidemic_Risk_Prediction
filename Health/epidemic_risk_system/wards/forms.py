from django import forms
from .models import Ward, EpidemicData, EnvironmentalData


class WardForm(forms.ModelForm):
    """Form for ward management"""
    
    class Meta:
        model = Ward
        fields = [
            'name', 'ward_code', 'ward_type', 'floor', 'building',
            'total_beds', 'occupied_beds', 'infection_count', 'suspected_cases',
            'confirmed_cases', 'recovered_cases', 'ventilation_level',
            'has_negative_pressure', 'has_hepa_filter', 'staff_count', 'staff_exposed',
            'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'ward_code': forms.TextInput(attrs={'class': 'form-control'}),
            'ward_type': forms.Select(attrs={'class': 'form-control'}),
            'floor': forms.NumberInput(attrs={'class': 'form-control'}),
            'building': forms.TextInput(attrs={'class': 'form-control'}),
            'total_beds': forms.NumberInput(attrs={'class': 'form-control'}),
            'occupied_beds': forms.NumberInput(attrs={'class': 'form-control'}),
            'infection_count': forms.NumberInput(attrs={'class': 'form-control'}),
            'suspected_cases': forms.NumberInput(attrs={'class': 'form-control'}),
            'confirmed_cases': forms.NumberInput(attrs={'class': 'form-control'}),
            'recovered_cases': forms.NumberInput(attrs={'class': 'form-control'}),
            'ventilation_level': forms.Select(attrs={'class': 'form-control'}),
            'has_negative_pressure': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'has_hepa_filter': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'staff_count': forms.NumberInput(attrs={'class': 'form-control'}),
            'staff_exposed': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class EpidemicDataForm(forms.ModelForm):
    """Form for epidemic data entry"""
    
    class Meta:
        model = EpidemicData
        fields = [
            'date', 'region', 'disease_name', 'daily_cases', 'total_cases',
            'daily_deaths', 'total_deaths', 'daily_recovered', 'total_recovered',
            'positivity_rate', 'reproduction_rate', 'source'
        ]
        widgets = {
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'region': forms.TextInput(attrs={'class': 'form-control'}),
            'disease_name': forms.TextInput(attrs={'class': 'form-control'}),
            'daily_cases': forms.NumberInput(attrs={'class': 'form-control'}),
            'total_cases': forms.NumberInput(attrs={'class': 'form-control'}),
            'daily_deaths': forms.NumberInput(attrs={'class': 'form-control'}),
            'total_deaths': forms.NumberInput(attrs={'class': 'form-control'}),
            'daily_recovered': forms.NumberInput(attrs={'class': 'form-control'}),
            'total_recovered': forms.NumberInput(attrs={'class': 'form-control'}),
            'positivity_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'reproduction_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'source': forms.Select(attrs={'class': 'form-control'}),
        }


class EnvironmentalDataForm(forms.ModelForm):
    """Form for environmental data entry"""
    
    class Meta:
        model = EnvironmentalData
        fields = [
            'date', 'location', 'temperature', 'humidity', 'air_quality_index',
            'season', 'indoor_temperature', 'indoor_humidity'
        ]
        widgets = {
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'temperature': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'humidity': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'air_quality_index': forms.NumberInput(attrs={'class': 'form-control'}),
            'season': forms.Select(attrs={'class': 'form-control'}),
            'indoor_temperature': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
            'indoor_humidity': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.1'}),
        }


class DataUploadForm(forms.Form):
    """Form for CSV data upload"""
    
    DATA_TYPE_CHOICES = [
        ('ward', 'Ward Data'),
        ('epidemic', 'Epidemic Data'),
        ('environmental', 'Environmental Data'),
    ]
    
    data_type = forms.ChoiceField(
        choices=DATA_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    csv_file = forms.FileField(
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': '.csv'})
    )

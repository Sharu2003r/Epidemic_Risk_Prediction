from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, OuterRef, Subquery, Count
from core.live_data import active_patients_queryset, latest_predictions_queryset, patient_metrics
from .models import Patient, PatientHistory
from .forms import PatientForm, PatientSearchForm
from wards.models import Ward
from predictions.models import RiskPrediction
from predictions.services import create_prediction_for_patient
from alerts.models import Alert
from core.models import SystemLog
from core.decorators import doctor_access_required, infection_control_or_admin_required


@login_required
def patient_list(request):
    """List all patients with search and filter"""
    patients = active_patients_queryset().select_related('ward')
    
    # Search functionality
    search_query = request.GET.get('search', '')
    ward_filter = request.GET.get('ward', '')
    status_filter = request.GET.get('status', '')
    risk_filter = request.GET.get('risk_level', '')
    
    if search_query:
        patients = patients.filter(
            Q(patient_id__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    if ward_filter:
        patients = patients.filter(ward_id=ward_filter)
    
    if status_filter:
        patients = patients.filter(status=status_filter)
    
    # Filter by risk level - use latest prediction per patient
    if risk_filter:
        patient_ids_with_risk = latest_predictions_queryset().filter(
            risk_category=risk_filter
        ).values_list('patient_id', flat=True)
        patients = patients.filter(id__in=patient_ids_with_risk)
    
    # Pagination
    paginator = Paginator(patients, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get wards for filter dropdown
    wards = Ward.objects.filter(is_active=True)
    
    metrics = patient_metrics()
    
    context = {
        'page_obj': page_obj,
        'wards': wards,
        'search_query': search_query,
        'ward_filter': ward_filter,
        'status_filter': status_filter,
        'risk_filter': risk_filter,
        'high_risk_count': metrics['high_risk_count'],
        'medium_risk_count': metrics['medium_risk_count'],
        'low_risk_count': metrics['low_risk_count'],
        'total_patients': metrics['total_patients'],
        'patients_with_predictions': metrics['patients_with_predictions'],
        'patients_without_predictions': metrics['patients_without_predictions'],
    }
    return render(request, 'patients/patient_list.html', context)


@login_required
def patient_detail(request, patient_id):
    """View patient details"""
    patient = get_object_or_404(Patient, patient_id=patient_id)
    
    # Get prediction history
    predictions = patient.predictions.order_by('-prediction_date')[:10]
    
    # Get patient history
    history = patient.history.order_by('-changed_at')[:10]
    
    context = {
        'patient': patient,
        'predictions': predictions,
        'history': history,
    }
    return render(request, 'patients/patient_detail.html', context)


@login_required
@doctor_access_required
def patient_create(request):
    """Create new patient"""
    if request.method == 'POST':
        form = PatientForm(request.POST)
        if form.is_valid():
            patient = form.save(commit=False)
            patient.created_by = request.user
            patient.save()

            auto_prediction = None
            try:
                auto_prediction = create_prediction_for_patient(patient)
            except Exception:
                auto_prediction = None
            
            # Log the action
            SystemLog.objects.create(
                user=request.user,
                action='patient_add',
                description=f'Patient {patient.patient_id} registered'
            )
            
            if auto_prediction is not None:
                messages.success(
                    request,
                    f'Patient {patient.full_name} registered successfully. Initial risk: {auto_prediction.risk_category.upper()}.'
                )
            else:
                messages.success(request, f'Patient {patient.full_name} registered successfully!')
            return redirect('patient_detail', patient_id=patient.patient_id)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PatientForm()
    
    return render(request, 'patients/patient_form.html', {
        'form': form,
        'title': 'Register New Patient'
    })


@login_required
@doctor_access_required
def patient_update(request, patient_id):
    """Update patient information"""
    patient = get_object_or_404(Patient, patient_id=patient_id)
    old_ward = patient.ward
    old_status = patient.status
    old_is_active = patient.is_active
    tracked_fields = [
        'ward_id',
        'status',
        'is_active',
        'admission_date',
        'has_chronic_disease',
        'has_respiratory_condition',
        'has_cardiovascular_condition',
        'has_diabetes',
        'has_immunodeficiency',
        'is_smoker',
        'previous_hospitalization',
        'date_of_birth',
    ]
    old_snapshot = {field: getattr(patient, field) for field in tracked_fields}
    
    if request.method == 'POST':
        form = PatientForm(request.POST, instance=patient)
        if form.is_valid():
            patient = form.save()

            new_snapshot = {field: getattr(patient, field) for field in tracked_fields}
            should_refresh_prediction = any(
                old_snapshot[field] != new_snapshot[field]
                for field in tracked_fields
            )

            auto_prediction = None
            if should_refresh_prediction:
                if patient.is_active and patient.status == 'admitted' and patient.ward_id:
                    try:
                        auto_prediction = create_prediction_for_patient(patient)
                    except Exception:
                        auto_prediction = None
                else:
                    Alert.auto_resolve_for_patient(patient)
            
            # Record history if ward or status changed
            if old_ward != patient.ward or old_status != patient.status:
                PatientHistory.objects.create(
                    patient=patient,
                    previous_ward=old_ward,
                    new_ward=patient.ward,
                    previous_status=old_status,
                    new_status=patient.status,
                    changed_by=request.user
                )
            
            # Log the action
            SystemLog.objects.create(
                user=request.user,
                action='patient_update',
                description=f'Patient {patient.patient_id} updated'
            )
            
            if auto_prediction is not None:
                messages.success(
                    request,
                    f'Patient {patient.full_name} updated successfully. Risk refreshed: {auto_prediction.risk_category.upper()}.'
                )
            elif should_refresh_prediction and not (patient.is_active and patient.status == 'admitted' and patient.ward_id):
                messages.success(
                    request,
                    f'Patient {patient.full_name} updated successfully. Alerts resolved because patient is no longer in active admitted care.'
                )
            else:
                messages.success(request, f'Patient {patient.full_name} updated successfully!')
            return redirect('patient_detail', patient_id=patient.patient_id)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PatientForm(instance=patient)
    
    return render(request, 'patients/patient_form.html', {
        'form': form,
        'patient': patient,
        'title': f'Update Patient: {patient.full_name}'
    })


@login_required
@doctor_access_required
def patient_discharge(request, patient_id):
    """Discharge patient"""
    patient = get_object_or_404(Patient, patient_id=patient_id)
    
    if request.method == 'POST':
        from django.utils import timezone
        
        old_status = patient.status
        patient.status = 'discharged'
        patient.discharge_date = timezone.now()
        patient.is_active = False
        patient.save()
        
        # Record history
        PatientHistory.objects.create(
            patient=patient,
            previous_ward=patient.ward,
            new_ward=None,
            previous_status=old_status,
            new_status='discharged',
            notes='Patient discharged',
            changed_by=request.user
        )
        
        messages.success(request, f'Patient {patient.full_name} discharged successfully!')
        return redirect('patient_list')
    
    return render(request, 'patients/patient_discharge.html', {'patient': patient})


@login_required
@infection_control_or_admin_required
def patient_bulk_upload(request):
    """Bulk upload patients from CSV"""
    if request.method == 'POST' and request.FILES.get('csv_file'):
        import csv
        from io import TextIOWrapper
        from datetime import datetime
        
        csv_file = TextIOWrapper(request.FILES['csv_file'].file, encoding='utf-8')
        reader = csv.DictReader(csv_file)
        
        success_count = 0
        error_count = 0
        errors = []
        
        for row in reader:
            try:
                # Parse date
                dob = datetime.strptime(row.get('date_of_birth', ''), '%Y-%m-%d').date()
                
                # Get or create ward
                ward = None
                ward_name = row.get('ward', '')
                if ward_name:
                    ward, _ = Ward.objects.get_or_create(name=ward_name)
                
                patient = Patient.objects.create(
                    first_name=row.get('first_name', ''),
                    last_name=row.get('last_name', ''),
                    date_of_birth=dob,
                    gender=row.get('gender', 'M'),
                    phone=row.get('phone', ''),
                    ward=ward,
                    has_chronic_disease=row.get('has_chronic_disease', '').lower() == 'true',
                    has_respiratory_condition=row.get('has_respiratory_condition', '').lower() == 'true',
                    has_diabetes=row.get('has_diabetes', '').lower() == 'true',
                    created_by=request.user
                )
                try:
                    create_prediction_for_patient(patient)
                except Exception:
                    pass
                success_count += 1
            except Exception as e:
                error_count += 1
                errors.append(f"Row error: {str(e)}")
        
        if success_count > 0:
            messages.success(request, f'Successfully uploaded {success_count} patients.')
        if error_count > 0:
            messages.warning(request, f'Failed to upload {error_count} patients. {"; ".join(errors[:3])}')
        
        return redirect('patient_list')
    
    return render(request, 'patients/patient_bulk_upload.html')

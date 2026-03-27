from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.db.models import Sum, Avg
from .models import Ward, EpidemicData, EnvironmentalData, WardDailyStats
from .epidemic_service import EpidemicDataService
from .forms import WardForm, EpidemicDataForm, EnvironmentalDataForm, DataUploadForm
import csv
from io import TextIOWrapper
from datetime import datetime
from core.decorators import infection_control_or_admin_required


@login_required
def ward_list(request):
    """List all wards"""
    wards = Ward.objects.filter(is_active=True)

    total_current_patients = sum(ward.current_patients for ward in wards)
    
    # Calculate statistics
    total_beds = wards.aggregate(total=Sum('total_beds'))['total'] or 0
    occupied_beds = total_current_patients
    total_infections = wards.aggregate(total=Sum('infection_count'))['total'] or 0
    
    context = {
        'wards': wards,
        'total_beds': total_beds,
        'occupied_beds': occupied_beds,
        'total_infections': total_infections,
        'occupancy_rate': round((occupied_beds / total_beds * 100), 2) if total_beds > 0 else 0,
    }
    return render(request, 'wards/ward_list.html', context)


@login_required
def ward_detail(request, ward_id):
    """View ward details"""
    from .weather_service import WeatherService
    from datetime import timedelta
    import json
    
    ward = get_object_or_404(Ward, id=ward_id)
    
    # Get patients in ward
    patients = ward.patients.filter(is_active=True).order_by('-admission_date')
    
    # Get daily stats
    daily_stats = ward.daily_stats.order_by('-date')[:30]

    # Use ward daily stats for latest statistics when available
    latest_stats = ward.daily_stats.order_by('-date').first()
    latest_epidemic = None
    latest_epidemic_record = EpidemicData.objects.order_by('-date').first()
    if latest_epidemic_record is None:
        try:
            EpidemicDataService.refresh_dataset(history_days=7)
            latest_epidemic_record = EpidemicData.objects.order_by('-date').first()
        except Exception:
            latest_epidemic_record = None

    if latest_stats:
        # Build a small dict for template consumption
        infection_rate = 0.0
        if latest_stats.patient_count > 0:
            infection_rate = round((latest_stats.total_infections / latest_stats.patient_count) * 100, 2)

        latest_epidemic = {
            'date': latest_stats.date,
            'infection_rate': infection_rate,
            'active_cases': latest_stats.patient_count,
            'new_cases': latest_stats.new_infections,
            'recovered_cases': latest_stats.recoveries,
        }
    else:
        ed = latest_epidemic_record
        if ed:
            latest_epidemic = {
                'date': ed.date,
                'infection_rate': getattr(ed, 'positivity_rate', 0.0),
                'active_cases': getattr(ed, 'daily_cases', 0),
                'new_cases': getattr(ed, 'daily_cases', 0),
                'recovered_cases': getattr(ed, 'daily_recovered', 0),
            }

    # Get latest environmental data - auto-fetch from API if not available or outdated
    latest_environmental = EnvironmentalData.objects.order_by('-date').first()
    from django.utils import timezone
    if latest_environmental is None or latest_environmental.date < timezone.now().date():
        try:
            latest_environmental, created = WeatherService.fetch_and_save_environmental_data()
        except Exception:
            pass  # Use existing data if API fails
    
    # Generate trend data for chart (last 30 days) using ward daily stats if available
    today = timezone.now().date()
    trend_dates = []
    trend_rates = []

    ward_trend_qs = ward.daily_stats.filter(date__gte=today - timedelta(days=30)).order_by('date')
    if ward_trend_qs.exists():
        for s in ward_trend_qs:
            trend_dates.append(s.date.strftime('%b %d'))
            if s.patient_count > 0:
                rate = round((s.total_infections / s.patient_count) * 100, 2)
            else:
                rate = 0.0
            trend_rates.append(rate)
    else:
        # Fallback to epidemic_data if ward stats not present
        epidemic_data = EpidemicData.objects.filter(date__gte=today - timedelta(days=30)).order_by('date')
        if epidemic_data.exists():
            for data in epidemic_data:
                trend_dates.append(data.date.strftime('%b %d'))
                rate = data.positivity_rate if data.positivity_rate else 0
                trend_rates.append(round(rate, 2))
    
    context = {
        'ward': ward,
        'patients': patients,
        'daily_stats': daily_stats,
        'latest_epidemic': latest_epidemic,
        'latest_environmental': latest_environmental,
        'trend_dates': json.dumps(trend_dates),
        'trend_rates': json.dumps(trend_rates),
    }
    return render(request, 'wards/ward_detail.html', context)


@login_required
@infection_control_or_admin_required
def ward_create(request):
    """Create new ward"""
    if request.method == 'POST':
        form = WardForm(request.POST)
        if form.is_valid():
            ward = form.save()
            messages.success(request, f'Ward {ward.name} created successfully!')
            return redirect('ward_detail', ward_id=ward.id)
    else:
        form = WardForm()
    
    return render(request, 'wards/ward_form.html', {
        'form': form,
        'title': 'Create New Ward'
    })


@login_required
@infection_control_or_admin_required
def ward_update(request, ward_id):
    """Update ward information"""
    ward = get_object_or_404(Ward, id=ward_id)
    
    if request.method == 'POST':
        form = WardForm(request.POST, instance=ward)
        if form.is_valid():
            form.save()
            messages.success(request, f'Ward {ward.name} updated successfully!')
            return redirect('ward_detail', ward_id=ward.id)
    else:
        form = WardForm(instance=ward)
    
    return render(request, 'wards/ward_form.html', {
        'form': form,
        'ward': ward,
        'title': f'Update Ward: {ward.name}'
    })


@login_required
def epidemic_data_list(request):
    """List epidemic data"""
    if request.GET.get('refresh') == '1' or not EpidemicData.objects.exists():
        try:
            records_written = EpidemicDataService.refresh_dataset()
            if records_written:
                messages.success(request, f'Live epidemic data refreshed successfully ({records_written} days synced).')
        except Exception as exc:
            messages.error(request, f'Failed to fetch live epidemic data: {exc}')

    data = EpidemicData.objects.all().order_by('-date')
    
    # Filter by date range
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    if start_date:
        data = data.filter(date__gte=start_date)
    if end_date:
        data = data.filter(date__lte=end_date)
    
    # Only show persisted live or manually entered DB data.
    page_number = request.GET.get('page')
    epidemic_data = []
    page_obj = None

    if data.exists():
        paginator = Paginator(data, 20)
        page_obj = paginator.get_page(page_number)
        # Normalize model instances into dicts for template
        epidemic_data = []
        for ed in page_obj.object_list:
            active_cases = max((getattr(ed, 'total_cases', 0) or 0) - (getattr(ed, 'total_deaths', 0) or 0) - (getattr(ed, 'total_recovered', 0) or 0), 0)
            epidemic_data.append({
                'date': ed.date,
                'active_cases': active_cases,
                'new_cases': getattr(ed, 'daily_cases', 0),
                'recovered_cases': getattr(ed, 'daily_recovered', 0),
                'infection_rate': getattr(ed, 'positivity_rate', 0.0),
                'transmission_rate': getattr(ed, 'reproduction_rate', 0.0),
                'pathogen_type': getattr(ed, 'disease_name', ''),
            })

    context = {
        'epidemic_data': epidemic_data,
        'page_obj': page_obj,
        'start_date': start_date,
        'end_date': end_date,
        'epidemic_country': EpidemicDataService.get_country(),
    }
    return render(request, 'wards/epidemic_data_list.html', context)


@login_required
@infection_control_or_admin_required
def epidemic_data_create(request):
    """Create epidemic data entry"""
    if request.method == 'POST':
        form = EpidemicDataForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Epidemic data added successfully!')
            return redirect('epidemic_data_list')
    else:
        form = EpidemicDataForm()
    
    return render(request, 'wards/epidemic_data_form.html', {
        'form': form,
        'title': 'Add Epidemic Data'
    })


@login_required
def environmental_data_list(request):
    """List environmental data"""
    from .weather_service import WeatherService
    
    # Auto-fetch latest environmental data
    if request.GET.get('refresh') == '1':
        try:
            env_data, created = WeatherService.fetch_and_save_environmental_data()
            if created:
                messages.success(request, 'Environmental data fetched and saved successfully!')
            else:
                messages.info(request, 'Environmental data updated for today.')
        except Exception as e:
            messages.error(request, f'Failed to fetch environmental data: {str(e)}')
    
    data = EnvironmentalData.objects.all()
    
    # Pagination
    paginator = Paginator(data, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get current weather data for display
    current_weather = WeatherService.get_complete_environmental_data()
    
    return render(request, 'wards/environmental_data_list.html', {
        'page_obj': page_obj,
        'current_weather': current_weather
    })


@login_required
@infection_control_or_admin_required
def environmental_data_create(request):
    """Create environmental data entry - auto-fetches from API"""
    from .weather_service import WeatherService
    
    if request.method == 'POST':
        # Check if user wants to fetch from API
        if 'fetch_api' in request.POST:
            try:
                env_data, created = WeatherService.fetch_and_save_environmental_data()
                if created:
                    messages.success(request, 'Environmental data fetched from API and saved!')
                else:
                    messages.info(request, 'Environmental data updated for today.')
                return redirect('environmental_data_list')
            except Exception as e:
                messages.error(request, f'Failed to fetch data: {str(e)}')
        else:
            form = EnvironmentalDataForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, 'Environmental data added successfully!')
                return redirect('environmental_data_list')
    else:
        # Pre-fill form with API data
        api_data = WeatherService.get_complete_environmental_data()
        initial_data = {
            'date': api_data['date'],
            'location': api_data['location'],
            'temperature': api_data['temperature'],
            'humidity': api_data['humidity'],
            'air_quality_index': api_data['air_quality_index'],
            'season': api_data['season'],
        }
        form = EnvironmentalDataForm(initial=initial_data)
    
    return render(request, 'wards/environmental_data_form.html', {
        'form': form,
        'title': 'Add Environmental Data',
        'show_api_button': True
    })


@login_required
@infection_control_or_admin_required
def data_upload(request):
    """Bulk upload data from CSV"""
    if request.method == 'POST':
        form = DataUploadForm(request.POST, request.FILES)
        if form.is_valid():
            data_type = form.cleaned_data['data_type']
            csv_file = TextIOWrapper(request.FILES['csv_file'].file, encoding='utf-8')
            reader = csv.DictReader(csv_file)
            
            success_count = 0
            error_count = 0
            
            for row in reader:
                try:
                    if data_type == 'ward':
                        Ward.objects.update_or_create(
                            ward_code=row.get('ward_code'),
                            defaults={
                                'name': row.get('name', ''),
                                'ward_type': row.get('ward_type', 'general'),
                                'total_beds': int(row.get('total_beds', 20)),
                                'occupied_beds': int(row.get('occupied_beds', 0)),
                                'infection_count': int(row.get('infection_count', 0)),
                                'ventilation_level': row.get('ventilation_level', 'good'),
                            }
                        )
                    elif data_type == 'epidemic':
                        EpidemicData.objects.update_or_create(
                            date=datetime.strptime(row.get('date'), '%Y-%m-%d').date(),
                            region=row.get('region', 'Local'),
                            disease_name=row.get('disease_name', 'Respiratory Infection'),
                            defaults={
                                'daily_cases': int(row.get('daily_cases', 0)),
                                'total_cases': int(row.get('total_cases', 0)),
                                'daily_deaths': int(row.get('daily_deaths', 0)),
                                'positivity_rate': float(row.get('positivity_rate', 0)),
                                'reproduction_rate': float(row.get('reproduction_rate', 1)),
                                'source': row.get('source', 'synthetic'),
                            }
                        )
                    elif data_type == 'environmental':
                        EnvironmentalData.objects.update_or_create(
                            date=datetime.strptime(row.get('date'), '%Y-%m-%d').date(),
                            location=row.get('location', 'Hospital'),
                            defaults={
                                'temperature': float(row.get('temperature', 25)),
                                'humidity': float(row.get('humidity', 50)),
                                'air_quality_index': int(row.get('air_quality_index', 50)),
                                'season': row.get('season', 'summer'),
                            }
                        )
                    success_count += 1
                except Exception as e:
                    error_count += 1
            
            messages.success(request, f'Uploaded {success_count} records. {error_count} errors.')
            return redirect('data_upload')
    else:
        form = DataUploadForm()
    
    return render(request, 'wards/data_upload.html', {'form': form})


@login_required
def ward_heatmap_data(request):
    """API endpoint for ward risk heatmap"""
    wards = Ward.objects.filter(is_active=True)
    data = []
    
    for ward in wards:
        data.append({
            'id': ward.id,
            'name': ward.name,
            'ward_type': ward.ward_type,
            'risk_score': ward.risk_score,
            'infection_rate': ward.infection_rate,
            'occupancy_rate': ward.occupancy_rate,
            'patient_count': ward.current_patients,
            'infection_count': ward.infection_count,
        })
    
    return JsonResponse({'wards': data})

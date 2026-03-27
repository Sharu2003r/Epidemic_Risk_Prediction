from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Count, Avg
from .decorators import admin_only, get_user_role
from .forms import CustomLoginForm, UserRegistrationForm, UserProfileForm
from .live_data import latest_predictions_queryset, patient_metrics, unresolved_alerts_queryset, ward_summary_queryset
from .models import UserProfile, SystemLog
from patients.models import Patient
from wards.models import Ward, EpidemicData
from predictions.models import RiskPrediction
from alerts.models import Alert


def home(request):
    """Home page view"""
    context = {
        'title': 'Hospital Epidemic Risk Prediction System',
        'description': 'AI-powered patient-specific epidemic risk assessment for hospitals'
    }
    return render(request, 'core/home.html', context)


def about(request):
    """About page view"""
    return render(request, 'core/about.html')


def user_login(request):
    """User login view"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            # Log the login activity
            SystemLog.objects.create(
                user=user,
                action='login',
                description=f'User {user.username} logged in',
                ip_address=get_client_ip(request)
            )
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = CustomLoginForm()
    
    return render(request, 'core/login.html', {'form': form})


def user_logout(request):
    """User logout view"""
    if request.user.is_authenticated:
        SystemLog.objects.create(
            user=request.user,
            action='logout',
            description=f'User {request.user.username} logged out',
            ip_address=get_client_ip(request)
        )
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('home')


def user_register(request):
    """User registration view"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, allow_role_selection=False, forced_role='nurse')
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Account created successfully! Welcome, {user.username}!')
            return redirect('dashboard')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = UserRegistrationForm(allow_role_selection=False, forced_role='nurse')
    
    return render(request, 'core/register.html', {'form': form})


@login_required
@admin_only
def admin_add_user(request):
    """Admin-only user creation view that does not log out or switch current session user."""
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, allow_role_selection=True)
        if form.is_valid():
            new_user = form.save()
            SystemLog.objects.create(
                user=request.user,
                action='data_upload',
                description=f'Admin {request.user.username} created user {new_user.username}'
            )
            messages.success(request, f'User {new_user.username} created successfully.')
            return redirect('dashboard')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = UserRegistrationForm(allow_role_selection=True)

    return render(request, 'core/register.html', {
        'form': form,
        'is_admin_add': True,
    })


@login_required
def dashboard(request):
    """Main dashboard view - redirects based on user role"""
    role = get_user_role(request.user)
    profile = request.user.profile
    
    metrics = patient_metrics()
    total_wards = Ward.objects.filter(is_active=True).count()
    recent_predictions = latest_predictions_queryset().order_by('-prediction_date')[:10]
    active_alerts = unresolved_alerts_queryset().order_by('-created_at')[:5]
    ward_stats = ward_summary_queryset().order_by('-infection_count')[:5]
    
    context = {
        'profile': profile,
        'total_patients': metrics['total_patients'],
        'total_wards': total_wards,
        'high_risk_count': metrics['high_risk_count'],
        'medium_risk_count': metrics['medium_risk_count'],
        'low_risk_count': metrics['low_risk_count'],
        'recent_predictions': recent_predictions,
        'active_alerts': active_alerts,
        'ward_stats': ward_stats,
    }
    
    if role == 'admin':
        return render(request, 'core/admin_dashboard.html', context)
    elif role in {'doctor', 'infection_control'}:
        return render(request, 'core/doctor_dashboard.html', context)
    else:
        return render(request, 'core/dashboard.html', context)


@login_required
def profile_view(request):
    """User profile view"""
    get_user_role(request.user)
    profile = request.user.profile
    
    return render(request, 'core/profile.html', {'profile': profile})


@login_required
def profile_edit(request):
    """Edit user profile and basic user info"""
    get_user_role(request.user)
    profile = request.user.profile

    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        # Also update user fields
        first_name = request.POST.get('first_name', request.user.first_name)
        last_name = request.POST.get('last_name', request.user.last_name)
        email = request.POST.get('email', request.user.email)

        if form.is_valid():
            form.save()
            request.user.first_name = first_name
            request.user.last_name = last_name
            request.user.email = email
            request.user.save()
            SystemLog.objects.create(
                user=request.user,
                action='profile_update',
                description=f'User {request.user.username} updated their profile'
            )
            messages.success(request, 'Profile updated successfully.')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = UserProfileForm(instance=profile)

    context = {
        'form': form,
        'profile': profile,
        'user_obj': request.user,
    }
    return render(request, 'core/profile_edit.html', context)


def get_client_ip(request):
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

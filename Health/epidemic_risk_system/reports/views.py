from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator
from django.db.models import Count, Avg, Sum, Q
from django.utils import timezone
from datetime import timedelta
import csv
import json
from .models import Report
from core.live_data import admitted_patients_queryset, latest_predictions_queryset, patient_metrics, ward_summary_queryset
from patients.models import Patient
from wards.models import Ward, EpidemicData, EnvironmentalData
from predictions.models import RiskPrediction
from alerts.models import Alert
from core.decorators import infection_control_or_admin_required


@login_required
def report_list(request):
    """List all generated reports"""
    reports = Report.objects.all()
    
    # Filter by type
    report_type = request.GET.get('type')
    if report_type:
        reports = reports.filter(report_type=report_type)
    
    # Pagination
    paginator = Paginator(reports, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'report_type': report_type,
    }
    return render(request, 'reports/report_list.html', context)


@login_required
def report_detail(request, report_id):
    """View report details"""
    report = get_object_or_404(Report, id=report_id)

    predictions = latest_predictions_queryset()
    if report.start_date and report.end_date:
        predictions = predictions.filter(
            prediction_date__date__gte=report.start_date,
            prediction_date__date__lte=report.end_date,
        )
    elif report.start_date:
        predictions = predictions.filter(prediction_date__date=report.start_date)

    if report.report_type == 'daily':
        total_patients = admitted_patients_queryset().count()
    elif report.start_date and report.end_date:
        total_patients = predictions.values('patient_id').distinct().count()
    else:
        total_patients = patient_metrics()['total_patients']

    summary_stats = {
        'total_patients': total_patients,
        'high_risk': predictions.filter(risk_category='high').count(),
        'medium_risk': predictions.filter(risk_category='medium').count(),
        'low_risk': predictions.filter(risk_category='low').count(),
    }

    return render(
        request,
        'reports/report_detail.html',
        {
            'report': report,
            'summary_stats': summary_stats,
        },
    )


@login_required
@infection_control_or_admin_required
def generate_report(request):
    """Generate new report"""
    if request.method == 'POST':
        report_type = request.POST.get('report_type')
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        
        # Generate report based on type
        if report_type == 'daily':
            report = generate_daily_summary(request.user, start_date)
        elif report_type == 'weekly':
            report = generate_weekly_summary(request.user)
        elif report_type == 'risk':
            report = generate_risk_analysis(request.user, start_date, end_date)
        elif report_type == 'ward':
            report = generate_ward_analysis(request.user)
        elif report_type == 'epidemic':
            report = generate_epidemic_trend(request.user, start_date, end_date)
        else:
            messages.error(request, 'Invalid report type')
            return redirect('generate_report')
        
        messages.success(request, f'Report "{report.title}" generated successfully!')
        return redirect('report_detail', report_id=report.id)
    
    return render(request, 'reports/generate_report.html')


@login_required
def daily_summary(request):
    """View daily summary dashboard"""
    today = timezone.now().date()
    metrics = patient_metrics()
    latest_predictions = latest_predictions_queryset()

    today_alerts = Alert.objects.filter(created_at__date=today).order_by('-created_at')

    ward_rows = ward_summary_queryset().order_by('-infection_count')
    ward_summary = []
    for ward in ward_rows:
        ward_predictions = latest_predictions.filter(ward_id=ward.id)
        high_count = ward_predictions.filter(risk_category='high').count()
        medium_count = ward_predictions.filter(risk_category='medium').count()
        low_count = ward_predictions.filter(risk_category='low').count()
        ward_summary.append({
            'name': ward.name,
            'patients': ward.patient_count,
            'occupancy': int(round(ward.occupancy_rate or 0)),
            'high_risk': high_count,
            'medium_risk': medium_count,
            'low_risk': low_count,
            'infection_rate': ward.infection_rate,
        })

    high_risk_patient_ids = latest_predictions.filter(
        risk_category='high'
    ).values_list('patient_id', flat=True)
    high_risk_patients = Patient.objects.filter(
        id__in=high_risk_patient_ids,
        is_active=True,
    ).select_related('ward').order_by('-admission_date')[:10]

    context = {
        'today': today,
        'total_patients': metrics['total_patients'],
        'high_risk': metrics['high_risk_count'],
        'medium_risk': metrics['medium_risk_count'],
        'low_risk': metrics['low_risk_count'],
        'today_alerts': today_alerts,
        'alerts_count': today_alerts.count(),
        'ward_summary': ward_summary,
        'high_risk_patients': high_risk_patients,
    }
    return render(request, 'reports/daily_summary.html', context)


@login_required
def analytics_dashboard(request):
    """Advanced analytics dashboard"""
    today = timezone.now().date()
    
    # Trend data (last 30 days)
    trend_data = []
    for i in range(30):
        date = today - timedelta(days=i)
        day_data = {
            'date': date.strftime('%Y-%m-%d'),
            'predictions': RiskPrediction.objects.filter(prediction_date__date=date).count(),
            'high_risk': RiskPrediction.objects.filter(
                prediction_date__date=date, risk_category='high'
            ).count(),
            'alerts': Alert.objects.filter(created_at__date=date).count(),
            'admissions': Patient.objects.filter(admission_date__date=date).count(),
        }
        trend_data.append(day_data)
    
    # Ward comparison (infection_rate is a model property, so compute in Python)
    wards = Ward.objects.filter(is_active=True).annotate(
        avg_risk=Avg('predictions__risk_score', filter=Q(predictions__is_latest=True, predictions__patient__is_active=True)),
        high_risk_count=Count('predictions', filter=Q(predictions__is_latest=True, predictions__patient__is_active=True, predictions__risk_category='high')),
        patient_count=Count('patients', filter=Q(patients__is_active=True), distinct=True)
    )
    ward_comparison = [
        {
            'name': ward.name,
            'avg_risk': ward.avg_risk or 0,
            'high_risk_count': ward.high_risk_count,
            'patient_count': ward.patient_count,
            'infection_rate': ward.infection_rate,
        }
        for ward in wards
    ]
    
    # Risk distribution
    risk_distribution = latest_predictions_queryset().values('risk_category').annotate(
        count=Count('id')
    ).order_by('risk_category')
    
    # Epidemic trend
    epidemic_trend = EpidemicData.objects.order_by('-date')[:30].values(
        'date', 'daily_cases', 'total_cases', 'reproduction_rate'
    )
    
    trend_data = list(reversed(trend_data))
    trend_dates = [item['date'] for item in trend_data]
    trend_high = [item['high_risk'] for item in trend_data]
    trend_medium = [max(item['predictions'] - item['high_risk'], 0) for item in trend_data]

    high_risk = 0
    medium_risk = 0
    low_risk = 0
    for item in risk_distribution:
        if item['risk_category'] == 'high':
            high_risk = item['count']
        elif item['risk_category'] == 'medium':
            medium_risk = item['count']
        elif item['risk_category'] == 'low':
            low_risk = item['count']

    ward_names = [item['name'] for item in ward_comparison]
    ward_infections = [item['infection_rate'] for item in ward_comparison]

    highest_risk_ward = None
    if ward_comparison:
        highest = max(ward_comparison, key=lambda w: w['infection_rate'])
        highest_risk_ward = type('WardInsight', (), highest)()

    metrics = patient_metrics()
    context = {
        'trend_data': trend_data,
        'trend_dates': json.dumps(trend_dates),
        'trend_high': json.dumps(trend_high),
        'trend_medium': json.dumps(trend_medium),
        'ward_comparison': ward_comparison,
        'risk_distribution': list(risk_distribution),
        'epidemic_trend': list(epidemic_trend),
        'ward_names': json.dumps(ward_names),
        'ward_infections': json.dumps(ward_infections),
        'high_risk': high_risk,
        'medium_risk': medium_risk,
        'low_risk': low_risk,
        'total_patients': metrics['total_patients'],
        'total_predictions': latest_predictions_queryset().count(),
        'avg_infection_rate': round((sum(ward_infections) / len(ward_infections)), 2) if ward_infections else 0,
        'active_alerts': Alert.objects.filter(is_resolved=False).count(),
        'model_accuracy': 95,
        'total_wards': len(ward_comparison),
        'highest_risk_ward': highest_risk_ward,
        'primary_risk_factor': 'Age and chronic conditions',
        'trend_direction': 'Stable',
        'accuracy_dates': json.dumps([]),
        'accuracy_values': json.dumps([]),
        'vulnerability_data': json.dumps([60, 45, 40, 35, 20, 70]),
        'age_distribution': json.dumps([5, 10, 20, 35, 50]),
    }
    return render(request, 'reports/analytics_dashboard.html', context)


@login_required
@infection_control_or_admin_required
def export_data(request, data_type):
    """Export data as CSV"""
    response = HttpResponse(content_type='text/csv')
    writer = csv.writer(response)
    
    if data_type == 'patients':
        response['Content-Disposition'] = 'attachment; filename="patients.csv"'
        writer.writerow(['Patient ID', 'Name', 'Age', 'Gender', 'Ward', 'Status', 
                        'Vulnerability Score', 'Admission Date'])
        
        for patient in Patient.objects.filter(is_active=True):
            writer.writerow([
                patient.patient_id,
                patient.full_name,
                patient.age,
                patient.gender,
                patient.ward.name if patient.ward else '',
                patient.status,
                patient.vulnerability_score,
                patient.admission_date.strftime('%Y-%m-%d')
            ])
    
    elif data_type == 'predictions':
        response['Content-Disposition'] = 'attachment; filename="predictions.csv"'
        writer.writerow(['Patient ID', 'Patient Name', 'Ward', 'Risk Score', 
                        'Risk Category', 'Prediction Date'])
        
        for pred in RiskPrediction.objects.select_related('patient', 'ward').all()[:1000]:
            writer.writerow([
                pred.patient.patient_id,
                pred.patient.full_name,
                pred.ward.name if pred.ward else '',
                pred.risk_percentage,
                pred.risk_category,
                pred.prediction_date.strftime('%Y-%m-%d %H:%M')
            ])
    
    elif data_type == 'alerts':
        response['Content-Disposition'] = 'attachment; filename="alerts.csv"'
        writer.writerow(['Alert Type', 'Title', 'Patient', 'Ward', 'Status', 'Created At'])
        
        for alert in Alert.objects.select_related('patient', 'ward').all()[:1000]:
            writer.writerow([
                alert.alert_type,
                alert.title,
                alert.patient.full_name if alert.patient else '',
                alert.ward.name if alert.ward else '',
                'Resolved' if alert.is_resolved else 'Open',
                alert.created_at.strftime('%Y-%m-%d %H:%M')
            ])
    
    return response


# Report generation functions
def generate_daily_summary(user, date=None):
    """Generate daily summary report"""
    if date:
        from datetime import datetime
        report_date = datetime.strptime(date, '%Y-%m-%d').date()
    else:
        report_date = timezone.now().date()
    
    # Gather data
    patient_count = admitted_patients_queryset().count()
    predictions = latest_predictions_queryset().filter(prediction_date__date=report_date)
    alerts = Alert.objects.filter(created_at__date=report_date)
    
    content = f"""
    <h2>Daily Summary Report - {report_date.strftime('%B %d, %Y')}</h2>
    
    <h3>Patient Statistics</h3>
    <ul>
        <li>Total Admitted Patients: {patient_count}</li>
        <li>New Admissions: {Patient.objects.filter(admission_date__date=report_date).count()}</li>
        <li>Discharges: {Patient.objects.filter(discharge_date__date=report_date).count()}</li>
    </ul>
    
    <h3>Risk Predictions</h3>
    <ul>
        <li>Total Predictions: {predictions.count()}</li>
        <li>High Risk: {predictions.filter(risk_category='high').count()}</li>
        <li>Medium Risk: {predictions.filter(risk_category='medium').count()}</li>
        <li>Low Risk: {predictions.filter(risk_category='low').count()}</li>
    </ul>
    
    <h3>Alerts</h3>
    <ul>
        <li>New Alerts: {alerts.count()}</li>
        <li>Critical Alerts: {alerts.filter(alert_type='critical').count()}</li>
        <li>Resolved: {alerts.filter(is_resolved=True).count()}</li>
    </ul>
    """
    
    report = Report.objects.create(
        title=f'Daily Summary - {report_date.strftime("%Y-%m-%d")}',
        report_type='daily',
        start_date=report_date,
        end_date=report_date,
        content=content,
        generated_by=user
    )
    
    return report


def generate_weekly_summary(user):
    """Generate weekly summary report"""
    today = timezone.now().date()
    week_start = today - timedelta(days=7)
    
    predictions = latest_predictions_queryset().filter(
        prediction_date__date__gte=week_start,
        prediction_date__date__lte=today
    )
    
    avg_score = predictions.aggregate(avg=Avg('risk_score'))['avg'] or 0
    
    content = f"""
    <h2>Weekly Summary Report</h2>
    <p>Period: {week_start.strftime('%B %d')} - {today.strftime('%B %d, %Y')}</p>
    
    <h3>Risk Prediction Summary</h3>
    <ul>
        <li>Total Predictions: {predictions.count()}</li>
        <li>High Risk Patients: {predictions.filter(risk_category='high').values('patient').distinct().count()}</li>
        <li>Average Risk Score: {avg_score:.2%}</li>
    </ul>
    """
    
    report = Report.objects.create(
        title=f'Weekly Summary - Week ending {today.strftime("%Y-%m-%d")}',
        report_type='weekly',
        start_date=week_start,
        end_date=today,
        content=content,
        generated_by=user
    )
    
    return report


def generate_risk_analysis(user, start_date=None, end_date=None):
    """Generate risk analysis report"""
    today = timezone.now().date()
    
    if not start_date:
        start = today - timedelta(days=30)
    else:
        from datetime import datetime
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
    
    if not end_date:
        end = today
    else:
        from datetime import datetime
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    predictions = latest_predictions_queryset().filter(
        prediction_date__date__gte=start,
        prediction_date__date__lte=end
    )
    
    risk_avg = predictions.aggregate(avg=Avg('risk_score'))['avg'] or 0
    
    content = f"""
    <h2>Risk Analysis Report</h2>
    <p>Period: {start.strftime('%B %d, %Y')} - {end.strftime('%B %d, %Y')}</p>
    
    <h3>Risk Distribution</h3>
    <ul>
        <li>High Risk: {predictions.filter(risk_category='high').count()}</li>
        <li>Medium Risk: {predictions.filter(risk_category='medium').count()}</li>
        <li>Low Risk: {predictions.filter(risk_category='low').count()}</li>
    </ul>
    
    <h3>Key Metrics</h3>
    <ul>
        <li>Average Risk Score: {risk_avg:.2%}</li>
        <li>Unique Patients Analyzed: {predictions.values('patient').distinct().count()}</li>
    </ul>
    """
    
    report = Report.objects.create(
        title=f'Risk Analysis - {start.strftime("%Y-%m-%d")} to {end.strftime("%Y-%m-%d")}',
        report_type='risk',
        start_date=start,
        end_date=end,
        content=content,
        generated_by=user
    )
    
    return report


def generate_ward_analysis(user):
    """Generate ward analysis report"""
    wards = Ward.objects.filter(is_active=True)
    
    ward_data = []
    for ward in wards:
        ward_data.append({
            'name': ward.name,
            'occupancy': ward.occupancy_rate,
            'infection_rate': ward.infection_rate,
            'risk_score': ward.risk_score
        })
    
    content = f"""
    <h2>Ward Analysis Report</h2>
    <p>Generated: {timezone.now().strftime('%B %d, %Y %H:%M')}</p>
    
    <h3>Ward Overview</h3>
    <table class="table">
        <thead>
            <tr>
                <th>Ward</th>
                <th>Occupancy</th>
                <th>Infection Rate</th>
                <th>Risk Score</th>
            </tr>
        </thead>
        <tbody>
    """
    
    for w in ward_data:
        content += f"""
            <tr>
                <td>{w['name']}</td>
                <td>{w['occupancy']:.1f}%</td>
                <td>{w['infection_rate']:.1f}%</td>
                <td>{w['risk_score']:.2f}</td>
            </tr>
        """
    
    content += """
        </tbody>
    </table>
    """
    
    report = Report.objects.create(
        title=f'Ward Analysis - {timezone.now().strftime("%Y-%m-%d")}',
        report_type='ward',
        content=content,
        generated_by=user
    )
    
    return report


def generate_epidemic_trend(user, start_date=None, end_date=None):
    """Generate epidemic trend report"""
    today = timezone.now().date()
    
    if not start_date:
        start = today - timedelta(days=30)
    else:
        from datetime import datetime
        start = datetime.strptime(start_date, '%Y-%m-%d').date()
    
    if not end_date:
        end = today
    else:
        from datetime import datetime
        end = datetime.strptime(end_date, '%Y-%m-%d').date()
    
    epidemic_data = EpidemicData.objects.filter(
        date__gte=start,
        date__lte=end
    ).order_by('date')
    
    content = f"""
    <h2>Epidemic Trend Report</h2>
    <p>Period: {start.strftime('%B %d, %Y')} - {end.strftime('%B %d, %Y')}</p>
    
    <h3>Summary Statistics</h3>
    <ul>
        <li>Total Data Points: {epidemic_data.count()}</li>
        <li>Total Cases: {epidemic_data.aggregate(total=Sum('daily_cases'))['total'] or 0}</li>
        <li>Average Daily Cases: {epidemic_data.aggregate(avg=Avg('daily_cases'))['avg'] or 0:.0f}</li>
        <li>Average R0: {epidemic_data.aggregate(avg=Avg('reproduction_rate'))['avg'] or 0:.2f}</li>
    </ul>
    """
    
    report = Report.objects.create(
        title=f'Epidemic Trend - {start.strftime("%Y-%m-%d")} to {end.strftime("%Y-%m-%d")}',
        report_type='epidemic',
        start_date=start,
        end_date=end,
        content=content,
        generated_by=user
    )
    
    return report

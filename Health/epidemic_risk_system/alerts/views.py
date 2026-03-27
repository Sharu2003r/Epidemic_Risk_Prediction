from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Count, Q
from .models import Alert, Notification


@login_required
def alert_list(request):
    """List all alerts"""
    alerts = Alert.objects.select_related('patient', 'ward').all()

    type_filter = request.GET.get('type', '')
    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')

    type_aliases = {
        'high_risk': 'warning',
        'outbreak': 'critical',
        'threshold': 'info',
    }
    if type_filter:
        mapped_type = type_aliases.get(type_filter, type_filter)
        if mapped_type in ['critical', 'warning', 'info']:
            alerts = alerts.filter(alert_type=mapped_type)

    if status_filter == 'active':
        alerts = alerts.filter(is_resolved=False, is_acknowledged=False)
    elif status_filter == 'acknowledged':
        alerts = alerts.filter(is_acknowledged=True, is_resolved=False)
    elif status_filter == 'resolved':
        alerts = alerts.filter(is_resolved=True)
    elif status_filter == 'unresolved':
        alerts = alerts.filter(is_resolved=False)
    elif status_filter == 'unacknowledged':
        alerts = alerts.filter(is_acknowledged=False)

    if priority_filter:
        priority_map = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
        resolved_priority = priority_map.get(priority_filter)
        if resolved_priority is None:
            try:
                resolved_priority = int(priority_filter)
            except (TypeError, ValueError):
                resolved_priority = None
        if resolved_priority in [1, 2, 3, 4]:
            alerts = alerts.filter(priority=resolved_priority)

    stats = Alert.objects.aggregate(
        total=Count('id'),
        critical=Count('id', filter=Q(priority=4)),
        high=Count('id', filter=Q(priority=3)),
        medium=Count('id', filter=Q(priority=2)),
        resolved=Count('id', filter=Q(is_resolved=True)),
        unresolved=Count('id', filter=Q(is_resolved=False)),
        unacknowledged=Count('id', filter=Q(is_acknowledged=False)),
    )

    # Pagination
    paginator = Paginator(alerts.order_by('-created_at'), 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'alerts': page_obj.object_list,
        'page_obj': page_obj,
        'stats': stats,
        'alert_type': type_filter,
        'status': status_filter,
        'critical_count': stats['critical'],
        'high_count': stats['high'],
        'medium_count': stats['medium'],
        'resolved_count': stats['resolved'],
        'priority_filter': priority_filter,
        'status_filter': status_filter,
        'type_filter': type_filter,
    }
    return render(request, 'alerts/alert_list.html', context)


@login_required
def alert_detail(request, alert_id):
    """View alert details"""
    alert = get_object_or_404(Alert, id=alert_id)
    
    # Mark as read
    if not alert.is_read:
        alert.mark_as_read()
    
    return render(request, 'alerts/alert_detail.html', {'alert': alert})


@login_required
def acknowledge_alert(request, alert_id):
    """Acknowledge an alert"""
    alert = get_object_or_404(Alert, id=alert_id)
    
    if not alert.is_acknowledged:
        alert.acknowledge(request.user)
        messages.success(request, 'Alert acknowledged successfully.')
    
    return redirect('alert_detail', alert_id=alert_id)


@login_required
def resolve_alert(request, alert_id):
    """Resolve an alert"""
    alert = get_object_or_404(Alert, id=alert_id)
    
    if request.method == 'POST':
        notes = request.POST.get('resolution_notes', '')
        alert.resolve(request.user, notes)
        messages.success(request, 'Alert resolved successfully.')
        return redirect('alert_list')
    
    return render(request, 'alerts/resolve_alert.html', {'alert': alert})


@login_required
def critical_alerts(request):
    """View only critical alerts"""
    alerts = Alert.objects.filter(
        priority=4,
        is_resolved=False
    ).select_related('patient', 'ward').order_by('-created_at')
    
    return render(request, 'alerts/critical_alerts.html', {'alerts': alerts})


@login_required
def notification_list(request):
    """User notifications"""
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(notifications, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'alerts/notifications.html', {
        'page_obj': page_obj,
        'notifications': page_obj.object_list,
    })


@login_required
def mark_notification_read(request, notification_id):
    """Mark notification as read"""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success'})
    return redirect('notification_list')


@login_required
def mark_all_notifications_read(request):
    """Mark all notifications as read"""
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, 'All notifications marked as read.')
    return redirect('notification_list')


# API Endpoints
@login_required
def api_unread_alerts_count(request):
    """Get count of unread alerts"""
    count = Alert.objects.filter(is_resolved=False).count()
    critical_count = Alert.objects.filter(alert_type='critical', is_resolved=False).count()
    
    return JsonResponse({
        'unresolved': count,
        'critical': critical_count
    })


@login_required
def api_recent_alerts(request):
    """Get recent alerts for dashboard"""
    alerts = Alert.objects.filter(is_resolved=False).order_by('-created_at')[:5]
    
    data = [{
        'id': a.id,
        'type': a.alert_type,
        'title': a.title,
        'patient': a.patient.full_name if a.patient else None,
        'created_at': a.created_at.isoformat(),
        'css_class': a.css_class
    } for a in alerts]
    
    return JsonResponse({'alerts': data})

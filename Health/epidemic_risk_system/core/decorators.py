from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect

from .models import UserProfile


DEFAULT_ROLE = 'nurse'
VALID_ROLES = {choice[0] for choice in UserProfile.ROLE_CHOICES}


def get_user_role(user):
    if user.is_superuser:
        return 'admin'

    profile, _ = UserProfile.objects.get_or_create(
        user=user,
        defaults={'role': DEFAULT_ROLE},
    )
    role = profile.role or DEFAULT_ROLE
    if role not in VALID_ROLES:
        return DEFAULT_ROLE
    return role


def require_role(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')

            user_role = get_user_role(request.user)
            if user_role not in allowed_roles:
                messages.error(request, 'You are not authorized to access this page.')
                return redirect('dashboard')

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def admin_only(view_func):
    return require_role('admin')(view_func)


def doctor_access_required(view_func):
    return require_role('admin', 'doctor', 'infection_control')(view_func)


def infection_control_or_admin_required(view_func):
    return require_role('admin', 'infection_control')(view_func)

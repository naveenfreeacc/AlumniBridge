
from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def current_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return 'admin'
    profile = getattr(user, 'profile', None)
    return getattr(profile, 'role', None)


def is_approved_user(user):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, 'profile', None)
    return bool(profile and profile.approval_status in ['approved', 'verified'])


def approved_required(view_func):
    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        profile = getattr(request.user, 'profile', None)
        if request.user.is_superuser or (profile and profile.approval_status in ['approved', 'verified']):
            return view_func(request, *args, **kwargs)
        messages.error(request, 'Your account must be approved before accessing this module.')
        return redirect('dashboard')
    return _wrapped


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            role = current_role(request.user)
            if role in roles or request.user.is_superuser:
                profile = getattr(request.user, 'profile', None)
                if request.user.is_superuser or (profile and profile.approval_status in ['approved', 'verified']) or role == 'admin':
                    return view_func(request, *args, **kwargs)
            messages.error(request, 'You do not have permission to access that page.')
            return redirect('dashboard')
        return _wrapped
    return decorator


def can_edit_owned(user, obj, owner_fields=('posted_by','created_by','uploaded_by','author','student','mentor','interviewer','reviewer')):
    role = current_role(user)
    if role in ['staff', 'admin'] or user.is_superuser:
        return True
    for field in owner_fields:
        if hasattr(obj, field) and getattr(obj, field) == user:
            return True
    return False

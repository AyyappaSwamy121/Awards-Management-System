from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from functools import wraps
from .models import UserProfile

def admin_required(view_func):
    """Decorator to require admin access."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('authentication:login')
        
        # Check if user is admin
        if hasattr(request.user, 'profile') and request.user.profile.is_admin:
            return view_func(request, *args, **kwargs)
        
        # Check if user is superuser
        if request.user.is_superuser:
            return view_func(request, *args, **kwargs)
        
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('ceremonies:home')
    
    return _wrapped_view

def moderator_required(view_func):
    """Decorator to require moderator or admin access."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('authentication:login')
        
        # Check if user is moderator or admin
        if hasattr(request.user, 'profile') and request.user.profile.is_moderator:
            return view_func(request, *args, **kwargs)
        
        # Check if user is superuser
        if request.user.is_superuser:
            return view_func(request, *args, **kwargs)
        
        messages.error(request, 'Access denied. Moderator privileges required.')
        return redirect('ceremonies:home')
    
    return _wrapped_view

def user_required(view_func):
    """Decorator to require authenticated user access."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('authentication:login')
        
        return view_func(request, *args, **kwargs)
    
    return _wrapped_view

def judge_required(view_func):
    """Decorator to require judge access."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('authentication:login')
        
        # Check if user is judge
        if hasattr(request.user, 'profile') and request.user.profile.role == 'judge':
            return view_func(request, *args, **kwargs)
        
        # Check if user is admin (admins can access judge features)
        if hasattr(request.user, 'profile') and request.user.profile.is_admin:
            return view_func(request, *args, **kwargs)
        
        # Check if user is superuser
        if request.user.is_superuser:
            return view_func(request, *args, **kwargs)
        
        messages.error(request, 'Access denied. Judge privileges required.')
        return redirect('ceremonies:home')
    
    return _wrapped_view 
from django.contrib.auth.models import User


def impersonation_context(request):
    """Add impersonation context to all templates."""
    context = {
        'is_impersonating': getattr(request, 'is_impersonating', False),
        'original_user_id': getattr(request, 'original_user_id', None),
    }
    
    # Add original user info if impersonating
    if context['is_impersonating'] and context['original_user_id']:
        try:
            original_user = User.objects.get(id=context['original_user_id'])
            context['original_user'] = original_user
        except User.DoesNotExist:
            context['original_user'] = None
    
    return context


def dashboard_context(request):
    """Add dashboard refresh context to templates."""
    context = {}
    
    # Check if dashboard refresh is needed
    if request.user.is_authenticated:
        dashboard_refresh_needed = request.session.pop('dashboard_refresh_needed', False)
        context['dashboard_refresh_needed'] = dashboard_refresh_needed
    
    return context 
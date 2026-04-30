from django.contrib.auth.models import User
from django.contrib import messages


class ImpersonationMiddleware:
    """Middleware to handle user impersonation functionality."""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Check if there's an impersonation session
        if 'impersonated_user_id' in request.session:
            try:
                # Get the impersonated user
                impersonated_user = User.objects.get(id=request.session['impersonated_user_id'])
                
                # Set the impersonated user as the current user
                request.user = impersonated_user
                
                # Add impersonation info to request
                request.is_impersonating = True
                request.original_user_id = request.session.get('original_user_id')
                
            except User.DoesNotExist:
                # Clear invalid impersonation session
                request.session.pop('impersonated_user_id', None)
                request.session.pop('original_user_id', None)
                request.is_impersonating = False
        
        response = self.get_response(request)
        return response 
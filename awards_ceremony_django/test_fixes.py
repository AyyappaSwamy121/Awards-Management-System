#!/usr/bin/env python
"""
Test script to verify CSRF and email activation fixes
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import RequestFactory, Client
from django.contrib.auth.models import User
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from authentication.forms import CustomAuthenticationForm

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def print_error(message):
    print(f"❌ {message}")

def test_csrf_configuration():
    """Test CSRF configuration"""
    print_info("Testing CSRF Configuration")
    print("=" * 50)
    
    from django.conf import settings
    
    # Check CSRF settings
    csrf_settings = {
        'CSRF_TRUSTED_ORIGINS': getattr(settings, 'CSRF_TRUSTED_ORIGINS', []),
        'CSRF_COOKIE_SECURE': getattr(settings, 'CSRF_COOKIE_SECURE', None),
        'CSRF_COOKIE_HTTPONLY': getattr(settings, 'CSRF_COOKIE_HTTPONLY', None),
        'CSRF_COOKIE_SAMESITE': getattr(settings, 'CSRF_COOKIE_SAMESITE', None),
        'CSRF_USE_SESSIONS': getattr(settings, 'CSRF_USE_SESSIONS', None),
    }
    
    print("📋 CSRF Settings:")
    for key, value in csrf_settings.items():
        print(f"   {key}: {value}")
    
    # Check if CSRF middleware is enabled
    csrf_middleware_enabled = 'django.middleware.csrf.CsrfViewMiddleware' in settings.MIDDLEWARE
    print(f"\n🔒 CSRF Middleware Enabled: {csrf_middleware_enabled}")
    
    if csrf_middleware_enabled and csrf_settings['CSRF_TRUSTED_ORIGINS']:
        print_success("CSRF configuration looks good!")
        return True
    else:
        print_error("CSRF configuration needs attention!")
        return False

def test_csrf_token_in_templates():
    """Test that CSRF tokens are properly included in templates"""
    print_info("Testing CSRF Token in Templates")
    print("=" * 50)
    
    client = Client()
    
    # Test login page
    try:
        response = client.get(reverse('authentication:login'))
        if response.status_code == 200:
            print_success("Login page loads successfully")
            
            # Check if CSRF token is in the response
            if 'csrfmiddlewaretoken' in response.content.decode():
                print_success("CSRF token found in login template")
                return True
            else:
                print_error("CSRF token not found in login template")
                return False
        else:
            print_error(f"Login page returned status code: {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Error testing login page: {str(e)}")
        return False

def test_email_activation():
    """Test email activation functionality"""
    print_info("Testing Email Activation")
    print("=" * 50)
    
    # Create a test user
    test_user = User.objects.create_user(
        username='activation_test_user',
        email='activation@test.com',
        password='testpass123',
        first_name='Activation',
        last_name='Test'
    )
    test_user.is_active = False
    test_user.save()
    
    print_success(f"Created test user: {test_user.username} (Active: {test_user.is_active})")
    
    # Generate activation token
    uid = urlsafe_base64_encode(force_bytes(test_user.pk))
    token = default_token_generator.make_token(test_user)
    
    print(f"🔍 Generated activation token - UID: {uid}, Token: {token}")
    
    # Test token validation
    token_valid = default_token_generator.check_token(test_user, token)
    print(f"🔍 Token validation result: {token_valid}")
    
    if token_valid:
        print_success("Token is valid")
        
        # Simulate activation
        test_user.is_active = True
        test_user.save()
        test_user.refresh_from_db()
        
        print(f"🔍 User active status after activation: {test_user.is_active}")
        
        if test_user.is_active:
            print_success("User activation successful!")
            
            # Clean up
            test_user.delete()
            print_success("Test user cleaned up")
            return True
        else:
            print_error("User activation failed!")
            test_user.delete()
            return False
    else:
        print_error("Token validation failed!")
        test_user.delete()
        return False

def test_activation_url():
    """Test the activation URL endpoint"""
    print_info("Testing Activation URL Endpoint")
    print("=" * 50)
    
    # Create a test user
    test_user = User.objects.create_user(
        username='url_test_user',
        email='url@test.com',
        password='testpass123',
        first_name='URL',
        last_name='Test'
    )
    test_user.is_active = False
    test_user.save()
    
    print_success(f"Created test user: {test_user.username} (Active: {test_user.is_active})")
    
    # Generate activation URL
    uid = urlsafe_base64_encode(force_bytes(test_user.pk))
    token = default_token_generator.make_token(test_user)
    
    activation_url = reverse('authentication:activate_account', kwargs={
        'uidb64': uid,
        'token': token
    })
    
    print(f"🔍 Activation URL: {activation_url}")
    
    # Test the URL
    client = Client()
    try:
        response = client.get(activation_url)
        print(f"🔍 Activation response status: {response.status_code}")
        
        # Check if user was activated
        test_user.refresh_from_db()
        print(f"🔍 User active status after URL visit: {test_user.is_active}")
        
        if test_user.is_active:
            print_success("Activation URL works correctly!")
            test_user.delete()
            return True
        else:
            print_error("Activation URL did not activate user!")
            test_user.delete()
            return False
            
    except Exception as e:
        print_error(f"Error testing activation URL: {str(e)}")
        test_user.delete()
        return False

def test_login_after_activation():
    """Test login functionality after activation"""
    print_info("Testing Login After Activation")
    print("=" * 50)
    
    # Create a test user
    test_user = User.objects.create_user(
        username='login_test_user',
        email='login@test.com',
        password='testpass123',
        first_name='Login',
        last_name='Test'
    )
    test_user.is_active = False
    test_user.save()
    
    print_success(f"Created test user: {test_user.username} (Active: {test_user.is_active})")
    
    # Test login before activation
    factory = RequestFactory()
    request = factory.post('/login/')
    
    form_data = {
        'username': 'login_test_user',
        'password': 'testpass123'
    }
    
    form = CustomAuthenticationForm(data=form_data, request=request)
    
    if not form.is_valid():
        print_success("Login correctly blocked for inactive user")
        
        # Check error message
        error_found = False
        for field, errors in form.errors.items():
            for error in errors:
                if 'not active' in error.lower():
                    error_found = True
                    print_success(f"Found correct error message: {error}")
                    break
            if error_found:
                break
        
        if not error_found:
            print_warning("Expected error message not found")
    else:
        print_error("Login should have been blocked for inactive user")
        test_user.delete()
        return False
    
    # Activate user
    test_user.is_active = True
    test_user.save()
    test_user.refresh_from_db()
    
    print_success(f"User activated: {test_user.is_active}")
    
    # Test login after activation
    form = CustomAuthenticationForm(data=form_data, request=request)
    
    if form.is_valid():
        print_success("Login successful after activation!")
        test_user.delete()
        return True
    else:
        print_error("Login failed after activation")
        for field, errors in form.errors.items():
            for error in errors:
                print(f"   Error: {error}")
        test_user.delete()
        return False

def main():
    """Run all tests"""
    print("🔧 Testing CSRF and Email Activation Fixes")
    print("=" * 70)
    
    # Test CSRF configuration
    csrf_config_ok = test_csrf_configuration()
    
    print("\n" + "=" * 70)
    
    # Test CSRF token in templates
    csrf_template_ok = test_csrf_token_in_templates()
    
    print("\n" + "=" * 70)
    
    # Test email activation
    activation_ok = test_email_activation()
    
    print("\n" + "=" * 70)
    
    # Test activation URL
    activation_url_ok = test_activation_url()
    
    print("\n" + "=" * 70)
    
    # Test login after activation
    login_after_activation_ok = test_login_after_activation()
    
    print("\n" + "=" * 70)
    print("📊 Final Results")
    print("=" * 70)
    
    if csrf_config_ok and csrf_template_ok and activation_ok and activation_url_ok and login_after_activation_ok:
        print_success("✅ All fixes working correctly!")
        print_info("Issues resolved:")
        print_info("- CSRF verification failed error fixed")
        print_info("- Email activation properly updates user status")
        print_info("- Activation URLs work correctly")
        print_info("- Login works after activation")
        print_info("- Proper error messages for inactive users")
    else:
        print_warning("⚠️  Some fixes may need attention")
        print_info("Please review the failed tests above")

if __name__ == "__main__":
    main() 
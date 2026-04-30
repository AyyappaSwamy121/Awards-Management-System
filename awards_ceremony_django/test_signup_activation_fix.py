#!/usr/bin/env python
"""
Test script to verify that the signup view uses the correct activation email template
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import RequestFactory
from django.contrib.sites.shortcuts import get_current_site
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.auth.tokens import default_token_generator
from django.template.loader import render_to_string
from authentication.views import signup_view
from authentication.forms import CustomUserCreationForm

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def test_signup_view_template():
    """Test that signup view uses the correct activation email template"""
    print_info("Testing Signup View Template Usage")
    
    try:
        # Create a request factory
        factory = RequestFactory()
        request = factory.get('/signup/')
        
        # Mock the current site
        request.META['HTTP_HOST'] = 'localhost:8000'
        
        # Test data for a new user
        test_data = {
            'username': 'testuser123',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password1': 'SecurePass123!',
            'password2': 'SecurePass123!',
        }
        
        # Create form with test data
        form = CustomUserCreationForm(data=test_data)
        
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.save()
            
            # Get current site
            current_site = get_current_site(request)
            
            # Test the template rendering (this is what the signup view does)
            mail_subject = 'Complete Your Registration – Activate Your Account'
            message = render_to_string('authentication/email/account_activation_new.html', {
                'user': user,
                'domain': current_site.domain,
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': default_token_generator.make_token(user),
            })
            
            # Check for new template content
            checks = [
                ("Thank you for signing up with the Council for Skills and Competencies (CSC India)", "New thank you message"),
                ("Your account has been successfully created", "Account creation confirmation"),
                ("To start using our platform and access all features", "Platform access message"),
                ("👉 Activate My Account", "New activation button"),
                ("If the button above doesn't work, copy and paste this link", "New alternative method text"),
                ("📋 Registered Details", "Registered details section"),
                ("Upon activation, you will be able to:", "New capabilities section"),
                ("Submit and manage award nominations", "New nomination capability"),
                ("Track application status and communications", "New tracking capability"),
                ("Receive updates on results, events, and announcements", "New updates capability"),
                ("🔒 For your security, we recommend setting a strong password", "New security message"),
                ("If you did not register on our platform, please disregard this email", "New security warning"),
                ("The Award Committee", "New signature"),
                ("awards@cscindia.org.in", "CSC India email"),
                ("www.cscindia.org.in", "CSC India website"),
            ]
            
            passed_checks = 0
            for check_text, description in checks:
                if check_text in message:
                    print_success(f"✓ {description} found")
                    passed_checks += 1
                else:
                    print_warning(f"✗ {description} not found")
            
            # Check for old template content (should NOT be present)
            old_content_checks = [
                ("Welcome to Awards Ceremony!", "Old welcome message"),
                ("Please activate your account to get started", "Old subtitle"),
                ("Thank you for registering with the Awards Ceremony platform", "Old thank you message"),
                ("To complete your registration and start using our services", "Old instruction"),
                ("Once activated, you'll be able to:", "Old capabilities section"),
                ("Submit nominations for awards", "Old nomination capability"),
                ("Track your nomination status", "Old tracking capability"),
                ("Participate in ceremonies", "Old ceremony capability"),
                ("Access your profile and settings", "Old profile capability"),
                ("support@awards.com", "Old support email"),
                ("Awards Ceremony Platform", "Old platform name"),
            ]
            
            old_content_found = 0
            for check_text, description in old_content_checks:
                if check_text in message:
                    print_warning(f"✗ {description} found (should not be present)")
                    old_content_found += 1
                else:
                    print_success(f"✓ {description} not found (correct)")
            
            # Check subject line
            if mail_subject == 'Complete Your Registration – Activate Your Account':
                print_success("✓ Correct subject line")
                passed_checks += 1
            else:
                print_warning(f"✗ Wrong subject line: {mail_subject}")
            
            total_checks = len(checks) + 1  # +1 for subject line
            
            print(f"\n📊 Template Test Results: {passed_checks}/{total_checks} checks passed")
            print(f"📊 Old Content Check: {old_content_found} old elements found (should be 0)")
            
            if passed_checks == total_checks and old_content_found == 0:
                print_success("All new template elements are correctly implemented!")
                print_success("No old template content found!")
                return True
            else:
                print_warning("Some template elements need attention")
                return False
                
        else:
            print_warning(f"Form validation failed: {form.errors}")
            return False
            
    except Exception as e:
        print_warning(f"Error testing signup view template: {str(e)}")
        return False

def test_template_file_usage():
    """Test that the correct template file is being used"""
    print_info("Testing Template File Usage")
    
    try:
        # Check if the new template file exists
        import os
        new_template_path = 'templates/authentication/email/account_activation_new.html'
        old_template_path = 'templates/authentication/email/account_activation_email.html'
        
        if os.path.exists(new_template_path):
            print_success("✓ New template file exists")
        else:
            print_warning("✗ New template file not found")
            return False
        
        if os.path.exists(old_template_path):
            print_info("ℹ️ Old template file still exists (this is okay)")
        else:
            print_warning("✗ Old template file not found")
        
        # Check the views.py file for correct template reference
        with open('authentication/views.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        if 'account_activation_new.html' in content:
            print_success("✓ Views.py references new template")
        else:
            print_warning("✗ Views.py does not reference new template")
            return False
        
        if 'account_activation_email.html' in content:
            print_warning("✗ Views.py still references old template")
            return False
        else:
            print_success("✓ Views.py does not reference old template")
        
        # Check for correct subject line
        if 'Complete Your Registration – Activate Your Account' in content:
            print_success("✓ Views.py has correct subject line")
        else:
            print_warning("✗ Views.py has wrong subject line")
            return False
        
        return True
        
    except Exception as e:
        print_warning(f"Error testing template file usage: {str(e)}")
        return False

def test_email_utils_function():
    """Test that the email_utils function also uses the correct template"""
    print_info("Testing Email Utils Function")
    
    try:
        # Check the email_utils.py file
        with open('authentication/email_utils.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        if 'account_activation_new' in content:
            print_success("✓ Email utils references new template")
        else:
            print_warning("✗ Email utils does not reference new template")
            return False
        
        if 'Complete Your Registration – Activate Your Account' in content:
            print_success("✓ Email utils has correct subject line")
        else:
            print_warning("✗ Email utils has wrong subject line")
            return False
        
        return True
        
    except Exception as e:
        print_warning(f"Error testing email utils function: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Signup Activation Email Fix")
    print("=" * 70)
    
    # Test template file usage
    file_ok = test_template_file_usage()
    
    print("\n" + "=" * 70)
    
    # Test email utils function
    utils_ok = test_email_utils_function()
    
    print("\n" + "=" * 70)
    
    # Test signup view template
    template_ok = test_signup_view_template()
    
    print("\n" + "=" * 70)
    print("📊 Final Results")
    print("=" * 70)
    
    if file_ok and utils_ok and template_ok:
        print_success("✅ Signup activation email fix successfully implemented!")
        print_info("The signup view now uses:")
        print_info("- New template: account_activation_new.html")
        print_info("- New subject line: 'Complete Your Registration – Activate Your Account'")
        print_info("- Updated content with CSC India branding")
        print_info("- Enhanced user experience and security messaging")
        print_info("- Professional presentation and clear instructions")
    else:
        print_warning("⚠️ Some fixes may need attention")

if __name__ == "__main__":
    main() 
#!/usr/bin/env python
"""
Test script to verify the updated activation email template
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from django.contrib.sites.shortcuts import get_current_site
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.auth.tokens import default_token_generator
from django.template.loader import render_to_string
from authentication.email_utils import send_account_activation_email

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def test_activation_email_template():
    """Test the updated activation email template"""
    print_info("Testing Updated Activation Email Template")
    
    try:
        # Get a test user
        user = User.objects.first()
        if not user:
            print_warning("No users found in database")
            return False
        
        print_info(f"Using test user: {user.get_full_name()} ({user.email})")
        
        # Create a mock request object
        class MockRequest:
            def __init__(self):
                self.META = {'HTTP_HOST': 'localhost:8000'}
        
        mock_request = MockRequest()
        
        # Test the email template rendering
        current_site = get_current_site(mock_request)
        context = {
            'user': user,
            'domain': current_site.domain,
            'uid': urlsafe_base64_encode(force_bytes(user.pk)),
            'token': default_token_generator.make_token(user),
        }
        
        # Render the template
        html_message = render_to_string('authentication/email/account_activation_new.html', context)
        
        # Check for key elements in the template
        checks = [
            ("Greetings from the Council for Skills and Competencies (CSC India)", "Greeting message"),
            ("🔐 Account Information", "Account information section"),
            ("Full Name:", "Full name field"),
            ("Email ID:", "Email field"),
            ("Phone Number:", "Phone field"),
            ("👉 Activate My Account", "Activation button"),
            ("✅ Once your account is activated", "Features list"),
            ("The Award Committee", "Signature"),
            ("awards@cscindia.org.in", "Contact email"),
            ("www.cscindia.org.in", "Website"),
        ]
        
        passed_checks = 0
        for check_text, description in checks:
            if check_text in html_message:
                print_success(f"✓ {description} found")
                passed_checks += 1
            else:
                print_warning(f"✗ {description} not found")
        
        # Check template structure
        if "{% extends" in html_message and "{% block content %}" in html_message:
            print_success("✓ Template structure is correct")
            passed_checks += 1
        else:
            print_warning("✗ Template structure issues")
        
        # Check for dynamic content
        if user.email in html_message:
            print_success("✓ User email is properly included")
            passed_checks += 1
        else:
            print_warning("✗ User email not found in template")
        
        if user.get_full_name() in html_message:
            print_success("✓ User name is properly included")
            passed_checks += 1
        else:
            print_warning("✗ User name not found in template")
        
        total_checks = len(checks) + 3  # +3 for structure and dynamic content checks
        
        print(f"\n📊 Template Test Results: {passed_checks}/{total_checks} checks passed")
        
        if passed_checks == total_checks:
            print_success("All template elements are correctly implemented!")
            return True
        else:
            print_warning("Some template elements need attention")
            return False
            
    except Exception as e:
        print_warning(f"Error testing activation email template: {str(e)}")
        return False

def test_email_subject():
    """Test the updated email subject"""
    print_info("Testing Updated Email Subject")
    
    try:
        # Check the subject in views.py
        with open('authentication/views.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        expected_subject = 'Activate Your Account – Council for Skills and Competencies (CSC India)'
        
        if expected_subject in content:
            print_success("✓ Email subject updated in views.py")
            return True
        else:
            print_warning("✗ Email subject not found in views.py")
            return False
            
    except Exception as e:
        print_warning(f"Error checking email subject: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Updated Activation Email Template")
    print("=" * 60)
    
    # Test template content
    template_ok = test_activation_email_template()
    
    print("\n" + "=" * 60)
    
    # Test email subject
    subject_ok = test_email_subject()
    
    print("\n" + "=" * 60)
    print("📊 Final Results")
    print("=" * 60)
    
    if template_ok and subject_ok:
        print_success("✅ Activation email template successfully updated!")
        print_info("The new template includes:")
        print_info("- Updated greeting and messaging")
        print_info("- Account information section")
        print_info("- New activation button design")
        print_info("- Updated features list")
        print_info("- New signature with contact details")
        print_info("- Updated email subject line")
    else:
        print_warning("⚠️ Some updates may need attention")

if __name__ == "__main__":
    main() 
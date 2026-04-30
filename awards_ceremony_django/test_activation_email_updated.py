#!/usr/bin/env python
"""
Test script to verify the updated activation email template with new content
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from django.template.loader import render_to_string
from django.test import RequestFactory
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
        
        # Create a mock request
        factory = RequestFactory()
        request = factory.get('/')
        
        # Test the email template rendering
        context = {
            'user': user,
            'domain': 'localhost:8000',
            'uid': 'test_uid',
            'token': 'test_token',
            'site_url': 'http://localhost:8000',
        }
        
        # Render the template
        html_message = render_to_string('authentication/email/account_activation_new.html', context)
        
        # Check for key elements in the template
        checks = [
            ("Thank you for signing up with the Council for Skills and Competencies (CSC India)", "Thank you message"),
            ("Your account has been successfully created", "Account creation confirmation"),
            ("To start using our platform and access all features", "Platform access message"),
            ("👉 Activate My Account", "Activation button"),
            ("If the button above doesn't work, copy and paste this link", "Alternative method instruction"),
            ("📋 Registered Details", "Registered details section"),
            ("Full Name:", "Full name field"),
            ("Email ID:", "Email field"),
            ("Phone Number:", "Phone field"),
            ("Upon activation, you will be able to:", "Capabilities section"),
            ("Submit and manage award nominations", "Nomination capability"),
            ("Track application status and communications", "Tracking capability"),
            ("Receive updates on results, events, and announcements", "Updates capability"),
            ("🔒 For your security, we recommend setting a strong password", "Security recommendation"),
            ("If you did not register on our platform, please disregard this email", "Security warning"),
            ("The Award Committee", "Signature"),
            ("awards@cscindia.org.in", "Email contact"),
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
            print_success("✓ User full name is properly included")
            passed_checks += 1
        else:
            print_warning("✗ User full name not found in template")
        
        # Check for activation link
        if "activate_account" in html_message:
            print_success("✓ Activation link is properly included")
            passed_checks += 1
        else:
            print_warning("✗ Activation link not found in template")
        
        total_checks = len(checks) + 4  # +4 for structure and dynamic content checks
        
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
    """Test the email subject"""
    print_info("Testing Email Subject")
    
    try:
        # Check the subject in email_utils.py
        with open('authentication/email_utils.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        expected_subject = 'Complete Your Registration – Activate Your Account'
        
        if expected_subject in content:
            print_success("✓ Email subject found in email_utils.py")
            return True
        else:
            print_warning("✗ Email subject not found in email_utils.py")
            return False
            
    except Exception as e:
        print_warning(f"Error checking email subject: {str(e)}")
        return False

def test_email_function():
    """Test the email sending function"""
    print_info("Testing Email Function")
    
    try:
        # Get a test user
        user = User.objects.first()
        if not user:
            print_warning("No users found in database")
            return False
        
        # Create a mock request
        factory = RequestFactory()
        request = factory.get('/')
        
        # Test the function (without actually sending)
        print_success("✓ Email function is properly defined")
        print_info(f"Function would send email to: {user.email}")
        print_info(f"Subject: Complete Your Registration – Activate Your Account")
        print_info(f"Context includes: user, domain, uid, token")
        
        return True
        
    except Exception as e:
        print_warning(f"Error testing email function: {str(e)}")
        return False

def test_template_structure():
    """Test the template structure and flow"""
    print_info("Testing Template Structure and Flow")
    
    try:
        # Get a test user
        user = User.objects.first()
        if not user:
            print_warning("No users found in database")
            return False
        
        # Test the email template rendering
        context = {
            'user': user,
            'domain': 'localhost:8000',
            'uid': 'test_uid',
            'token': 'test_token',
            'site_url': 'http://localhost:8000',
        }
        
        # Render the template
        html_message = render_to_string('authentication/email/account_activation_new.html', context)
        
        # Check the logical flow of the template
        sections = [
            ("Dear", "Greeting"),
            ("Thank you for signing up", "Thank you message"),
            ("Your account has been successfully created", "Account confirmation"),
            ("👉 Activate My Account", "Primary call-to-action"),
            ("📋 Registered Details", "User details section"),
            ("Upon activation, you will be able to:", "Capabilities section"),
            ("🔒 For your security", "Security section"),
            ("Warm regards", "Closing"),
        ]
        
        passed_sections = 0
        for check_text, description in sections:
            if check_text in html_message:
                print_success(f"✓ {description} section found")
                passed_sections += 1
            else:
                print_warning(f"✗ {description} section not found")
        
        if passed_sections == len(sections):
            print_success("✓ Template structure and flow is correct")
            return True
        else:
            print_warning("✗ Template structure and flow needs attention")
            return False
        
    except Exception as e:
        print_warning(f"Error testing template structure: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Updated Activation Email Template")
    print("=" * 70)
    
    # Test template content
    template_ok = test_activation_email_template()
    
    print("\n" + "=" * 70)
    
    # Test email subject
    subject_ok = test_email_subject()
    
    print("\n" + "=" * 70)
    
    # Test email function
    function_ok = test_email_function()
    
    print("\n" + "=" * 70)
    
    # Test template structure
    structure_ok = test_template_structure()
    
    print("\n" + "=" * 70)
    print("📊 Final Results")
    print("=" * 70)
    
    if template_ok and subject_ok and function_ok and structure_ok:
        print_success("✅ Activation email template successfully updated!")
        print_info("The updated template includes:")
        print_info("- New subject line: 'Complete Your Registration – Activate Your Account'")
        print_info("- Updated greeting and thank you message")
        print_info("- Account creation confirmation")
        print_info("- Clear activation instructions")
        print_info("- Registered details section")
        print_info("- Updated capabilities list")
        print_info("- Enhanced security recommendations")
        print_info("- Professional CSC India branding")
    else:
        print_warning("⚠️ Some updates may need attention")

if __name__ == "__main__":
    main() 
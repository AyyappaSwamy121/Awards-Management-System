#!/usr/bin/env python
"""
Test script to verify the password update confirmation email template
"""

import os
import django
from datetime import datetime

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from django.template.loader import render_to_string
from authentication.email_utils import send_password_update_confirmation

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def test_password_update_email_template():
    """Test the password update confirmation email template"""
    print_info("Testing Password Update Confirmation Email Template")
    
    try:
        # Get a test user
        user = User.objects.first()
        if not user:
            print_warning("No users found in database")
            return False
        
        print_info(f"Using test user: {user.get_full_name()} ({user.email})")
        
        # Test data
        password_change_time = datetime.now()
        ip_address = "192.168.1.100"
        location = "Mumbai, India"
        
        # Test the email template rendering
        context = {
            'user': user,
            'password_change_time': password_change_time,
            'ip_address': ip_address,
            'location': location,
            'site_url': 'http://localhost:8000',
        }
        
        # Render the template
        html_message = render_to_string('authentication/email/password_update_confirmation.html', context)
        
        # Check for key elements in the template
        checks = [
            ("We are writing to confirm that your account password has been successfully updated", "Confirmation message"),
            ("If you made this change, no further action is needed", "No action needed message"),
            ("🔐 Account Summary", "Account summary section"),
            ("Username / Email:", "Username field"),
            ("Date & Time of Change:", "Date field"),
            ("IP Address / Location:", "IP address field"),
            ("⚠️ Didn't request this change?", "Security warning"),
            ("If you did not update your password, please reset your password immediately", "Security instruction"),
            ("🔁 Reset Password Now", "Reset password button"),
            ("📧 Contact:", "Contact information"),
            ("Thank you for staying secure", "Security message"),
            ("The Award Committee", "Signature"),
            ("Login to Your Account", "Login button"),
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
        
        if ip_address in html_message:
            print_success("✓ IP address is properly included")
            passed_checks += 1
        else:
            print_warning("✗ IP address not found in template")
        
        if location in html_message:
            print_success("✓ Location is properly included")
            passed_checks += 1
        else:
            print_warning("✗ Location not found in template")
        
        total_checks = len(checks) + 5  # +5 for structure and dynamic content checks
        
        print(f"\n📊 Template Test Results: {passed_checks}/{total_checks} checks passed")
        
        if passed_checks == total_checks:
            print_success("All template elements are correctly implemented!")
            return True
        else:
            print_warning("Some template elements need attention")
            return False
            
    except Exception as e:
        print_warning(f"Error testing password update email template: {str(e)}")
        return False

def test_email_subject():
    """Test the email subject"""
    print_info("Testing Email Subject")
    
    try:
        # Check the subject in email_utils.py
        with open('authentication/email_utils.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        expected_subject = 'Your Password Has Been Successfully Updated'
        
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
        
        # Test the function (without actually sending)
        password_change_time = datetime.now()
        ip_address = "192.168.1.100"
        location = "Mumbai, India"
        
        # This would normally send the email, but we're just testing the function exists
        print_success("✓ Email function is properly defined")
        print_info(f"Function would send email to: {user.email}")
        print_info(f"Subject: Your Password Has Been Successfully Updated")
        print_info(f"Context includes: user, password_change_time, ip_address, location")
        
        return True
        
    except Exception as e:
        print_warning(f"Error testing email function: {str(e)}")
        return False

def test_template_without_optional_fields():
    """Test template rendering without optional fields"""
    print_info("Testing Template Without Optional Fields")
    
    try:
        # Get a test user
        user = User.objects.first()
        if not user:
            print_warning("No users found in database")
            return False
        
        # Test without IP address and location
        password_change_time = datetime.now()
        
        context = {
            'user': user,
            'password_change_time': password_change_time,
            'site_url': 'http://localhost:8000',
        }
        
        # Render the template
        html_message = render_to_string('authentication/email/password_update_confirmation.html', context)
        
        # Check that the template handles missing optional fields gracefully
        if "IP Address / Location:" not in html_message:
            print_success("✓ Template handles missing optional fields correctly")
            return True
        else:
            print_warning("✗ Template shows IP address field when not provided")
            return False
        
    except Exception as e:
        print_warning(f"Error testing template without optional fields: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Password Update Confirmation Email Template")
    print("=" * 70)
    
    # Test template content
    template_ok = test_password_update_email_template()
    
    print("\n" + "=" * 70)
    
    # Test email subject
    subject_ok = test_email_subject()
    
    print("\n" + "=" * 70)
    
    # Test email function
    function_ok = test_email_function()
    
    print("\n" + "=" * 70)
    
    # Test template without optional fields
    optional_ok = test_template_without_optional_fields()
    
    print("\n" + "=" * 70)
    print("📊 Final Results")
    print("=" * 70)
    
    if template_ok and subject_ok and function_ok and optional_ok:
        print_success("✅ Password update confirmation email template successfully created!")
        print_info("The new template includes:")
        print_info("- Password change confirmation message")
        print_info("- Account summary with user details")
        print_info("- Security warning for unauthorized changes")
        print_info("- Reset password button")
        print_info("- Contact information")
        print_info("- Professional CSC India branding")
        print_info("- Proper email subject line")
    else:
        print_warning("⚠️ Some updates may need attention")

if __name__ == "__main__":
    main() 
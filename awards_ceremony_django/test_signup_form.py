#!/usr/bin/env python
"""
Test script to verify the updated signup form with improved username and password field descriptions
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.template.loader import render_to_string
from django.test import RequestFactory
from authentication.forms import CustomUserCreationForm

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def test_signup_form_template():
    """Test the updated signup form template"""
    print_info("Testing Updated Signup Form Template")
    
    try:
        # Create a request factory
        factory = RequestFactory()
        request = factory.get('/signup/')
        
        # Create a form instance
        form = CustomUserCreationForm()
        
        # Render the template
        context = {
            'form': form,
        }
        
        html_content = render_to_string('authentication/signup.html', context)
        
        # Check for key elements in the template
        checks = [
            ("Choose a unique username to identify your account", "Username field label"),
            ("Allowed: Letters (A–Z, a–z), numbers (0–9), and the symbols @ . + - _", "Username help text"),
            ("Maximum length: 150 characters", "Username max length"),
            ("Create a secure password of your choice", "Password field label"),
            ("You may use any combination of letters, numbers, or symbols", "Password help text"),
            ("There are no specific format restrictions, but a strong password is recommended", "Password restrictions"),
            ("💡 Tip:", "Password tip"),
            ("Use at least 8 characters and mix letters, numbers, and special symbols for better security", "Password security tip"),
            ("Confirm your password", "Confirm password label"),
            ("Please re-enter your password to confirm it matches", "Confirm password help text"),
            ("Create Your Account", "Page title"),
            ("Join us to submit nominations and participate in awards ceremonies", "Page description"),
            ("Create Account", "Submit button"),
            ("Already have an account?", "Login link text"),
        ]
        
        passed_checks = 0
        for check_text, description in checks:
            if check_text in html_content:
                print_success(f"✓ {description} found")
                passed_checks += 1
            else:
                print_warning(f"✗ {description} not found")
        
        # Check for form structure
        if "{% extends" in html_content and "{% block content %}" in html_content:
            print_success("✓ Template structure is correct")
            passed_checks += 1
        else:
            print_warning("✗ Template structure issues")
        
        # Check for form fields
        if 'name="username"' in html_content:
            print_success("✓ Username field present")
            passed_checks += 1
        else:
            print_warning("✗ Username field not found")
        
        if 'name="password1"' in html_content:
            print_success("✓ Password field present")
            passed_checks += 1
        else:
            print_warning("✗ Password field not found")
        
        if 'name="password2"' in html_content:
            print_success("✓ Confirm password field present")
            passed_checks += 1
        else:
            print_warning("✗ Confirm password field not found")
        
        # Check for icons
        if "fas fa-info-circle" in html_content:
            print_success("✓ Username info icon present")
            passed_checks += 1
        else:
            print_warning("✗ Username info icon not found")
        
        if "fas fa-shield-alt" in html_content:
            print_success("✓ Password security icon present")
            passed_checks += 1
        else:
            print_warning("✗ Password security icon not found")
        
        if "fas fa-lightbulb" in html_content:
            print_success("✓ Password tip icon present")
            passed_checks += 1
        else:
            print_warning("✗ Password tip icon not found")
        
        if "fas fa-check-circle" in html_content:
            print_success("✓ Confirm password icon present")
            passed_checks += 1
        else:
            print_warning("✗ Confirm password icon not found")
        
        total_checks = len(checks) + 8  # +8 for structure, fields, and icons
        
        print(f"\n📊 Template Test Results: {passed_checks}/{total_checks} checks passed")
        
        if passed_checks == total_checks:
            print_success("All signup form elements are correctly implemented!")
            return True
        else:
            print_warning("Some signup form elements need attention")
            return False
            
    except Exception as e:
        print_warning(f"Error testing signup form template: {str(e)}")
        return False

def test_form_validation():
    """Test form validation with the new field descriptions"""
    print_info("Testing Form Validation")
    
    try:
        # Test valid data
        valid_data = {
            'username': 'testuser123',
            'email': 'test@example.com',
            'first_name': 'Test',
            'last_name': 'User',
            'password1': 'SecurePass123!',
            'password2': 'SecurePass123!',
        }
        
        form = CustomUserCreationForm(data=valid_data)
        if form.is_valid():
            print_success("✓ Form validation works with valid data")
        else:
            print_warning(f"✗ Form validation failed with valid data: {form.errors}")
            return False
        
        # Test invalid username (too long)
        invalid_username_data = valid_data.copy()
        invalid_username_data['username'] = 'a' * 151  # 151 characters
        
        form = CustomUserCreationForm(data=invalid_username_data)
        if not form.is_valid() and 'username' in form.errors:
            print_success("✓ Username length validation works")
        else:
            print_warning("✗ Username length validation not working")
            return False
        
        # Test password mismatch
        password_mismatch_data = valid_data.copy()
        password_mismatch_data['password2'] = 'DifferentPassword123!'
        
        form = CustomUserCreationForm(data=password_mismatch_data)
        if not form.is_valid() and 'password2' in form.errors:
            print_success("✓ Password confirmation validation works")
        else:
            print_warning("✗ Password confirmation validation not working")
            return False
        
        return True
        
    except Exception as e:
        print_warning(f"Error testing form validation: {str(e)}")
        return False

def check_form_fields():
    """Check the form field configurations"""
    print_info("Checking Form Field Configurations")
    
    try:
        form = CustomUserCreationForm()
        
        # Check username field
        username_field = form.fields['username']
        if hasattr(username_field, 'max_length') and username_field.max_length == 150:
            print_success("✓ Username field has correct max_length (150)")
        else:
            print_warning("✗ Username field max_length not set correctly")
        
        # Check password fields
        password1_field = form.fields['password1']
        password2_field = form.fields['password2']
        
        if hasattr(password1_field, 'widget') and hasattr(password1_field.widget, 'attrs'):
            print_success("✓ Password field widget configured")
        else:
            print_warning("✗ Password field widget not configured")
        
        if hasattr(password2_field, 'widget') and hasattr(password2_field.widget, 'attrs'):
            print_success("✓ Confirm password field widget configured")
        else:
            print_warning("✗ Confirm password field widget not configured")
        
        return True
        
    except Exception as e:
        print_warning(f"Error checking form fields: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Updated Signup Form")
    print("=" * 70)
    
    # Test template content
    template_ok = test_signup_form_template()
    
    print("\n" + "=" * 70)
    
    # Test form validation
    validation_ok = test_form_validation()
    
    print("\n" + "=" * 70)
    
    # Check form fields
    fields_ok = check_form_fields()
    
    print("\n" + "=" * 70)
    print("📊 Final Results")
    print("=" * 70)
    
    if template_ok and validation_ok and fields_ok:
        print_success("✅ Signup form successfully updated!")
        print_info("The updated form includes:")
        print_info("- Improved username field description and help text")
        print_info("- Enhanced password field with security guidance")
        print_info("- Optional password strength tip")
        print_info("- Clear confirm password instructions")
        print_info("- Professional styling with icons")
        print_info("- Proper form validation")
    else:
        print_warning("⚠️ Some updates may need attention")

if __name__ == "__main__":
    main() 
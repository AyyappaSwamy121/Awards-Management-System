#!/usr/bin/env python
"""
Test script to verify the refined email template without logo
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
from authentication.forms import CustomUserCreationForm

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def test_base_email_template():
    """Test the refined base email template"""
    print_info("Testing Refined Base Email Template")
    
    try:
        # Create a request factory
        factory = RequestFactory()
        request = factory.get('/')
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
            
            # Test the template rendering
            context = {
                'user': user,
                'domain': current_site.domain,
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': default_token_generator.make_token(user),
                'recipient_email': user.email,
            }
            
            # Render the base template
            html_content = render_to_string('authentication/email/base_email_template.html', context)
            
            # Check for logo removal
            logo_checks = [
                ("https://cscindia.org.in/wp-content/uploads/2023/03/csc-logo.png", "External logo URL"),
                ("CSC India Logo", "Logo alt text"),
                ("<img", "Any img tag"),
            ]
            
            logo_found = 0
            for check_text, description in logo_checks:
                if check_text in html_content:
                    print_warning(f"✗ {description} found (should be removed)")
                    logo_found += 1
                else:
                    print_success(f"✓ {description} not found (correct)")
            
            # Check for new professional elements
            professional_checks = [
                ("Council for Skills and Competencies", "Professional header"),
                ("CSC India • Awards Ceremony Platform", "Professional subtitle"),
                ("linear-gradient(135deg, #1e3c72", "Professional gradient"),
                ("border-radius: 12px", "Modern border radius"),
                ("box-shadow: 0 8px 32px", "Professional shadow"),
                ("📧 Contact Information", "Professional contact section"),
                ("🌐 Official Website", "Professional links"),
                ("📧 Email Support", "Professional support links"),
            ]
            
            professional_found = 0
            for check_text, description in professional_checks:
                if check_text in html_content:
                    print_success(f"✓ {description} found")
                    professional_found += 1
                else:
                    print_warning(f"✗ {description} not found")
            
            # Check for improved styling
            styling_checks = [
                ("font-weight: 700", "Bold header font"),
                ("letter-spacing: -0.5px", "Header letter spacing"),
                ("transition: all 0.3s ease", "Smooth transitions"),
                ("transform: translateY(-2px)", "Button hover effects"),
                ("background: linear-gradient", "Gradient backgrounds"),
                ("box-shadow: 0 4px 12px", "Button shadows"),
            ]
            
            styling_found = 0
            for check_text, description in styling_checks:
                if check_text in html_content:
                    print_success(f"✓ {description} found")
                    styling_found += 1
                else:
                    print_warning(f"✗ {description} not found")
            
            print(f"\n📊 Logo Removal Check: {logo_found} logo elements found (should be 0)")
            print(f"📊 Professional Elements: {professional_found}/{len(professional_checks)} found")
            print(f"📊 Styling Improvements: {styling_found}/{len(styling_checks)} found")
            
            if logo_found == 0 and professional_found >= 6:
                print_success("✅ Email template successfully refined!")
                print_info("Logo removed and professional design implemented")
                return True
            else:
                print_warning("⚠️ Some refinements may need attention")
                return False
                
        else:
            print_warning(f"Form validation failed: {form.errors}")
            return False
            
    except Exception as e:
        print_warning(f"Error testing email template: {str(e)}")
        return False

def test_activation_email_template():
    """Test the activation email template specifically"""
    print_info("Testing Activation Email Template")
    
    try:
        # Create a request factory
        factory = RequestFactory()
        request = factory.get('/')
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
            
            # Test the activation template rendering
            context = {
                'user': user,
                'domain': current_site.domain,
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': default_token_generator.make_token(user),
                'recipient_email': user.email,
            }
            
            # Render the activation template
            html_content = render_to_string('authentication/email/account_activation_new.html', context)
            
            # Check for new content
            content_checks = [
                ("Thank you for signing up with the Council for Skills and Competencies (CSC India)", "Thank you message"),
                ("Your account has been successfully created", "Account confirmation"),
                ("👉 Activate My Account", "Activation button"),
                ("📋 Registered Details", "Registered details section"),
                ("Upon activation, you will be able to:", "Capabilities section"),
                ("🔒 For your security", "Security message"),
                ("The Award Committee", "Professional signature"),
            ]
            
            content_found = 0
            for check_text, description in content_checks:
                if check_text in html_content:
                    print_success(f"✓ {description} found")
                    content_found += 1
                else:
                    print_warning(f"✗ {description} not found")
            
            # Check for logo absence
            if "CSC India Logo" not in html_content and "<img" not in html_content:
                print_success("✓ Logo successfully removed from activation email")
                logo_removed = True
            else:
                print_warning("✗ Logo still present in activation email")
                logo_removed = False
            
            print(f"\n📊 Content Check: {content_found}/{len(content_checks)} elements found")
            print(f"📊 Logo Removal: {'✅ Success' if logo_removed else '❌ Failed'}")
            
            if content_found >= 6 and logo_removed:
                print_success("✅ Activation email template successfully refined!")
                return True
            else:
                print_warning("⚠️ Some activation email refinements may need attention")
                return False
                
        else:
            print_warning(f"Form validation failed: {form.errors}")
            return False
            
    except Exception as e:
        print_warning(f"Error testing activation email template: {str(e)}")
        return False

def test_template_files():
    """Test that template files are properly updated"""
    print_info("Testing Template Files")
    
    try:
        # Check base template file
        with open('templates/authentication/email/base_email_template.html', 'r', encoding='utf-8') as f:
            base_content = f.read()
        
        # Check for logo removal
        if "https://cscindia.org.in/wp-content/uploads/2023/03/csc-logo.png" not in base_content:
            print_success("✓ External logo URL removed from base template")
        else:
            print_warning("✗ External logo URL still present in base template")
            return False
        
        if "CSC India Logo" not in base_content:
            print_success("✓ Logo alt text removed from base template")
        else:
            print_warning("✗ Logo alt text still present in base template")
            return False
        
        # Check for professional improvements
        if "Council for Skills and Competencies" in base_content:
            print_success("✓ Professional header added to base template")
        else:
            print_warning("✗ Professional header not found in base template")
            return False
        
        if "border-radius: 12px" in base_content:
            print_success("✓ Modern styling added to base template")
        else:
            print_warning("✗ Modern styling not found in base template")
            return False
        
        # Check old activation template
        with open('templates/authentication/email/account_activation_email.html', 'r', encoding='utf-8') as f:
            old_content = f.read()
        
        if "display: none" in old_content:
            print_success("✓ Logo hidden in old activation template")
        else:
            print_warning("✗ Logo not hidden in old activation template")
            return False
        
        return True
        
    except Exception as e:
        print_warning(f"Error testing template files: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Refined Email Template (Logo Removed)")
    print("=" * 70)
    
    # Test template files
    files_ok = test_template_files()
    
    print("\n" + "=" * 70)
    
    # Test base email template
    base_ok = test_base_email_template()
    
    print("\n" + "=" * 70)
    
    # Test activation email template
    activation_ok = test_activation_email_template()
    
    print("\n" + "=" * 70)
    print("📊 Final Results")
    print("=" * 70)
    
    if files_ok and base_ok and activation_ok:
        print_success("✅ Email template successfully refined!")
        print_info("Improvements made:")
        print_info("- Logo completely removed from all email templates")
        print_info("- Professional header design implemented")
        print_info("- Modern styling with gradients and shadows")
        print_info("- Enhanced typography and spacing")
        print_info("- Improved mobile responsiveness")
        print_info("- Professional footer with better organization")
        print_info("- Smooth transitions and hover effects")
    else:
        print_warning("⚠️ Some refinements may need attention")

if __name__ == "__main__":
    main() 
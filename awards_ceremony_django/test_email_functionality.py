#!/usr/bin/env python
"""
Test script for email functionality
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from authentication.utils import create_default_email_templates, send_form_submission_confirmation
from authentication.pdf_utils import generate_invoice_pdf
from django.contrib.auth.models import User

def test_email_functionality():
    """Test the email functionality"""
    print("Setting up email templates...")
    
    try:
        # Create default email templates
        create_default_email_templates()
        print("✓ Email templates created successfully")
        
        # Test form submission confirmation
        test_user_email = "test@example.com"
        test_form_data = {
            'nomination_title': 'Test Nomination',
            'category': 'Test Category',
            'ceremony': 'Test Ceremony',
            'company_name': 'Test Company',
            'description': 'This is a test nomination description.',
        }
        
        print("Testing form submission confirmation email...")
        result = send_form_submission_confirmation(
            user_email=test_user_email,
            form_data=test_form_data,
            form_type="nomination"
        )
        
        if result:
            print("✓ Form submission confirmation email sent successfully")
        else:
            print("✗ Form submission confirmation email failed")
        
        # Test PDF generation
        print("Testing PDF generation...")
        test_invoice_data = {
            'invoice_number': 'INV-TEST-001',
            'customer_name': 'Test Customer',
            'customer_email': 'customer@example.com',
            'amount': 100.00,
            'description': 'Test Service',
            'due_date': '2025-08-27',
        }
        
        pdf_content = generate_invoice_pdf(test_invoice_data)
        if pdf_content:
            print("✓ PDF generation successful")
            print(f"  PDF size: {len(pdf_content)} bytes")
        else:
            print("✗ PDF generation failed")
        
        print("\nEmail functionality test completed!")
        
    except Exception as e:
        print(f"✗ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_email_functionality() 
#!/usr/bin/env python
"""
Test script to verify that the CSC India logo appears correctly in email templates.
"""
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.template.loader import render_to_string
from django.conf import settings

def test_email_template_with_logo(template_name, context=None):
    """Test if an email template renders correctly with the logo."""
    if context is None:
        context = {}
    
    try:
        # Add some default context for testing
        test_context = {
            'recipient_email': 'test@example.com',
            'award_name': 'Excellence in Technology',
            'nominee_prefix': 'Mr.',
            'nominee_full_name': 'John Doe',
            'nominee_designation': 'Software Engineer',
            'proposer_name': 'Jane Smith',
            'payment': type('Payment', (), {
                'transaction_id': 'TXN123456',
                'amount': '500.00',
                'get_payment_method_display': lambda: 'UPI',
                'get_payment_type_display': lambda: 'Nomination Fee',
                'admin_decision_date': '2024-01-15 10:30:00',
                'user': type('User', (), {'get_full_name': lambda: 'John Doe', 'username': 'johndoe'})(),
                'nomination': type('Nomination', (), {
                    'get_award_name_display': lambda: 'Excellence in Technology',
                    'category': type('Category', (), {'name': 'Technology'})(),
                    'ceremony': type('Ceremony', (), {'name': 'CSC India Awards 2024'})()
                })()
            })(),
            **context
        }
        
        # Render the template
        html_content = render_to_string(f'authentication/email/{template_name}', test_context)
        
        # Check if the logo elements are present
        logo_checks = [
            'csc-logo',
            'logo-quadrants',
            'logo-quadrant',
            'Council for Skills and Competencies',
            'Empowering India\'s Future'
        ]
        
        missing_elements = []
        for check in logo_checks:
            if check not in html_content:
                missing_elements.append(check)
        
        if missing_elements:
            print(f"  ❌ Missing logo elements: {', '.join(missing_elements)}")
            return False
        else:
            print(f"  ✅ Logo elements found successfully")
            return True
            
    except Exception as e:
        print(f"  ❌ Error rendering template: {str(e)}")
        return False

def main():
    """Main test function."""
    print("🧪 Testing Email Templates with CSC India Logo")
    print("=" * 50)
    
    # Test templates
    test_templates = [
        'nomination_approved.html',
        'payment_approved.html',
        'base_email_template.html'
    ]
    
    success_count = 0
    total_count = len(test_templates)
    
    for template in test_templates:
        print(f"\n📧 Testing: {template}")
        
        if test_email_template_with_logo(template):
            success_count += 1
    
    print(f"\n" + "=" * 50)
    print(f"✅ Test Complete!")
    print(f"📊 Successfully tested: {success_count}/{total_count} templates")
    
    if success_count == total_count:
        print("🎉 All email templates are working correctly with the logo!")
    else:
        print("⚠️  Some templates may need manual review.")

if __name__ == "__main__":
    main() 
#!/usr/bin/env python
"""
Test script to verify the updated nomination acknowledgment email template
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from django.template.loader import render_to_string
from nominations.models import Nomination
from authentication.email_utils import send_nomination_acknowledgment

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def test_nomination_email_template():
    """Test the updated nomination acknowledgment email template"""
    print_info("Testing Updated Nomination Acknowledgment Email Template")
    
    try:
        # Get a test nomination
        nomination = Nomination.objects.first()
        if not nomination:
            print_warning("No nominations found in database")
            return False
        
        print_info(f"Using test nomination: {nomination.award_name} (ID: {nomination.id})")
        print_info(f"Nominee: {nomination.nominee.get_full_name()} ({nomination.nominee.email})")
        
        # Test the email template rendering
        context = {
            'nomination': nomination,
            'site_url': 'http://localhost:8000',
        }
        
        # Render the template
        html_message = render_to_string('authentication/email/nomination_acknowledgment.html', context)
        
        # Check for key elements in the template
        checks = [
            ("Thank you for submitting your nomination", "Thank you message"),
            ("Pending Payment", "Payment status"),
            ("📝 Nomination Summary", "Nomination summary section"),
            ("Award Name:", "Award name field"),
            ("Nominee Name:", "Nominee name field"),
            ("Email ID:", "Email field"),
            ("Phone Number:", "Phone field"),
            ("Organization / Institution:", "Organization field"),
            ("Designation / Role:", "Designation field"),
            ("Years of Experience / Service:", "Experience field"),
            ("Key Achievements:", "Achievements field"),
            ("Declaration Accepted:", "Declaration field"),
            ("Nomination ID / Reference Number:", "Nomination ID field"),
            ("💳 Payment Details", "Payment details section"),
            ("Amount Payable:", "Amount field"),
            ("Payment Due Date:", "Due date field"),
            ("To proceed with the evaluation of your nomination", "Payment instruction"),
            ("You will be securely redirected to the payment page", "Secure redirect message"),
            ("👉 Click Here to Pay Now", "Payment button"),
            ("This link will guide you to the secure payment gateway", "Gateway note"),
            ("Kindly ensure timely payment to avoid delays", "Timely payment note"),
            ("⚠️ Important:", "Payment warning"),
            ("📌 Next Steps", "Next steps section"),
            ("🌟 Why This Nomination Matters", "Benefits section"),
            ("❓ Need Help?", "Help section"),
            ("📧 Email:", "Contact email"),
            ("🌐 Website:", "Website"),
            ("📞 Helpline:", "Helpline"),
            ("📄 Important Notes", "Important notes section"),
            ("The Award Committee", "Signature"),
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
        if nomination.nominee.email in html_message:
            print_success("✓ Nominee email is properly included")
            passed_checks += 1
        else:
            print_warning("✗ Nominee email not found in template")
        
        if nomination.award_name in html_message:
            print_success("✓ Award name is properly included")
            passed_checks += 1
        else:
            print_warning("✗ Award name not found in template")
        
        if str(nomination.id) in html_message:
            print_success("✓ Nomination ID is properly included")
            passed_checks += 1
        else:
            print_warning("✗ Nomination ID not found in template")
        
        total_checks = len(checks) + 4  # +4 for structure and dynamic content checks
        
        print(f"\n📊 Template Test Results: {passed_checks}/{total_checks} checks passed")
        
        if passed_checks == total_checks:
            print_success("All template elements are correctly implemented!")
            return True
        else:
            print_warning("Some template elements need attention")
            return False
            
    except Exception as e:
        print_warning(f"Error testing nomination email template: {str(e)}")
        return False

def test_email_subject():
    """Test the updated email subject"""
    print_info("Testing Updated Email Subject")
    
    try:
        # Check the subject in email_utils.py
        with open('authentication/email_utils.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        expected_subject = 'Nomination Submitted Successfully – Complete Payment to Proceed with Evaluation'
        
        if expected_subject in content:
            print_success("✓ Email subject updated in email_utils.py")
            return True
        else:
            print_warning("✗ Email subject not found in email_utils.py")
            return False
            
    except Exception as e:
        print_warning(f"Error checking email subject: {str(e)}")
        return False

def check_nomination_data():
    """Check the current nomination data"""
    print_info("Checking Current Nomination Data")
    
    try:
        nominations = Nomination.objects.all()
        total_nominations = nominations.count()
        
        print_info(f"Total nominations: {total_nominations}")
        
        if total_nominations > 0:
            nomination = nominations.first()
            print_info(f"Sample nomination details:")
            print_info(f"  - Award: {nomination.award_name}")
            print_info(f"  - Nominee: {nomination.nominee.get_full_name()}")
            print_info(f"  - Email: {nomination.nominee.email}")
            print_info(f"  - Status: {nomination.status}")
            print_info(f"  - Submitted: {nomination.submitted_at}")
            
            # Check for optional fields
            if hasattr(nomination, 'organization') and nomination.organization:
                print_info(f"  - Organization: {nomination.organization}")
            if hasattr(nomination, 'designation') and nomination.designation:
                print_info(f"  - Designation: {nomination.designation}")
            if hasattr(nomination, 'years_of_experience') and nomination.years_of_experience:
                print_info(f"  - Experience: {nomination.years_of_experience} years")
        
        return True
        
    except Exception as e:
        print_warning(f"Error checking nomination data: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Updated Nomination Acknowledgment Email Template")
    print("=" * 70)
    
    # Check nomination data
    data_ok = check_nomination_data()
    
    print("\n" + "=" * 70)
    
    # Test template content
    template_ok = test_nomination_email_template()
    
    print("\n" + "=" * 70)
    
    # Test email subject
    subject_ok = test_email_subject()
    
    print("\n" + "=" * 70)
    print("📊 Final Results")
    print("=" * 70)
    
    if template_ok and subject_ok and data_ok:
        print_success("✅ Nomination acknowledgment email template successfully updated!")
        print_info("The new template includes:")
        print_info("- Updated greeting and payment status")
        print_info("- Comprehensive nomination summary")
        print_info("- Payment details and instructions")
        print_info("- Next steps and benefits")
        print_info("- Contact information and support")
        print_info("- Important notes and disclaimers")
        print_info("- Updated email subject line")
    else:
        print_warning("⚠️ Some updates may need attention")

if __name__ == "__main__":
    main() 
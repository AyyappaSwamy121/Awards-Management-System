#!/usr/bin/env python
"""
Test script to verify nomination approval email functionality
"""
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from nominations.models import Nomination
from authentication.email_utils import send_nomination_approval_email

def test_nomination_approval_email():
    """Test nomination approval email functionality"""
    try:
        # Get a sample nomination (you can modify this to test with a specific nomination)
        nomination = Nomination.objects.filter(status='approved').first()
        
        if not nomination:
            print("❌ No approved nominations found. Please approve a nomination first.")
            return False
        
        print(f"Testing nomination approval email for nomination ID: {nomination.id}")
        print(f"Nominee: {nomination.nominee_full_name or nomination.nominee.get_full_name()}")
        print(f"Award: {nomination.get_award_name_display() if nomination.award_name else nomination.category.name}")
        print(f"Email: {nomination.nominee_email or nomination.nominee.email}")
        
        # Send the approval email
        success = send_nomination_approval_email(nomination)
        
        if success:
            print("✅ Nomination approval email sent successfully!")
            return True
        else:
            print("❌ Failed to send nomination approval email")
            return False
            
    except Exception as e:
        print(f"❌ Error testing nomination approval email: {str(e)}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Nomination Approval Email Functionality")
    print("=" * 50)
    
    success = test_nomination_approval_email()
    
    if success:
        print("\n✅ All tests passed!")
    else:
        print("\n❌ Tests failed!") 
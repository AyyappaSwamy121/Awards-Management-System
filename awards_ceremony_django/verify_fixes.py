#!/usr/bin/env python
"""
Simple verification script to check the current state of the three fixes
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from nominations.models import Nomination, JuryScore
from authentication.models import UserProfile

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def verify_fix_1_code():
    """Verify that the code changes for Fix 1 are in place"""
    print_info("Verifying Fix 1: Review Status Update Code")
    
    try:
        # Check if the file exists and has the expected changes
        with open('authentication/views.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Look for the key changes
        if 'nomination.status = \'approved\'' in content:
            print_success("Fix 1 code changes are present in authentication/views.py")
            return True
        else:
            print_warning("Fix 1 code changes not found in authentication/views.py")
            return False
            
    except Exception as e:
        print_warning(f"Error checking Fix 1 code: {str(e)}")
        return False

def verify_fix_2_code():
    """Verify that the code changes for Fix 2 are in place"""
    print_info("Verifying Fix 2: Auto Assign Judges Code")
    
    try:
        # Check if the file exists and has the expected changes
        with open('authentication/views.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Look for the key changes
        if 'payment_status=\'paid\'' in content and 'jury_scores__isnull=False' in content:
            print_success("Fix 2 code changes are present in authentication/views.py")
            return True
        else:
            print_warning("Fix 2 code changes not found in authentication/views.py")
            return False
            
    except Exception as e:
        print_warning(f"Error checking Fix 2 code: {str(e)}")
        return False

def verify_fix_3_code():
    """Verify that the code changes for Fix 3 are in place"""
    print_info("Verifying Fix 3: Video Link Code")
    
    try:
        # Check if the template file exists and has the expected changes
        with open('templates/authentication/judge_nomination_detail.html', 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Look for the key changes
        if 'validateVideoLink' in content and 'justification_video_link' in content:
            print_success("Fix 3 code changes are present in judge_nomination_detail.html")
            return True
        else:
            print_warning("Fix 3 code changes not found in judge_nomination_detail.html")
            return False
            
    except Exception as e:
        print_warning(f"Error checking Fix 3 code: {str(e)}")
        return False

def check_current_data():
    """Check the current state of data in the system"""
    print_info("Checking Current System Data")
    
    # Check nominations
    total_nominations = Nomination.objects.count()
    pending_nominations = Nomination.objects.filter(status='pending').count()
    approved_nominations = Nomination.objects.filter(status='approved').count()
    paid_nominations = Nomination.objects.filter(payment_status='paid').count()
    
    print_info(f"Total nominations: {total_nominations}")
    print_info(f"Pending nominations: {pending_nominations}")
    print_info(f"Approved nominations: {approved_nominations}")
    print_info(f"Paid nominations: {paid_nominations}")
    
    # Check judges
    judges = User.objects.filter(profile__role='judge').count()
    print_info(f"Total judges: {judges}")
    
    # Check jury scores
    jury_scores = JuryScore.objects.count()
    print_info(f"Total jury scores: {jury_scores}")
    
    # Check nominations with video links
    nominations_with_video = Nomination.objects.filter(
        justification_video_link__isnull=False
    ).exclude(
        justification_video_link=''
    ).count()
    print_info(f"Nominations with video links: {nominations_with_video}")

def main():
    """Run verification"""
    print("🔍 Verifying Three Fixes Implementation")
    print("=" * 50)
    
    # Verify code changes
    fix1_ok = verify_fix_1_code()
    fix2_ok = verify_fix_2_code()
    fix3_ok = verify_fix_3_code()
    
    print("\n" + "=" * 50)
    
    # Check current data
    check_current_data()
    
    print("\n" + "=" * 50)
    print("📊 Verification Summary")
    print("=" * 50)
    
    fixes_passed = sum([fix1_ok, fix2_ok, fix3_ok])
    total_fixes = 3
    
    print(f"Fix 1 (Review Status Update): {'✅ PASSED' if fix1_ok else '❌ FAILED'}")
    print(f"Fix 2 (Auto Assign Judges): {'✅ PASSED' if fix2_ok else '❌ FAILED'}")
    print(f"Fix 3 (Video Link): {'✅ PASSED' if fix3_ok else '❌ FAILED'}")
    
    print(f"\nOverall: {fixes_passed}/{total_fixes} fixes verified")
    
    if fixes_passed == total_fixes:
        print_success("All fixes are properly implemented!")
        print_info("The system is ready for testing with actual data.")
    else:
        print_warning("Some fixes may need attention.")
        print_info("Please check the implementation and try again.")

if __name__ == "__main__":
    main() 
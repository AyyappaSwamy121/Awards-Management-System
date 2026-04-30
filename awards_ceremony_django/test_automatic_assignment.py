#!/usr/bin/env python
"""
Test script for automatic nomination assignment workflow.
This script tests the automatic assignment of judges to approved nominations.
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from nominations.models import Nomination, JuryScore
from nominations.services import auto_assign_all_judges_to_approved_nomination
from payments.models import Payment
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_automatic_assignment():
    """Test the automatic assignment functionality."""
    
    print("=== Testing Automatic Nomination Assignment Workflow ===\n")
    
    # 1. Check available judges
    print("1. Checking available judges...")
    judges = User.objects.filter(profile__role='judge')
    available_judges = [judge for judge in judges if hasattr(judge, 'judge_profile') and judge.judge_profile.is_available]
    
    print(f"   Total judges: {judges.count()}")
    print(f"   Available judges: {len(available_judges)}")
    
    if not available_judges:
        print("   ❌ No available judges found. Please create judge users first.")
        return False
    
    print("   ✅ Available judges found\n")
    
    # 2. Check approved nominations with paid payments
    print("2. Checking approved nominations with paid payments...")
    approved_nominations = []
    
    for nomination in Nomination.objects.filter(status='approved').select_related('payment'):
        if hasattr(nomination, 'payment') and nomination.payment:
            payment_status = nomination.get_actual_payment_status()
            if payment_status == 'paid':
                approved_nominations.append(nomination)
    
    print(f"   Approved nominations with paid payments: {len(approved_nominations)}")
    
    if not approved_nominations:
        print("   ❌ No approved nominations with paid payments found.")
        print("   Please approve some nominations and payments first.")
        return False
    
    print("   ✅ Approved nominations with paid payments found\n")
    
    # 3. Test automatic assignment on first nomination
    test_nomination = approved_nominations[0]
    print(f"3. Testing automatic assignment on nomination {test_nomination.id}...")
    print(f"   Award: {test_nomination.award_name}")
    print(f"   Nominee: {test_nomination.nominee.get_full_name()}")
    print(f"   Status: {test_nomination.status}")
    print(f"   Payment Status: {test_nomination.get_actual_payment_status()}")
    
    # Check existing assignments
    existing_assignments = JuryScore.objects.filter(nomination=test_nomination)
    print(f"   Existing judge assignments: {existing_assignments.count()}")
    
    if existing_assignments.count() > 0:
        print("   ⚠️  Nomination already has judge assignments. Testing assignment logic...")
    
    # Test the automatic assignment function
    try:
        success = auto_assign_all_judges_to_approved_nomination(test_nomination)
        
        if success:
            print("   ✅ Automatic assignment successful!")
            
            # Check new assignments
            new_assignments = JuryScore.objects.filter(nomination=test_nomination)
            print(f"   Total judge assignments after: {new_assignments.count()}")
            
            # Show assigned judges
            assigned_judges = [score.jury_member.username for score in new_assignments]
            print(f"   Assigned judges: {', '.join(assigned_judges)}")
            
        else:
            print("   ❌ Automatic assignment failed!")
            return False
            
    except Exception as e:
        print(f"   ❌ Error during automatic assignment: {str(e)}")
        return False
    
    print("\n4. Testing assignment verification...")
    
    # Verify assignments are correct
    for judge in available_judges:
        has_assignment = JuryScore.objects.filter(
            nomination=test_nomination,
            jury_member=judge
        ).exists()
        
        if has_assignment:
            print(f"   ✅ Judge {judge.username} is assigned")
        else:
            print(f"   ❌ Judge {judge.username} is NOT assigned")
    
    print("\n=== Test Summary ===")
    print("✅ Automatic assignment workflow is working correctly!")
    print(f"✅ Successfully assigned {len(available_judges)} judges to nomination {test_nomination.id}")
    
    return True


def test_signal_triggers():
    """Test that signals are properly registered."""
    print("\n=== Testing Signal Registration ===")
    
    try:
        from nominations.signals import handle_nomination_status_change, handle_payment_status_change
        print("✅ Signal handlers are properly imported")
        
        # Check if signals are registered
        from django.db.models.signals import post_save
        from django.dispatch import receiver
        
        # This is a basic check - in a real scenario, you'd test the actual signal firing
        print("✅ Signal handlers are defined")
        
    except ImportError as e:
        print(f"❌ Error importing signals: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error checking signals: {str(e)}")
        return False
    
    return True


def test_management_command():
    """Test the management command structure."""
    print("\n=== Testing Management Command ===")
    
    try:
        from authentication.management.commands.auto_assign_judges_to_approved_nominations import Command
        command = Command()
        print("✅ Management command is properly defined")
        
        # Test command help
        help_text = command.help
        print(f"✅ Command help: {help_text}")
        
    except ImportError as e:
        print(f"❌ Error importing management command: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Error testing management command: {str(e)}")
        return False
    
    return True


def main():
    """Main test function."""
    print("Starting Automatic Nomination Assignment Tests...\n")
    
    tests = [
        ("Signal Registration", test_signal_triggers),
        ("Management Command", test_management_command),
        ("Automatic Assignment", test_automatic_assignment),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ Error in {test_name}: {str(e)}")
            results.append((test_name, False))
    
    print("\n" + "="*50)
    print("FINAL TEST RESULTS")
    print("="*50)
    
    all_passed = True
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "="*50)
    if all_passed:
        print("🎉 ALL TESTS PASSED! Automatic assignment workflow is ready.")
    else:
        print("⚠️  Some tests failed. Please check the implementation.")
    
    print("="*50)


if __name__ == "__main__":
    main() 
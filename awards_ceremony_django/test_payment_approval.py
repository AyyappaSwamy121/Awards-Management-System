#!/usr/bin/env python
"""
Test script to verify payment approval process
Run this script to test the payment approval functionality
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from payments.models import Payment
from nominations.models import Nomination
from django.utils import timezone

def test_payment_approval():
    """Test the payment approval process"""
    print("🧪 Testing Payment Approval Process")
    print("=" * 50)
    
    # Find a test payment
    test_payment = Payment.objects.filter(status='pending').first()
    
    if not test_payment:
        print("❌ No pending payments found for testing")
        return False
    
    print(f"📋 Testing with Payment ID: {test_payment.id}")
    print(f"   Transaction ID: {test_payment.transaction_id}")
    print(f"   Amount: ₹{test_payment.amount}")
    print(f"   Payment Method: {test_payment.get_payment_method_display()}")
    print(f"   Current Status: {test_payment.status}")
    
    if test_payment.nomination:
        print(f"   Related Nomination: {test_payment.nomination.id}")
        print(f"   Nomination Payment Status: {test_payment.nomination.payment_status}")
    
    # Get admin user
    admin_user = User.objects.filter(is_staff=True).first()
    if not admin_user:
        print("❌ No admin user found")
        return False
    
    print(f"   Admin User: {admin_user.username}")
    
    # Test approval
    print("\n✅ Testing Payment Approval...")
    
    # Store original statuses
    original_payment_status = test_payment.status
    original_nomination_status = test_payment.nomination.payment_status if test_payment.nomination else None
    
    try:
        # Approve the payment
        test_payment.mark_approved(admin_user=admin_user, notes="Test approval")
        
        # Check results
        test_payment.refresh_from_db()
        
        print(f"   Payment Status: {original_payment_status} → {test_payment.status}")
        print(f"   Admin Decision Date: {test_payment.admin_decision_date}")
        print(f"   Admin Decision By: {test_payment.admin_decision_by}")
        print(f"   Completed At: {test_payment.completed_at}")
        
        if test_payment.nomination:
            test_payment.nomination.refresh_from_db()
            print(f"   Nomination Payment Status: {original_nomination_status} → {test_payment.nomination.payment_status}")
        
        # Verify the approval worked
        success = True
        if test_payment.status != 'approved':
            print("❌ Payment status not updated to 'approved'")
            success = False
        
        if not test_payment.admin_decision_date:
            print("❌ Admin decision date not set")
            success = False
        
        if not test_payment.completed_at:
            print("❌ Completed at timestamp not set")
            success = False
        
        if test_payment.nomination and test_payment.nomination.payment_status != 'paid':
            print("❌ Nomination payment status not updated to 'paid'")
            success = False
        
        if success:
            print("✅ Payment approval test PASSED")
        else:
            print("❌ Payment approval test FAILED")
        
        return success
        
    except Exception as e:
        print(f"❌ Error during payment approval: {e}")
        return False

def test_payment_rejection():
    """Test the payment rejection process"""
    print("\n🧪 Testing Payment Rejection Process")
    print("=" * 50)
    
    # Find a test payment
    test_payment = Payment.objects.filter(status='pending').first()
    
    if not test_payment:
        print("❌ No pending payments found for testing")
        return False
    
    print(f"📋 Testing with Payment ID: {test_payment.id}")
    print(f"   Transaction ID: {test_payment.transaction_id}")
    
    # Get admin user
    admin_user = User.objects.filter(is_staff=True).first()
    if not admin_user:
        print("❌ No admin user found")
        return False
    
    # Store original statuses
    original_payment_status = test_payment.status
    original_nomination_status = test_payment.nomination.payment_status if test_payment.nomination else None
    
    try:
        # Reject the payment
        test_payment.mark_rejected(admin_user=admin_user, notes="Test rejection")
        
        # Check results
        test_payment.refresh_from_db()
        
        print(f"   Payment Status: {original_payment_status} → {test_payment.status}")
        print(f"   Admin Decision Date: {test_payment.admin_decision_date}")
        print(f"   Admin Notes: {test_payment.admin_notes}")
        
        if test_payment.nomination:
            test_payment.nomination.refresh_from_db()
            print(f"   Nomination Payment Status: {original_nomination_status} → {test_payment.nomination.payment_status}")
        
        # Verify the rejection worked
        success = True
        if test_payment.status != 'rejected':
            print("❌ Payment status not updated to 'rejected'")
            success = False
        
        if not test_payment.admin_decision_date:
            print("❌ Admin decision date not set")
            success = False
        
        if test_payment.nomination and test_payment.nomination.payment_status != 'failed':
            print("❌ Nomination payment status not updated to 'failed'")
            success = False
        
        if success:
            print("✅ Payment rejection test PASSED")
        else:
            print("❌ Payment rejection test FAILED")
        
        return success
        
    except Exception as e:
        print(f"❌ Error during payment rejection: {e}")
        return False

def check_payment_consistency():
    """Check for payment status inconsistencies"""
    print("\n🔍 Checking Payment Status Consistency")
    print("=" * 50)
    
    inconsistencies = []
    
    for payment in Payment.objects.all():
        # Check nomination payment status
        if payment.nomination:
            if payment.status == 'approved' and payment.nomination.payment_status != 'paid':
                inconsistencies.append(f"Payment {payment.id}: approved but nomination status is {payment.nomination.payment_status}")
            elif payment.status == 'rejected' and payment.nomination.payment_status != 'failed':
                inconsistencies.append(f"Payment {payment.id}: rejected but nomination status is {payment.nomination.payment_status}")
            elif payment.status == 'completed' and payment.nomination.payment_status != 'paid':
                inconsistencies.append(f"Payment {payment.id}: completed but nomination status is {payment.nomination.payment_status}")
    
    if inconsistencies:
        print("❌ Found inconsistencies:")
        for issue in inconsistencies:
            print(f"   - {issue}")
        return False
    else:
        print("✅ No inconsistencies found")
        return True

def main():
    """Main test function"""
    print("🚀 Payment Approval System Test Suite")
    print("=" * 60)
    
    # Check if we have payments to test
    total_payments = Payment.objects.count()
    pending_payments = Payment.objects.filter(status='pending').count()
    
    print(f"📊 Payment Statistics:")
    print(f"   Total Payments: {total_payments}")
    print(f"   Pending Payments: {pending_payments}")
    
    if total_payments == 0:
        print("❌ No payments found in the database")
        return
    
    # Run tests
    approval_success = test_payment_approval()
    rejection_success = test_payment_rejection()
    consistency_success = check_payment_consistency()
    
    # Summary
    print("\n📋 Test Summary")
    print("=" * 30)
    print(f"Payment Approval: {'✅ PASS' if approval_success else '❌ FAIL'}")
    print(f"Payment Rejection: {'✅ PASS' if rejection_success else '❌ FAIL'}")
    print(f"Status Consistency: {'✅ PASS' if consistency_success else '❌ FAIL'}")
    
    if all([approval_success, rejection_success, consistency_success]):
        print("\n🎉 All tests PASSED! Payment approval system is working correctly.")
    else:
        print("\n⚠️  Some tests FAILED. Please check the issues above.")

if __name__ == "__main__":
    main() 
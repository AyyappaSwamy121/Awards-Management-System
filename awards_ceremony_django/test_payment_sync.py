#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from payments.models import Payment
from nominations.models import Nomination
from django.contrib.auth.models import User

def test_payment_nomination_sync():
    """Test the synchronization between payment and nomination status"""
    print("🔍 Testing Payment-Nomination Status Synchronization...")
    print("=" * 60)
    
    # Get all payments with nominations
    payments_with_nominations = Payment.objects.filter(
        payment_type='nomination',
        nomination__isnull=False
    ).select_related('nomination')
    
    print(f"Found {payments_with_nominations.count()} payments with nominations:")
    print()
    
    for payment in payments_with_nominations:
        nomination = payment.nomination
        print(f"📋 Payment ID: {payment.id}")
        print(f"   Transaction ID: {payment.transaction_id}")
        print(f"   Payment Status: {payment.status}")
        print(f"   Payment Amount: ₹{payment.amount}")
        print(f"   Nomination ID: {nomination.id}")
        print(f"   Nomination Award: {nomination.award_name}")
        print(f"   Nomination Payment Status: {nomination.payment_status}")
        print(f"   Actual Payment Status: {nomination.get_actual_payment_status()}")
        print(f"   Payment Status Display: {nomination.get_payment_status_display()}")
        
        # Check if there's a mismatch
        if payment.status == 'approved' and nomination.get_actual_payment_status() != 'paid':
            print(f"   ⚠️  MISMATCH: Payment approved but nomination shows {nomination.get_actual_payment_status()}")
        elif payment.status == 'approved' and nomination.get_actual_payment_status() == 'paid':
            print(f"   ✅ SYNCED: Payment approved and nomination shows paid")
        else:
            print(f"   ℹ️  Status: {payment.status} -> {nomination.get_actual_payment_status()}")
        print("-" * 50)
    
    # Test specific payment ID 7 (from the user's example)
    print("\n🎯 Testing Payment ID 7 specifically:")
    print("-" * 40)
    
    try:
        payment_7 = Payment.objects.get(id=7)
        nomination_7 = payment_7.nomination
        
        print(f"Payment ID 7:")
        print(f"   Status: {payment_7.status}")
        print(f"   Transaction ID: {payment_7.transaction_id}")
        print(f"   Amount: ₹{payment_7.amount}")
        
        if nomination_7:
            print(f"   Nomination ID: {nomination_7.id}")
            print(f"   Nomination Payment Status: {nomination_7.payment_status}")
            print(f"   Actual Payment Status: {nomination_7.get_actual_payment_status()}")
            print(f"   Payment Status Display: {nomination_7.get_payment_status_display()}")
            
            if payment_7.status == 'approved' and nomination_7.get_actual_payment_status() == 'paid':
                print(f"   ✅ Payment and nomination are properly synchronized!")
            else:
                print(f"   ⚠️  There might be a synchronization issue")
        else:
            print(f"   ⚠️  No nomination found for this payment")
            
    except Payment.DoesNotExist:
        print(f"   ❌ Payment ID 7 not found")
    
    print("\n💡 Summary:")
    print("=" * 30)
    print("1. The get_actual_payment_status() method now checks for both 'completed' and 'approved' payment statuses")
    print("2. The admin nomination management template now uses get_actual_payment_status() instead of payment_status")
    print("3. This should resolve the mismatch between payment approval and nomination status display")

if __name__ == "__main__":
    test_payment_nomination_sync() 
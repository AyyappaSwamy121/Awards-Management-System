#!/usr/bin/env python
"""
Diagnostic script to check payment and nomination synchronization
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from payments.models import Payment
from nominations.models import Nomination

def check_payment_nomination_sync():
    """Check if payments and nominations are properly synchronized"""
    print("🔍 Checking Payment-Nomination Synchronization...")
    print("=" * 60)
    
    # Get all payments with nominations
    payments_with_nominations = Payment.objects.filter(
        payment_type='nomination',
        nomination__isnull=False
    ).select_related('nomination')
    
    print(f"📊 Total payments with nominations: {payments_with_nominations.count()}")
    print()
    
    mismatches = []
    
    for payment in payments_with_nominations:
        nomination = payment.nomination
        payment_status = payment.status
        nomination_payment_status = nomination.payment_status
        
        print(f"Payment ID: {payment.id}")
        print(f"  Transaction ID: {payment.transaction_id}")
        print(f"  Payment Status: {payment_status}")
        print(f"  Nomination ID: {nomination.id}")
        print(f"  Nomination Payment Status: {nomination_payment_status}")
        
        # Check for mismatches
        if payment_status == 'approved' and nomination_payment_status != 'paid':
            mismatches.append({
                'payment_id': payment.id,
                'nomination_id': nomination.id,
                'payment_status': payment_status,
                'nomination_payment_status': nomination_payment_status,
                'transaction_id': payment.transaction_id
            })
            print(f"  ❌ MISMATCH: Payment approved but nomination not marked as paid")
        elif payment_status == 'rejected' and nomination_payment_status != 'failed':
            mismatches.append({
                'payment_id': payment.id,
                'nomination_id': nomination.id,
                'payment_status': payment_status,
                'nomination_payment_status': nomination_payment_status,
                'transaction_id': payment.transaction_id
            })
            print(f"  ❌ MISMATCH: Payment rejected but nomination not marked as failed")
        else:
            print(f"  ✅ Statuses match correctly")
        
        print()
    
    if mismatches:
        print("🚨 MISMATCHES FOUND:")
        print("=" * 60)
        for mismatch in mismatches:
            print(f"Payment {mismatch['payment_id']} (Transaction: {mismatch['transaction_id']})")
            print(f"  Payment Status: {mismatch['payment_status']}")
            print(f"  Nomination {mismatch['nomination_id']} Payment Status: {mismatch['nomination_payment_status']}")
            print()
        
        print("🔧 Would you like to fix these mismatches? (y/n): ", end="")
        response = input().lower().strip()
        
        if response == 'y':
            fix_mismatches(mismatches)
    else:
        print("✅ All payment-nomination statuses are synchronized correctly!")

def fix_mismatches(mismatches):
    """Fix the mismatches between payment and nomination statuses"""
    print("🔧 Fixing mismatches...")
    
    for mismatch in mismatches:
        try:
            payment = Payment.objects.get(id=mismatch['payment_id'])
            nomination = Nomination.objects.get(id=mismatch['nomination_id'])
            
            if payment.status == 'approved':
                nomination.payment_status = 'paid'
                print(f"✅ Fixed: Nomination {nomination.id} payment status set to 'paid'")
            elif payment.status == 'rejected':
                nomination.payment_status = 'failed'
                print(f"✅ Fixed: Nomination {nomination.id} payment status set to 'failed'")
            
            nomination.save()
            
        except (Payment.DoesNotExist, Nomination.DoesNotExist) as e:
            print(f"❌ Error fixing mismatch: {e}")
    
    print("🔧 Mismatch fixing completed!")

if __name__ == "__main__":
    check_payment_nomination_sync() 
#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from payments.models import Payment

def check_transaction_ids():
    """Check existing UPI transaction IDs"""
    print("🔍 Checking existing UPI transaction IDs...")
    print("=" * 50)
    
    # Get all UPI payments with transaction IDs
    upi_payments = Payment.objects.filter(
        payment_method='upi',
        upi_transaction_id__isnull=False
    ).exclude(upi_transaction_id='')
    
    if not upi_payments.exists():
        print("✅ No UPI transaction IDs found in the database.")
        return
    
    print(f"📊 Found {upi_payments.count()} UPI payments with transaction IDs:")
    print()
    
    for payment in upi_payments:
        status_icon = {
            'pending': '⏳',
            'completed': '✅',
            'approved': '✅',
            'rejected': '❌',
            'failed': '❌',
            'cancelled': '❌'
        }.get(payment.status, '❓')
        
        print(f"{status_icon} Transaction ID: {payment.upi_transaction_id}")
        print(f"   Status: {payment.get_status_display()}")
        print(f"   Amount: ₹{payment.amount}")
        print(f"   User: {payment.user.username}")
        print(f"   Created: {payment.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
        print("-" * 40)
    
    # Check for the specific transaction ID
    specific_id = "T2508041810070002767025"
    existing = Payment.objects.filter(upi_transaction_id=specific_id).first()
    
    if existing:
        print(f"⚠️  Transaction ID '{specific_id}' already exists!")
        print(f"   Status: {existing.get_status_display()}")
        print(f"   User: {existing.user.username}")
        print(f"   Created: {existing.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print(f"✅ Transaction ID '{specific_id}' is available for use.")

if __name__ == "__main__":
    check_transaction_ids() 
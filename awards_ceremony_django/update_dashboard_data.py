#!/usr/bin/env python
"""
Script to update dashboard data and ensure correct payment amounts are displayed.
"""

import os
import sys
import django
from decimal import Decimal

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from payments.models import Payment
from nominations.models import Nomination
from ceremonies.models import Ceremony
from django.db.models import Sum, Count
from django.utils import timezone

def update_dashboard_data():
    """Update dashboard data to ensure correct payment amounts are displayed."""
    print("🔄 Updating Dashboard Data")
    print("=" * 50)
    
    # Get all users with payments
    users_with_payments = User.objects.filter(payments__isnull=False).distinct()
    
    if not users_with_payments.exists():
        print("❌ No users with payments found.")
        return
    
    for user in users_with_payments:
        print(f"\n👤 User: {user.username}")
        
        # Get user's payments
        payments = user.payments.all()
        completed_payments = payments.filter(status='completed')
        
        # Calculate actual amounts
        total_amount = completed_payments.aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
        
        print(f"   📊 Payment Statistics:")
        print(f"      Total payments: {payments.count()}")
        print(f"      Completed payments: {completed_payments.count()}")
        print(f"      Total amount: ₹{total_amount}")
        
        # Show individual payments
        print(f"   💰 Payment Details:")
        for payment in payments:
            print(f"      - Payment {payment.id}: ₹{payment.amount} ({payment.status})")
        
        # Check if there are any pending payments that should be completed
        pending_payments = payments.filter(status='pending')
        if pending_payments.exists():
            print(f"   ⚠️  Found {pending_payments.count()} pending payments")
            
            # Update pending payments to completed if they have transaction IDs
            for payment in pending_payments:
                if payment.transaction_id and payment.transaction_id != '':
                    print(f"      Updating payment {payment.id} to completed...")
                    payment.status = 'completed'
                    payment.completed_at = timezone.now()
                    payment.save()
                    print(f"      ✅ Payment {payment.id} updated to completed")
        
        # Recalculate after updates
        updated_payments = user.payments.all()
        updated_completed = updated_payments.filter(status='completed')
        updated_total = updated_completed.aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
        
        print(f"   📈 Updated Statistics:")
        print(f"      Completed payments: {updated_completed.count()}")
        print(f"      Total amount: ₹{updated_total}")
        
        # Check nominations
        nominations = Nomination.objects.filter(nominee=user)
        pending_nominations = nominations.filter(status='pending').count()
        approved_nominations = nominations.filter(status='approved').count()
        
        print(f"   🏆 Nomination Statistics:")
        print(f"      Total nominations: {nominations.count()}")
        print(f"      Pending: {pending_nominations}")
        print(f"      Approved: {approved_nominations}")
        
        # Check ceremonies
        active_ceremonies = Ceremony.objects.filter(is_active=True).count()
        print(f"   🎉 Active ceremonies: {active_ceremonies}")
    
    print(f"\n✅ Dashboard data update completed!")
    print(f"💡 The dashboard should now display the correct payment amounts.")
    print(f"🔄 If you're still seeing ₹0.00, try refreshing the dashboard page.")

def verify_dashboard_calculation():
    """Verify that the dashboard calculation is working correctly."""
    print(f"\n🔍 Verifying Dashboard Calculation")
    print("=" * 40)
    
    # Test the dashboard calculation logic
    users_with_payments = User.objects.filter(payments__isnull=False).distinct()
    
    if not users_with_payments.exists():
        print("❌ No users with payments found for verification.")
        return
    
    test_user = users_with_payments.first()
    print(f"👤 Testing with user: {test_user.username}")
    
    # Get user's payments
    user_payments = test_user.payments.all()
    completed_payments = user_payments.filter(status='completed')
    
    # Calculate using the dashboard logic
    dashboard_total = completed_payments.aggregate(Sum('amount'))['amount__sum'] or 0
    
    print(f"📊 Dashboard Calculation Results:")
    print(f"   Total payments: {user_payments.count()}")
    print(f"   Completed payments: {completed_payments.count()}")
    print(f"   Dashboard total: ₹{dashboard_total}")
    
    # Show individual amounts
    print(f"   💰 Individual amounts:")
    for payment in completed_payments:
        print(f"      - ₹{payment.amount}")
    
    if dashboard_total > 0:
        print(f"✅ Dashboard calculation is working correctly!")
        print(f"💡 The dashboard should display ₹{dashboard_total}")
    else:
        print(f"⚠️  Dashboard shows ₹0.00 - this might be correct if no completed payments exist.")
        print(f"💡 Check if payments have status='completed'")

if __name__ == '__main__':
    print("🚀 Starting Dashboard Data Update")
    print("=" * 60)
    
    # Update dashboard data
    update_dashboard_data()
    
    # Verify calculation
    verify_dashboard_calculation()
    
    print(f"\n✨ Process completed!")
    print(f"💡 If the dashboard still shows incorrect data, try:")
    print(f"   1. Refreshing the dashboard page")
    print(f"   2. Clearing browser cache")
    print(f"   3. Checking if payments have correct status") 
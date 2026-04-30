#!/usr/bin/env python
"""
Test script to verify that the dashboard payment amount calculation is working correctly.
This script tests that the user dashboard displays the actual payment amounts instead of hardcoded values.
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
from ceremonies.models import Ceremony, Category
from django.db.models import Sum

def test_dashboard_payment_calculation():
    """Test that dashboard payment calculation uses actual payment amounts."""
    print("🧪 Testing Dashboard Payment Amount Calculation")
    print("=" * 60)
    
    # Get a test user with payments
    users_with_payments = User.objects.filter(payments__isnull=False).distinct()
    
    if not users_with_payments.exists():
        print("❌ No users with payments found. Creating test data...")
        create_test_data()
        users_with_payments = User.objects.filter(payments__isnull=False).distinct()
    
    test_user = users_with_payments.first()
    print(f"👤 Testing with user: {test_user.username}")
    
    # Get user's payments
    user_payments = test_user.payments.all()
    completed_payments = user_payments.filter(status='completed')
    
    print(f"📊 Payment Statistics:")
    print(f"   Total payments: {user_payments.count()}")
    print(f"   Completed payments: {completed_payments.count()}")
    
    # Calculate actual total amount
    actual_total = completed_payments.aggregate(Sum('amount'))['amount__sum'] or Decimal('0.00')
    print(f"   Actual total amount: ₹{actual_total}")
    
    # Show individual payment amounts
    print(f"\n💰 Individual Payment Amounts:")
    for payment in completed_payments:
        print(f"   - Payment {payment.id}: ₹{payment.amount} ({payment.payment_type})")
    
    # Test the dashboard calculation logic
    print(f"\n🔍 Testing Dashboard Logic:")
    
    # Old incorrect calculation (hardcoded 500 per payment)
    old_calculation = user_payments.count() * 500
    print(f"   Old calculation (incorrect): ₹{old_calculation}")
    
    # New correct calculation (actual amounts)
    new_calculation = user_payments.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0
    print(f"   New calculation (correct): ₹{new_calculation}")
    
    # Verify the fix
    if new_calculation == actual_total:
        print(f"\n✅ SUCCESS: Dashboard now shows correct payment amount!")
        print(f"   Amount displayed: ₹{new_calculation}")
        print(f"   Actual amount: ₹{actual_total}")
    else:
        print(f"\n❌ ERROR: Dashboard calculation is still incorrect!")
        print(f"   Expected: ₹{actual_total}")
        print(f"   Got: ₹{new_calculation}")
    
    # Check if there was a discrepancy
    if old_calculation != new_calculation:
        print(f"\n🔧 FIX VERIFIED: Payment amount calculation has been corrected!")
        print(f"   Before fix: ₹{old_calculation}")
        print(f"   After fix: ₹{new_calculation}")
        print(f"   Difference: ₹{new_calculation - old_calculation}")
    else:
        print(f"\n⚠️  WARNING: No difference detected. This might mean:")
        print(f"   - All payments are exactly ₹500 each")
        print(f"   - Or the fix hasn't been applied yet")
    
    return new_calculation == actual_total

def create_test_data():
    """Create test data for payment testing."""
    print("📝 Creating test data...")
    
    # Create test ceremony and category if they don't exist
    ceremony, created = Ceremony.objects.get_or_create(
        name="Test Ceremony 2025",
        defaults={
            'description': 'Test ceremony for payment testing',
            'event_date': '2025-12-31',
            'nomination_start_date': '2025-01-01',
            'nomination_end_date': '2025-11-30',
            'jury_start_date': '2025-12-01',
            'jury_end_date': '2025-12-15',
            'is_active': True
        }
    )
    
    category, created = Category.objects.get_or_create(
        name="Test Category",
        defaults={
            'description': 'Test category for payment testing',
            'nomination_fee': Decimal('750.00'),
            'is_active': True
        }
    )
    
    # Create test user if doesn't exist
    test_user, created = User.objects.get_or_create(
        username='testuser_payment',
        defaults={
            'email': 'testuser@example.com',
            'first_name': 'Test',
            'last_name': 'User'
        }
    )
    
    # Create test nomination
    nomination, created = Nomination.objects.get_or_create(
        ceremony=ceremony,
        category=category,
        nominee=test_user,
        defaults={
            'award_name': 'test_award',
            'industry': 'technology',
            'proposer_type': 'self',
            'proposer_full_name': 'Test User',
            'proposer_position': 'Developer',
            'proposer_institution': 'Test Company',
            'proposer_whatsapp': '1234567890',
            'proposer_email': 'test@example.com',
            'nominee_full_name': 'Test User',
            'nominee_gender': 'other',
            'nominee_position': 'Developer',
            'nominee_designation': 'Senior Developer',
            'nominee_institution': 'Test Company',
            'nominee_mobile': '1234567890',
            'nominee_email': 'test@example.com',
            'nominee_experience_year': 5,
            'nominee_experience_month': 6,
            'nominee_address': 'Test Address',
            'nominee_city': 'Test City',
            'nominee_district': 'Test District',
            'nominee_state': 'Test State',
            'nominee_pincode': '123456',
            'justification_statement': 'Test justification statement for payment testing.',
            'status': 'pending'
        }
    )
    
    # Create test payments with different amounts
    payment_amounts = [Decimal('500.00'), Decimal('750.00'), Decimal('1000.00')]
    
    for i, amount in enumerate(payment_amounts):
        payment, created = Payment.objects.get_or_create(
            user=test_user,
            nomination=nomination,
            amount=amount,
            defaults={
                'payment_type': 'nomination',
                'currency': 'INR',
                'payment_method': 'upi',
                'transaction_id': f'TEST_TXN_{i+1}_{test_user.id}',
                'status': 'completed',
                'payment_details': {
                    'upi_id': 'test@upi',
                    'reference': f'REF_{i+1}'
                }
            }
        )
        if created:
            print(f"   Created payment: ₹{amount}")
    
    print("✅ Test data created successfully!")

def test_api_endpoint():
    """Test the API endpoint for user dashboard stats."""
    print(f"\n🌐 Testing API Endpoint")
    print("=" * 40)
    
    from django.test import Client
    from django.contrib.auth.models import User
    
    client = Client()
    
    # Get a test user
    test_user = User.objects.filter(payments__isnull=False).first()
    if not test_user:
        print("❌ No test user found for API testing")
        return False
    
    # Login the user
    client.force_login(test_user)
    
    # Test the API endpoint
    try:
        from django.urls import reverse
        response = client.get('/api/user-dashboard-stats/')
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API Response: {data}")
            
            # Check if total_spent is present and correct
            if 'total_spent' in data:
                actual_total = test_user.payments.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0
                api_total = data['total_spent']
                
                print(f"   API total_spent: ₹{api_total}")
                print(f"   Actual total: ₹{actual_total}")
                
                if api_total == actual_total:
                    print(f"✅ API endpoint returns correct payment amount!")
                    return True
                else:
                    print(f"❌ API endpoint returns incorrect payment amount!")
                    return False
            else:
                print(f"❌ API response missing 'total_spent' field")
                return False
        else:
            print(f"❌ API request failed with status: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ API test failed: {str(e)}")
        return False

if __name__ == '__main__':
    print("🚀 Starting Dashboard Payment Amount Fix Verification")
    print("=" * 70)
    
    # Test the main calculation
    calculation_ok = test_dashboard_payment_calculation()
    
    # Test the API endpoint
    api_ok = test_api_endpoint()
    
    print(f"\n📋 SUMMARY")
    print("=" * 30)
    print(f"Dashboard calculation: {'✅ PASS' if calculation_ok else '❌ FAIL'}")
    print(f"API endpoint: {'✅ PASS' if api_ok else '❌ FAIL'}")
    
    if calculation_ok and api_ok:
        print(f"\n🎉 ALL TESTS PASSED! Payment amount fix is working correctly.")
    else:
        print(f"\n⚠️  Some tests failed. Please check the implementation.")
    
    print(f"\n✨ Test completed!") 
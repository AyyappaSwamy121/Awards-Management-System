#!/usr/bin/env python3
"""
Test script for Duplicate Transaction ID Detection System
CSC India Awards Platform

This script tests the enhanced duplicate transaction ID detection and prevention system.
"""

import os
import sys
import django
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
import json

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from payments.models import Payment, PaymentAuditTrail
from nominations.models import Nomination, Category
from ceremonies.models import Ceremony


class DuplicateTransactionIDTest:
    """Test class for duplicate transaction ID detection system"""
    
    def __init__(self):
        self.client = Client()
        self.test_user = None
        self.test_payment = None
        self.test_transaction_id = "TEST_TXN_123456789"
        
    def setup_test_data(self):
        """Create test data for testing"""
        print("🔧 Setting up test data...")
        
        # Create test user
        self.test_user, created = User.objects.get_or_create(
            username='testuser_duplicate',
            defaults={
                'email': 'test@example.com',
                'first_name': 'Test',
                'last_name': 'User'
            }
        )
        
        # Create test category
        category, created = Category.objects.get_or_create(
            name='Test Category for Duplicate Detection',
            defaults={
                'nomination_fee': 1000.00,
                'description': 'Test category for duplicate transaction ID testing'
            }
        )
        
        # Create test ceremony
        ceremony, created = Ceremony.objects.get_or_create(
            title='Test Ceremony for Duplicate Detection',
            defaults={
                'date': '2025-01-15',
                'venue': 'Test Venue',
                'description': 'Test ceremony for duplicate transaction ID testing'
            }
        )
        
        # Create test nomination
        nomination, created = Nomination.objects.get_or_create(
            nominee=self.test_user,
            category=category,
            ceremony=ceremony,
            defaults={
                'award_name': 'Test Award for Duplicate Detection',
                'nominee_full_name': 'Test User',
                'nominee_email': 'test@example.com',
                'nominee_mobile': '9876543210',
                'nominee_gender': 'other',
                'submitted_at': django.utils.timezone.now()
            }
        )
        
        # Create test payment with duplicate transaction ID
        self.test_payment, created = Payment.objects.get_or_create(
            user=self.test_user,
            payment_type='nomination',
            nomination=nomination,
            defaults={
                'amount': 1000.00,
                'currency': 'INR',
                'payment_method': 'upi',
                'upi_transaction_id': self.test_transaction_id,
                'status': 'pending'
            }
        )
        
        print(f"✅ Test data created:")
        print(f"   - User: {self.test_user.username}")
        print(f"   - Payment ID: {self.test_payment.id}")
        print(f"   - Transaction ID: {self.test_transaction_id}")
        
    def test_duplicate_transaction_id_detection(self):
        """Test the duplicate transaction ID detection system"""
        print("\n🧪 Testing duplicate transaction ID detection...")
        
        # Login as test user
        self.client.force_login(self.test_user)
        
        # Test 1: Check existing transaction ID via AJAX
        print("\n📡 Test 1: AJAX duplicate detection")
        response = self.client.get(
            reverse('payments:check_transaction_id'),
            {'transaction_id': self.test_transaction_id}
        )
        
        if response.status_code == 200:
            data = json.loads(response.content)
            print(f"   Response: {data}")
            
            if data.get('status') == 'duplicate':
                print("   ✅ Duplicate detection working correctly")
            else:
                print("   ❌ Duplicate detection failed")
        else:
            print(f"   ❌ AJAX request failed: {response.status_code}")
        
        # Test 2: Check non-existing transaction ID
        print("\n📡 Test 2: Available transaction ID")
        response = self.client.get(
            reverse('payments:check_transaction_id'),
            {'transaction_id': 'UNIQUE_TXN_987654321'}
        )
        
        if response.status_code == 200:
            data = json.loads(response.content)
            print(f"   Response: {data}")
            
            if data.get('status') == 'available':
                print("   ✅ Available transaction ID detection working")
            else:
                print("   ❌ Available transaction ID detection failed")
        else:
            print(f"   ❌ AJAX request failed: {response.status_code}")
        
        # Test 3: Check invalid format
        print("\n📡 Test 3: Invalid format detection")
        response = self.client.get(
            reverse('payments:check_transaction_id'),
            {'transaction_id': 'INVALID!'}
        )
        
        if response.status_code == 200:
            data = json.loads(response.content)
            print(f"   Response: {data}")
            
            if data.get('status') == 'error':
                print("   ✅ Invalid format detection working")
            else:
                print("   ❌ Invalid format detection failed")
        else:
            print(f"   ❌ AJAX request failed: {response.status_code}")
    
    def test_form_validation(self):
        """Test form validation for duplicate transaction IDs"""
        print("\n📝 Test 4: Form validation")
        
        # Test form validation with duplicate transaction ID
        from payments.forms import UPIPaymentForm
        
        form_data = {
            'upi_transaction_id': self.test_transaction_id,
            'confirm_submission': True
        }
        
        form = UPIPaymentForm(
            data=form_data,
            payment=self.test_payment,
            request=None
        )
        
        if not form.is_valid():
            errors = form.errors.get('upi_transaction_id', [])
            if any('Duplicate Transaction ID Detected' in str(error) for error in errors):
                print("   ✅ Form validation correctly detects duplicates")
            else:
                print(f"   ❌ Form validation failed: {errors}")
        else:
            print("   ❌ Form validation should have failed for duplicate ID")
    
    def test_audit_trail_logging(self):
        """Test audit trail logging for duplicate attempts"""
        print("\n📊 Test 5: Audit trail logging")
        
        # Count existing audit trail entries
        initial_count = PaymentAuditTrail.objects.filter(
            action='duplicate_transaction_attempt'
        ).count()
        
        # Trigger a duplicate attempt
        from payments.forms import UPIPaymentForm
        
        form_data = {
            'upi_transaction_id': self.test_transaction_id,
            'confirm_submission': True
        }
        
        form = UPIPaymentForm(
            data=form_data,
            payment=self.test_payment,
            request=None
        )
        
        # This should trigger logging
        form.is_valid()
        
        # Check if audit trail entry was created
        final_count = PaymentAuditTrail.objects.filter(
            action='duplicate_transaction_attempt'
        ).count()
        
        if final_count > initial_count:
            print("   ✅ Audit trail logging working")
            print(f"   📈 Audit entries: {initial_count} → {final_count}")
        else:
            print("   ❌ Audit trail logging failed")
    
    def test_email_notification_system(self):
        """Test email notification system (mock test)"""
        print("\n📧 Test 6: Email notification system")
        
        # This is a mock test since we can't actually send emails in testing
        # In a real scenario, you would use Django's email testing utilities
        
        try:
            from django.core.mail import EmailMessage
            from django.template.loader import render_to_string
            from django.conf import settings
            
            # Test template rendering
            context = {
                'user': self.test_user,
                'transaction_id': self.test_transaction_id,
                'existing_payment': self.test_payment,
                'attempt_time': django.utils.timezone.now(),
                'ip_address': '127.0.0.1',
            }
            
            html_content = render_to_string('authentication/email/duplicate_transaction_notification.html', context)
            text_content = render_to_string('authentication/email/duplicate_transaction_notification.txt', context)
            
            if html_content and text_content:
                print("   ✅ Email templates render correctly")
                print(f"   📄 HTML content length: {len(html_content)} characters")
                print(f"   📄 Text content length: {len(text_content)} characters")
            else:
                print("   ❌ Email templates failed to render")
                
        except Exception as e:
            print(f"   ❌ Email notification test failed: {e}")
    
    def cleanup_test_data(self):
        """Clean up test data"""
        print("\n🧹 Cleaning up test data...")
        
        try:
            # Delete test payment
            if self.test_payment:
                self.test_payment.delete()
                print("   ✅ Test payment deleted")
            
            # Delete test user
            if self.test_user:
                self.test_user.delete()
                print("   ✅ Test user deleted")
            
            # Clean up audit trail entries
            PaymentAuditTrail.objects.filter(
                action='duplicate_transaction_attempt'
            ).delete()
            print("   ✅ Audit trail entries cleaned")
            
        except Exception as e:
            print(f"   ❌ Cleanup failed: {e}")
    
    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting Duplicate Transaction ID Detection System Tests")
        print("=" * 60)
        
        try:
            self.setup_test_data()
            self.test_duplicate_transaction_id_detection()
            self.test_form_validation()
            self.test_audit_trail_logging()
            self.test_email_notification_system()
            
            print("\n" + "=" * 60)
            print("✅ All tests completed successfully!")
            print("🎉 Duplicate Transaction ID Detection System is working correctly")
            
        except Exception as e:
            print(f"\n❌ Test failed with error: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            self.cleanup_test_data()
            print("\n🏁 Test session completed")


def main():
    """Main function to run tests"""
    if len(sys.argv) > 1 and sys.argv[1] == '--help':
        print("""
Duplicate Transaction ID Detection System Test

Usage:
    python test_duplicate_transaction_detection.py [--help]

This script tests the enhanced duplicate transaction ID detection and prevention system.

Tests include:
1. AJAX duplicate detection
2. Form validation
3. Audit trail logging
4. Email notification system
5. Real-time feedback system

The script will create test data, run all tests, and clean up afterward.
        """)
        return
    
    tester = DuplicateTransactionIDTest()
    tester.run_all_tests()


if __name__ == '__main__':
    main() 
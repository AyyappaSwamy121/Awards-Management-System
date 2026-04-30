#!/usr/bin/env python
"""
Test script to verify receipt functionality in Django admin
"""

import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import RequestFactory
from django.contrib.auth.models import User
from payments.models import Payment
from authentication.admin import PaymentAdmin
from authentication.pdf_utils import generate_payment_receipt_pdf

def test_receipt_generation():
    """Test the receipt generation functionality"""
    print("Testing receipt generation...")
    
    try:
        # Test PDF generation
        payment_data = {
            'receipt_number': 'RCP-000001',
            'transaction_id': 'TXN-TEST123',
            'customer_name': 'Test User',
            'customer_email': 'test@example.com',
            'amount': 100.00,
            'currency': 'INR',
            'payment_method': 'Stripe',
            'payment_date': '2024-01-01 12:00:00',
            'description': 'Test Payment',
            'status': 'Completed',
        }
        
        pdf_content = generate_payment_receipt_pdf(payment_data)
        print(f"✓ PDF generated successfully. Size: {len(pdf_content)} bytes")
        
        # Test PaymentAdmin view_receipt method
        factory = RequestFactory()
        request = factory.get('/admin/payments/payment/')
        
        # Create a test user
        user, created = User.objects.get_or_create(
            username='testadmin',
            defaults={'email': 'admin@test.com', 'is_staff': True, 'is_superuser': True}
        )
        request.user = user
        
        # Create a test payment
        payment, created = Payment.objects.get_or_create(
            transaction_id='TXN-TEST123',
            defaults={
                'user': user,
                'payment_type': 'nomination',
                'amount': 100.00,
                'currency': 'INR',
                'payment_method': 'stripe',
                'status': 'completed'
            }
        )
        
        # Test the view_receipt method
        admin = PaymentAdmin(Payment, None)
        response = admin.view_receipt(request, payment.id)
        
        if response.status_code == 200:
            print("✓ Receipt view method works correctly")
        else:
            print(f"✗ Receipt view method returned status code: {response.status_code}")
            
    except Exception as e:
        print(f"✗ Error testing receipt functionality: {str(e)}")
        import traceback
        traceback.print_exc()

def test_payment_admin_registration():
    """Test that PaymentAdmin is properly registered"""
    print("\nTesting PaymentAdmin registration...")
    
    try:
        from django.contrib import admin
        from payments.models import Payment
        
        # Check if Payment is registered
        if admin.site.is_registered(Payment):
            print("✓ Payment model is registered in admin")
            
            # Get the admin class
            admin_class = admin.site._registry[Payment]
            print(f"✓ Admin class: {admin_class.__class__.__name__}")
            
            # Check if it has the receipt functionality
            if hasattr(admin_class, 'view_receipt'):
                print("✓ PaymentAdmin has view_receipt method")
            else:
                print("✗ PaymentAdmin missing view_receipt method")
                
            if hasattr(admin_class, 'get_urls'):
                print("✓ PaymentAdmin has get_urls method")
            else:
                print("✗ PaymentAdmin missing get_urls method")
                
        else:
            print("✗ Payment model is not registered in admin")
            
    except Exception as e:
        print(f"✗ Error testing admin registration: {str(e)}")

if __name__ == '__main__':
    print("Testing Receipt Functionality")
    print("=" * 40)
    
    test_receipt_generation()
    test_payment_admin_registration()
    
    print("\nTest completed!") 
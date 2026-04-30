#!/usr/bin/env python
"""
Test to verify dashboard template fix
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import RequestFactory, Client
from django.contrib.auth.models import User
from authentication.views import dashboard_view

def test_dashboard_template():
    """Test that dashboard template renders without errors"""
    print("🔧 Testing Dashboard Template Fix")
    print("=" * 40)
    
    try:
        # Get or create test user
        user, created = User.objects.get_or_create(
            username='test_dashboard_user',
            defaults={
                'email': 'test_dashboard@example.com',
                'first_name': 'Test',
                'last_name': 'Dashboard'
            }
        )
        
        print(f"✅ Using test user: {user.username}")
        
        # Create request
        factory = RequestFactory()
        request = factory.get('/auth/dashboard/')
        request.user = user
        
        # Test dashboard view
        print("\n1. Testing dashboard view...")
        response = dashboard_view(request)
        
        if response.status_code == 200:
            print("✅ Dashboard view returns 200 status")
            
            # Check if template renders without errors
            content = response.content.decode()
            if 'multiply' not in content:
                print("✅ Template does not contain invalid 'multiply' filter")
            else:
                print("❌ Template still contains 'multiply' filter")
                return False
                
            # Check if total_payments_amount is in context
            if 'total_payments_amount' in content or '₹0' in content:
                print("✅ Template contains payment amount information")
            else:
                print("⚠ Template may not display payment amount correctly")
                
        else:
            print(f"❌ Dashboard view returned status {response.status_code}")
            return False
        
        # Test with client
        print("\n2. Testing with Django client...")
        client = Client()
        client.force_login(user)
        
        response = client.get('/auth/dashboard/')
        
        if response.status_code == 200:
            print("✅ Client request successful")
            
            # Check for specific content
            content = response.content.decode()
            if 'Welcome back' in content:
                print("✅ Dashboard shows welcome message")
            else:
                print("⚠ Dashboard may not be displaying correctly")
                
        else:
            print(f"❌ Client request failed with status {response.status_code}")
            return False
        
        print("\n🎉 Dashboard template fix is working!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_dashboard_template()
    if success:
        print("\n✅ Dashboard template error has been fixed!")
    else:
        print("\n❌ Please check the dashboard implementation.") 
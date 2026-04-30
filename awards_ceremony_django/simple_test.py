#!/usr/bin/env python
"""
Simple test script to verify Track Status and My Nominations pages are working
"""

import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User

def test_pages_with_existing_user():
    """Test pages with an existing user"""
    print("🔍 Testing pages with existing user...")
    
    # Get an existing user
    try:
        user = User.objects.first()
        if not user:
            print("❌ No users found in database. Please create a user first.")
            return
        
        print(f"✅ Using existing user: {user.username}")
        
        # Test the views
        client = Client()
        client.login(username=user.username, password='password')  # Try common password
        
        # Test Track Status page
        try:
            response = client.get('/auth/task-status/')
            print(f"✅ Track Status page status code: {response.status_code}")
            
            if response.status_code == 200:
                print("✅ Track Status page loaded successfully!")
            elif response.status_code == 302:
                print("⚠️ Track Status page redirected (likely login required)")
            else:
                print(f"❌ Track Status page failed with status: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Track Status page error: {str(e)}")
        
        # Test My Nominations page
        try:
            response = client.get('/nominations/my-nominations/')
            print(f"✅ My Nominations page status code: {response.status_code}")
            
            if response.status_code == 200:
                print("✅ My Nominations page loaded successfully!")
            elif response.status_code == 302:
                print("⚠️ My Nominations page redirected (likely login required)")
            else:
                print(f"❌ My Nominations page failed with status: {response.status_code}")
                
        except Exception as e:
            print(f"❌ My Nominations page error: {str(e)}")
        
        # Test User History page
        try:
            response = client.get('/auth/user-history/')
            print(f"✅ User History page status code: {response.status_code}")
            
            if response.status_code == 200:
                print("✅ User History page loaded successfully!")
            elif response.status_code == 302:
                print("⚠️ User History page redirected (likely login required)")
            else:
                print(f"❌ User History page failed with status: {response.status_code}")
                
        except Exception as e:
            print(f"❌ User History page error: {str(e)}")
        
    except Exception as e:
        print(f"❌ Test error: {str(e)}")

def test_url_patterns():
    """Test that URL patterns are correctly configured"""
    print("\n🔍 Testing URL patterns...")
    
    try:
        from django.urls import reverse
        
        # Test URL patterns
        urls_to_test = [
            'authentication:task_status',
            'authentication:user_history',
            'nominations:my_nominations',
        ]
        
        for url_name in urls_to_test:
            try:
                url = reverse(url_name)
                print(f"✅ URL pattern '{url_name}' resolves to: {url}")
            except Exception as e:
                print(f"❌ URL pattern '{url_name}' failed: {str(e)}")
                
    except Exception as e:
        print(f"❌ URL pattern test error: {str(e)}")

if __name__ == '__main__':
    print("🚀 Starting simple page tests...\n")
    
    test_url_patterns()
    test_pages_with_existing_user()
    
    print("\n✅ All tests completed!") 
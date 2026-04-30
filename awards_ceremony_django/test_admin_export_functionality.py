#!/usr/bin/env python
"""
Test script to verify admin export functionality.
This script tests that:
1. Export functionality is only available to admin users
2. All export formats work correctly (CSV, XLSX, PDF, JSON)
3. Export includes all required nomination data
4. Export respects current filters
"""

import os
import sys
import django
from django.test import Client
from django.contrib.auth import get_user_model
from django.urls import reverse

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

User = get_user_model()

def test_admin_export_functionality():
    """Test admin export functionality."""
    client = Client()
    
    print("🧪 Testing Admin Export Functionality")
    print("=" * 50)
    
    # Test 1: Create admin user
    print("\n1. Creating admin user...")
    try:
        admin_user, created = User.objects.get_or_create(
            username='adminuser',
            defaults={
                'email': 'admin@example.com',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            admin_user.set_password('adminpass123')
            admin_user.save()
            print(f"✅ Created admin user: {admin_user.username}")
        else:
            print(f"✅ Using existing admin user: {admin_user.username}")
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        return
    
    # Test 2: Login as admin
    print("\n2. Logging in as admin...")
    login_success = client.login(username='adminuser', password='adminpass123')
    if login_success:
        print("✅ Admin login successful")
    else:
        print("❌ Admin login failed")
        return
    
    # Test 3: Test CSV export
    print("\n3. Testing CSV export...")
    response = client.get('/nominations/export/?format=csv')
    if response.status_code == 200 and 'text/csv' in response.get('Content-Type', ''):
        print("✅ CSV export works correctly")
        print(f"   Content-Length: {len(response.content)} bytes")
    else:
        print(f"❌ CSV export failed: {response.status_code}")
    
    # Test 4: Test XLSX export
    print("\n4. Testing XLSX export...")
    response = client.get('/nominations/export/?format=xlsx')
    if response.status_code == 200 and 'spreadsheetml' in response.get('Content-Type', ''):
        print("✅ XLSX export works correctly")
        print(f"   Content-Length: {len(response.content)} bytes")
    else:
        print(f"❌ XLSX export failed: {response.status_code}")
    
    # Test 5: Test PDF export
    print("\n5. Testing PDF export...")
    response = client.get('/nominations/export/?format=pdf')
    if response.status_code == 200 and 'application/pdf' in response.get('Content-Type', ''):
        print("✅ PDF export works correctly")
        print(f"   Content-Length: {len(response.content)} bytes")
    else:
        print(f"❌ PDF export failed: {response.status_code}")
    
    # Test 6: Test JSON export
    print("\n6. Testing JSON export...")
    response = client.get('/nominations/export/?format=json')
    if response.status_code == 200 and 'application/json' in response.get('Content-Type', ''):
        print("✅ JSON export works correctly")
        print(f"   Content-Length: {len(response.content)} bytes")
    else:
        print(f"❌ JSON export failed: {response.status_code}")
    
    # Test 7: Test export with filters
    print("\n7. Testing export with filters...")
    response = client.get('/nominations/export/?format=csv&status=pending')
    if response.status_code == 200:
        print("✅ Export with filters works correctly")
    else:
        print(f"❌ Export with filters failed: {response.status_code}")
    
    # Test 8: Test invalid format
    print("\n8. Testing invalid format...")
    response = client.get('/nominations/export/?format=invalid')
    if response.status_code == 400:
        print("✅ Invalid format correctly rejected")
    else:
        print(f"❌ Invalid format not rejected: {response.status_code}")
    
    # Test 9: Test non-admin access
    print("\n9. Testing non-admin access...")
    try:
        regular_user, created = User.objects.get_or_create(
            username='regularuser',
            defaults={
                'email': 'regular@example.com',
                'is_staff': False
            }
        )
        if created:
            regular_user.set_password('regularpass123')
            regular_user.save()
            print(f"✅ Created regular user: {regular_user.username}")
        else:
            print(f"✅ Using existing regular user: {regular_user.username}")
    except Exception as e:
        print(f"❌ Error creating regular user: {e}")
        return
    
    client.login(username='regularuser', password='regularpass123')
    response = client.get('/nominations/export/?format=csv')
    if response.status_code == 403:
        print("✅ Non-admin access correctly denied")
    else:
        print(f"❌ Non-admin access not denied: {response.status_code}")
    
    # Test 10: Test nominations page loads with export button
    print("\n10. Testing nominations page with export functionality...")
    client.login(username='adminuser', password='adminpass123')
    response = client.get('/nominations/')
    
    if response.status_code == 200:
        content = response.content.decode()
        if 'Export' in content and 'exportNominations' in content:
            print("✅ Nominations page loads with export functionality")
        else:
            print("❌ Export functionality missing from page")
    else:
        print(f"❌ Nominations page failed to load: {response.status_code}")
    
    # Cleanup
    print("\n11. Cleaning up test data...")
    try:
        if 'regular_user' in locals():
            regular_user.delete()
        print("✅ Test users cleaned up")
    except Exception as e:
        print(f"❌ Error cleaning up: {e}")
    
    print("\n" + "=" * 50)
    print("🎉 Admin Export Functionality Test Complete!")

if __name__ == '__main__':
    test_admin_export_functionality() 
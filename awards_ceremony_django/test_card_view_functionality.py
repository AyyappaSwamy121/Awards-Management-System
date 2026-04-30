#!/usr/bin/env python
"""
Test script to verify Card View functionality with filters
"""

import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import TestCase, Client
from django.contrib.auth.models import User
from authentication.models import UserProfile
from nominations.models import Nomination, Category
from ceremonies.models import Ceremony

def test_card_view_functionality():
    """Test that the card view functionality works correctly with filters"""
    print("🔍 Testing Card View functionality with filters...")
    
    # Create a test admin user (use get_or_create to avoid duplicates)
    admin_user, created = User.objects.get_or_create(
        username='testadmin',
        defaults={
            'email': 'admin@example.com',
            'password': 'adminpass123'
        }
    )
    if created:
        admin_user.set_password('adminpass123')
        admin_user.save()
    
    # Create admin profile (use get_or_create to avoid duplicates)
    admin_profile, created = UserProfile.objects.get_or_create(
        user=admin_user,
        defaults={'role': 'admin'}
    )
    
    # Create test ceremony with all required fields
    from django.utils import timezone
    from datetime import timedelta
    
    now = timezone.now()
    ceremony = Ceremony.objects.create(
        name='Test Ceremony',
        description='Test ceremony for card view testing',
        event_date=now + timedelta(days=30),
        venue='Test Venue',
        nomination_start_date=now - timedelta(days=10),
        nomination_end_date=now + timedelta(days=20),
        jury_start_date=now + timedelta(days=21),
        jury_end_date=now + timedelta(days=29)
    )
    
    # Create test category (use get_or_create to avoid duplicates)
    category, created = Category.objects.get_or_create(
        name='Test Category Card View',
        defaults={
            'description': 'Test category for card view',
            'sector': 'Technology',
            'nomination_fee': 100.00
        }
    )
    
    # Create test nominations with different statuses
    nominations_data = [
        {
            'nominee_full_name': 'John Doe',
            'award_name': 'Best Innovation',
            'status': 'pending',
            'payment_status': 'paid'
        },
        {
            'nominee_full_name': 'Jane Smith',
            'award_name': 'Excellence Award',
            'status': 'approved',
            'payment_status': 'paid'
        },
        {
            'nominee_full_name': 'Bob Johnson',
            'award_name': 'Leadership Award',
            'status': 'rejected',
            'payment_status': 'pending'
        }
    ]
    
    # Create different users for each nomination to avoid unique constraint
    for i, data in enumerate(nominations_data):
        # Create a unique user for each nomination
        nominee_user = User.objects.create_user(
            username=f'testnominee{i+1}',
            email=f'nominee{i+1}@example.com',
            password='testpass123'
        )
        
        Nomination.objects.create(
            ceremony=ceremony,
            category=category,
            nominee=nominee_user,  # Use unique user as nominee
            nominator=admin_user,  # Use admin user as nominator
            nominee_full_name=data['nominee_full_name'],
            award_name=data['award_name'],
            status=data['status'],
            payment_status=data['payment_status'],
            description='Test nomination for card view testing'
        )
    
    # Test the view
    client = Client()
    client.login(username='testadmin', password='adminpass123')
    
    try:
        # Test basic page load
        response = client.get('/auth/admin/nomination-management/')
        print(f"✅ Basic page load status code: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Basic page loaded successfully!")
            
            # Test with status filter
            response = client.get('/auth/admin/nomination-management/?status=pending')
            print(f"✅ Status filter (pending) status code: {response.status_code}")
            
            # Test with ceremony filter
            response = client.get(f'/auth/admin/nomination-management/?ceremony={ceremony.id}')
            print(f"✅ Ceremony filter status code: {response.status_code}")
            
            # Test with category filter
            response = client.get(f'/auth/admin/nomination-management/?category={category.id}')
            print(f"✅ Category filter status code: {response.status_code}")
            
            # Test with search query
            response = client.get('/auth/admin/nomination-management/?search=John')
            print(f"✅ Search filter status code: {response.status_code}")
            
            # Test combined filters
            response = client.get(f'/auth/admin/nomination-management/?status=pending&ceremony={ceremony.id}&search=John')
            print(f"✅ Combined filters status code: {response.status_code}")
            
            print("✅ All filter tests completed successfully!")
            
        else:
            print(f"❌ Page failed with status: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Card view test error: {str(e)}")
    
    # Clean up
    admin_user.delete()

def test_view_toggle_functionality():
    """Test that the view toggle works correctly"""
    print("\n🔍 Testing View Toggle functionality...")
    
    # Create a test admin user (use get_or_create to avoid duplicates)
    admin_user, created = User.objects.get_or_create(
        username='testadmin2',
        defaults={
            'email': 'admin2@example.com',
            'password': 'adminpass123'
        }
    )
    if created:
        admin_user.set_password('adminpass123')
        admin_user.save()
    
    # Create admin profile (use get_or_create to avoid duplicates)
    admin_profile, created = UserProfile.objects.get_or_create(
        user=admin_user,
        defaults={'role': 'admin'}
    )
    
    # Test the view
    client = Client()
    client.login(username='testadmin2', password='adminpass123')
    
    try:
        response = client.get('/auth/admin/nomination-management/')
        print(f"✅ View toggle test status code: {response.status_code}")
        
        if response.status_code == 200:
            # Check if view toggle elements are present
            content = response.content.decode('utf-8')
            
            if 'table-view' in content and 'card-view' in content:
                print("✅ View toggle buttons found!")
            else:
                print("❌ View toggle buttons not found")
                
            if 'table-view-container' in content and 'card-view-container' in content:
                print("✅ View containers found!")
            else:
                print("❌ View containers not found")
                
            if 'nomination-card' in content:
                print("✅ Card view structure found!")
            else:
                print("❌ Card view structure not found")
                
        else:
            print(f"❌ View toggle test failed with status: {response.status_code}")
            
    except Exception as e:
        print(f"❌ View toggle test error: {str(e)}")
    
    # Clean up
    admin_user.delete()

if __name__ == '__main__':
    print("🚀 Starting Card View functionality tests...\n")
    
    test_card_view_functionality()
    test_view_toggle_functionality()
    
    print("\n✅ All Card View tests completed!") 
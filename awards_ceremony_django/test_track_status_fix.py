#!/usr/bin/env python
"""
Test script to verify Track Status and My Nominations pages are working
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
from payments.models import Payment

def test_track_status_page():
    """Test that the track status page loads without errors"""
    print("🔍 Testing Track Status page...")
    
    # Create a test user
    user = User.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123'
    )
    
    # Create user profile (use get_or_create to avoid duplicates)
    profile, created = UserProfile.objects.get_or_create(
        user=user,
        defaults={'role': 'user'}
    )
    
    # Create test data
    ceremony = Ceremony.objects.create(
        name='Test Ceremony',
        description='Test ceremony for testing',
        event_date='2024-12-31'
    )
    
    category = Category.objects.create(
        name='Test Category',
        description='Test category',
        ceremony=ceremony
    )
    
    # Create a test nomination
    nomination = Nomination.objects.create(
        ceremony=ceremony,
        category=category,
        nominee=user,
        nominator=user,
        description='Test nomination',
        status='pending'
    )
    
    # Create a test payment
    payment = Payment.objects.create(
        user=user,
        payment_type='nomination',
        nomination=nomination,
        amount=100.00,
        payment_method='cash',
        status='completed'
    )
    
    # Test the view
    client = Client()
    client.login(username='testuser', password='testpass123')
    
    try:
        response = client.get('/authentication/task-status/')
        print(f"✅ Track Status page status code: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Track Status page loaded successfully!")
        else:
            print(f"❌ Track Status page failed with status: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Track Status page error: {str(e)}")
    
    # Clean up
    user.delete()

def test_my_nominations_page():
    """Test that the my nominations page loads without errors"""
    print("\n🔍 Testing My Nominations page...")
    
    # Create a test user
    user = User.objects.create_user(
        username='testuser2',
        email='test2@example.com',
        password='testpass123'
    )
    
    # Create user profile (use get_or_create to avoid duplicates)
    profile, created = UserProfile.objects.get_or_create(
        user=user,
        defaults={'role': 'user'}
    )
    
    # Create test data
    ceremony = Ceremony.objects.create(
        name='Test Ceremony 2',
        description='Test ceremony for testing',
        event_date='2024-12-31'
    )
    
    category = Category.objects.create(
        name='Test Category 2',
        description='Test category',
        ceremony=ceremony
    )
    
    # Create a test nomination
    nomination = Nomination.objects.create(
        ceremony=ceremony,
        category=category,
        nominee=user,
        nominator=user,
        description='Test nomination',
        status='pending'
    )
    
    # Test the view
    client = Client()
    client.login(username='testuser2', password='testpass123')
    
    try:
        response = client.get('/nominations/my-nominations/')
        print(f"✅ My Nominations page status code: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ My Nominations page loaded successfully!")
        else:
            print(f"❌ My Nominations page failed with status: {response.status_code}")
            
    except Exception as e:
        print(f"❌ My Nominations page error: {str(e)}")
    
    # Clean up
    user.delete()

def test_user_history_page():
    """Test that the user history page loads without errors"""
    print("\n🔍 Testing User History page...")
    
    # Create a test user
    user = User.objects.create_user(
        username='testuser3',
        email='test3@example.com',
        password='testpass123'
    )
    
    # Create user profile (use get_or_create to avoid duplicates)
    profile, created = UserProfile.objects.get_or_create(
        user=user,
        defaults={'role': 'user'}
    )
    
    # Test the view
    client = Client()
    client.login(username='testuser3', password='testpass123')
    
    try:
        response = client.get('/authentication/user-history/')
        print(f"✅ User History page status code: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ User History page loaded successfully!")
        else:
            print(f"❌ User History page failed with status: {response.status_code}")
            
    except Exception as e:
        print(f"❌ User History page error: {str(e)}")
    
    # Clean up
    user.delete()

if __name__ == '__main__':
    print("🚀 Starting Track Status and Nominations page tests...\n")
    
    test_track_status_page()
    test_my_nominations_page()
    test_user_history_page()
    
    print("\n✅ All tests completed!") 
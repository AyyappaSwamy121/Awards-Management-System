#!/usr/bin/env python
"""
Test script to verify Remove Judge functionality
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
from nominations.models import Nomination, Category, JuryScore
from ceremonies.models import Ceremony

def test_remove_judge_functionality():
    """Test that the remove judge functionality works correctly"""
    print("🔍 Testing Remove Judge functionality...")
    
    # Create a test admin user
    admin_user = User.objects.create_user(
        username='admin_test',
        email='admin@test.com',
        password='adminpass123'
    )
    
    # Create admin profile
    admin_profile, created = UserProfile.objects.get_or_create(
        user=admin_user,
        defaults={'role': 'admin'}
    )
    
    # Create a test judge user
    judge_user = User.objects.create_user(
        username='judge_test',
        email='judge@test.com',
        password='judgepass123'
    )
    
    # Create judge profile
    judge_profile, created = UserProfile.objects.get_or_create(
        user=judge_user,
        defaults={'role': 'judge'}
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
        nominee=judge_user,
        nominator=judge_user,
        description='Test nomination',
        status='approved'
    )
    
    # Test the view before removing judge
    client = Client()
    client.login(username='admin_test', password='adminpass123')
    
    try:
        # First, check that the judge is visible in the management view
        response = client.get('/auth/admin/judge-management/')
        print(f"✅ Judge Management page status code: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Judge Management page loaded successfully!")
            
            # Check if judge is in the response
            if 'judge_test' in str(response.content):
                print("✅ Judge is visible in management view")
            else:
                print("❌ Judge not found in management view")
        else:
            print(f"❌ Judge Management page failed with status: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Judge Management page error: {str(e)}")
    
    # Test removing the judge
    try:
        response = client.post('/auth/admin/judge-management/', {
            'action': 'remove_judge',
            'judge_id': judge_user.id
        })
        print(f"✅ Remove judge POST status code: {response.status_code}")
        
        if response.status_code == 302:  # Redirect after successful removal
            print("✅ Remove judge action completed successfully!")
            
            # Check if judge role was removed
            judge_profile.refresh_from_db()
            if judge_profile.role == 'user':
                print("✅ Judge role successfully changed to 'user'")
            else:
                print(f"❌ Judge role not changed. Current role: {judge_profile.role}")
        else:
            print(f"❌ Remove judge action failed with status: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Remove judge action error: {str(e)}")
    
    # Clean up
    admin_user.delete()
    judge_user.delete()

def test_remove_judge_with_assignments():
    """Test that judges with assignments cannot be removed"""
    print("\n🔍 Testing Remove Judge with assignments...")
    
    # Create a test admin user
    admin_user = User.objects.create_user(
        username='admin_test2',
        email='admin2@test.com',
        password='adminpass123'
    )
    
    # Create admin profile
    admin_profile, created = UserProfile.objects.get_or_create(
        user=admin_user,
        defaults={'role': 'admin'}
    )
    
    # Create a test judge user
    judge_user = User.objects.create_user(
        username='judge_test2',
        email='judge2@test.com',
        password='judgepass123'
    )
    
    # Create judge profile
    judge_profile, created = UserProfile.objects.get_or_create(
        user=judge_user,
        defaults={'role': 'judge'}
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
        nominee=judge_user,
        nominator=judge_user,
        description='Test nomination',
        status='approved'
    )
    
    # Create a jury score (assignment) for the judge
    jury_score = JuryScore.objects.create(
        jury_member=judge_user,
        nomination=nomination,
        score=85,
        comments='Test score'
    )
    
    # Test removing judge with assignments
    client = Client()
    client.login(username='admin_test2', password='adminpass123')
    
    try:
        response = client.post('/auth/admin/judge-management/', {
            'action': 'remove_judge',
            'judge_id': judge_user.id
        })
        print(f"✅ Remove judge with assignments POST status code: {response.status_code}")
        
        if response.status_code == 302:  # Redirect after attempted removal
            print("✅ Remove judge action completed (should show warning)")
            
            # Check if judge role was NOT removed (should still be judge)
            judge_profile.refresh_from_db()
            if judge_profile.role == 'judge':
                print("✅ Judge role correctly preserved (has assignments)")
            else:
                print(f"❌ Judge role incorrectly changed. Current role: {judge_profile.role}")
        else:
            print(f"❌ Remove judge action failed with status: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Remove judge action error: {str(e)}")
    
    # Clean up
    admin_user.delete()
    judge_user.delete()

if __name__ == '__main__':
    print("🚀 Starting Remove Judge functionality tests...\n")
    
    test_remove_judge_functionality()
    test_remove_judge_with_assignments()
    
    print("\n✅ All Remove Judge tests completed!") 
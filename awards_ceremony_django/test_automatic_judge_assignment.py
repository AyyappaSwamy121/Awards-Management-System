#!/usr/bin/env python
"""
Test script to verify automatic judge assignment functionality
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
from django.utils import timezone
from authentication.models import UserProfile
from nominations.models import Nomination, JuryScore
from ceremonies.models import Ceremony, Category
from payments.models import Payment
from nominations.services import auto_assign_judges_to_nomination, manual_assign_judge_to_nomination

def test_automatic_judge_assignment():
    """Test automatic judge assignment when payment is completed"""
    print("🔍 Testing Automatic Judge Assignment...")
    
    # Create test users
    admin_user, created = User.objects.get_or_create(
        username='testadmin',
        defaults={
            'email': 'admin@test.com',
            'password': 'testpass123'
        }
    )
    if created:
        admin_user.set_password('testpass123')
        admin_user.save()
    
    nominee_user, created = User.objects.get_or_create(
        username='testnominee',
        defaults={
            'email': 'nominee@test.com',
            'password': 'testpass123'
        }
    )
    if created:
        nominee_user.set_password('testpass123')
        nominee_user.save()
    
    # Create user profiles
    admin_profile, _ = UserProfile.objects.get_or_create(
        user=admin_user,
        defaults={'role': 'admin', 'is_admin': True}
    )
    
    nominee_profile, _ = UserProfile.objects.get_or_create(
        user=nominee_user,
        defaults={'role': 'user'}
    )
    
    # Create test judges
    judge1, created = User.objects.get_or_create(
        username='judge1',
        defaults={
            'email': 'judge1@test.com',
            'password': 'testpass123'
        }
    )
    if created:
        judge1.set_password('testpass123')
        judge1.save()
    
    judge2, created = User.objects.get_or_create(
        username='judge2',
        defaults={
            'email': 'judge2@test.com',
            'password': 'testpass123'
        }
    )
    if created:
        judge2.set_password('testpass123')
        judge2.save()
    
    # Create judge profiles
    judge1_profile, _ = UserProfile.objects.get_or_create(
        user=judge1,
        defaults={'role': 'judge'}
    )
    
    judge2_profile, _ = UserProfile.objects.get_or_create(
        user=judge2,
        defaults={'role': 'judge'}
    )
    
    # Create JudgeProfile objects
    from nominations.models import JudgeProfile
    judge1_judge_profile, _ = JudgeProfile.objects.get_or_create(
        user=judge1,
        defaults={'is_available': True}
    )
    
    judge2_judge_profile, _ = JudgeProfile.objects.get_or_create(
        user=judge2,
        defaults={'is_available': True}
    )
    
    # Create test ceremony and category
    ceremony, created = Ceremony.objects.get_or_create(
        name='Test Ceremony Auto Assignment',
        defaults={
            'description': 'Test ceremony for automatic judge assignment',
            'event_date': '2024-12-31',
            'nomination_start_date': timezone.now(),
            'nomination_end_date': timezone.now() + timezone.timedelta(days=30),
            'jury_start_date': timezone.now() + timezone.timedelta(days=31),
            'jury_end_date': timezone.now() + timezone.timedelta(days=60),
            'venue': 'Test Venue'
        }
    )
    
    category, created = Category.objects.get_or_create(
        name='Test Category Auto Assignment',
        defaults={
            'description': 'Test category for automatic judge assignment',
            'nomination_fee': 100.00,
            'sector': 'Technology'
        }
    )
    
    # Create test nomination
    nomination, created = Nomination.objects.get_or_create(
        ceremony=ceremony,
        category=category,
        nominee=nominee_user,
        defaults={
            'nominator': nominee_user,
            'description': 'Test nomination for automatic judge assignment',
            'status': 'pending',
            'nominee_full_name': 'Test Nominee',
            'nominee_email': 'nominee@test.com',
            'nominee_institution': 'Test Institution'
        }
    )
    
    # Create payment for the nomination
    payment, created = Payment.objects.get_or_create(
        user=nominee_user,
        payment_type='nomination',
        nomination=nomination,
        defaults={
            'amount': 100.00,
            'payment_method': 'cash',
            'status': 'completed'
        }
    )
    
    print(f"✅ Created test nomination: {nomination.id}")
    print(f"✅ Created payment: {payment.id}")
    print(f"✅ Available judges: {judge1.username}, {judge2.username}")
    
    # Test automatic judge assignment
    print("\n🔍 Testing automatic judge assignment...")
    success = auto_assign_judges_to_nomination(nomination)
    
    if success:
        print("✅ Automatic judge assignment successful!")
        
        # Check if judges were assigned
        jury_scores = JuryScore.objects.filter(nomination=nomination)
        print(f"✅ Assigned {jury_scores.count()} judges to nomination")
        
        for jury_score in jury_scores:
            print(f"   - Judge: {jury_score.jury_member.username}")
            print(f"   - Final Score: {jury_score.is_final}")
    else:
        print("❌ Automatic judge assignment failed!")
    
    # Test manual judge assignment
    print("\n🔍 Testing manual judge assignment...")
    success, message = manual_assign_judge_to_nomination(nomination, judge1, admin_user)
    
    if success:
        print(f"✅ Manual judge assignment successful: {message}")
    else:
        print(f"❌ Manual judge assignment failed: {message}")
    
    # Clean up
    admin_user.delete()
    nominee_user.delete()
    judge1.delete()
    judge2.delete()
    ceremony.delete()
    category.delete()
    
    print("\n✅ Test completed!")

def test_judge_assignment_api():
    """Test judge assignment API endpoints"""
    print("\n🔍 Testing Judge Assignment API...")
    
    # Create test client
    client = Client()
    
    # Create test admin user
    admin_user, created = User.objects.get_or_create(
        username='testadmin_api',
        defaults={
            'email': 'admin_api@test.com',
            'password': 'testpass123'
        }
    )
    if created:
        admin_user.set_password('testpass123')
        admin_user.save()
    
    admin_profile, _ = UserProfile.objects.get_or_create(
        user=admin_user,
        defaults={'role': 'admin', 'is_admin': True}
    )
    
    # Login as admin
    client.login(username='testadmin_api', password='testpass123')
    
    # Test get available judges endpoint
    print("🔍 Testing get available judges endpoint...")
    response = client.get('/auth/admin/get-available-judges/')
    print(f"✅ Response status: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Found {data.get('count', 0)} available judges")
    else:
        print(f"❌ Failed to get available judges: {response.status_code}")
    
    # Clean up
    admin_user.delete()
    
    print("✅ API test completed!")

if __name__ == '__main__':
    print("🚀 Starting Automatic Judge Assignment Tests...\n")
    
    test_automatic_judge_assignment()
    test_judge_assignment_api()
    
    print("\n✅ All tests completed!") 
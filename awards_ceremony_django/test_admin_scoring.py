#!/usr/bin/env python
"""
Test script to verify admin scoring functionality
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

def test_admin_scoring_functionality():
    """Test admin scoring functionality"""
    print("🔍 Testing Admin Scoring Functionality...")
    
    # Create test users
    admin_user, created = User.objects.get_or_create(
        username='testadmin_scoring',
        defaults={
            'email': 'admin_scoring@test.com',
            'password': 'testpass123'
        }
    )
    if created:
        admin_user.set_password('testpass123')
        admin_user.save()
    
    nominee_user, created = User.objects.get_or_create(
        username='testnominee_scoring',
        defaults={
            'email': 'nominee_scoring@test.com',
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
    
    # Create test ceremony and category
    ceremony, created = Ceremony.objects.get_or_create(
        name='Test Ceremony Scoring',
        defaults={
            'description': 'Test ceremony for scoring',
            'event_date': '2024-12-31',
            'nomination_start_date': timezone.now(),
            'nomination_end_date': timezone.now() + timezone.timedelta(days=30),
            'jury_start_date': timezone.now() + timezone.timedelta(days=31),
            'jury_end_date': timezone.now() + timezone.timedelta(days=60),
            'venue': 'Test Venue'
        }
    )
    
    category, created = Category.objects.get_or_create(
        name='Test Category Scoring',
        defaults={
            'description': 'Test category for scoring',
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
            'description': 'Test nomination for scoring',
            'status': 'pending',
            'nominee_full_name': 'Test Nominee Scoring',
            'nominee_email': 'nominee_scoring@test.com',
            'nominee_institution': 'Test Institution'
        }
    )
    
    print(f"✅ Created test nomination: {nomination.id}")
    print(f"✅ Created admin user: {admin_user.username}")
    
    # Test admin scoring view
    client = Client()
    client.login(username='testadmin_scoring', password='testpass123')
    
    # Test GET request to scoring page
    print("\n🔍 Testing admin scoring page access...")
    response = client.get(f'/auth/admin/score-nomination/{nomination.id}/')
    print(f"✅ Scoring page status: {response.status_code}")
    
    if response.status_code == 200:
        print("✅ Admin scoring page loaded successfully!")
    else:
        print(f"❌ Admin scoring page failed with status: {response.status_code}")
    
    # Test POST request with scoring data
    print("\n🔍 Testing admin scoring submission...")
    scoring_data = {
        'criterion_innovation': '8',
        'criterion_impact': '7',
        'criterion_excellence': '9',
        'criterion_leadership': '6',
        'criterion_sustainability': '7',
        'criterion_community_contribution': '8',
        'criterion_technical_skill': '9',
        'criterion_business_acumen': '7',
        'criterion_creativity': '8',
        'criterion_professionalism': '9',
        'comments': 'Excellent nomination with strong technical skills and innovation.'
    }
    
    response = client.post(f'/auth/admin/score-nomination/{nomination.id}/', scoring_data)
    print(f"✅ Scoring submission status: {response.status_code}")
    
    if response.status_code == 302:  # Redirect after successful submission
        print("✅ Admin scoring submission successful!")
        
        # Check if jury score was created
        jury_score = JuryScore.objects.filter(
            nomination=nomination,
            jury_member=admin_user
        ).first()
        
        if jury_score:
            print(f"✅ Jury score created with total score: {jury_score.total_score}")
            print(f"✅ Comments: {jury_score.comments}")
            print(f"✅ Is final: {jury_score.is_final}")
        else:
            print("❌ Jury score was not created")
    else:
        print(f"❌ Admin scoring submission failed with status: {response.status_code}")
    
    # Clean up
    admin_user.delete()
    nominee_user.delete()
    ceremony.delete()
    category.delete()
    
    print("\n✅ Admin scoring test completed!")

def test_scoring_criteria():
    """Test scoring criteria and calculations"""
    print("\n🔍 Testing Scoring Criteria...")
    
    # Test criteria definitions
    criteria = [
        ('innovation', 'Innovation & Creativity'),
        ('impact', 'Impact & Results'),
        ('excellence', 'Excellence & Quality'),
        ('leadership', 'Leadership & Vision'),
        ('sustainability', 'Sustainability & Long-term Value'),
        ('community_contribution', 'Community Contribution'),
        ('technical_skill', 'Technical Skill & Expertise'),
        ('business_acumen', 'Business Acumen'),
        ('creativity', 'Creativity & Originality'),
        ('professionalism', 'Professionalism & Ethics')
    ]
    
    print(f"✅ Found {len(criteria)} scoring criteria:")
    for criterion_key, criterion_name in criteria:
        print(f"   - {criterion_key}: {criterion_name}")
    
    # Test score calculation
    test_scores = {
        'innovation': 8,
        'impact': 7,
        'excellence': 9,
        'leadership': 6,
        'sustainability': 7,
        'community_contribution': 8,
        'technical_skill': 9,
        'business_acumen': 7,
        'creativity': 8,
        'professionalism': 9
    }
    
    total_score = sum(test_scores.values())
    average_score = total_score / len(test_scores)
    
    print(f"✅ Test scores calculated:")
    print(f"   - Total score: {total_score}")
    print(f"   - Average score: {average_score:.1f}")
    
    print("✅ Scoring criteria test completed!")

if __name__ == '__main__':
    print("🚀 Starting Admin Scoring Tests...\n")
    
    test_admin_scoring_functionality()
    test_scoring_criteria()
    
    print("\n✅ All admin scoring tests completed!") 
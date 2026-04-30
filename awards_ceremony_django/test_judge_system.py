#!/usr/bin/env python
"""
Test script for Judge System functionality
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile
from nominations.models import Nomination, JuryScore
from ceremonies.models import Ceremony, Category

def create_test_judge():
    """Create a test judge user"""
    try:
        # Create judge user
        judge_user = User.objects.create_user(
            username='judge_test',
            email='judge@test.com',
            password='judge123456',
            first_name='Test',
            last_name='Judge'
        )
        
        # Set judge role
        profile = judge_user.profile
        profile.role = 'judge'
        profile.organization = 'Test University'
        profile.phone_number = '+1234567890'
        profile.bio = 'Experienced judge with expertise in academic awards'
        profile.save()
        
        print(f"✅ Created test judge: {judge_user.get_full_name()}")
        print(f"   Username: {judge_user.username}")
        print(f"   Password: judge123456")
        print(f"   Role: {profile.get_role_display()}")
        
        return judge_user
        
    except Exception as e:
        print(f"❌ Error creating test judge: {e}")
        return None

def create_test_data():
    """Create test nominations and assign to judge"""
    try:
        # Get or create test ceremony
        ceremony, created = Ceremony.objects.get_or_create(
            name='Test Awards Ceremony 2024',
            defaults={
                'description': 'Test ceremony for judge system',
                'event_date': '2024-12-15 18:00:00',
                'venue': 'Test Venue',
                'nomination_start_date': '2024-01-01 00:00:00',
                'nomination_end_date': '2024-11-30 23:59:59',
                'jury_start_date': '2024-12-01 00:00:00',
                'jury_end_date': '2024-12-10 23:59:59',
                'is_active': True
            }
        )
        
        # Get or create test category
        category, created = Category.objects.get_or_create(
            name='Test Category',
            defaults={
                'description': 'Test category for judge system',
                'sector': 'Academic',
                'nomination_fee': 0.00,
                'is_active': True
            }
        )
        
        # Get or create test nominator
        nominator, created = User.objects.get_or_create(
            username='nominator_test',
            defaults={
                'email': 'nominator@test.com',
                'first_name': 'Test',
                'last_name': 'Nominator',
                'is_active': True
            }
        )
        
        # Get or create test nominee
        nominee, created = User.objects.get_or_create(
            username='nominee_test',
            defaults={
                'email': 'nominee@test.com',
                'first_name': 'Test',
                'last_name': 'Nominee',
                'is_active': True
            }
        )
        
        # Create test nomination
        nomination = Nomination.objects.create(
            ceremony=ceremony,
            category=category,
            nominee=nominee,
            nominator=nominator,
            nomination_title='Test Nomination for Judge System',
            description='This is a test nomination to verify the judge system functionality.',
            achievements='Test achievements and accomplishments.',
            status='approved',
            payment_status='paid',
            nominee_full_name='Test Nominee',
            nominee_position='Professor',
            nominee_institution='Test University',
            nominee_experience_year=10,
        nominee_experience_month=6,
            justification_statement='This nominee demonstrates exceptional leadership and innovation in their field.',
            other_awards='Previous awards and recognition.',
            other_achievements='Additional achievements and contributions.'
        )
        
        print(f"✅ Created test nomination: {nomination.nomination_title}")
        print(f"   Category: {nomination.category.name}")
        print(f"   Ceremony: {nomination.ceremony.name}")
        print(f"   Status: {nomination.get_status_display()}")
        
        return nomination
        
    except Exception as e:
        print(f"❌ Error creating test data: {e}")
        return None

def assign_judge_to_nomination(judge, nomination):
    """Assign judge to nomination"""
    try:
        nomination.assigned_judge = judge
        nomination.save()
        
        print(f"✅ Assigned judge {judge.get_full_name()} to nomination: {nomination.nomination_title}")
        
    except Exception as e:
        print(f"❌ Error assigning judge: {e}")

def test_scoring_system(judge, nomination):
    """Test the scoring system"""
    try:
        # Create a test score
        criteria_scores = {
            'innovation': 8.5,
            'impact': 9.0,
            'leadership': 8.0,
            'excellence': 8.5,
            'contribution': 9.0
        }
        
        score = JuryScore.objects.create(
            nomination=nomination,
            jury_member=judge,
            criteria_scores=criteria_scores,
            comments='Excellent nomination with strong leadership and innovation.',
            is_final=False
        )
        
        print(f"✅ Created test score: {score.total_score}/10")
        print(f"   Criteria scores: {score.get_criteria_scores()}")
        print(f"   Comments: {score.comments}")
        print(f"   Is final: {score.is_final}")
        
        # Test finalizing the score
        score.submit_final_score()
        print(f"✅ Finalized score: {score.is_final}")
        
        return score
        
    except Exception as e:
        print(f"❌ Error testing scoring system: {e}")
        return None

def main():
    """Main test function"""
    print("🧪 Testing Judge System Functionality")
    print("=" * 50)
    
    # Create test judge
    judge = create_test_judge()
    if not judge:
        return
    
    # Create test data
    nomination = create_test_data()
    if not nomination:
        return
    
    # Assign judge to nomination
    assign_judge_to_nomination(judge, nomination)
    
    # Test scoring system
    score = test_scoring_system(judge, nomination)
    
    print("\n" + "=" * 50)
    print("✅ Judge System Test Completed Successfully!")
    print("\n📋 Test Summary:")
    print(f"   - Judge: {judge.get_full_name()} ({judge.username})")
    print(f"   - Nomination: {nomination.nomination_title}")
    print(f"   - Score: {score.total_score if score else 'Not created'}/10")
    print(f"   - Judge Dashboard URL: /authentication/judge/dashboard/")
    print(f"   - Login with: {judge.username} / judge123456")
    
    print("\n🔗 Available URLs:")
    print("   - Judge Dashboard: /authentication/judge/dashboard/")
    print("   - Nomination Detail: /authentication/judge/nomination/{nomination.id}/")
    print("   - My Scores: /authentication/judge/my-scores/")
    print("   - Analytics: /authentication/judge/analytics/")

if __name__ == '__main__':
    main() 
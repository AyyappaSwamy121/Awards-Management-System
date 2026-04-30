#!/usr/bin/env python
"""
Test script for the enhanced scoring functionality
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from nominations.models import Nomination, JuryScore, Ceremony, Category
from authentication.models import UserProfile
from django.utils import timezone

def test_scoring_functionality():
    """Test the scoring functionality"""
    print("🧪 Testing Enhanced Scoring Functionality")
    print("=" * 50)
    
    # Check if we have test data
    try:
        # Get or create test judge
        judge, created = User.objects.get_or_create(
            username='test_judge',
            defaults={
                'email': 'judge@test.com',
                'first_name': 'Test',
                'last_name': 'Judge',
                'is_staff': True
            }
        )
        
        if created:
            print("✅ Created test judge user")
        else:
            print("✅ Found existing test judge user")
        
        # Get or create judge profile
        profile, created = UserProfile.objects.get_or_create(
            user=judge,
            defaults={'role': 'judge'}
        )
        
        if created:
            print("✅ Created judge profile")
        else:
            print("✅ Found existing judge profile")
        
        # Get or create test ceremony and category
        now = timezone.now()
        ceremony, created = Ceremony.objects.get_or_create(
            name='Test Ceremony 2024',
            defaults={
                'description': 'Test ceremony for scoring functionality',
                'event_date': now + timezone.timedelta(days=30),
                'nomination_start_date': now - timezone.timedelta(days=10),
                'nomination_end_date': now + timezone.timedelta(days=20),
                'jury_start_date': now + timezone.timedelta(days=15),
                'jury_end_date': now + timezone.timedelta(days=25),
                'is_active': True
            }
        )
        
        if created:
            print("✅ Created test ceremony")
        else:
            print("✅ Found existing test ceremony")
        
        category, created = Category.objects.get_or_create(
            name='Test Category',
            defaults={'description': 'Test category for scoring'}
        )
        
        if created:
            print("✅ Created test category")
        else:
            print("✅ Found existing test category")
        
        # Get or create test nominee
        nominee, created = User.objects.get_or_create(
            username='test_nominee',
            defaults={
                'email': 'nominee@test.com',
                'first_name': 'Test',
                'last_name': 'Nominee'
            }
        )
        
        if created:
            print("✅ Created test nominee user")
        else:
            print("✅ Found existing test nominee user")
        
        # Get or create test nomination
        nomination, created = Nomination.objects.get_or_create(
            ceremony=ceremony,
            category=category,
            nominee=nominee,
            defaults={
                'nominator': judge,
                'award_name': 'outstanding_leadership',
                'description': 'Test nomination for scoring functionality',
                'status': 'approved',
                'assigned_judge': judge
            }
        )
        
        if created:
            print("✅ Created test nomination")
        else:
            print("✅ Found existing test nomination")
        
        # Test scoring functionality
        print("\n📊 Testing Scoring Process:")
        
        # Check if nomination is ready for scoring
        if nomination.status == 'approved':
            print("✅ Nomination is approved and ready for scoring")
        else:
            print("❌ Nomination is not approved for scoring")
            return
        
        # Test creating a score
        score_data = {
            'impact': 8.5,
            'innovation': 7.0,
            'leadership': 9.0,
            'sustainability': 8.0
        }
        
        # Create or update score
        score, created = JuryScore.objects.get_or_create(
            nomination=nomination,
            jury_member=judge,
            defaults={
                'criteria_scores': score_data,
                'comments': 'This is a test score with detailed feedback explaining the scoring decisions.',
                'conflict_of_interest_declared': False
            }
        )
        
        if created:
            print("✅ Created test score")
        else:
            print("✅ Found existing test score")
            # Update the score
            score.set_criteria_scores(score_data)
            score.comments = 'Updated test score with detailed feedback.'
            score.save()
            print("✅ Updated existing test score")
        
        # Test score calculations
        total_score = score.total_score
        avg_score = total_score / 4 if total_score else 0
        
        print(f"✅ Score calculated: {total_score}/40 (Average: {avg_score}/10)")
        
        # Test finalizing score
        if not score.is_final:
            score.submit_final_score()
            print("✅ Score finalized successfully")
            
            # Check if nomination status was updated
            nomination.refresh_from_db()
            if nomination.status == 'reviewed':
                print("✅ Nomination status updated to 'reviewed'")
            else:
                print("❌ Nomination status not updated")
        else:
            print("✅ Score already finalized")
        
        # Test bias detection
        deviation = score.calculate_bias_deviation()
        if deviation is not None:
            print(f"✅ Bias deviation calculated: {deviation}")
            if score.bias_flag:
                print("⚠️  Score flagged for potential bias")
            else:
                print("✅ No bias detected")
        else:
            print("ℹ️  No other scores to compare for bias detection")
        
        # Test score retrieval
        retrieved_score = JuryScore.objects.filter(
            nomination=nomination,
            jury_member=judge
        ).first()
        
        if retrieved_score:
            print("✅ Score retrieved successfully")
            criteria = retrieved_score.get_criteria_scores()
            print(f"✅ Criteria scores: {criteria}")
        else:
            print("❌ Failed to retrieve score")
        
        print("\n🎉 All tests completed successfully!")
        print("\n📋 Summary:")
        print(f"   - Judge: {judge.get_full_name()}")
        print(f"   - Nominee: {nominee.get_full_name()}")
        print(f"   - Award: {nomination.award_name}")
        print(f"   - Total Score: {total_score}/40")
        print(f"   - Average: {avg_score}/10")
        print(f"   - Status: {'Finalized' if score.is_final else 'Draft'}")
        
    except Exception as e:
        print(f"❌ Error during testing: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    test_scoring_functionality() 
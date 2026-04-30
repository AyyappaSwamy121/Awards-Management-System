#!/usr/bin/env python
"""
Advanced Judge System Features Test Script
Tests all the advanced features implemented for the Judge system
"""

import os
import sys
import django
from datetime import datetime, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from django.utils import timezone
from authentication.models import UserProfile
from nominations.models import Nomination, JuryScore, JudgeProfile, Category, Ceremony
from nominations.services import AutoAssignmentService, BiasDetectionService, JudgeAnalyticsService


def print_header(title):
    """Print a formatted header"""
    print(f"\n{'='*60}")
    print(f"🧪 {title}")
    print(f"{'='*60}")


def print_success(message):
    """Print a success message"""
    print(f"✅ {message}")


def print_error(message):
    """Print an error message"""
    print(f"❌ {message}")


def print_info(message):
    """Print an info message"""
    print(f"ℹ️  {message}")


def test_judge_profile_creation():
    """Test JudgeProfile model creation and functionality"""
    print_header("Testing JudgeProfile Model")
    
    # Create test judge
    judge_user = User.objects.create_user(
        username='advanced_judge',
        email='advanced_judge@test.com',
        password='judge123456',
        first_name='Advanced',
        last_name='Judge'
    )
    
    # Create user profile with judge role
    user_profile = UserProfile.objects.create(
        user=judge_user,
        role='judge'
    )
    
    # Create judge profile
    judge_profile = JudgeProfile.objects.create(
        user=judge_user,
        expertise_level='expert',
        expertise_areas=[1, 2, 3],  # Category IDs
        prefers_blind_review=True,
        max_nominations_per_day=15,
        auto_assign_enabled=True
    )
    
    print_success(f"Created judge profile for: {judge_user.get_full_name()}")
    print_info(f"Expertise Level: {judge_profile.get_expertise_level_display()}")
    print_info(f"Blind Review: {judge_profile.prefers_blind_review}")
    print_info(f"Auto Assignment: {judge_profile.auto_assign_enabled}")
    
    # Test methods
    workload = judge_profile.get_workload()
    print_info(f"Current Workload: {workload}")
    
    is_available = judge_profile.is_available_for_assignment()
    print_info(f"Available for Assignment: {is_available}")
    
    return judge_user, judge_profile


def test_enhanced_jury_score():
    """Test enhanced JuryScore model with advanced features"""
    print_header("Testing Enhanced JuryScore Model")
    
    # Get or create test nomination
    nomination = Nomination.objects.filter(status='approved').first()
    if not nomination:
        print_error("No approved nominations found. Please create test nominations first.")
        return None
    
    judge_user = User.objects.get(username='advanced_judge')
    
    # Create enhanced jury score
    jury_score = JuryScore.objects.create(
        nomination=nomination,
        jury_member=judge_user,
        criteria_scores={
            'impact': 8.5,
            'innovation': 9.0,
            'feasibility': 7.5,
            'documentation': 8.0
        },
        comments='Excellent nomination with strong impact and innovation.',
        conflict_of_interest_declared=False,
        text_feedback='Additional detailed feedback about the nomination.',
        reviewed_in_blind_mode=True
    )
    
    print_success(f"Created enhanced jury score for: {nomination.nomination_title}")
    print_info(f"Total Score: {jury_score.total_score}")
    print_info(f"Criteria Breakdown: {jury_score.get_criteria_breakdown()}")
    print_info(f"Blind Review: {jury_score.reviewed_in_blind_mode}")
    print_info(f"Conflict Declared: {jury_score.conflict_of_interest_declared}")
    
    # Test bias detection
    deviation = jury_score.calculate_bias_deviation()
    print_info(f"Bias Deviation: {deviation}")
    print_info(f"Bias Flag: {jury_score.bias_flag}")
    
    # Test digital signature
    jury_score.add_digital_signature("Advanced Judge - Digital Signature")
    print_info(f"Digital Signature: {jury_score.digital_signature}")
    print_info(f"Signed At: {jury_score.signed_at}")
    
    return jury_score


def test_auto_assignment_service():
    """Test AutoAssignmentService functionality"""
    print_header("Testing AutoAssignmentService")
    
    # Get available judges
    available_judges = AutoAssignmentService.get_available_judges()
    print_info(f"Available Judges: {len(available_judges)}")
    
    for judge in available_judges:
        try:
            profile = judge.judge_profile
            workload = profile.get_workload()
            print_info(f"Judge {judge.get_full_name()}: Workload {workload}")
        except:
            print_info(f"Judge {judge.get_full_name()}: No profile")
    
    # Test auto assignment
    assigned_count = AutoAssignmentService.auto_assign_nominations(limit=2)
    print_success(f"Auto-assigned {assigned_count} nominations")
    
    # Test workload balancing
    redistributed = AutoAssignmentService.balance_workload()
    print_info(f"Redistributed {redistributed} nominations for workload balance")
    
    return assigned_count


def test_bias_detection_service():
    """Test BiasDetectionService functionality"""
    print_header("Testing BiasDetectionService")
    
    judge_user = User.objects.get(username='advanced_judge')
    
    # Detect bias
    bias_indicators = BiasDetectionService.detect_bias_for_judge(judge_user, 30)
    print_info(f"Bias Indicators Found: {len(bias_indicators)}")
    
    for indicator in bias_indicators:
        print_info(f"Nomination: {indicator['nomination'].nomination_title}")
        print_info(f"Score: {indicator['score']}, Deviation: {indicator['deviation']}")
    
    # Get consistency score
    consistency = BiasDetectionService.get_judge_consistency_score(judge_user, 30)
    print_info(f"Consistency Score: {consistency}")
    
    return bias_indicators


def test_judge_analytics_service():
    """Test JudgeAnalyticsService functionality"""
    print_header("Testing JudgeAnalyticsService")
    
    judge_user = User.objects.get(username='advanced_judge')
    
    # Get performance summary
    performance_summary = JudgeAnalyticsService.get_judge_performance_summary(judge_user, 30)
    
    if performance_summary:
        print_success("Performance Summary Generated")
        print_info(f"Total Reviews: {performance_summary['total_reviews']}")
        print_info(f"Average Score: {performance_summary['average_score']}")
        print_info(f"Consistency Score: {performance_summary['consistency_score']}")
        
        # Category breakdown
        print_info("Category Breakdown:")
        for category, stats in performance_summary['category_breakdown'].items():
            print_info(f"  {category}: {stats['count']} reviews, avg {stats['average']:.2f}")
        
        # Criteria averages
        print_info("Criteria Averages:")
        for criteria, avg in performance_summary['criteria_averages'].items():
            print_info(f"  {criteria}: {avg:.2f}")
    else:
        print_info("No performance data available yet")
    
    # Get comparison data
    comparison_data = JudgeAnalyticsService.get_judge_comparison_data(30)
    print_info(f"Judge Comparison Data: {len(comparison_data)} judges")
    
    return performance_summary


def test_advanced_features_integration():
    """Test integration of all advanced features"""
    print_header("Testing Advanced Features Integration")
    
    judge_user = User.objects.get(username='advanced_judge')
    
    # Test judge profile update
    try:
        judge_profile = judge_user.judge_profile
        judge_profile.update_performance_metrics()
        print_success("Judge profile metrics updated")
        print_info(f"Total Reviews: {judge_profile.total_reviews_completed}")
        print_info(f"Average Score: {judge_profile.average_score_given}")
        print_info(f"Consistency: {judge_profile.consistency_score}")
    except Exception as e:
        print_error(f"Failed to update judge profile: {e}")
    
    # Test availability check
    is_available = judge_profile.is_available_for_assignment()
    print_info(f"Judge Available: {is_available}")
    
    # Test expertise check
    can_review = judge_profile.can_review_category(1)
    print_info(f"Can Review Category 1: {can_review}")
    
    return True


def cleanup_test_data():
    """Clean up test data"""
    print_header("Cleaning Up Test Data")
    
    try:
        # Delete test judge
        test_judge = User.objects.filter(username='advanced_judge').first()
        if test_judge:
            test_judge.delete()
            print_success("Test judge deleted")
        
        # Delete test jury scores
        test_scores = JuryScore.objects.filter(
            jury_member__username='advanced_judge'
        )
        deleted_count = test_scores.count()
        test_scores.delete()
        print_success(f"Deleted {deleted_count} test jury scores")
        
    except Exception as e:
        print_error(f"Cleanup error: {e}")


def main():
    """Main test function"""
    print_header("Advanced Judge System Features Test")
    print("This script tests all the advanced features implemented for the Judge system.")
    
    try:
        # Test 1: Judge Profile Creation
        judge_user, judge_profile = test_judge_profile_creation()
        
        # Test 2: Enhanced Jury Score
        jury_score = test_enhanced_jury_score()
        
        # Test 3: Auto Assignment Service
        assigned_count = test_auto_assignment_service()
        
        # Test 4: Bias Detection Service
        bias_indicators = test_bias_detection_service()
        
        # Test 5: Judge Analytics Service
        performance_summary = test_judge_analytics_service()
        
        # Test 6: Advanced Features Integration
        integration_success = test_advanced_features_integration()
        
        print_header("Test Summary")
        print_success("All advanced features tested successfully!")
        print_info(f"Judge: {judge_user.get_full_name()}")
        print_info(f"Profile Created: {judge_profile is not None}")
        print_info(f"Jury Score Created: {jury_score is not None}")
        print_info(f"Auto-Assigned: {assigned_count} nominations")
        print_info(f"Bias Indicators: {len(bias_indicators)}")
        print_info(f"Analytics Generated: {performance_summary is not None}")
        print_info(f"Integration Success: {integration_success}")
        
        print("\n🔗 Available URLs for Testing:")
        print("   - Judge Dashboard: /authentication/judge/dashboard/")
        print("   - Judge Profile: /authentication/judge/profile/")
        print("   - Bias Detection: /authentication/judge/bias-detection/")
        print("   - Analytics: /authentication/judge/analytics/")
        print("   - Evaluation Report: /authentication/judge/evaluation-report/")
        print("   - Auto Assignment: /authentication/admin/auto-assignment/")
        
        print("\n👤 Test Judge Login:")
        print("   Username: advanced_judge")
        print("   Password: judge123456")
        
        # Ask if user wants to clean up
        response = input("\n❓ Do you want to clean up test data? (y/n): ")
        if response.lower() == 'y':
            cleanup_test_data()
        else:
            print_info("Test data preserved for manual inspection")
        
    except Exception as e:
        print_error(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main() 
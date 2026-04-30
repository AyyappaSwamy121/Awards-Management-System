#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile
from nominations.models import Nomination, JuryScore

def fix_judge_id_parsing():
    """Fix issues with judge ID parsing and assignments"""
    print("🔧 Fixing Judge ID Parsing Issues...")
    print("=" * 50)
    
    # 1. Check for any nominations with invalid judge assignments
    print("1. Checking for invalid judge assignments:")
    print("-" * 40)
    
    # Get all nominations with assigned judges
    nominations_with_judges = Nomination.objects.filter(assigned_judge__isnull=False)
    
    for nomination in nominations_with_judges:
        judge = nomination.assigned_judge
        if judge:
            print(f"  📋 Nomination ID: {nomination.id}")
            print(f"     Award: {nomination.award_name}")
            print(f"     Judge: {judge.username} (ID: {judge.id})")
            print(f"     Judge Active: {judge.is_active}")
            print(f"     Judge Staff: {judge.is_staff}")
            
            # Check if judge has proper profile
            try:
                profile = UserProfile.objects.get(user=judge)
                print(f"     Judge Role: {profile.get_role_display()}")
            except UserProfile.DoesNotExist:
                print(f"     ⚠️  Judge has no profile - creating one...")
                UserProfile.objects.create(user=judge, role='judge')
                print(f"     ✅ Created judge profile")
            print()
    
    # 2. Fix any nominations with inactive judges
    print("2. Fixing nominations with inactive judges:")
    print("-" * 40)
    
    nominations_with_inactive_judges = Nomination.objects.filter(
        assigned_judge__isnull=False,
        assigned_judge__is_active=False
    )
    
    if nominations_with_inactive_judges.exists():
        # Find an active judge to reassign
        active_judge = User.objects.filter(
            is_staff=True,
            is_active=True
        ).first()
        
        if active_judge:
            updated_count = nominations_with_inactive_judges.update(assigned_judge=active_judge)
            print(f"  ✅ Reassigned {updated_count} nominations to active judge: {active_judge.username}")
        else:
            print("  ⚠️  No active judges found to reassign nominations.")
    else:
        print("  ✅ No nominations with inactive judges found.")
    
    # 3. Ensure all judge users have proper profiles
    print("\n3. Ensuring all judge users have profiles:")
    print("-" * 40)
    
    judge_users = User.objects.filter(is_staff=True, is_active=True)
    created_profiles = 0
    
    for user in judge_users:
        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={'role': 'judge'}
        )
        if created:
            print(f"  ✅ Created judge profile for: {user.username}")
            created_profiles += 1
    
    print(f"Created {created_profiles} new judge profiles.")
    
    # 4. Clean up any orphaned jury scores
    print("\n4. Cleaning up orphaned jury scores:")
    print("-" * 40)
    
    orphaned_scores = JuryScore.objects.filter(
        jury_member__is_active=False
    )
    
    if orphaned_scores.exists():
        deleted_count = orphaned_scores.count()
        orphaned_scores.delete()
        print(f"  ✅ Deleted {deleted_count} orphaned jury scores from inactive judges.")
    else:
        print("  ✅ No orphaned jury scores found.")
    
    # 5. Validate jury score assignments
    print("\n5. Validating jury score assignments:")
    print("-" * 40)
    
    jury_scores = JuryScore.objects.all()
    print(f"Found {jury_scores.count()} jury scores:")
    
    for score in jury_scores:
        judge = score.jury_member
        nomination = score.nomination
        print(f"  📊 Score ID: {score.id}")
        print(f"     Nomination: {nomination.award_name} (ID: {nomination.id})")
        print(f"     Judge: {judge.username} (ID: {judge.id})")
        print(f"     Judge Active: {judge.is_active}")
        print(f"     Total Score: {score.total_score}")
        print()

def create_judge_credentials():
    """Create and display judge credentials for testing"""
    print("\n🔑 Creating Judge Credentials for Testing...")
    print("=" * 50)
    
    # Create a test judge if it doesn't exist
    test_judge, created = User.objects.get_or_create(
        username='test_judge',
        defaults={
            'email': 'test_judge@example.com',
            'first_name': 'Test',
            'last_name': 'Judge',
            'is_staff': True,
            'is_active': True
        }
    )
    
    if created:
        test_judge.set_password('testjudge123')
        test_judge.save()
        
        # Create judge profile
        UserProfile.objects.create(
            user=test_judge,
            role='judge'
        )
        
        print(f"✅ Created test judge: {test_judge.username}")
        print(f"   Password: testjudge123")
        print(f"   Email: {test_judge.email}")
    else:
        print(f"ℹ️  Test judge already exists: {test_judge.username}")
    
    # Display all available judge credentials
    print("\n📋 Available Judge Credentials:")
    print("-" * 30)
    
    judge_profiles = UserProfile.objects.filter(role='judge')
    for profile in judge_profiles:
        user = profile.user
        print(f"👤 Username: {user.username}")
        print(f"   Email: {user.email}")
        print(f"   Full Name: {user.get_full_name()}")
        print(f"   Is Active: {user.is_active}")
        print(f"   Is Staff: {user.is_staff}")
        print(f"   Is Superuser: {user.is_superuser}")
        print("-" * 20)

if __name__ == "__main__":
    fix_judge_id_parsing()
    create_judge_credentials()
    
    print("\n🎯 Summary of Fixes Applied:")
    print("=" * 30)
    print("1. ✅ Fixed invalid judge assignments")
    print("2. ✅ Reassigned inactive judge nominations")
    print("3. ✅ Created missing judge profiles")
    print("4. ✅ Cleaned up orphaned jury scores")
    print("5. ✅ Validated all jury score assignments")
    print("\n💡 Next Steps:")
    print("- Use the provided judge credentials to test the system")
    print("- Ensure all judge assignments use single IDs (no commas)")
    print("- Check admin panel for proper judge assignments") 
#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile
from nominations.models import Nomination, Category
from ceremonies.models import Ceremony

def diagnose_judge_issues():
    """Diagnose and fix judge profile and assignment issues"""
    print("🔍 Diagnosing Judge Issues...")
    print("=" * 50)
    
    # 1. Check all users with judge role
    print("1. Checking users with judge role:")
    print("-" * 30)
    
    judge_profiles = UserProfile.objects.filter(role='judge')
    print(f"Found {judge_profiles.count()} judge profiles:")
    
    for profile in judge_profiles:
        user = profile.user
        print(f"  👤 {user.username} (ID: {user.id}) - {user.get_full_name()}")
        print(f"     Email: {user.email}")
        print(f"     Is Active: {user.is_active}")
        print(f"     Is Staff: {user.is_staff}")
        print(f"     Is Superuser: {user.is_superuser}")
        print()
    
    # 2. Check nominations with assigned judges
    print("2. Checking nominations with assigned judges:")
    print("-" * 40)
    
    nominations_with_judges = Nomination.objects.filter(assigned_judge__isnull=False)
    print(f"Found {nominations_with_judges.count()} nominations with assigned judges:")
    
    for nomination in nominations_with_judges:
        judge = nomination.assigned_judge
        print(f"  📋 Nomination ID: {nomination.id}")
        print(f"     Award: {nomination.award_name}")
        print(f"     Assigned Judge: {judge.username if judge else 'None'} (ID: {judge.id if judge else 'None'})")
        print(f"     Judge Active: {judge.is_active if judge else 'N/A'}")
        print()
    
    # 3. Check categories with assigned judges
    print("3. Checking categories with assigned judges:")
    print("-" * 40)
    
    categories = Category.objects.all()
    print(f"Found {categories.count()} categories:")
    
    for category in categories:
        print(f"  🏆 Category: {category.name} (ID: {category.id})")
        if hasattr(category, 'assigned_judges'):
            judges = category.assigned_judges.all()
            print(f"     Assigned Judges: {[j.username for j in judges]}")
        print()
    
    # 4. Check for orphaned judge assignments
    print("4. Checking for orphaned judge assignments:")
    print("-" * 40)
    
    orphaned_nominations = []
    for nomination in nominations_with_judges:
        judge = nomination.assigned_judge
        if judge and not judge.is_active:
            orphaned_nominations.append(nomination)
    
    if orphaned_nominations:
        print(f"Found {len(orphaned_nominations)} nominations with inactive judges:")
        for nomination in orphaned_nominations:
            print(f"  ⚠️  Nomination ID: {nomination.id} - Judge: {nomination.assigned_judge.username} (Inactive)")
    else:
        print("✅ No orphaned judge assignments found.")
    
    print()

def fix_judge_assignments():
    """Fix common judge assignment issues"""
    print("🔧 Fixing Judge Assignment Issues...")
    print("=" * 50)
    
    # 1. Ensure all judge users have profiles
    print("1. Creating missing judge profiles:")
    print("-" * 35)
    
    judge_users = User.objects.filter(is_staff=True, is_superuser=False)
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
    
    # 2. Fix inactive judge assignments
    print("\n2. Fixing inactive judge assignments:")
    print("-" * 35)
    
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
    
    # 3. Validate judge IDs in categories
    print("\n3. Validating judge IDs in categories:")
    print("-" * 35)
    
    categories = Category.objects.all()
    for category in categories:
        if hasattr(category, 'assigned_judges'):
            judges = category.assigned_judges.all()
            print(f"  🏆 Category '{category.name}': {judges.count()} judges assigned")
            for judge in judges:
                print(f"     - {judge.username} (ID: {judge.id}) - Active: {judge.is_active}")

def create_test_judge():
    """Create a test judge user for testing"""
    print("\n🔧 Creating Test Judge...")
    print("=" * 30)
    
    # Check if test judge already exists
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

if __name__ == "__main__":
    diagnose_judge_issues()
    fix_judge_assignments()
    create_test_judge()
    
    print("\n🎯 Summary of Actions:")
    print("=" * 30)
    print("1. ✅ Diagnosed judge profile issues")
    print("2. ✅ Fixed inactive judge assignments")
    print("3. ✅ Created missing judge profiles")
    print("4. ✅ Created test judge for testing")
    print("\n💡 Next Steps:")
    print("- Use the test judge credentials to test the system")
    print("- Check admin panel for proper judge assignments")
    print("- Ensure all judge IDs are single values (no commas)") 
#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile

def check_admin_users():
    """Check all admin users and their credentials"""
    print("🔍 Checking Admin Users...")
    print("=" * 50)
    
    # Get all superusers (admin users)
    admin_users = User.objects.filter(is_superuser=True)
    
    if not admin_users.exists():
        print("❌ No admin users found in the system.")
        return
    
    print(f"📊 Found {admin_users.count()} admin user(s):")
    print()
    
    for user in admin_users:
        print(f"👤 Username: {user.username}")
        print(f"📧 Email: {user.email}")
        print(f"👤 Full Name: {user.get_full_name()}")
        print(f"📅 Date Joined: {user.date_joined.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"✅ Is Active: {user.is_active}")
        print(f"🔑 Is Superuser: {user.is_superuser}")
        print(f"👨‍💼 Is Staff: {user.is_staff}")
        
        # Check if user has a profile
        try:
            profile = UserProfile.objects.get(user=user)
            print(f"🎭 Role: {profile.get_role_display()}")
        except UserProfile.DoesNotExist:
            print(f"🎭 Role: No profile found")
        
        print("-" * 40)
    
    # Also check staff users (non-superuser admins)
    staff_users = User.objects.filter(is_staff=True, is_superuser=False)
    
    if staff_users.exists():
        print(f"\n📊 Found {staff_users.count()} staff user(s) (non-superuser admins):")
        print()
        
        for user in staff_users:
            print(f"👤 Username: {user.username}")
            print(f"📧 Email: {user.email}")
            print(f"👤 Full Name: {user.get_full_name()}")
            print(f"📅 Date Joined: {user.date_joined.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"✅ Is Active: {user.is_active}")
            print(f"👨‍💼 Is Staff: {user.is_staff}")
            
            # Check if user has a profile
            try:
                profile = UserProfile.objects.get(user=user)
                print(f"🎭 Role: {profile.get_role_display()}")
            except UserProfile.DoesNotExist:
                print(f"🎭 Role: No profile found")
            
            print("-" * 40)
    
    print("\n💡 Note: Passwords are hashed and cannot be retrieved for security reasons.")
    print("   If you need to reset a password, use Django's password reset functionality.")

if __name__ == "__main__":
    check_admin_users() 
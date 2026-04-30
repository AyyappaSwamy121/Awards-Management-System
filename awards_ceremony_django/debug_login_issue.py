#!/usr/bin/env python
"""
Debug script to troubleshoot login issues
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.hashers import check_password
from django.db import connection

User = get_user_model()

def check_database_connection():
    """Check if database connection is working"""
    print("🔍 Checking Database Connection...")
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            print("✅ Database connection successful")
            return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

def list_all_users():
    """List all users in the system"""
    print("\n👥 All Users in System:")
    print("=" * 80)
    users = User.objects.all().order_by('id')
    
    if not users.exists():
        print("❌ No users found in database")
        return []
    
    for user in users:
        print(f"ID: {user.id:3d} | Username: {user.username:20s} | Email: {user.email:30s} | Active: {user.is_active} | Staff: {user.is_staff} | Superuser: {user.is_superuser}")
    
    return users

def check_specific_user(username_or_email):
    """Check details of a specific user"""
    print(f"\n🔍 Checking User: {username_or_email}")
    print("=" * 50)
    
    # Try to find user by username or email
    user = None
    
    # Check by email first
    if '@' in username_or_email:
        try:
            user = User.objects.filter(email__iexact=username_or_email.strip().lower()).first()
            if user:
                print(f"✅ User found by email: {user.email}")
        except Exception as e:
            print(f"❌ Error searching by email: {e}")
    
    # Check by username if not found by email
    if not user:
        try:
            user = User.objects.filter(username__iexact=username_or_email.strip().lower()).first()
            if user:
                print(f"✅ User found by username: {user.username}")
        except Exception as e:
            print(f"❌ Error searching by username: {e}")
    
    if not user:
        print(f"❌ No user found with: {username_or_email}")
        return None
    
    # Display user details
    print(f"\n📋 User Details:")
    print(f"   ID: {user.id}")
    print(f"   Username: {user.username}")
    print(f"   Email: {user.email}")
    print(f"   First Name: {user.first_name}")
    print(f"   Last Name: {user.last_name}")
    print(f"   Is Active: {user.is_active}")
    print(f"   Is Staff: {user.is_staff}")
    print(f"   Is Superuser: {user.is_superuser}")
    print(f"   Date Joined: {user.date_joined}")
    print(f"   Last Login: {user.last_login}")
    
    # Check if user has a profile
    try:
        if hasattr(user, 'profile'):
            profile = user.profile
            print(f"   Profile - Is Admin: {getattr(profile, 'is_admin', 'N/A')}")
            print(f"   Profile - Is Moderator: {getattr(profile, 'is_moderator', 'N/A')}")
        else:
            print("   Profile: No profile found")
    except Exception as e:
        print(f"   Profile: Error checking profile - {e}")
    
    return user

def test_authentication(username_or_email, password):
    """Test authentication with given credentials"""
    print(f"\n🔐 Testing Authentication:")
    print("=" * 50)
    print(f"Username/Email: {username_or_email}")
    print(f"Password: {'*' * len(password)}")
    
    # Find the user first
    user = None
    if '@' in username_or_email:
        user = User.objects.filter(email__iexact=username_or_email.strip().lower()).first()
    else:
        user = User.objects.filter(username__iexact=username_or_email.strip().lower()).first()
    
    if not user:
        print("❌ User not found")
        return False
    
    print(f"✅ User found: {user.username}")
    
    # Test password directly
    print(f"\n🔑 Testing Password...")
    if user.check_password(password):
        print("✅ Password is correct")
    else:
        print("❌ Password is incorrect")
        return False
    
    # Test Django authentication
    print(f"\n🔐 Testing Django Authentication...")
    auth_user = authenticate(username=user.username, password=password)
    if auth_user:
        print("✅ Django authentication successful")
        print(f"   Authenticated user: {auth_user.username}")
        print(f"   User is active: {auth_user.is_active}")
        return True
    else:
        print("❌ Django authentication failed")
        return False

def reset_user_password(username_or_email, new_password):
    """Reset user password"""
    print(f"\n🔧 Resetting Password:")
    print("=" * 50)
    
    # Find the user
    user = None
    if '@' in username_or_email:
        user = User.objects.filter(email__iexact=username_or_email.strip().lower()).first()
    else:
        user = User.objects.filter(username__iexact=username_or_email.strip().lower()).first()
    
    if not user:
        print(f"❌ User not found: {username_or_email}")
        return False
    
    try:
        user.set_password(new_password)
        user.save()
        print(f"✅ Password reset successful for: {user.username}")
        print(f"   New password: {new_password}")
        return True
    except Exception as e:
        print(f"❌ Password reset failed: {e}")
        return False

def check_admin_panel():
    """Check admin panel configuration"""
    print(f"\n⚙️  Admin Panel Configuration:")
    print("=" * 50)
    
    # Check if admin is configured
    try:
        from django.contrib import admin
        print("✅ Django admin is configured")
    except Exception as e:
        print(f"❌ Django admin configuration error: {e}")
    
    # Check admin URLs
    try:
        from django.urls import reverse
        admin_url = reverse('admin:index')
        print(f"✅ Admin URL: {admin_url}")
    except Exception as e:
        print(f"❌ Admin URL error: {e}")
    
    # Check superusers
    superusers = User.objects.filter(is_superuser=True)
    print(f"✅ Superusers found: {superusers.count()}")
    for user in superusers:
        print(f"   - {user.username} ({user.email})")

def main():
    """Main diagnostic function"""
    print("🚀 Login Issue Diagnostic Tool")
    print("=" * 80)
    
    # Check database connection
    if not check_database_connection():
        print("❌ Cannot proceed without database connection")
        return
    
    # List all users
    users = list_all_users()
    
    # Check admin panel
    check_admin_panel()
    
    print(f"\n🔧 Troubleshooting Options:")
    print("=" * 50)
    print("1. Check specific user details")
    print("2. Test authentication")
    print("3. Reset user password")
    print("4. Exit")
    
    while True:
        try:
            choice = input("\nEnter your choice (1-4): ").strip()
            
            if choice == '1':
                username_or_email = input("Enter username or email: ").strip()
                check_specific_user(username_or_email)
                
            elif choice == '2':
                username_or_email = input("Enter username or email: ").strip()
                password = input("Enter password: ").strip()
                test_authentication(username_or_email, password)
                
            elif choice == '3':
                username_or_email = input("Enter username or email: ").strip()
                new_password = input("Enter new password: ").strip()
                if reset_user_password(username_or_email, new_password):
                    print(f"\n✅ Password reset successful!")
                    print(f"   You can now login with:")
                    print(f"   Username/Email: {username_or_email}")
                    print(f"   Password: {new_password}")
                
            elif choice == '4':
                print("👋 Goodbye!")
                break
                
            else:
                print("❌ Invalid choice. Please enter 1-4.")
                
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    main() 
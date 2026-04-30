#!/usr/bin/env python
"""
Script to check user details in the database
"""
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User

def check_user(username_or_email):
    """Check user details in the database"""
    try:
        # Try to find user by username
        user = User.objects.get(username=username_or_email)
        print(f"✅ Found user by username: {username_or_email}")
    except User.DoesNotExist:
        try:
            # Try to find user by email
            user = User.objects.get(email=username_or_email)
            print(f"✅ Found user by email: {username_or_email}")
        except User.DoesNotExist:
            print(f"❌ No user found with username or email: {username_or_email}")
            return None
    
    # Print user details
    print(f"User ID: {user.id}")
    print(f"Username: {user.username}")
    print(f"Email: {user.email}")
    print(f"First Name: {user.first_name}")
    print(f"Last Name: {user.last_name}")
    print(f"Is Active: {user.is_active}")
    print(f"Is Staff: {user.is_staff}")
    print(f"Is Superuser: {user.is_superuser}")
    print(f"Date Joined: {user.date_joined}")
    print(f"Last Login: {user.last_login}")
    
    return user

if __name__ == '__main__':
    # Check the user that was created
    print("Checking user: 238w5a5411@vrsec.ac.in")
    user = check_user('238w5a5411@vrsec.ac.in')
    
    if user:
        print("\n" + "="*50)
        print("Testing authentication...")
        from django.contrib.auth import authenticate
        
        # Test authentication with email
        auth_user = authenticate(username=user.username, password='your_password_here')
        if auth_user:
            print("✅ Authentication successful with username")
        else:
            print("❌ Authentication failed with username")
        
        # Test authentication with email
        auth_user = authenticate(username=user.email, password='your_password_here')
        if auth_user:
            print("✅ Authentication successful with email")
        else:
            print("❌ Authentication failed with email") 
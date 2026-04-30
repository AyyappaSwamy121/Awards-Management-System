#!/usr/bin/env python
"""
Comprehensive fix for login issues
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from django.test import RequestFactory
from django.contrib.auth.hashers import make_password, check_password
from authentication.forms import CustomAuthenticationForm

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def print_error(message):
    print(f"❌ {message}")

def fix_user_password(username_or_email, new_password):
    """Fix user password and ensure account is active"""
    print_info(f"Fixing password for: {username_or_email}")
    
    # Find user
    username_lower = username_or_email.strip().lower()
    
    if '@' in username_lower:
        user = User.objects.filter(email__iexact=username_lower).first()
    else:
        user = User.objects.filter(username__iexact=username_lower).first()
    
    if not user:
        print_error(f"No user found with: {username_or_email}")
        return False
    
    print_success(f"Found user: {user.username}")
    print(f"   - Email: {user.email}")
    print(f"   - Active: {user.is_active}")
    print(f"   - Staff: {user.is_staff}")
    
    # Ensure user is active
    if not user.is_active:
        print_warning("User account is not active. Activating...")
        user.is_active = True
        user.save()
        print_success("User account activated")
    
    # Set new password
    user.set_password(new_password)
    user.save()
    print_success(f"Password updated for user: {user.username}")
    
    # Verify the password works
    password_check = user.check_password(new_password)
    print(f"   Password verification: {password_check}")
    
    return True

def test_authentication_flow(username_or_email, password):
    """Test the complete authentication flow"""
    print_info("Testing complete authentication flow")
    
    # Step 1: Find user
    username_lower = username_or_email.strip().lower()
    
    if '@' in username_lower:
        user = User.objects.filter(email__iexact=username_lower).first()
    else:
        user = User.objects.filter(username__iexact=username_lower).first()
    
    if not user:
        print_error("User not found")
        return False
    
    print_success(f"User found: {user.username}")
    
    # Step 2: Test direct password check
    password_check = user.check_password(password)
    print(f"   Direct password check: {password_check}")
    
    if not password_check:
        print_error("Password check failed")
        return False
    
    # Step 3: Test Django authenticate
    factory = RequestFactory()
    request = factory.post('/login/')
    authenticated_user = authenticate(request, username=user.username, password=password)
    
    print(f"   Django authenticate: {authenticated_user is not None}")
    
    if not authenticated_user:
        print_error("Django authenticate failed")
        return False
    
    # Step 4: Test form validation
    form_data = {
        'username': username_or_email,
        'password': password
    }
    
    form = CustomAuthenticationForm(data=form_data, request=request)
    form_valid = form.is_valid()
    
    print(f"   Form validation: {form_valid}")
    
    if not form_valid:
        print_error("Form validation failed")
        for field, errors in form.errors.items():
            for error in errors:
                print(f"     Error: {error}")
        return False
    
    print_success("All authentication tests passed!")
    return True

def create_test_user():
    """Create a test user for debugging"""
    print_info("Creating test user for debugging")
    
    test_username = "testuser123"
    test_email = "test@example.com"
    test_password = "TestPass123!"
    
    # Check if user already exists
    existing_user = User.objects.filter(username=test_username).first()
    if existing_user:
        print_warning(f"Test user already exists: {existing_user.username}")
        return existing_user
    
    # Create new test user
    user = User.objects.create_user(
        username=test_username,
        email=test_email,
        password=test_password,
        first_name="Test",
        last_name="User"
    )
    user.is_active = True
    user.save()
    
    print_success(f"Created test user: {user.username}")
    print(f"   - Email: {user.email}")
    print(f"   - Password: {test_password}")
    print(f"   - Active: {user.is_active}")
    
    return user

def main():
    """Main function to fix login issues"""
    print("🔧 Login Issue Fix Tool")
    print("=" * 60)
    
    print("Choose an option:")
    print("1. Fix password for existing user")
    print("2. Test authentication flow")
    print("3. Create test user")
    print("4. Debug specific login issue")
    
    choice = input("\nEnter your choice (1-4): ").strip()
    
    if choice == "1":
        print("\n" + "=" * 60)
        username_or_email = input("Enter username or email: ").strip()
        new_password = input("Enter new password: ").strip()
        
        if fix_user_password(username_or_email, new_password):
            print_success("Password fixed successfully!")
            print(f"Try logging in with: {username_or_email} and the new password")
        else:
            print_error("Failed to fix password")
    
    elif choice == "2":
        print("\n" + "=" * 60)
        username_or_email = input("Enter username or email: ").strip()
        password = input("Enter password: ").strip()
        
        if test_authentication_flow(username_or_email, password):
            print_success("Authentication flow working correctly!")
        else:
            print_error("Authentication flow failed")
    
    elif choice == "3":
        print("\n" + "=" * 60)
        user = create_test_user()
        if user:
            print_success("Test user created successfully!")
            print(f"Try logging in with:")
            print(f"   Username: {user.username}")
            print(f"   Email: {user.email}")
            print(f"   Password: TestPass123!")
    
    elif choice == "4":
        print("\n" + "=" * 60)
        username_or_email = input("Enter username or email: ").strip()
        password = input("Enter password: ").strip()
        
        print("\n" + "=" * 60)
        print("🔍 Detailed Debug Information")
        print("=" * 60)
        
        # Find user
        username_lower = username_or_email.strip().lower()
        
        if '@' in username_lower:
            user = User.objects.filter(email__iexact=username_lower).first()
            print(f"Looking up user by email: {username_lower}")
        else:
            user = User.objects.filter(username__iexact=username_lower).first()
            print(f"Looking up user by username: {username_lower}")
        
        if not user:
            print_error("No user found")
            return
        
        print_success(f"User found: {user.username}")
        print(f"   - Email: {user.email}")
        print(f"   - Active: {user.is_active}")
        print(f"   - Staff: {user.is_staff}")
        print(f"   - Superuser: {user.is_superuser}")
        print(f"   - Date joined: {user.date_joined}")
        print(f"   - Last login: {user.last_login}")
        
        # Test password
        password_check = user.check_password(password)
        print(f"\nPassword check: {password_check}")
        
        if not password_check:
            print_error("Password is incorrect")
            print_info("This could be due to:")
            print("   - Wrong password")
            print("   - Password was reset but you're using old password")
            print("   - Case sensitivity issues")
            return
        
        # Test Django authenticate
        factory = RequestFactory()
        request = factory.post('/login/')
        authenticated_user = authenticate(request, username=user.username, password=password)
        
        print(f"\nDjango authenticate: {authenticated_user is not None}")
        
        if not authenticated_user:
            print_error("Django authenticate failed")
            print_info("This could be due to:")
            print("   - Authentication backend issues")
            print("   - User account not active")
            print("   - Custom authentication logic")
            return
        
        # Test form
        form_data = {
            'username': username_or_email,
            'password': password
        }
        
        form = CustomAuthenticationForm(data=form_data, request=request)
        form_valid = form.is_valid()
        
        print(f"\nForm validation: {form_valid}")
        
        if not form_valid:
            print_error("Form validation failed")
            for field, errors in form.errors.items():
                for error in errors:
                    print(f"   Error: {error}")
            return
        
        print_success("All checks passed! Login should work.")
        print_info("If you're still having issues, try:")
        print("   - Clearing browser cache")
        print("   - Using a different browser")
        print("   - Checking for browser extensions")
    
    else:
        print_error("Invalid choice")

if __name__ == "__main__":
    main() 
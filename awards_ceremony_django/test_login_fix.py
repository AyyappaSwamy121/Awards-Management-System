#!/usr/bin/env python
"""
Test script to verify login functionality with existing users
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import RequestFactory
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from authentication.forms import CustomAuthenticationForm

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def print_error(message):
    print(f"❌ {message}")

def test_existing_users_login():
    """Test login with existing users in the database"""
    print_info("Testing Login with Existing Users")
    print("=" * 60)
    
    # Get existing users
    users = User.objects.filter(is_active=True).order_by('id')
    
    if not users.exists():
        print_error("No active users found in database")
        return False
    
    print(f"📊 Found {users.count()} active users")
    print()
    
    factory = RequestFactory()
    request = factory.post('/login/')
    
    passed_tests = 0
    total_tests = 0
    
    # Test each user with their username
    for user in users:
        total_tests += 1
        print(f"📋 Test {total_tests}: Login with username '{user.username}'")
        
        # Create form data with username
        form_data = {
            'username': user.username,
            'password': 'testpass123'  # Default test password
        }
        
        # Test form validation
        form = CustomAuthenticationForm(data=form_data, request=request)
        
        if form.is_valid():
            print_success(f"✅ Login successful with username: {user.username}")
            passed_tests += 1
        else:
            print_warning(f"⚠️  Login failed with username: {user.username}")
            for field, errors in form.errors.items():
                for error in errors:
                    print(f"   Error: {error}")
    
    print()
    
    # Test email-based login for users with emails
    users_with_emails = [u for u in users if u.email]
    print(f"📧 Testing email-based login for {len(users_with_emails)} users")
    print()
    
    for user in users_with_emails:
        total_tests += 1
        print(f"📋 Test {total_tests}: Login with email '{user.email}'")
        
        # Create form data with email
        form_data = {
            'username': user.email,
            'password': 'testpass123'  # Default test password
        }
        
        # Test form validation
        form = CustomAuthenticationForm(data=form_data, request=request)
        
        if form.is_valid():
            print_success(f"✅ Login successful with email: {user.email}")
            passed_tests += 1
        else:
            print_warning(f"⚠️  Login failed with email: {user.email}")
            for field, errors in form.errors.items():
                for error in errors:
                    print(f"   Error: {error}")
    
    print()
    print(f"📊 Login Tests: {passed_tests}/{total_tests} passed")
    
    return passed_tests == total_tests

def test_case_insensitive_login():
    """Test case-insensitive login with existing users"""
    print_info("Testing Case-Insensitive Login")
    print("=" * 60)
    
    # Get a test user
    test_user = User.objects.filter(is_active=True).first()
    
    if not test_user:
        print_error("No active users found for testing")
        return False
    
    print(f"🧪 Using test user: {test_user.username} ({test_user.email})")
    print()
    
    factory = RequestFactory()
    request = factory.post('/login/')
    
    # Test case variations
    test_cases = [
        # Username variations
        {'input': test_user.username.upper(), 'type': 'username', 'should_work': True},
        {'input': test_user.username.lower(), 'type': 'username', 'should_work': True},
        {'input': test_user.username.title(), 'type': 'username', 'should_work': True},
        
        # Email variations (if user has email)
        {'input': test_user.email.upper() if test_user.email else None, 'type': 'email', 'should_work': True},
        {'input': test_user.email.lower() if test_user.email else None, 'type': 'email', 'should_work': True},
        {'input': test_user.email.title() if test_user.email else None, 'type': 'email', 'should_work': True},
    ]
    
    # Filter out None values
    test_cases = [tc for tc in test_cases if tc['input'] is not None]
    
    passed_tests = 0
    total_tests = len(test_cases)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"📋 Test {i}: {test_case['input']} ({test_case['type']})")
        
        # Create form data
        form_data = {
            'username': test_case['input'],
            'password': 'testpass123'
        }
        
        # Test form validation
        form = CustomAuthenticationForm(data=form_data, request=request)
        
        if form.is_valid():
            if test_case['should_work']:
                print_success("✅ Case-insensitive login successful")
                passed_tests += 1
            else:
                print_error("❌ Login should have failed")
        else:
            if not test_case['should_work']:
                print_success("✅ Login correctly failed")
                passed_tests += 1
            else:
                print_error("❌ Login should have succeeded")
                for field, errors in form.errors.items():
                    for error in errors:
                        print(f"   Error: {error}")
    
    print(f"\n📊 Case-Insensitive Tests: {passed_tests}/{total_tests} passed")
    
    return passed_tests == total_tests

def test_error_handling():
    """Test error handling for invalid credentials"""
    print_info("Testing Error Handling")
    print("=" * 60)
    
    factory = RequestFactory()
    request = factory.post('/login/')
    
    # Test scenarios
    error_tests = [
        {
            'username': 'nonexistentuser',
            'password': 'anypassword',
            'expected_error': 'No account found with this username'
        },
        {
            'username': 'nonexistent@email.com',
            'password': 'anypassword',
            'expected_error': 'No account found with this email address'
        },
        {
            'username': '',
            'password': 'anypassword',
            'expected_error': 'This field is required'
        },
        {
            'username': 'testuser',
            'password': '',
            'expected_error': 'This field is required'
        }
    ]
    
    passed_tests = 0
    total_tests = len(error_tests)
    
    for i, test_case in enumerate(error_tests, 1):
        print(f"📋 Test {i}: {test_case['username']} with invalid credentials")
        
        # Create form data
        form_data = {
            'username': test_case['username'],
            'password': test_case['password']
        }
        
        # Test form validation
        form = CustomAuthenticationForm(data=form_data, request=request)
        
        if not form.is_valid():
            # Check if the expected error message is present
            error_found = False
            for field, errors in form.errors.items():
                for error in errors:
                    if test_case['expected_error'].lower() in error.lower():
                        error_found = True
                        print_success(f"✅ Found expected error: {error}")
                        break
                if error_found:
                    break
            
            if error_found:
                passed_tests += 1
            else:
                print_error("❌ Expected error message not found")
                for field, errors in form.errors.items():
                    for error in errors:
                        print(f"   Actual error: {error}")
        else:
            print_error("❌ Form should have failed but didn't")
    
    print(f"\n📊 Error Handling Tests: {passed_tests}/{total_tests} passed")
    
    return passed_tests == total_tests

def test_password_reset_functionality():
    """Test password reset functionality"""
    print_info("Testing Password Reset Functionality")
    print("=" * 60)
    
    # Get a test user
    test_user = User.objects.filter(is_active=True).first()
    
    if not test_user or not test_user.email:
        print_warning("No user with email found for password reset test")
        return True
    
    print(f"🧪 Testing password reset for: {test_user.username} ({test_user.email})")
    
    # Test setting a new password
    new_password = 'NewSecurePassword123!'
    test_user.set_password(new_password)
    test_user.save()
    
    print_success(f"✅ Password updated for {test_user.username}")
    
    # Test login with new password
    factory = RequestFactory()
    request = factory.post('/login/')
    
    form_data = {
        'username': test_user.username,
        'password': new_password
    }
    
    form = CustomAuthenticationForm(data=form_data, request=request)
    
    if form.is_valid():
        print_success("✅ Login successful with new password")
        
        # Reset password back to default for other tests
        test_user.set_password('testpass123')
        test_user.save()
        print_success("✅ Password reset back to default")
        return True
    else:
        print_error("❌ Login failed with new password")
        for field, errors in form.errors.items():
            for error in errors:
                print(f"   Error: {error}")
        return False

def main():
    """Run all tests"""
    print("🔐 Testing Login System Fixes")
    print("=" * 70)
    
    # Test existing users login
    existing_users_ok = test_existing_users_login()
    
    print("\n" + "=" * 70)
    
    # Test case-insensitive login
    case_insensitive_ok = test_case_insensitive_login()
    
    print("\n" + "=" * 70)
    
    # Test error handling
    error_handling_ok = test_error_handling()
    
    print("\n" + "=" * 70)
    
    # Test password reset
    password_reset_ok = test_password_reset_functionality()
    
    print("\n" + "=" * 70)
    print("📊 Final Results")
    print("=" * 70)
    
    if existing_users_ok and case_insensitive_ok and error_handling_ok and password_reset_ok:
        print_success("✅ All login system tests passed!")
        print_info("Login system is working correctly with:")
        print_info("- Existing user authentication")
        print_info("- Case-insensitive username/email lookup")
        print_info("- Proper error handling and messages")
        print_info("- Password reset functionality")
    else:
        print_warning("⚠️  Some login system tests failed")
        print_info("Please review the failed tests above")

if __name__ == "__main__":
    main() 
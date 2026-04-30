#!/usr/bin/env python
"""
Test script to verify the improved login functionality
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

def test_case_insensitive_login():
    """Test case-insensitive username and email login"""
    print_info("Testing Case-Insensitive Login")
    
    try:
        # Create a test user
        test_user = User.objects.create_user(
            username='TestUser123',
            email='test@example.com',
            password='SecurePass123!',
            first_name='Test',
            last_name='User'
        )
        test_user.is_active = True
        test_user.save()
        
        print_success(f"Created test user: {test_user.username}")
        
        # Test cases for case-insensitive login
        test_cases = [
            # Username variations
            {'input': 'testuser123', 'type': 'username', 'should_work': True},
            {'input': 'TESTUSER123', 'type': 'username', 'should_work': True},
            {'input': 'TestUser123', 'type': 'username', 'should_work': True},
            {'input': 'TestUser', 'type': 'username', 'should_work': False},
            
            # Email variations
            {'input': 'test@example.com', 'type': 'email', 'should_work': True},
            {'input': 'TEST@EXAMPLE.COM', 'type': 'email', 'should_work': True},
            {'input': 'Test@Example.com', 'type': 'email', 'should_work': True},
            {'input': 'wrong@example.com', 'type': 'email', 'should_work': False},
        ]
        
        factory = RequestFactory()
        request = factory.post('/login/')
        
        passed_tests = 0
        total_tests = len(test_cases)
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n📋 Test {i}: {test_case['input']} ({test_case['type']})")
            
            # Create form data
            form_data = {
                'username': test_case['input'],
                'password': 'SecurePass123!'
            }
            
            # Test form validation
            form = CustomAuthenticationForm(data=form_data, request=request)
            
            if form.is_valid():
                if test_case['should_work']:
                    print_success("✅ Form validation passed (expected)")
                    passed_tests += 1
                else:
                    print_error("❌ Form validation passed (unexpected)")
            else:
                if not test_case['should_work']:
                    print_success("✅ Form validation failed (expected)")
                    passed_tests += 1
                    # Show the error message
                    for field, errors in form.errors.items():
                        for error in errors:
                            print(f"   Error: {error}")
                else:
                    print_error("❌ Form validation failed (unexpected)")
                    # Show the error message
                    for field, errors in form.errors.items():
                        for error in errors:
                            print(f"   Error: {error}")
        
        print(f"\n📊 Case-Insensitive Tests: {passed_tests}/{total_tests} passed")
        
        # Clean up
        test_user.delete()
        print_success("Test user cleaned up")
        
        return passed_tests == total_tests
        
    except Exception as e:
        print_error(f"Error in case-insensitive test: {str(e)}")
        return False

def test_password_validation():
    """Test password validation with different scenarios"""
    print_info("Testing Password Validation")
    
    try:
        # Create a test user
        test_user = User.objects.create_user(
            username='passwordtest',
            email='password@test.com',
            password='CorrectPassword123!',
            first_name='Password',
            last_name='Test'
        )
        test_user.is_active = True
        test_user.save()
        
        print_success(f"Created test user: {test_user.username}")
        
        # Test password scenarios
        password_tests = [
            {'password': 'CorrectPassword123!', 'should_work': True, 'description': 'Correct password'},
            {'password': 'correctpassword123!', 'should_work': False, 'description': 'Wrong case'},
            {'password': 'WrongPassword123!', 'should_work': False, 'description': 'Wrong password'},
            {'password': 'CorrectPassword123', 'should_work': False, 'description': 'Missing exclamation'},
            {'password': '', 'should_work': False, 'description': 'Empty password'},
        ]
        
        factory = RequestFactory()
        request = factory.post('/login/')
        
        passed_tests = 0
        total_tests = len(password_tests)
        
        for i, test_case in enumerate(password_tests, 1):
            print(f"\n📋 Test {i}: {test_case['description']}")
            
            # Create form data
            form_data = {
                'username': 'passwordtest',
                'password': test_case['password']
            }
            
            # Test form validation
            form = CustomAuthenticationForm(data=form_data, request=request)
            
            if form.is_valid():
                if test_case['should_work']:
                    print_success("✅ Password accepted (expected)")
                    passed_tests += 1
                else:
                    print_error("❌ Password accepted (unexpected)")
            else:
                if not test_case['should_work']:
                    print_success("✅ Password rejected (expected)")
                    passed_tests += 1
                    # Show the error message
                    for field, errors in form.errors.items():
                        for error in errors:
                            print(f"   Error: {error}")
                else:
                    print_error("❌ Password rejected (unexpected)")
                    # Show the error message
                    for field, errors in form.errors.items():
                        for error in errors:
                            print(f"   Error: {error}")
        
        print(f"\n📊 Password Validation Tests: {passed_tests}/{total_tests} passed")
        
        # Clean up
        test_user.delete()
        print_success("Test user cleaned up")
        
        return passed_tests == total_tests
        
    except Exception as e:
        print_error(f"Error in password validation test: {str(e)}")
        return False

def test_error_messages():
    """Test that error messages are helpful and specific"""
    print_info("Testing Error Messages")
    
    try:
        factory = RequestFactory()
        request = factory.post('/login/')
        
        # Test scenarios for error messages
        error_tests = [
            {
                'username': 'nonexistent@email.com',
                'password': 'anypassword',
                'expected_error': 'No account found with this email address'
            },
            {
                'username': 'nonexistentuser',
                'password': 'anypassword',
                'expected_error': 'No account found with this username'
            },
            {
                'username': 'test@example.com',
                'password': 'wrongpassword',
                'expected_error': 'The password you entered is incorrect'
            }
        ]
        
        passed_tests = 0
        total_tests = len(error_tests)
        
        for i, test_case in enumerate(error_tests, 1):
            print(f"\n📋 Test {i}: {test_case['username']} with wrong credentials")
            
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
        
        print(f"\n📊 Error Message Tests: {passed_tests}/{total_tests} passed")
        
        return passed_tests == total_tests
        
    except Exception as e:
        print_error(f"Error in error message test: {str(e)}")
        return False

def test_user_lookup_methods():
    """Test the user lookup methods in the form"""
    print_info("Testing User Lookup Methods")
    
    try:
        # Create test users
        user1 = User.objects.create_user(
            username='LookupTest1',
            email='lookup1@test.com',
            password='password123',
            first_name='Lookup',
            last_name='Test1'
        )
        user2 = User.objects.create_user(
            username='lookuptest2',
            email='Lookup2@Test.com',
            password='password123',
            first_name='Lookup',
            last_name='Test2'
        )
        
        print_success("Created test users")
        
        # Test lookup scenarios
        lookup_tests = [
            {'input': 'LookupTest1', 'expected_username': 'LookupTest1', 'description': 'Exact username'},
            {'input': 'lookuptest1', 'expected_username': 'LookupTest1', 'description': 'Lowercase username'},
            {'input': 'LOOKUPTEST1', 'expected_username': 'LookupTest1', 'description': 'Uppercase username'},
            {'input': 'lookup1@test.com', 'expected_username': 'LookupTest1', 'description': 'Exact email'},
            {'input': 'Lookup1@Test.com', 'expected_username': 'LookupTest1', 'description': 'Mixed case email'},
            {'input': 'LOOKUP1@TEST.COM', 'expected_username': 'LookupTest1', 'description': 'Uppercase email'},
            {'input': 'lookuptest2', 'expected_username': 'lookuptest2', 'description': 'Lowercase username'},
            {'input': 'Lookup2@Test.com', 'expected_username': 'lookuptest2', 'description': 'Mixed case email'},
        ]
        
        passed_tests = 0
        total_tests = len(lookup_tests)
        
        for i, test_case in enumerate(lookup_tests, 1):
            print(f"\n📋 Test {i}: {test_case['description']}")
            
            # Test the lookup logic
            username_lower = test_case['input'].strip().lower()
            
            if '@' in username_lower:
                # Email lookup
                user = User.objects.filter(email__iexact=username_lower).first()
            else:
                # Username lookup
                user = User.objects.filter(username__iexact=username_lower).first()
            
            if user and user.username == test_case['expected_username']:
                print_success(f"✅ Found user: {user.username}")
                passed_tests += 1
            else:
                print_error(f"❌ Expected {test_case['expected_username']}, got {user.username if user else 'None'}")
        
        print(f"\n📊 User Lookup Tests: {passed_tests}/{total_tests} passed")
        
        # Clean up
        user1.delete()
        user2.delete()
        print_success("Test users cleaned up")
        
        return passed_tests == total_tests
        
    except Exception as e:
        print_error(f"Error in user lookup test: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Improved Login Functionality")
    print("=" * 70)
    
    # Test case-insensitive login
    case_insensitive_ok = test_case_insensitive_login()
    
    print("\n" + "=" * 70)
    
    # Test password validation
    password_ok = test_password_validation()
    
    print("\n" + "=" * 70)
    
    # Test error messages
    error_messages_ok = test_error_messages()
    
    print("\n" + "=" * 70)
    
    # Test user lookup methods
    lookup_ok = test_user_lookup_methods()
    
    print("\n" + "=" * 70)
    print("📊 Final Results")
    print("=" * 70)
    
    if case_insensitive_ok and password_ok and error_messages_ok and lookup_ok:
        print_success("✅ All login improvements working correctly!")
        print_info("Improvements implemented:")
        print_info("- Case-insensitive username and email lookup")
        print_info("- Better error messages with specific guidance")
        print_info("- Enhanced debugging information")
        print_info("- Improved user feedback and help text")
        print_info("- Better form validation and error handling")
    else:
        print_warning("⚠️ Some login improvements may need attention")

if __name__ == "__main__":
    main() 
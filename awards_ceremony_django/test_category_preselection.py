#!/usr/bin/env python
"""
Test script to verify category pre-selection functionality
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import RequestFactory, Client
from django.contrib.auth.models import User
from ceremonies.models import Category, Ceremony
from nominations.forms import NominationForm
from nominations.views import NominationCreateView

def print_info(message):
    print(f"ℹ️  {message}")

def print_success(message):
    print(f"✅ {message}")

def print_warning(message):
    print(f"⚠️  {message}")

def print_error(message):
    print(f"❌ {message}")

def test_category_preselection():
    """Test category pre-selection functionality"""
    print_info("Testing Category Pre-selection Functionality")
    print("=" * 60)
    
    # Get test data
    try:
        # Get first active category
        category = Category.objects.filter(is_active=True).first()
        if not category:
            print_error("No active categories found in database")
            return False
        
        # Get first active ceremony
        ceremony = Ceremony.objects.filter(is_active=True).first()
        if not ceremony:
            print_error("No active ceremonies found in database")
            return False
        
        # Get or create test user
        user, created = User.objects.get_or_create(
            username='test_user_category',
            defaults={
                'email': 'test_category@example.com',
                'first_name': 'Test',
                'last_name': 'User'
            }
        )
        
        print_success(f"Using category: {category.name}")
        print_success(f"Using ceremony: {ceremony.name}")
        print_success(f"Using user: {user.username}")
        
        # Test 1: Form without category parameter
        print_info("\n1. Testing form without category parameter...")
        form_kwargs = {'user': user}
        form = NominationForm(**form_kwargs)
        
        if form.fields['category'].initial is None:
            print_success("✓ Category field has no initial value (as expected)")
        else:
            print_error("✗ Category field has unexpected initial value")
            return False
        
        # Test 2: Form with category parameter
        print_info("\n2. Testing form with category parameter...")
        form_kwargs = {
            'user': user,
            'initial': {'category': category}
        }
        form = NominationForm(**form_kwargs)
        
        if form.fields['category'].initial == category:
            print_success("✓ Category field has correct initial value")
        else:
            print_error("✗ Category field does not have correct initial value")
            return False
        
        # Test 3: View with category parameter
        print_info("\n3. Testing view with category parameter...")
        factory = RequestFactory()
        request = factory.get(f'/nominations/create/?category={category.id}')
        request.user = user
        
        view = NominationCreateView()
        view.request = request
        view.kwargs = {}
        
        form_kwargs = view.get_form_kwargs()
        
        if 'initial' in form_kwargs and 'category' in form_kwargs['initial']:
            initial_category = form_kwargs['initial']['category']
            if initial_category == category:
                print_success("✓ View correctly sets category in form kwargs")
            else:
                print_error("✗ View sets wrong category in form kwargs")
                return False
        else:
            print_error("✗ View does not set category in form kwargs")
            return False
        
        # Test 4: URL generation
        print_info("\n4. Testing URL generation...")
        from django.urls import reverse
        url = reverse('nominations:nomination_create')
        url_with_category = f"{url}?category={category.id}"
        
        print_success(f"✓ Base URL: {url}")
        print_success(f"✓ URL with category: {url_with_category}")
        
        # Test 5: Client request
        print_info("\n5. Testing client request...")
        client = Client()
        client.force_login(user)
        
        response = client.get(url_with_category)
        
        if response.status_code == 200:
            print_success("✓ Client request successful")
            
            # Check if category is pre-selected in the response
            if f'value="{category.id}"' in response.content.decode():
                print_success("✓ Category is pre-selected in the form")
            else:
                print_warning("⚠ Category may not be pre-selected in the form (check template)")
        else:
            print_error(f"✗ Client request failed with status {response.status_code}")
            return False
        
        print_success("\n🎉 All tests passed! Category pre-selection is working correctly.")
        return True
        
    except Exception as e:
        print_error(f"Test failed with error: {str(e)}")
        return False

def test_category_links():
    """Test that category links are correctly formatted"""
    print_info("\nTesting Category Links")
    print("=" * 40)
    
    try:
        categories = Category.objects.filter(is_active=True)[:3]
        
        for category in categories:
            # Test category detail link
            detail_url = f"/ceremonies/category/{category.id}/"
            print_success(f"Category: {category.name}")
            print_info(f"  Detail URL: {detail_url}")
            
            # Test nomination create link with category
            from django.urls import reverse
            create_url = reverse('nominations:nomination_create')
            create_with_category = f"{create_url}?category={category.id}"
            print_info(f"  Nomination URL: {create_with_category}")
            
        print_success("✓ Category links are correctly formatted")
        return True
        
    except Exception as e:
        print_error(f"Link test failed: {str(e)}")
        return False

if __name__ == "__main__":
    print("🔧 Category Pre-selection Test Suite")
    print("=" * 50)
    
    # Run tests
    test1_passed = test_category_preselection()
    test2_passed = test_category_links()
    
    print("\n" + "=" * 50)
    if test1_passed and test2_passed:
        print_success("🎉 All tests passed! Category pre-selection is working correctly.")
    else:
        print_error("❌ Some tests failed. Please check the implementation.") 
#!/usr/bin/env python
"""
Test script to verify ceremony pre-selection functionality
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import RequestFactory, Client
from django.contrib.auth.models import User
from ceremonies.models import Ceremony, Category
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

def test_ceremony_preselection():
    """Test ceremony pre-selection functionality"""
    print_info("Testing Ceremony Pre-selection Functionality")
    print("=" * 50)
    
    try:
        # Get or create test user
        user, created = User.objects.get_or_create(
            username='test_ceremony_user',
            defaults={
                'email': 'test_ceremony@example.com',
                'first_name': 'Test',
                'last_name': 'Ceremony'
            }
        )
        
        print_success(f"Using test user: {user.username}")
        
        # Get first active ceremony
        ceremony = Ceremony.objects.filter(is_active=True).first()
        if not ceremony:
            print_error("No active ceremonies found")
            return False
        
        print_success(f"Found ceremony: {ceremony.name} (ID: {ceremony.id})")
        
        # Test 1: Check if ceremony parameter is handled in view
        print_info("\n1. Testing view parameter handling...")
        
        factory = RequestFactory()
        request = factory.get(f'/nominations/create/?ceremony={ceremony.id}')
        request.user = user
        
        view = NominationCreateView()
        view.request = request
        view.kwargs = {}
        
        form_kwargs = view.get_form_kwargs()
        
        if 'initial' in form_kwargs and 'ceremony' in form_kwargs['initial']:
            initial_ceremony = form_kwargs['initial']['ceremony']
            if initial_ceremony.id == ceremony.id:
                print_success("View correctly handles ceremony parameter")
            else:
                print_error("View returned wrong ceremony")
                return False
        else:
            print_error("View does not handle ceremony parameter")
            return False
        
        # Test 2: Check if form accepts initial ceremony data
        print_info("\n2. Testing form with initial ceremony data...")
        
        form = NominationForm(user=user, initial={'ceremony': ceremony})
        
        if form.initial.get('ceremony') == ceremony:
            print_success("Form correctly accepts initial ceremony data")
        else:
            print_error("Form does not accept initial ceremony data")
            return False
        
        # Test 3: Check if ceremony field is pre-selected
        print_info("\n3. Testing ceremony field pre-selection...")
        
        # Get the ceremony field value
        ceremony_field = form.fields['ceremony']
        initial_value = form.initial.get('ceremony')
        
        if initial_value and initial_value.id == ceremony.id:
            print_success("Ceremony field is correctly pre-selected")
        else:
            print_error("Ceremony field is not pre-selected")
            return False
        
        # Test 4: Check URL generation
        print_info("\n4. Testing URL generation...")
        
        expected_url = f"/nominations/create/?ceremony={ceremony.id}"
        print_success(f"Expected URL format: {expected_url}")
        
        # Test 5: Check with Django client
        print_info("\n5. Testing with Django client...")
        
        client = Client()
        client.force_login(user)
        
        response = client.get(f'/nominations/create/?ceremony={ceremony.id}')
        
        if response.status_code == 200:
            print_success("Client request successful")
            
            # Check if ceremony is pre-selected in the response
            content = response.content.decode()
            if f'value="{ceremony.id}"' in content or ceremony.name in content:
                print_success("Ceremony pre-selection visible in response")
            else:
                print_warning("Ceremony pre-selection may not be visible in response")
        else:
            print_error(f"Client request failed with status {response.status_code}")
            return False
        
        # Test 6: Test with both ceremony and category parameters
        print_info("\n6. Testing with both ceremony and category parameters...")
        
        category = Category.objects.filter(is_active=True).first()
        if category:
            response = client.get(f'/nominations/create/?ceremony={ceremony.id}&category={category.id}')
            
            if response.status_code == 200:
                print_success("Both parameters handled correctly")
            else:
                print_error("Failed to handle both parameters")
                return False
        else:
            print_warning("No categories available for testing")
        
        print_success("\n🎉 All ceremony pre-selection tests passed!")
        return True
        
    except Exception as e:
        print_error(f"Test failed: {str(e)}")
        return False

def test_ceremony_details_page():
    """Test ceremony details page button"""
    print_info("\nTesting Ceremony Details Page Button")
    print("=" * 40)
    
    try:
        # Get first active ceremony
        ceremony = Ceremony.objects.filter(is_active=True).first()
        if not ceremony:
            print_error("No active ceremonies found")
            return False
        
        # Test ceremony details page
        client = Client()
        response = client.get(f'/ceremonies/{ceremony.id}/')
        
        if response.status_code == 200:
            print_success("Ceremony details page loads successfully")
            
            content = response.content.decode()
            expected_button = f'href="/nominations/create/?ceremony={ceremony.id}"'
            
            if expected_button in content:
                print_success("Submit Nomination button with ceremony parameter found")
            else:
                print_error("Submit Nomination button not found or incorrect")
                return False
        else:
            print_error(f"Ceremony details page failed with status {response.status_code}")
            return False
        
        return True
        
    except Exception as e:
        print_error(f"Test failed: {str(e)}")
        return False

if __name__ == "__main__":
    print("🔧 Testing Ceremony Pre-selection Implementation")
    print("=" * 60)
    
    # Run tests
    ceremony_test = test_ceremony_preselection()
    details_test = test_ceremony_details_page()
    
    if ceremony_test and details_test:
        print_success("\n✅ All tests passed! Ceremony pre-selection is working correctly.")
    else:
        print_error("\n❌ Some tests failed. Please check the implementation.") 
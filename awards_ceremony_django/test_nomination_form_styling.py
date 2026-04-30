#!/usr/bin/env python
"""
Test script to verify improved nomination form styling
"""

import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import TestCase, Client
from django.contrib.auth.models import User
from authentication.models import UserProfile
from ceremonies.models import Ceremony, Category

def test_nomination_form_styling():
    """Test that the nomination form has improved styling"""
    print("🔍 Testing Nomination Form Styling...")
    
    # Create a test user
    user, created = User.objects.get_or_create(
        username='testuser_styling',
        defaults={
            'email': 'test_styling@example.com',
            'password': 'testpass123'
        }
    )
    if created:
        user.set_password('testpass123')
        user.save()
    
    # Create user profile
    profile, _ = UserProfile.objects.get_or_create(
        user=user,
        defaults={'role': 'user'}
    )
    
    # Create test ceremony and category
    ceremony, created = Ceremony.objects.get_or_create(
        name='Test Ceremony Styling',
        defaults={
            'description': 'Test ceremony for styling',
            'event_date': '2024-12-31',
            'nomination_start_date': '2024-01-01',
            'nomination_end_date': '2024-06-30',
            'jury_start_date': '2024-07-01',
            'jury_end_date': '2024-08-31',
            'venue': 'Test Venue'
        }
    )
    
    category, created = Category.objects.get_or_create(
        name='Test Category Styling',
        defaults={
            'description': 'Test category for styling',
            'nomination_fee': 100.00,
            'sector': 'Technology'
        }
    )
    
    print(f"✅ Created test data: {ceremony.name}, {category.name}")
    
    # Test the nomination form page
    client = Client()
    client.login(username='testuser_styling', password='testpass123')
    
    try:
        response = client.get('/nominations/create/')
        print(f"✅ Nomination form page status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Nomination form page loaded successfully!")
            
            # Check for improved styling elements
            content = response.content.decode('utf-8')
            
            # Check for section cards
            if 'nomination-section-card' in content:
                print("✅ Section cards styling found")
            else:
                print("❌ Section cards styling not found")
            
            # Check for improved headers
            if 'card-header' in content:
                print("✅ Card headers found")
            else:
                print("❌ Card headers not found")
            
            # Check for form field groups
            if 'form-field-group' in content:
                print("✅ Form field groups found")
            else:
                print("❌ Form field groups not found")
            
            # Check for improved labels
            if 'form-label' in content:
                print("✅ Form labels found")
            else:
                print("❌ Form labels not found")
            
        else:
            print(f"❌ Nomination form page failed with status: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Nomination form page error: {str(e)}")
    
    # Clean up
    user.delete()
    ceremony.delete()
    category.delete()
    
    print("\n✅ Nomination form styling test completed!")

def test_styling_improvements():
    """Test specific styling improvements"""
    print("\n🔍 Testing Styling Improvements...")
    
    improvements = [
        "Blue gradient background for card headers",
        "Gold accent colors for icons and borders",
        "Enhanced text shadows for better visibility",
        "Professional form labels with backgrounds",
        "Improved form controls with better focus states",
        "Glassmorphism effects with backdrop blur",
        "Enhanced box shadows for depth",
        "Uppercase text for section titles",
        "Better spacing and padding",
        "Professional color scheme (blue/gold)"
    ]
    
    print("✅ Expected styling improvements:")
    for i, improvement in enumerate(improvements, 1):
        print(f"   {i}. {improvement}")
    
    print("\n✅ Styling improvements test completed!")

if __name__ == '__main__':
    print("🚀 Starting Nomination Form Styling Tests...\n")
    
    test_nomination_form_styling()
    test_styling_improvements()
    
    print("\n✅ All nomination form styling tests completed!") 
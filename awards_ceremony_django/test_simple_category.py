#!/usr/bin/env python
"""
Simple test to verify category pre-selection functionality
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from ceremonies.models import Category
from nominations.forms import NominationForm
from django.contrib.auth.models import User

def test_category_preselection():
    """Simple test for category pre-selection"""
    print("🔧 Testing Category Pre-selection")
    print("=" * 40)
    
    try:
        # Get first active category
        category = Category.objects.filter(is_active=True).first()
        if not category:
            print("❌ No active categories found")
            return False
        
        print(f"✅ Found category: {category.name} (ID: {category.id})")
        
        # Get or create test user
        user, created = User.objects.get_or_create(
            username='test_user_simple',
            defaults={'email': 'test@example.com'}
        )
        
        # Test form without category
        print("\n1. Testing form without category...")
        form1 = NominationForm(user=user)
        if form1.fields['category'].initial is None:
            print("✅ Form has no initial category (correct)")
        else:
            print("❌ Form has unexpected initial category")
            return False
        
        # Test form with category
        print("\n2. Testing form with category...")
        form2 = NominationForm(user=user, initial={'category': category})
        if form2.fields['category'].initial == category:
            print("✅ Form has correct initial category")
        else:
            print("❌ Form does not have correct initial category")
            return False
        
        # Test URL generation
        print("\n3. Testing URL generation...")
        from django.urls import reverse
        base_url = reverse('nominations:nomination_create')
        url_with_category = f"{base_url}?category={category.id}"
        print(f"✅ Base URL: {base_url}")
        print(f"✅ URL with category: {url_with_category}")
        
        print("\n🎉 All tests passed! Category pre-selection is working.")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_category_preselection()
    if success:
        print("\n✅ Category pre-selection implementation is ready!")
    else:
        print("\n❌ Please check the implementation.") 
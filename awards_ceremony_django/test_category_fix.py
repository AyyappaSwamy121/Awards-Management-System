#!/usr/bin/env python
"""
Test script to verify category visibility fix
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import Client
from ceremonies.models import Category

def test_category_fix():
    """Test that all categories are visible on frontend"""
    
    print("🔍 Testing Category Visibility Fix")
    print("=" * 40)
    
    # 1. Check total categories
    total_categories = Category.objects.filter(is_active=True).count()
    print(f"📊 Total active categories: {total_categories}")
    
    # 2. Test frontend page
    client = Client()
    response = client.get('/categories/')
    
    if response.status_code == 200:
        print("✅ Frontend page accessible")
        
        # Check if pagination is being used
        if hasattr(response.context, 'page_obj') and response.context['page_obj']:
            page_obj = response.context['page_obj']
            print(f"📄 Pagination: Page {page_obj.number} of {page_obj.paginator.num_pages}")
            print(f"📊 Items per page: {page_obj.paginator.per_page}")
            print(f"📋 Total items: {page_obj.paginator.count}")
            
            # Check if all categories are visible
            if page_obj.paginator.num_pages == 1:
                print("✅ All categories are on a single page")
                categories_on_page = len(page_obj.object_list)
                print(f"📊 Categories on page: {categories_on_page}")
                
                if categories_on_page == total_categories:
                    print("✅ All categories are visible!")
                else:
                    print(f"❌ Missing categories: {total_categories - categories_on_page}")
            else:
                print("⚠️  Multiple pages detected")
                # Check all pages
                all_categories = []
                for page_num in range(1, page_obj.paginator.num_pages + 1):
                    page_response = client.get(f'/categories/?page={page_num}')
                    if page_response.status_code == 200 and hasattr(page_response.context, 'page_obj'):
                        page_categories = list(page_response.context['page_obj'].object_list)
                        all_categories.extend(page_categories)
                        print(f"   Page {page_num}: {len(page_categories)} categories")
                
                print(f"📊 Total categories across all pages: {len(all_categories)}")
                
                if len(all_categories) == total_categories:
                    print("✅ All categories are visible across all pages!")
                else:
                    print(f"❌ Missing categories: {total_categories - len(all_categories)}")
        else:
            print("📄 No pagination detected")
            if response.context and 'categories' in response.context:
                categories_on_page = len(response.context['categories'])
                print(f"📊 Categories on page: {categories_on_page}")
                
                if categories_on_page == total_categories:
                    print("✅ All categories are visible!")
                else:
                    print(f"❌ Missing categories: {total_categories - categories_on_page}")
            else:
                print("⚠️  No categories found in response context")
    else:
        print(f"❌ Frontend page failed: {response.status_code}")
    
    # 3. List all categories for verification
    print(f"\n📋 All Categories:")
    print("-" * 30)
    categories = Category.objects.filter(is_active=True).order_by('id')
    for cat in categories:
        print(f"ID: {cat.id} | {cat.name}")
    
    print(f"\n🎉 Test Complete!")
    print("=" * 40)

if __name__ == '__main__':
    test_category_fix() 
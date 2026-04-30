#!/usr/bin/env python
"""
Investigation script to check category visibility issues
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import Client
from ceremonies.models import Category
from ceremonies.views import CategoryListView
from django.contrib.auth import get_user_model

User = get_user_model()

def investigate_category_visibility():
    """Investigate why one category is missing from frontend"""
    
    print("🔍 Category Visibility Investigation")
    print("=" * 50)
    
    # 1. Check all categories in database
    all_categories = Category.objects.all().order_by('id')
    print(f"📊 Total categories in database: {all_categories.count()}")
    
    print("\n📋 All Categories in Database:")
    print("-" * 40)
    for cat in all_categories:
        print(f"ID: {cat.id} | Name: {cat.name} | Active: {cat.is_active} | Sector: {cat.sector}")
    
    # 2. Check active categories only
    active_categories = Category.objects.filter(is_active=True).order_by('id')
    print(f"\n✅ Active categories: {active_categories.count()}")
    
    print("\n📋 Active Categories:")
    print("-" * 40)
    for cat in active_categories:
        print(f"ID: {cat.id} | Name: {cat.name} | Sector: {cat.sector}")
    
    # 3. Check inactive categories
    inactive_categories = Category.objects.filter(is_active=False).order_by('id')
    print(f"\n❌ Inactive categories: {inactive_categories.count()}")
    
    if inactive_categories.exists():
        print("\n📋 Inactive Categories:")
        print("-" * 40)
        for cat in inactive_categories:
            print(f"ID: {cat.id} | Name: {cat.name} | Sector: {cat.sector}")
    
    # 4. Test the CategoryListView queryset
    print(f"\n🔧 Testing CategoryListView Queryset")
    print("-" * 40)
    
    # Create a mock request
    client = Client()
    request = client.get('/categories/').wsgi_request
    
    # Test the view's get_queryset method
    view = CategoryListView()
    view.request = request
    view.kwargs = {}
    view.args = []
    
    try:
        queryset = view.get_queryset()
        print(f"✅ CategoryListView queryset count: {queryset.count()}")
        
        print("\n📋 Categories in CategoryListView:")
        print("-" * 40)
        for cat in queryset:
            print(f"ID: {cat.id} | Name: {cat.name} | Active: {cat.is_active}")
        
        # Check if there's a difference
        missing_categories = set(active_categories.values_list('id', flat=True)) - set(queryset.values_list('id', flat=True))
        if missing_categories:
            print(f"\n⚠️  Missing categories from view: {missing_categories}")
            for cat_id in missing_categories:
                cat = Category.objects.get(id=cat_id)
                print(f"   - ID: {cat.id} | Name: {cat.name} | Active: {cat.is_active}")
        else:
            print("\n✅ All active categories are included in the view")
            
    except Exception as e:
        print(f"❌ Error testing CategoryListView: {e}")
    
    # 5. Test the actual frontend page
    print(f"\n🌐 Testing Frontend Page")
    print("-" * 40)
    
    response = client.get('/categories/')
    if response.status_code == 200:
        print("✅ Frontend page accessible")
        
        # Check if pagination is being used
        if hasattr(response.context, 'page_obj') and response.context['page_obj']:
            print(f"📄 Pagination detected: Page {response.context['page_obj'].number} of {response.context['page_obj'].paginator.num_pages}")
            print(f"📊 Items per page: {response.context['page_obj'].paginator.per_page}")
            print(f"📋 Total items: {response.context['page_obj'].paginator.count}")
            
            # Check if all categories are on the first page
            if response.context['page_obj'].paginator.num_pages > 1:
                print("⚠️  Multiple pages detected - categories might be split across pages")
                
                # Check all pages
                all_items = []
                for page_num in range(1, response.context['page_obj'].paginator.num_pages + 1):
                    page_response = client.get(f'/categories/?page={page_num}')
                    if page_response.status_code == 200 and hasattr(page_response.context, 'page_obj') and page_response.context['page_obj']:
                        page_items = list(page_response.context['page_obj'].object_list)
                        all_items.extend(page_items)
                        print(f"   Page {page_num}: {len(page_items)} categories")
                
                print(f"📊 Total categories across all pages: {len(all_items)}")
                
                # Check for missing categories
                frontend_ids = {cat.id for cat in all_items}
                backend_ids = set(active_categories.values_list('id', flat=True))
                missing_from_frontend = backend_ids - frontend_ids
                
                if missing_from_frontend:
                    print(f"❌ Categories missing from frontend: {missing_from_frontend}")
                    for cat_id in missing_from_frontend:
                        cat = Category.objects.get(id=cat_id)
                        print(f"   - ID: {cat.id} | Name: {cat.name}")
                else:
                    print("✅ All active categories are visible on frontend")
            else:
                print("📄 Single page detected")
                page_items = list(response.context['page_obj'].object_list)
                print(f"📊 Categories on page: {len(page_items)}")
                
                # Check for missing categories
                frontend_ids = {cat.id for cat in page_items}
                backend_ids = set(active_categories.values_list('id', flat=True))
                missing_from_frontend = backend_ids - frontend_ids
                
                if missing_from_frontend:
                    print(f"❌ Categories missing from frontend: {missing_from_frontend}")
                    for cat_id in missing_from_frontend:
                        cat = Category.objects.get(id=cat_id)
                        print(f"   - ID: {cat.id} | Name: {cat.name}")
                else:
                    print("✅ All active categories are visible on frontend")
        else:
            print("📄 No pagination detected")
            if response.context and 'categories' in response.context:
                categories_on_page = response.context['categories']
                print(f"📊 Categories on page: {len(categories_on_page)}")
                
                # Check for missing categories
                frontend_ids = {cat.id for cat in categories_on_page}
                backend_ids = set(active_categories.values_list('id', flat=True))
                missing_from_frontend = backend_ids - frontend_ids
                
                if missing_from_frontend:
                    print(f"❌ Categories missing from frontend: {missing_from_frontend}")
                    for cat_id in missing_from_frontend:
                        cat = Category.objects.get(id=cat_id)
                        print(f"   - ID: {cat.id} | Name: {cat.name}")
                else:
                    print("✅ All active categories are visible on frontend")
            else:
                print("⚠️  No categories found in response context")
    else:
        print(f"❌ Frontend page failed: {response.status_code}")
    
    # 6. Check for any special filtering
    print(f"\n🔍 Checking for Special Filters")
    print("-" * 40)
    
    # Check if there are any categories with empty names or special characters
    empty_name_categories = Category.objects.filter(name='')
    if empty_name_categories.exists():
        print(f"⚠️  Categories with empty names: {empty_name_categories.count()}")
        for cat in empty_name_categories:
            print(f"   - ID: {cat.id} | Name: '{cat.name}' | Active: {cat.is_active}")
    
    # Check for categories with very long names
    long_name_categories = []
    for cat in Category.objects.all():
        if len(cat.name) > 100:
            long_name_categories.append(cat)
    
    if long_name_categories:
        print(f"⚠️  Categories with very long names: {len(long_name_categories)}")
        for cat in long_name_categories:
            print(f"   - ID: {cat.id} | Name length: {len(cat.name)} | Active: {cat.is_active}")
    
    # Check for duplicate names
    from django.db.models import Count
    duplicate_names = Category.objects.values('name').annotate(count=Count('id')).filter(count__gt=1)
    if duplicate_names.exists():
        print(f"⚠️  Duplicate category names found: {duplicate_names.count()}")
        for dup in duplicate_names:
            cats = Category.objects.filter(name=dup['name'])
            print(f"   - Name: '{dup['name']}' | Count: {dup['count']}")
            for cat in cats:
                print(f"     ID: {cat.id} | Active: {cat.is_active}")
    
    print(f"\n🎉 Investigation Complete!")
    print("=" * 50)
    print("📝 Summary:")
    print(f"   - Total categories: {all_categories.count()}")
    print(f"   - Active categories: {active_categories.count()}")
    print(f"   - Inactive categories: {inactive_categories.count()}")
    
    if inactive_categories.exists():
        print(f"   - ⚠️  Found {inactive_categories.count()} inactive categories that won't show on frontend")

if __name__ == '__main__':
    investigate_category_visibility() 
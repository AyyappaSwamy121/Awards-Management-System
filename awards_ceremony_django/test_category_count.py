#!/usr/bin/env python
"""
Test script to check Category count and identify display issues
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from ceremonies.models import Category
from django.contrib.admin.sites import site
from django.test import Client
from django.contrib.auth import get_user_model

User = get_user_model()

def test_category_count():
    """Test the Category count and admin display"""
    
    print("🔍 Category Count Investigation")
    print("=" * 50)
    
    # 1. Check total categories in database
    total_categories = Category.objects.count()
    print(f"📊 Total categories in database: {total_categories}")
    
    # 2. Check active categories
    active_categories = Category.objects.filter(is_active=True).count()
    print(f"✅ Active categories: {active_categories}")
    
    # 3. Check inactive categories
    inactive_categories = Category.objects.filter(is_active=False).count()
    print(f"❌ Inactive categories: {inactive_categories}")
    
    # 4. List all categories with their status
    print("\n📋 All Categories:")
    print("-" * 30)
    for category in Category.objects.all().order_by('name'):
        status = "✅ Active" if category.is_active else "❌ Inactive"
        print(f"{category.id:2d}. {category.name:<30} | {status}")
    
    # 5. Check admin configuration
    print("\n🔧 Admin Configuration:")
    print("-" * 30)
    
    # Get the CategoryAdmin instance
    category_admin = site._registry.get(Category)
    if category_admin:
        print(f"✅ CategoryAdmin is registered")
        print(f"📄 List display: {category_admin.list_display}")
        print(f"🔍 List filter: {category_admin.list_filter}")
        print(f"📝 Search fields: {category_admin.search_fields}")
        
        # Check if list_per_page is set
        if hasattr(category_admin, 'list_per_page'):
            print(f"📄 List per page: {category_admin.list_per_page}")
        else:
            print(f"📄 List per page: Not set (using Django default)")
    else:
        print("❌ CategoryAdmin is not registered")
    
    # 6. Test admin view access
    print("\n🌐 Admin View Test:")
    print("-" * 30)
    
    # Create a test admin user
    admin_user, created = User.objects.get_or_create(
        username='testadmin',
        defaults={
            'email': 'admin@test.com',
            'is_staff': True,
            'is_superuser': True
        }
    )
    
    if created:
        admin_user.set_password('testpass123')
        admin_user.save()
        print("✅ Created test admin user")
    else:
        print("✅ Using existing test admin user")
    
    # Test admin access
    client = Client()
    client.login(username='testadmin', password='testpass123')
    
    # Test the admin changelist view
    response = client.get('/admin/ceremonies/category/')
    
    if response.status_code == 200:
        print("✅ Admin changelist view loads successfully")
        
        # Check if pagination is present
        content = response.content.decode('utf-8')
        if 'paginator' in content:
            print("📄 Pagination detected in response")
        else:
            print("📄 No pagination detected")
            
        # Check for category names in response
        category_names_in_response = []
        for category in Category.objects.all():
            if category.name in content:
                category_names_in_response.append(category.name)
        
        print(f"📋 Categories found in response: {len(category_names_in_response)}")
        for name in category_names_in_response:
            print(f"   - {name}")
            
        # Check if any categories are missing
        missing_categories = []
        for category in Category.objects.all():
            if category.name not in content:
                missing_categories.append(category.name)
        
        if missing_categories:
            print(f"❌ Missing categories in response: {len(missing_categories)}")
            for name in missing_categories:
                print(f"   - {name}")
        else:
            print("✅ All categories found in response")
            
    else:
        print(f"❌ Admin changelist view failed with status: {response.status_code}")
    
    # 7. Check for any potential issues
    print("\n🔍 Potential Issues:")
    print("-" * 30)
    
    # Check for categories with empty names
    empty_name_categories = Category.objects.filter(name='')
    if empty_name_categories.exists():
        print(f"⚠️  Categories with empty names: {empty_name_categories.count()}")
    
    # Check for duplicate names
    from django.db.models import Count
    duplicate_names = Category.objects.values('name').annotate(count=Count('id')).filter(count__gt=1)
    if duplicate_names.exists():
        print(f"⚠️  Duplicate category names found: {duplicate_names.count()}")
    
    # Check for very long names that might cause display issues
    long_name_categories = []
    for category in Category.objects.all():
        if len(category.name) > 100:
            long_name_categories.append(category.name)
    
    if long_name_categories:
        print(f"⚠️  Categories with very long names: {len(long_name_categories)}")
        for name in long_name_categories:
            print(f"   - {name[:50]}...")
    
    # 8. Final Summary
    print("\n🎯 Final Summary:")
    print("-" * 30)
    print(f"✅ Total categories in database: {total_categories}")
    print(f"✅ Categories found in admin response: {len(category_names_in_response)}")
    
    if total_categories == len(category_names_in_response):
        print("🎉 SUCCESS: All categories are properly displayed in the admin panel!")
    else:
        print(f"❌ ISSUE: {total_categories - len(category_names_in_response)} categories are missing from the admin display")
    
    # Clean up
    if created:
        admin_user.delete()
        print("\n🧹 Cleaned up test admin user")
    
    print("\n🎉 Category count investigation completed!")

if __name__ == '__main__':
    test_category_count() 
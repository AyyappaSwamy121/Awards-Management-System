#!/usr/bin/env python
"""
Test script to verify enhanced category detail page functionality
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from ceremonies.models import Category, Ceremony
from nominations.models import Nomination
from django.utils import timezone

User = get_user_model()

def test_enhanced_category_detail():
    """Test the enhanced category detail page functionality"""
    
    print("🔍 Testing Enhanced Category Detail Page")
    print("=" * 50)
    
    # 1. Check if categories exist
    categories = Category.objects.all()
    print(f"📊 Total categories found: {categories.count()}")
    
    if categories.count() == 0:
        print("⚠️  No categories found. Creating test categories...")
        
        # Create a test ceremony
        ceremony = Ceremony.objects.create(
            name="Test Ceremony 2024",
            description="Test ceremony for category detail testing",
            venue="Test Venue",
            event_date=timezone.now() + timezone.timedelta(days=30),
            nomination_start_date=timezone.now() - timezone.timedelta(days=10),
            nomination_end_date=timezone.now() + timezone.timedelta(days=20),
            jury_start_date=timezone.now() + timezone.timedelta(days=25),
            jury_end_date=timezone.now() + timezone.timedelta(days=28),
            is_active=True
        )
        
        # Create test categories
        test_categories = [
            {
                'name': 'Best Teacher Award',
                'description': 'Award for outstanding teaching excellence',
                'sector': 'Education',
                'nomination_fee': 500.00,
                'is_active': True
            },
            {
                'name': 'Research Excellence Award',
                'description': 'Award for exceptional research contributions',
                'sector': 'Research',
                'nomination_fee': 750.00,
                'is_active': True
            }
        ]
        
        for cat_data in test_categories:
            Category.objects.create(**cat_data)
        
        print("✅ Test categories created successfully")
        categories = Category.objects.all()
    
    # 2. Test category detail view for each category
    client = Client()
    
    for category in categories:
        print(f"\n📋 Testing Category: {category.name}")
        print("-" * 40)
        
        # Test category detail page
        response = client.get(f'/categories/{category.id}/')
        
        if response.status_code == 200:
            print("✅ Category detail page accessible")
            
            content = str(response.content)
            
            # Check for enhanced features
            if 'all_nominations' in content or 'All Nominations' in content:
                print("✅ All nominations section found")
            else:
                print("⚠️  All nominations section not found")
            
            if 'Payment Status Overview' in content:
                print("✅ Payment status overview found")
            else:
                print("⚠️  Payment status overview not found")
            
            if 'Enhanced Statistics' in content or 'Total Nominations' in content:
                print("✅ Enhanced statistics found")
            else:
                print("⚠️  Enhanced statistics not found")
            
            # Check for image support
            if 'category.image.url' in content or 'img-fluid' in content:
                print("✅ Image support found")
            else:
                print("⚠️  Image support not found")
            
            # Check nomination data
            nominations = category.nominations.all()
            print(f"   Nominations in category: {nominations.count()}")
            
            if nominations.count() > 0:
                print("   Recent nominations:")
                for nom in nominations.order_by('-submitted_at')[:3]:
                    nominee_name = nom.nominee_full_name or nom.nominee.get_full_name() or nom.nominee.username
                    print(f"     - {nominee_name} ({nom.status}) - {nom.submitted_at.strftime('%Y-%m-%d')}")
        else:
            print(f"❌ Category detail page failed: {response.status_code}")
    
    # 3. Test admin functionality for image upload
    print(f"\n🔧 Testing Admin Image Upload Functionality")
    print("-" * 50)
    
    # Create admin user if not exists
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
        print("✅ Test admin user created")
    else:
        print("✅ Test admin user already exists")
    
    # Test admin login
    client.login(username='testadmin', password='testpass123')
    
    # Test category admin change view
    if categories.exists():
        category = categories.first()
        response = client.get(f'/admin/ceremonies/category/{category.id}/change/')
        if response.status_code == 200:
            print("✅ Category admin change view accessible")
            
            content = str(response.content)
            if 'image' in content:
                print("✅ Image field found in admin")
            else:
                print("⚠️  Image field not found in admin")
        else:
            print(f"❌ Category admin change view failed: {response.status_code}")
    
    # 4. Test nomination details in view
    print(f"\n📊 Testing Nomination Details in View")
    print("-" * 40)
    
    for category in categories:
        nominations = category.nominations.all()
        print(f"\nCategory: {category.name}")
        print(f"  Total nominations: {nominations.count()}")
        
        if nominations.count() > 0:
            # Status breakdown
            status_counts = nominations.values('status').annotate(count=django.db.models.Count('id'))
            print("  Status breakdown:")
            for status in status_counts:
                print(f"    - {status['status'].title()}: {status['count']}")
            
            # Payment status breakdown
            payment_counts = nominations.values('payment_status').annotate(count=django.db.models.Count('id'))
            print("  Payment status breakdown:")
            for payment in payment_counts:
                print(f"    - {payment['payment_status'].title()}: {payment['count']}")
    
    print(f"\n🎉 Enhanced Category Detail Test Complete!")
    print("=" * 50)
    print("📝 Summary:")
    print(f"   - Categories tested: {categories.count()}")
    print(f"   - Total nominations across all categories: {Nomination.objects.count()}")
    print(f"   - Admin functionality: {'✅ Working' if response.status_code == 200 else '❌ Issues detected'}")

if __name__ == '__main__':
    test_enhanced_category_detail() 
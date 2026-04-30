#!/usr/bin/env python
"""
Test script to verify enhanced Category admin functionality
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

def test_category_admin_enhancement():
    """Test the enhanced Category admin functionality"""
    
    print("🔍 Testing Enhanced Category Admin")
    print("=" * 50)
    
    # 1. Check if categories exist
    categories = Category.objects.all()
    print(f"📊 Total categories found: {categories.count()}")
    
    if categories.count() == 0:
        print("⚠️  No categories found. Creating test categories...")
        
        # Create a test ceremony
        ceremony = Ceremony.objects.create(
            name="Test Ceremony 2024",
            description="Test ceremony for admin testing",
            venue="Test Venue",
            event_date=timezone.now() + timezone.timedelta(days=30),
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
    
    # 2. Check nomination data for each category
    for category in categories:
        print(f"\n📋 Category: {category.name}")
        print("-" * 30)
        
        nominations = category.nominations.all()
        print(f"   Total nominations: {nominations.count()}")
        
        if nominations.count() > 0:
            # Status breakdown
            status_counts = nominations.values('status').annotate(count=django.db.models.Count('id'))
            print("   Status breakdown:")
            for status in status_counts:
                print(f"     - {status['status'].title()}: {status['count']}")
            
            # Payment status breakdown
            payment_counts = nominations.values('payment_status').annotate(count=django.db.models.Count('id'))
            print("   Payment status breakdown:")
            for payment in payment_counts:
                print(f"     - {payment['payment_status'].title()}: {payment['count']}")
            
            # Show recent nominations
            recent_nominations = nominations.order_by('-submitted_at')[:3]
            print("   Recent nominations:")
            for nom in recent_nominations:
                nominee_name = nom.nominee_full_name or nom.nominee.get_full_name() or nom.nominee.username
                nominator_name = nom.proposer_full_name or nom.nominator.get_full_name() or nom.nominator.username
                print(f"     - {nominee_name} (by {nominator_name}) - {nom.status} - {nom.submitted_at.strftime('%Y-%m-%d')}")
        else:
            print("   No nominations submitted yet")
    
    # 3. Test admin view functionality
    print(f"\n🔧 Testing Admin View Functionality")
    print("-" * 40)
    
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
    
    # Test client
    client = Client()
    client.login(username='testadmin', password='testpass123')
    
    # Test category admin list view
    response = client.get('/admin/ceremonies/category/')
    if response.status_code == 200:
        print("✅ Category admin list view accessible")
        
        # Check if nomination count is displayed
        if 'nomination_count' in str(response.content):
            print("✅ Nomination count column is displayed")
        else:
            print("⚠️  Nomination count column not found")
    else:
        print(f"❌ Category admin list view failed: {response.status_code}")
    
    # Test category detail view
    if categories.exists():
        category = categories.first()
        response = client.get(f'/admin/ceremonies/category/{category.id}/change/')
        if response.status_code == 200:
            print("✅ Category detail view accessible")
            
            # Check for nomination statistics and details
            content = str(response.content)
            if 'nomination_statistics' in content or 'Nomination Statistics' in content:
                print("✅ Nomination statistics section found")
            else:
                print("⚠️  Nomination statistics section not found")
            
            if 'nomination_details' in content or 'Nomination Details' in content:
                print("✅ Nomination details section found")
            else:
                print("⚠️  Nomination details section not found")
        else:
            print(f"❌ Category detail view failed: {response.status_code}")
    
    print(f"\n🎉 Enhanced Category Admin Test Complete!")
    print("=" * 50)
    print("📝 Summary:")
    print(f"   - Categories found: {categories.count()}")
    print(f"   - Total nominations across all categories: {Nomination.objects.count()}")
    print(f"   - Admin functionality: {'✅ Working' if response.status_code == 200 else '❌ Issues detected'}")

if __name__ == '__main__':
    test_category_admin_enhancement() 
#!/usr/bin/env python
"""
Test script to verify admin dashboard data generation
"""
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append('/c%3A/Users/ASUS/Downloads/csc/awards_ceremony_django_corrected/awards_ceremony_django_corrected/awards_ceremony_django')

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile
from nominations.models import Nomination
from payments.models import Payment
from ceremonies.models import Ceremony, Category
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
import json

def test_admin_dashboard_data():
    """Test the data generation for admin dashboard"""
    print("Testing Admin Dashboard Data Generation")
    print("=" * 50)
    
    # Test user role distribution
    print("\n1. User Role Distribution:")
    user_roles = list(UserProfile.objects.values('role').annotate(
        count=Count('id')
    ).order_by('role'))
    print(f"Raw data: {user_roles}")
    
    # Ensure we have data for all expected roles
    expected_roles = ['admin', 'moderator', 'regular_user', 'judge']
    existing_roles = [item['role'] for item in user_roles]
    for role in expected_roles:
        if role not in existing_roles:
            user_roles.append({'role': role, 'count': 0})
    
    print(f"Processed data: {user_roles}")
    print(f"JSON: {json.dumps(user_roles)}")
    
    # Test nominations by status
    print("\n2. Nominations by Status:")
    nominations_by_status = list(Nomination.objects.values('status').annotate(
        count=Count('id')
    ).order_by('status'))
    print(f"Raw data: {nominations_by_status}")
    
    # Ensure we have data for all expected statuses
    expected_statuses = ['pending', 'approved', 'rejected', 'winner']
    existing_statuses = [item['status'] for item in nominations_by_status]
    for status in expected_statuses:
        if status not in existing_statuses:
            nominations_by_status.append({'status': status, 'count': 0})
    
    print(f"Processed data: {nominations_by_status}")
    print(f"JSON: {json.dumps(nominations_by_status)}")
    
    # Test trend data
    print("\n3. Trend Data:")
    last_30_days = timezone.now() - timedelta(days=30)
    
    nomination_trend = list(Nomination.objects.filter(
        submitted_at__gte=last_30_days
    ).values('submitted_at__date').annotate(
        count=Count('id')
    ).order_by('submitted_at__date'))
    
    print(f"Nomination trend: {nomination_trend}")
    print(f"JSON: {json.dumps(nomination_trend, default=str)}")
    
    # Test KPIs
    print("\n4. KPIs:")
    kpis = {
        'total_users': User.objects.count(),
        'total_nominations': Nomination.objects.count(),
        'total_ceremonies': Ceremony.objects.count(),
        'total_categories': Category.objects.count(),
    }
    print(f"KPIs: {kpis}")
    
    print("\n" + "=" * 50)
    print("Test completed!")

if __name__ == "__main__":
    test_admin_dashboard_data() 
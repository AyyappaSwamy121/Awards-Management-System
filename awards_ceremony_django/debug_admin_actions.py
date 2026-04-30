#!/usr/bin/env python
"""
Debug script to test admin actions and queryset behavior.
Run this script with: python manage.py shell < debug_admin_actions.py
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from nominations.models import Nomination
from nominations.admin import NominationAdmin
from django.test import RequestFactory
from django.contrib.admin.sites import AdminSite

def debug_admin_actions():
    """Debug admin actions to understand queryset behavior"""
    
    print("=== Admin Actions Debug ===")
    
    # Check if there are any nominations
    total_nominations = Nomination.objects.count()
    print(f"Total nominations in database: {total_nominations}")
    
    if total_nominations == 0:
        print("No nominations found in database!")
        return
    
    # Get some sample nominations
    sample_nominations = Nomination.objects.all()[:3]
    print(f"Sample nominations: {[n.award_name for n in sample_nominations]}")
    
    # Check if there are any judges
    judges = User.objects.filter(profile__role='judge')
    print(f"Judges found: {judges.count()}")
    for judge in judges:
        print(f"- {judge.get_full_name()} ({judge.username})")
    
    # Test the admin queryset
    admin_site = AdminSite()
    admin_instance = NominationAdmin(Nomination, admin_site)
    
    # Create a mock request
    factory = RequestFactory()
    request = factory.get('/admin/nominations/nomination/')
    request.user = User.objects.filter(is_superuser=True).first()
    
    if not request.user:
        print("No superuser found!")
        return
    
    # Test the get_queryset method
    queryset = admin_instance.get_queryset(request)
    print(f"Admin queryset count: {queryset.count()}")
    
    # Test with specific nomination IDs
    if sample_nominations:
        nomination_ids = [n.id for n in sample_nominations]
        print(f"Testing with nomination IDs: {nomination_ids}")
        
        # Test raw queryset approach
        raw_queryset = Nomination.objects.filter(id__in=nomination_ids)
        print(f"Raw queryset count: {raw_queryset.count()}")
        
        # Test admin queryset approach
        admin_filtered = queryset.filter(id__in=nomination_ids)
        print(f"Admin filtered queryset count: {admin_filtered.count()}")
        
        # Compare the results
        raw_ids = set(raw_queryset.values_list('id', flat=True))
        admin_ids = set(admin_filtered.values_list('id', flat=True))
        
        print(f"Raw queryset IDs: {raw_ids}")
        print(f"Admin queryset IDs: {admin_ids}")
        print(f"Difference: {raw_ids - admin_ids}")
    
    print("\n=== Debug completed ===")

if __name__ == '__main__':
    debug_admin_actions() 
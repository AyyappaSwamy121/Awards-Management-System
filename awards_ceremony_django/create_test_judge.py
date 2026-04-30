#!/usr/bin/env python
"""
Script to create a test judge user for testing bulk judge assignment functionality.
Run this script with: python manage.py shell < create_test_judge.py
"""

import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile

def create_test_judge():
    """Create a test judge user if it doesn't exist"""
    
    # Check if test judge already exists
    username = 'test_judge'
    if User.objects.filter(username=username).exists():
        print(f"User '{username}' already exists.")
        return
    
    # Create the user
    user = User.objects.create_user(
        username=username,
        email='test_judge@example.com',
        password='testpass123',
        first_name='Test',
        last_name='Judge'
    )
    
    # Create user profile with judge role
    UserProfile.objects.create(
        user=user,
        role='judge',
        organization='Test Organization',
        phone_number='1234567890'
    )
    
    print(f"Successfully created test judge user: {username}")
    print(f"Username: {username}")
    print(f"Password: testpass123")
    print(f"Email: test_judge@example.com")

def list_judges():
    """List all users with judge role"""
    judges = User.objects.filter(profile__role='judge')
    
    if judges.exists():
        print(f"\nFound {judges.count()} judge(s):")
        for judge in judges:
            print(f"- {judge.get_full_name()} ({judge.username}) - {judge.email}")
    else:
        print("\nNo judges found in the database.")

if __name__ == '__main__':
    print("=== Judge Management Script ===")
    
    # List existing judges
    list_judges()
    
    # Create test judge
    print("\nCreating test judge...")
    create_test_judge()
    
    # List judges again
    print("\nUpdated judge list:")
    list_judges()
    
    print("\n=== Script completed ===") 
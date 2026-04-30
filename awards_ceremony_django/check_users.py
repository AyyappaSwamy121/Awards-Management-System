#!/usr/bin/env python
"""
Script to check users in the database and identify login issues
"""

import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User

def check_users():
    """Check all users in the database"""
    print("🔍 Checking Users in Database")
    print("=" * 50)
    
    users = User.objects.all().order_by('id')
    
    if not users.exists():
        print("❌ No users found in database")
        return
    
    print(f"📊 Total users: {users.count()}")
    print()
    
    # Check for duplicate emails
    email_counts = {}
    for user in users:
        if user.email:
            email_counts[user.email.lower()] = email_counts.get(user.email.lower(), 0) + 1
    
    duplicate_emails = {email: count for email, count in email_counts.items() if count > 1}
    
    if duplicate_emails:
        print("⚠️  DUPLICATE EMAILS FOUND:")
        for email, count in duplicate_emails.items():
            print(f"   {email}: {count} users")
        print()
    
    # List all users
    print("👥 All Users:")
    for user in users:
        status = "✅ Active" if user.is_active else "❌ Inactive"
        print(f"   ID: {user.id:3d} | Username: {user.username:20s} | Email: {user.email:30s} | {status}")
    
    print()
    
    # Check specific email that's causing issues
    test_email = "test@example.com"
    users_with_email = User.objects.filter(email__iexact=test_email)
    
    if users_with_email.exists():
        print(f"🔍 Users with email '{test_email}':")
        for user in users_with_email:
            print(f"   - {user.username} (ID: {user.id}, Active: {user.is_active})")
    else:
        print(f"✅ No users found with email '{test_email}'")
    
    print()
    
    # Check for users with similar usernames
    print("🔍 Checking for similar usernames:")
    usernames = [user.username.lower() for user in users]
    for i, user in enumerate(users):
        username_lower = user.username.lower()
        similar = [u for u in usernames if u != username_lower and (username_lower in u or u in username_lower)]
        if similar:
            print(f"   {user.username}: similar to {similar}")

if __name__ == "__main__":
    check_users() 
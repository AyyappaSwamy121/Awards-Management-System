#!/usr/bin/env python
"""
Script to set up user roles for testing
"""
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserProfile

def setup_user_roles():
    """Set up user roles for testing."""
    
    # Get the user we created
    try:
        user = User.objects.get(email='238w5a5411@vrsec.ac.in')
        print(f"Found user: {user.username} ({user.email})")
        
        # Get or create profile
        profile, created = UserProfile.objects.get_or_create(user=user)
        if created:
            print("✅ Created new profile for user")
        else:
            print("✅ Profile already exists")
        
        # Set user as admin for testing
        profile.role = 'admin'
        profile.organization = 'CSC India'
        profile.phone_number = '+91-9876543210'
        profile.bio = 'System Administrator for Awards Ceremony Platform'
        profile.address = 'New Delhi, India'
        profile.save()
        
        print(f"✅ Set user role to: {profile.get_role_display()}")
        print(f"✅ Organization: {profile.organization}")
        print(f"✅ Phone: {profile.phone_number}")
        
        # Also make user staff for admin access
        user.is_staff = True
        user.save()
        print("✅ Made user staff member")
        
        return True
        
    except User.DoesNotExist:
        print("❌ User not found")
        return False

if __name__ == '__main__':
    print("Setting up user roles...")
    success = setup_user_roles()
    if success:
        print("\n🎉 Role setup completed successfully!")
        print("You can now test the admin dashboard features.")
    else:
        print("\n❌ Role setup failed!") 
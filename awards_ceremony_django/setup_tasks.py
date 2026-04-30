#!/usr/bin/env python
"""
Script to set up tasks for existing users
"""
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.contrib.auth.models import User
from authentication.models import UserTask
from django.utils import timezone

def setup_user_tasks():
    """Set up tasks for existing users."""
    
    # Get all users
    users = User.objects.all()
    print(f"Found {users.count()} users")
    
    for user in users:
        print(f"\nProcessing user: {user.username} ({user.email})")
        
        # Check if user already has tasks
        existing_tasks = user.tasks.count()
        if existing_tasks > 0:
            print(f"  ✅ User already has {existing_tasks} tasks")
            continue
        
        # Create default tasks for user
        default_tasks = [
            ('first_login', 'completed'),
            ('email_verified', 'completed'),
            ('profile_complete', 'pending'),
            ('profile_picture', 'pending'),
            ('organization_info', 'pending'),
            ('nomination_submitted', 'pending'),
            ('documents_uploaded', 'pending'),
            ('payment_completed', 'pending'),
        ]
        
        created_count = 0
        for task_type, status in default_tasks:
            task, created = UserTask.objects.get_or_create(
                user=user,
                task_type=task_type,
                defaults={
                    'status': status,
                    'completed_at': timezone.now() if status == 'completed' else None
                }
            )
            if created:
                created_count += 1
                print(f"  ✅ Created task: {task.get_task_type_display()} ({status})")
        
        print(f"  📊 Created {created_count} new tasks for user")
    
    print(f"\n🎉 Task setup completed!")

if __name__ == '__main__':
    print("Setting up tasks for existing users...")
    setup_user_tasks() 
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from authentication.models import UserProfile
from django.db import transaction


class Command(BaseCommand):
    help = 'Clean up duplicate UserProfile entries and ensure all users have profiles'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without making changes',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be made'))
        
        # Find users without profiles
        users_without_profiles = User.objects.filter(profile__isnull=True)
        self.stdout.write(f"Found {users_without_profiles.count()} users without profiles")
        
        # Find duplicate profiles
        from django.db.models import Count
        duplicate_profiles = UserProfile.objects.values('user_id').annotate(
            count=Count('id')
        ).filter(count__gt=1)
        
        self.stdout.write(f"Found {duplicate_profiles.count()} users with duplicate profiles")
        
        if not dry_run:
            with transaction.atomic():
                # Create profiles for users without them
                for user in users_without_profiles:
                    UserProfile.objects.create(user=user)
                    self.stdout.write(f"Created profile for user: {user.username}")
                
                # Clean up duplicate profiles
                for dup in duplicate_profiles:
                    user_id = dup['user_id']
                    profiles = UserProfile.objects.filter(user_id=user_id).order_by('created_at')
                    
                    # Keep the first profile, delete the rest
                    first_profile = profiles.first()
                    profiles_to_delete = profiles.exclude(id=first_profile.id)
                    
                    for profile in profiles_to_delete:
                        self.stdout.write(f"Deleting duplicate profile {profile.id} for user {profile.user.username}")
                        profile.delete()
        
        # Final verification
        final_users_without_profiles = User.objects.filter(profile__isnull=True)
        final_duplicate_profiles = UserProfile.objects.values('user_id').annotate(
            count=Count('id')
        ).filter(count__gt=1)
        
        self.stdout.write(
            self.style.SUCCESS(
                f"Cleanup complete. Users without profiles: {final_users_without_profiles.count()}, "
                f"Duplicate profiles: {final_duplicate_profiles.count()}"
            )
        ) 
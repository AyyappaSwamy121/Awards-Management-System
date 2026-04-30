from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from authentication.models import UserProfile
from django.core.exceptions import ValidationError


class Command(BaseCommand):
    help = 'Create a judge account with proper role assignment'

    def add_arguments(self, parser):
        parser.add_argument('--username', type=str, required=True, help='Username for the judge')
        parser.add_argument('--email', type=str, required=True, help='Email for the judge')
        parser.add_argument('--password', type=str, required=True, help='Password for the judge')
        parser.add_argument('--first-name', type=str, default='', help='First name of the judge')
        parser.add_argument('--last-name', type=str, default='', help='Last name of the judge')
        parser.add_argument('--organization', type=str, default='', help='Organization of the judge')

    def handle(self, *args, **options):
        username = options['username']
        email = options['email']
        password = options['password']
        first_name = options['first_name']
        last_name = options['last_name']
        organization = options['organization']

        # Check if user already exists
        if User.objects.filter(username=username).exists():
            self.stdout.write(
                self.style.ERROR(f'User with username "{username}" already exists.')
            )
            return

        if User.objects.filter(email=email).exists():
            self.stdout.write(
                self.style.ERROR(f'User with email "{email}" already exists.')
            )
            return

        try:
            # Create the user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                is_active=True
            )

            # Create or update the user profile with judge role
            profile, created = UserProfile.objects.get_or_create(
                user=user,
                defaults={
                    'role': 'judge',
                    'organization': organization,
                }
            )

            if not created:
                # Update existing profile
                profile.role = 'judge'
                if organization:
                    profile.organization = organization
                profile.save()

            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully created judge account:\n'
                    f'Username: {username}\n'
                    f'Email: {email}\n'
                    f'Password: {password}\n'
                    f'Role: Judge\n'
                    f'Organization: {organization or "Not specified"}'
                )
            )

            self.stdout.write(
                self.style.WARNING(
                    '\n⚠️  IMPORTANT: Please change the password after first login for security!'
                )
            )

        except ValidationError as e:
            self.stdout.write(
                self.style.ERROR(f'Validation error: {e}')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error creating judge account: {e}')
            ) 
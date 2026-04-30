from django.core.management.base import BaseCommand
from authentication.utils import create_default_email_templates


class Command(BaseCommand):
    help = 'Create default email templates for the system'

    def handle(self, *args, **options):
        self.stdout.write('Creating default email templates...')
        
        try:
            create_default_email_templates()
            self.stdout.write(
                self.style.SUCCESS('Successfully created default email templates')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Failed to create email templates: {str(e)}')
            ) 
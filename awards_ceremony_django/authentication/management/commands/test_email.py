from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings

class Command(BaseCommand):
    help = 'Test email functionality'

    def add_arguments(self, parser):
        parser.add_argument('--to', type=str, help='Recipient email address')

    def handle(self, *args, **options):
        recipient = options.get('to', 'test@example.com')
        
        self.stdout.write(f"Testing email functionality...")
        self.stdout.write(f"From: {settings.DEFAULT_FROM_EMAIL}")
        self.stdout.write(f"To: {recipient}")
        self.stdout.write(f"SMTP Host: {settings.EMAIL_HOST}")
        self.stdout.write(f"SMTP Port: {settings.EMAIL_PORT}")
        self.stdout.write(f"Use SSL: {getattr(settings, 'EMAIL_USE_SSL', False)}")
        self.stdout.write(f"Use TLS: {getattr(settings, 'EMAIL_USE_TLS', False)}")
        
        try:
            send_mail(
                subject='Test Email - Awards Ceremony',
                message='This is a test email to verify email functionality.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient],
                fail_silently=False,
            )
            self.stdout.write(
                self.style.SUCCESS('✅ Email sent successfully!')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Email sending failed: {str(e)}')
            ) 
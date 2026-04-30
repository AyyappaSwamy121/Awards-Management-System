#!/usr/bin/env python
"""
Test script to verify email functionality
"""
import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from django.core.mail import send_mail
from django.conf import settings

def test_email():
    """Test email sending functionality"""
    try:
        # Test email
        subject = 'Test Email - Awards Ceremony'
        message = 'This is a test email to verify that the email functionality is working correctly.'
        from_email = settings.DEFAULT_FROM_EMAIL
        recipient_list = ['test@example.com']  # Replace with your test email
        
        print(f"Sending test email from: {from_email}")
        print(f"Email settings:")
        print(f"  EMAIL_HOST: {settings.EMAIL_HOST}")
        print(f"  EMAIL_PORT: {settings.EMAIL_PORT}")
        print(f"  EMAIL_USE_TLS: {settings.EMAIL_USE_TLS}")
        print(f"  EMAIL_HOST_USER: {settings.EMAIL_HOST_USER}")
        
        # Send the email
        send_mail(subject, message, from_email, recipient_list, fail_silently=False)
        print("✅ Test email sent successfully!")
        return True
    except Exception as e:
        print(f"❌ Email sending failed: {str(e)}")
        return False

if __name__ == '__main__':
    test_email() 
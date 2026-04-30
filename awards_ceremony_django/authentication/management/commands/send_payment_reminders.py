from django.core.management.base import BaseCommand
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from datetime import timedelta
import logging

from payments.models import Payment, PaymentAuditTrail

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Send payment deadline reminders to users'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be sent without actually sending emails',
        )
        parser.add_argument(
            '--hours-before',
            type=int,
            default=24,
            help='Send reminders this many hours before deadline (default: 24)',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        hours_before = options['hours_before']
        
        self.stdout.write(
            self.style.SUCCESS(f'Starting payment reminder process (dry-run: {dry_run})')
        )
        
        # Calculate the reminder time
        reminder_time = timezone.now() + timedelta(hours=hours_before)
        
        # Find payments that need reminders
        payments_to_remind = Payment.objects.filter(
            payment_deadline__lte=reminder_time,
            payment_deadline__gt=timezone.now(),
            status='pending',
            reminder_sent=False,
            payment_type='nomination'
        ).select_related('user', 'nomination', 'nomination__category')
        
        self.stdout.write(f'Found {payments_to_remind.count()} payments needing reminders')
        
        if dry_run:
            self.stdout.write('DRY RUN - No emails will be sent')
        
        success_count = 0
        error_count = 0
        
        for payment in payments_to_remind:
            try:
                if not dry_run:
                    self.send_reminder_email(payment)
                    
                    # Mark reminder as sent
                    payment.reminder_sent = True
                    payment.reminder_sent_at = timezone.now()
                    payment.save()
                    
                    # Log the reminder
                    PaymentAuditTrail.log_action(
                        payment=payment,
                        action='reminder_sent',
                        performed_by=None,  # System action
                        notes=f'Automatic reminder sent {hours_before} hours before deadline'
                    )
                
                self.stdout.write(
                    f'{"[DRY RUN] " if dry_run else ""}Reminder sent for payment {payment.transaction_id} to {payment.user.email}'
                )
                success_count += 1
                
            except Exception as e:
                error_count += 1
                self.stdout.write(
                    self.style.ERROR(f'Failed to send reminder for payment {payment.transaction_id}: {str(e)}')
                )
                logger.error(f'Failed to send payment reminder for {payment.transaction_id}: {str(e)}')
        
        # Summary
        self.stdout.write(
            self.style.SUCCESS(
                f'Payment reminder process completed. '
                f'Success: {success_count}, Errors: {error_count}'
            )
        )
    
    def send_reminder_email(self, payment):
        """Send payment deadline reminder email"""
        context = {
            'payment': payment,
            'user': payment.user,
            'deadline': payment.payment_deadline,
            'category_name': payment.get_category_name(),
            'hours_remaining': int((payment.payment_deadline - timezone.now()).total_seconds() / 3600),
        }
        
        # Render email templates
        html_content = render_to_string('authentication/email/payment_reminder.html', context)
        text_content = render_to_string('authentication/email/payment_reminder.txt', context)
        
        # Send email
        send_mail(
            subject=f'Payment Deadline Reminder - {payment.transaction_id}',
            message=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[payment.user.email],
            html_message=html_content,
            fail_silently=False,
        )
        
        logger.info(f'Payment reminder email sent for payment {payment.transaction_id} to {payment.user.email}') 
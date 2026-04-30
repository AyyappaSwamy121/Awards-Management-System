from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Q
from payments.models import Payment, PaymentAuditTrail
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Payment approval workflow management commands'

    def add_arguments(self, parser):
        parser.add_argument(
            'action',
            choices=['list_pending', 'approve_bulk', 'reject_bulk', 'send_reminders', 'cleanup_old', 'stats'],
            help='Action to perform'
        )
        parser.add_argument(
            '--payment-ids',
            nargs='+',
            type=int,
            help='Specific payment IDs to process'
        )
        parser.add_argument(
            '--admin-user',
            type=str,
            help='Admin username for approval/rejection actions'
        )
        parser.add_argument(
            '--reason',
            type=str,
            help='Reason for rejection'
        )
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Number of days for cleanup (default: 7)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without making changes'
        )

    def handle(self, *args, **options):
        action = options['action']
        dry_run = options['dry_run']

        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be made'))

        if action == 'list_pending':
            self.list_pending_payments()
        elif action == 'approve_bulk':
            self.approve_bulk_payments(options)
        elif action == 'reject_bulk':
            self.reject_bulk_payments(options)
        elif action == 'send_reminders':
            self.send_approval_reminders(options)
        elif action == 'cleanup_old':
            self.cleanup_old_payments(options)
        elif action == 'stats':
            self.show_payment_stats()

    def list_pending_payments(self):
        """List all pending payments that need approval"""
        pending_payments = Payment.objects.filter(
            status='pending',
            payment_method='upi'
        ).select_related('user', 'nomination').order_by('created_at')

        if not pending_payments:
            self.stdout.write(self.style.SUCCESS('No pending payments found'))
            return

        self.stdout.write(self.style.SUCCESS(f'Found {pending_payments.count()} pending payments:'))
        self.stdout.write('')

        for payment in pending_payments:
            self.stdout.write(
                f'ID: {payment.id} | '
                f'Transaction: {payment.transaction_id} | '
                f'User: {payment.user.username} | '
                f'Amount: ₹{payment.amount} | '
                f'Type: {payment.get_payment_type_display()} | '
                f'Created: {payment.created_at.strftime("%Y-%m-%d %H:%M")}'
            )
            
            if payment.nomination:
                self.stdout.write(f'  └─ Nomination: {payment.nomination.title}')
            
            if payment.upi_transaction_id:
                self.stdout.write(f'  └─ UPI ID: {payment.upi_transaction_id}')
            
            self.stdout.write('')

    def approve_bulk_payments(self, options):
        """Bulk approve payments"""
        payment_ids = options['payment_ids']
        admin_username = options['admin_user']
        dry_run = options['dry_run']

        if not payment_ids:
            raise CommandError('Please provide payment IDs using --payment-ids')

        if not admin_username:
            raise CommandError('Please provide admin username using --admin-user')

        try:
            admin_user = User.objects.get(username=admin_username)
        except User.DoesNotExist:
            raise CommandError(f'Admin user "{admin_username}" not found')

        payments = Payment.objects.filter(
            id__in=payment_ids,
            status='pending'
        )

        if not payments:
            self.stdout.write(self.style.WARNING('No pending payments found with the provided IDs'))
            return

        approved_count = 0
        for payment in payments:
            try:
                if not dry_run:
                    payment.mark_approved(admin_user, "Bulk approval via management command")
                    PaymentAuditTrail.log_action(
                        payment, 'approved', admin_user,
                        notes="Bulk approval via management command"
                    )
                
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Approved payment {payment.transaction_id}')
                )
                approved_count += 1
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Failed to approve payment {payment.transaction_id}: {str(e)}')
                )

        self.stdout.write(self.style.SUCCESS(f'Successfully approved {approved_count} payment(s)'))

    def reject_bulk_payments(self, options):
        """Bulk reject payments"""
        payment_ids = options['payment_ids']
        admin_username = options['admin_user']
        reason = options['reason']
        dry_run = options['dry_run']

        if not payment_ids:
            raise CommandError('Please provide payment IDs using --payment-ids')

        if not admin_username:
            raise CommandError('Please provide admin username using --admin-user')

        if not reason:
            raise CommandError('Please provide rejection reason using --reason')

        try:
            admin_user = User.objects.get(username=admin_username)
        except User.DoesNotExist:
            raise CommandError(f'Admin user "{admin_username}" not found')

        payments = Payment.objects.filter(
            id__in=payment_ids,
            status='pending'
        )

        if not payments:
            self.stdout.write(self.style.WARNING('No pending payments found with the provided IDs'))
            return

        rejected_count = 0
        for payment in payments:
            try:
                if not dry_run:
                    payment.mark_rejected(admin_user, reason)
                    PaymentAuditTrail.log_action(
                        payment, 'rejected', admin_user,
                        notes=f"Bulk rejection via management command: {reason}"
                    )
                
                self.stdout.write(
                    self.style.SUCCESS(f'✗ Rejected payment {payment.transaction_id}')
                )
                rejected_count += 1
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Failed to reject payment {payment.transaction_id}: {str(e)}')
                )

        self.stdout.write(self.style.SUCCESS(f'Successfully rejected {rejected_count} payment(s)'))

    def send_approval_reminders(self, options):
        """Send reminders for pending payments"""
        days_old = options.get('days', 3)
        cutoff_date = timezone.now() - timedelta(days=days_old)
        
        pending_payments = Payment.objects.filter(
            status='pending',
            created_at__lt=cutoff_date
        ).select_related('user')

        if not pending_payments:
            self.stdout.write(self.style.SUCCESS(f'No pending payments older than {days_old} days found'))
            return

        reminder_count = 0
        for payment in pending_payments:
            try:
                # Import here to avoid circular imports
                from payments.admin import PaymentAdmin
                admin_instance = PaymentAdmin(Payment, None)
                
                if not options['dry_run']:
                    admin_instance.send_approval_reminder_email(payment)
                
                self.stdout.write(
                    f'✓ Reminder sent for payment {payment.transaction_id} to {payment.user.email}'
                )
                reminder_count += 1
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Failed to send reminder for payment {payment.transaction_id}: {str(e)}')
                )

        self.stdout.write(self.style.SUCCESS(f'Successfully sent {reminder_count} reminder(s)'))

    def cleanup_old_payments(self, options):
        """Clean up old rejected/failed payments"""
        days = options['days']
        cutoff_date = timezone.now() - timedelta(days=days)
        
        old_payments = Payment.objects.filter(
            status__in=['rejected', 'failed', 'cancelled'],
            created_at__lt=cutoff_date
        )

        if not old_payments:
            self.stdout.write(self.style.SUCCESS(f'No old payments to clean up'))
            return

        self.stdout.write(f'Found {old_payments.count()} old payments to clean up:')
        
        for payment in old_payments:
            self.stdout.write(
                f'  - {payment.transaction_id} ({payment.get_status_display()}) - {payment.created_at.strftime("%Y-%m-%d")}'
            )

        if not options['dry_run']:
            # In a real implementation, you might want to archive these instead of deleting
            # For now, we'll just mark them as archived
            old_payments.update(status='cancelled')
            self.stdout.write(self.style.SUCCESS(f'Cleaned up {old_payments.count()} old payments'))
        else:
            self.stdout.write(self.style.WARNING(f'Would clean up {old_payments.count()} old payments'))

    def show_payment_stats(self):
        """Show payment statistics"""
        total_payments = Payment.objects.count()
        pending_payments = Payment.objects.filter(status='pending').count()
        approved_payments = Payment.objects.filter(status='approved').count()
        rejected_payments = Payment.objects.filter(status='rejected').count()
        completed_payments = Payment.objects.filter(status='completed').count()
        
        upi_payments = Payment.objects.filter(payment_method='upi').count()
        stripe_payments = Payment.objects.filter(payment_method='stripe').count()
        
        nomination_payments = Payment.objects.filter(payment_type='nomination').count()
        ticket_payments = Payment.objects.filter(payment_type='ticket').count()
        
        # Recent activity (last 7 days)
        week_ago = timezone.now() - timedelta(days=7)
        recent_payments = Payment.objects.filter(created_at__gte=week_ago).count()
        
        self.stdout.write(self.style.SUCCESS('Payment Statistics:'))
        self.stdout.write('=' * 50)
        self.stdout.write(f'Total Payments: {total_payments}')
        self.stdout.write(f'Recent Payments (7 days): {recent_payments}')
        self.stdout.write('')
        
        self.stdout.write('Status Breakdown:')
        self.stdout.write(f'  Pending: {pending_payments}')
        self.stdout.write(f'  Approved: {approved_payments}')
        self.stdout.write(f'  Rejected: {rejected_payments}')
        self.stdout.write(f'  Completed: {completed_payments}')
        self.stdout.write('')
        
        self.stdout.write('Payment Method Breakdown:')
        self.stdout.write(f'  UPI: {upi_payments}')
        self.stdout.write(f'  Stripe: {stripe_payments}')
        self.stdout.write('')
        
        self.stdout.write('Payment Type Breakdown:')
        self.stdout.write(f'  Nomination: {nomination_payments}')
        self.stdout.write(f'  Ticket: {ticket_payments}')
        
        # Approval rate
        if total_payments > 0:
            approval_rate = (approved_payments / total_payments) * 100
            self.stdout.write('')
            self.stdout.write(f'Approval Rate: {approval_rate:.1f}%') 
from django.core.management.base import BaseCommand
from django.db import transaction
from payments.models import Payment
from nominations.models import Nomination
from django.contrib.auth.models import User
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Synchronize payment statuses across all related objects and fix inconsistencies'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be changed without making changes',
        )
        parser.add_argument(
            '--fix-all',
            action='store_true',
            help='Fix all inconsistencies found',
        )
        parser.add_argument(
            '--payment-id',
            type=int,
            help='Fix specific payment by ID',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        fix_all = options['fix_all']
        payment_id = options['payment_id']

        self.stdout.write(
            self.style.SUCCESS('Starting payment status synchronization...')
        )

        if dry_run:
            self.stdout.write(
                self.style.WARNING('DRY RUN MODE - No changes will be made')
            )

        # Get payments to process
        if payment_id:
            payments = Payment.objects.filter(id=payment_id)
            if not payments.exists():
                self.stdout.write(
                    self.style.ERROR(f'Payment with ID {payment_id} not found')
                )
                return
        else:
            payments = Payment.objects.all()

        inconsistencies_found = 0
        fixed_count = 0

        for payment in payments:
            inconsistencies = self.check_payment_consistency(payment)
            
            if inconsistencies:
                inconsistencies_found += 1
                self.stdout.write(
                    self.style.WARNING(f'\nInconsistencies found for Payment {payment.id}:')
                )
                for issue in inconsistencies:
                    self.stdout.write(f'  - {issue}')

                if fix_all or payment_id:
                    if not dry_run:
                        try:
                            with transaction.atomic():
                                self.fix_payment_consistency(payment)
                                fixed_count += 1
                                self.stdout.write(
                                    self.style.SUCCESS(f'  ✓ Fixed Payment {payment.id}')
                                )
                        except Exception as e:
                            self.stdout.write(
                                self.style.ERROR(f'  ✗ Failed to fix Payment {payment.id}: {e}')
                            )
                    else:
                        self.stdout.write(
                            self.style.SUCCESS(f'  ✓ Would fix Payment {payment.id}')
                        )

        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write('SYNCHRONIZATION SUMMARY')
        self.stdout.write('='*50)
        self.stdout.write(f'Total payments processed: {payments.count()}')
        self.stdout.write(f'Inconsistencies found: {inconsistencies_found}')
        self.stdout.write(f'Fixed: {fixed_count}')
        
        if dry_run and inconsistencies_found > 0:
            self.stdout.write(
                self.style.WARNING(
                    f'\nRun with --fix-all to fix all {inconsistencies_found} inconsistencies'
                )
            )

    def check_payment_consistency(self, payment):
        """Check for inconsistencies in payment status and related objects"""
        inconsistencies = []

        # Check nomination payment status
        if payment.nomination:
            if payment.status == 'approved' and payment.nomination.payment_status != 'paid':
                inconsistencies.append(
                    f'Payment status is "approved" but nomination payment_status is "{payment.nomination.payment_status}"'
                )
            elif payment.status == 'rejected' and payment.nomination.payment_status != 'failed':
                inconsistencies.append(
                    f'Payment status is "rejected" but nomination payment_status is "{payment.nomination.payment_status}"'
                )
            elif payment.status == 'completed' and payment.nomination.payment_status != 'paid':
                inconsistencies.append(
                    f'Payment status is "completed" but nomination payment_status is "{payment.nomination.payment_status}"'
                )

        # Check ticket purchase status
        if payment.ticket_purchase:
            if payment.status == 'approved' and payment.ticket_purchase.status != 'confirmed':
                inconsistencies.append(
                    f'Payment status is "approved" but ticket status is "{payment.ticket_purchase.status}"'
                )
            elif payment.status == 'rejected' and payment.ticket_purchase.status != 'cancelled':
                inconsistencies.append(
                    f'Payment status is "rejected" but ticket status is "{payment.ticket_purchase.status}"'
                )

        # Check for missing admin decision info for approved/rejected payments
        if payment.status in ['approved', 'rejected']:
            if not payment.admin_decision_date:
                inconsistencies.append(
                    f'Payment status is "{payment.status}" but admin_decision_date is not set'
                )
            if not payment.admin_decision_by:
                inconsistencies.append(
                    f'Payment status is "{payment.status}" but admin_decision_by is not set'
                )

        # Check for completed_at timestamp for approved payments
        if payment.status == 'approved' and not payment.completed_at:
            inconsistencies.append(
                'Payment status is "approved" but completed_at is not set'
            )

        return inconsistencies

    def fix_payment_consistency(self, payment):
        """Fix inconsistencies in payment status and related objects"""
        from django.utils import timezone

        # Get admin user for decision tracking
        admin_user = payment.admin_decision_by
        if not admin_user:
            # Try to find an admin user
            admin_user = User.objects.filter(is_staff=True).first()

        # Fix nomination payment status
        if payment.nomination:
            if payment.status == 'approved':
                payment.nomination.payment_status = 'paid'
                payment.nomination.save()
            elif payment.status == 'rejected':
                payment.nomination.payment_status = 'failed'
                payment.nomination.save()
            elif payment.status == 'completed':
                payment.nomination.payment_status = 'paid'
                payment.nomination.save()

        # Fix ticket purchase status
        if payment.ticket_purchase:
            if payment.status == 'approved':
                payment.ticket_purchase.status = 'confirmed'
                payment.ticket_purchase.save()
            elif payment.status == 'rejected':
                payment.ticket_purchase.status = 'cancelled'
                payment.ticket_purchase.save()

        # Fix missing admin decision info
        if payment.status in ['approved', 'rejected']:
            if not payment.admin_decision_date:
                payment.admin_decision_date = timezone.now()
            if not payment.admin_decision_by and admin_user:
                payment.admin_decision_by = admin_user

        # Fix missing completed_at for approved payments
        if payment.status == 'approved' and not payment.completed_at:
            payment.completed_at = timezone.now()

        # Save the payment
        payment.save()

        # Log the fix
        logger.info(f'Fixed payment consistency for Payment {payment.id}')

    def log_audit_trail(self, payment, action, notes=""):
        """Log the fix in audit trail"""
        try:
            from payments.models import PaymentAuditTrail
            PaymentAuditTrail.log_action(
                payment=payment,
                action='status_synchronized',
                performed_by=payment.admin_decision_by,
                notes=f'Payment status synchronized: {notes}'
            )
        except Exception as e:
            logger.warning(f'Failed to log audit trail for payment {payment.id}: {e}') 
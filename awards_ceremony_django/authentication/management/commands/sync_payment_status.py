from django.core.management.base import BaseCommand
from django.db import transaction
from nominations.models import Nomination
from payments.models import Payment


class Command(BaseCommand):
    help = 'Sync payment status between Payment and Nomination models'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without making changes',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN MODE - No changes will be made'))
        
        # Get all nominations with payments
        nominations_with_payments = Nomination.objects.filter(
            payment__isnull=False
        ).select_related('payment')
        
        updated_count = 0
        errors = []
        
        for nomination in nominations_with_payments:
            try:
                payment = nomination.payment
                current_status = nomination.payment_status
                
                # Determine correct status based on payment
                if payment.status == 'completed':
                    correct_status = 'paid'
                elif payment.status == 'failed':
                    correct_status = 'failed'
                elif payment.status == 'pending':
                    correct_status = 'pending'
                else:
                    correct_status = current_status
                
                # Check if update is needed
                if current_status != correct_status:
                    if dry_run:
                        self.stdout.write(
                            f'Would update nomination {nomination.id}: '
                            f'{current_status} -> {correct_status} '
                            f'(payment status: {payment.status})'
                        )
                    else:
                        with transaction.atomic():
                            nomination.payment_status = correct_status
                            nomination.save(update_fields=['payment_status'])
                            self.stdout.write(
                                f'Updated nomination {nomination.id}: '
                                f'{current_status} -> {correct_status}'
                            )
                    updated_count += 1
                
            except Exception as e:
                error_msg = f'Error processing nomination {nomination.id}: {str(e)}'
                errors.append(error_msg)
                self.stdout.write(self.style.ERROR(error_msg))
        
        # Summary
        if dry_run:
            self.stdout.write(
                self.style.SUCCESS(
                    f'DRY RUN: Would update {updated_count} nominations'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'Successfully updated {updated_count} nominations'
                )
            )
        
        if errors:
            self.stdout.write(
                self.style.ERROR(f'Encountered {len(errors)} errors')
            )
        
        # Show statistics
        total_nominations = Nomination.objects.count()
        nominations_with_payments_count = nominations_with_payments.count()
        
        self.stdout.write(f'\nStatistics:')
        self.stdout.write(f'Total nominations: {total_nominations}')
        self.stdout.write(f'Nominations with payments: {nominations_with_payments_count}')
        self.stdout.write(f'Updated: {updated_count}')
        
        # Show payment status distribution
        self.stdout.write(f'\nPayment Status Distribution:')
        status_counts = {}
        for nomination in nominations_with_payments:
            status = nomination.get_actual_payment_status()
            status_counts[status] = status_counts.get(status, 0) + 1
        
        for status, count in sorted(status_counts.items()):
            self.stdout.write(f'  {status}: {count}') 
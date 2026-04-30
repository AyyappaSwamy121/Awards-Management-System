from django.core.management.base import BaseCommand
from django.db.models import Q
from nominations.models import Nomination, JuryScore
from nominations.services import auto_assign_all_judges_to_approved_nomination
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Automatically assign all available judges to approved nominations that have paid payments'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without actually doing it',
        )
        parser.add_argument(
            '--nomination-id',
            type=int,
            help='Process only a specific nomination ID',
        )
        parser.add_argument(
            '--ceremony-id',
            type=int,
            help='Process only nominations from a specific ceremony',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        nomination_id = options.get('nomination_id')
        ceremony_id = options.get('ceremony_id')
        
        # Build queryset for approved nominations
        queryset = Nomination.objects.filter(status='approved')
        
        if nomination_id:
            queryset = queryset.filter(id=nomination_id)
        
        if ceremony_id:
            queryset = queryset.filter(ceremony_id=ceremony_id)
        
        # Filter nominations that have paid payments
        approved_nominations = []
        for nomination in queryset.select_related('payment'):
            if hasattr(nomination, 'payment') and nomination.payment:
                payment_status = nomination.get_actual_payment_status()
                if payment_status == 'paid':
                    approved_nominations.append(nomination)
        
        if not approved_nominations:
            self.stdout.write(
                self.style.WARNING('No approved nominations with paid payments found.')
            )
            return
        
        self.stdout.write(
            self.style.SUCCESS(f'Found {len(approved_nominations)} approved nominations with paid payments.')
        )
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('DRY RUN MODE - No changes will be made.')
            )
        
        success_count = 0
        error_count = 0
        
        for nomination in approved_nominations:
            try:
                # Check if judges are already assigned
                existing_assignments = JuryScore.objects.filter(nomination=nomination).count()
                
                if existing_assignments > 0:
                    self.stdout.write(
                        f'Nomination {nomination.id} ({nomination.award_name}) already has {existing_assignments} judge(s) assigned. Skipping.'
                    )
                    continue
                
                if dry_run:
                    self.stdout.write(
                        f'Would auto-assign judges to nomination {nomination.id} ({nomination.award_name})'
                    )
                    success_count += 1
                else:
                    success = auto_assign_all_judges_to_approved_nomination(nomination)
                    if success:
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'Successfully auto-assigned judges to nomination {nomination.id} ({nomination.award_name})'
                            )
                        )
                        success_count += 1
                    else:
                        self.stdout.write(
                            self.style.ERROR(
                                f'Failed to auto-assign judges to nomination {nomination.id} ({nomination.award_name})'
                            )
                        )
                        error_count += 1
                        
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'Error processing nomination {nomination.id}: {str(e)}'
                    )
                )
                error_count += 1
        
        # Summary
        if dry_run:
            self.stdout.write(
                self.style.SUCCESS(
                    f'DRY RUN SUMMARY: Would process {success_count} nominations successfully.'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'SUMMARY: Successfully processed {success_count} nominations, {error_count} errors.'
                )
            ) 
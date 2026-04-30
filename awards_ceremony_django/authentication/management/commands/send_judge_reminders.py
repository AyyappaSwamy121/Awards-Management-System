from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth.models import User
from authentication.models import UserProfile
from nominations.models import Nomination, JuryScore
from authentication.judge_notifications import JudgeNotificationService
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Send reminder emails to judges for pending nominations'

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            type=str,
            choices=['reminder', 'deadline'],
            default='reminder',
            help='Type of reminder to send (reminder or deadline)'
        )
        parser.add_argument(
            '--days',
            type=int,
            default=3,
            help='Number of days to consider for overdue nominations (default: 3)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be sent without actually sending emails'
        )

    def handle(self, *args, **options):
        reminder_type = options['type']
        days_threshold = options['days']
        dry_run = options['dry_run']

        self.stdout.write(
            self.style.SUCCESS(f'Starting {reminder_type} reminder process...')
        )

        # Get all judges
        judges = User.objects.filter(profile__role='judge', is_active=True)
        
        total_emails = 0
        total_judges = 0

        for judge in judges:
            try:
                # Get assigned nominations for this judge
                assigned_nominations = Nomination.objects.filter(
                    assigned_judge=judge,
                    status='approved'
                )

                # Get nominations that haven't been scored by this judge
                pending_nominations = assigned_nominations.exclude(
                    jury_scores__jury_member=judge
                )

                if reminder_type == 'deadline':
                    # For deadline reminders, only include nominations older than threshold
                    cutoff_date = timezone.now() - timedelta(days=days_threshold)
                    pending_nominations = pending_nominations.filter(
                        submitted_at__lt=cutoff_date
                    )

                if pending_nominations.exists():
                    total_judges += 1
                    
                    if dry_run:
                        self.stdout.write(
                            f'[DRY RUN] Would send {reminder_type} reminder to {judge.email} '
                            f'for {pending_nominations.count()} nomination(s)'
                        )
                    else:
                        # Send the appropriate notification
                        if reminder_type == 'deadline':
                            success = JudgeNotificationService.send_deadline_reminder(
                                judge, list(pending_nominations)
                            )
                        else:
                            success = JudgeNotificationService.send_reminder_notification(
                                judge, list(pending_nominations)
                            )
                        
                        if success:
                            total_emails += 1
                            self.stdout.write(
                                self.style.SUCCESS(
                                    f'✓ Sent {reminder_type} reminder to {judge.email} '
                                    f'for {pending_nominations.count()} nomination(s)'
                                )
                            )
                        else:
                            self.stdout.write(
                                self.style.ERROR(
                                    f'✗ Failed to send {reminder_type} reminder to {judge.email}'
                                )
                            )

            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error processing judge {judge.email}: {str(e)}')
                )

        # Summary
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f'\n[DRY RUN SUMMARY] Would send {reminder_type} reminders to '
                    f'{total_judges} judges for pending nominations'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'\n✓ Successfully sent {reminder_type} reminders to '
                    f'{total_emails} out of {total_judges} judges'
                )
            )

        self.stdout.write(
            self.style.SUCCESS(f'{reminder_type.title()} reminder process completed!')
        ) 
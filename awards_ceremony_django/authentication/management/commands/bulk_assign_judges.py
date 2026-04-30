from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from django.db.models import Count, Q
from nominations.models import Nomination, JuryScore
from nominations.services import select_optimal_judges
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Bulk assign judges to nominations with various strategies'

    def add_arguments(self, parser):
        parser.add_argument(
            '--strategy',
            type=str,
            choices=['auto', 'round_robin', 'load_balanced', 'expertise_based'],
            default='auto',
            help='Strategy for assigning judges'
        )
        parser.add_argument(
            '--max-judges',
            type=int,
            default=5,
            help='Maximum number of judges per nomination (default: 5)'
        )
        parser.add_argument(
            '--min-judges',
            type=int,
            default=1,
            help='Minimum number of judges per nomination (default: 1)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be done without making changes'
        )
        parser.add_argument(
            '--category',
            type=str,
            help='Only process nominations from specific category'
        )
        parser.add_argument(
            '--ceremony',
            type=str,
            help='Only process nominations from specific ceremony'
        )

    def handle(self, *args, **options):
        strategy = options['strategy']
        max_judges = options['max_judges']
        min_judges = options['min_judges']
        dry_run = options['dry_run']
        
        # Get available judges
        judges = User.objects.filter(profile__role='judge', is_active=True)
        if not judges.exists():
            raise CommandError('No active judges found in the system')
        
        # Get nominations to process
        nominations = Nomination.objects.filter(
            status__in=['pending', 'approved']
        )
        
        if options['category']:
            nominations = nominations.filter(category__name__icontains=options['category'])
        
        if options['ceremony']:
            nominations = nominations.filter(ceremony__name__icontains=options['ceremony'])
        
        # Filter nominations that need more judges
        nominations_needing_judges = []
        for nomination in nominations:
            current_judge_count = nomination.jury_scores.count()
            if current_judge_count < max_judges:
                nominations_needing_judges.append(nomination)
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Found {len(nominations_needing_judges)} nominations needing judge assignments'
            )
        )
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('DRY RUN MODE - No changes will be made')
            )
        
        # Apply strategy
        if strategy == 'auto':
            self._auto_assign_strategy(nominations_needing_judges, judges, max_judges, min_judges, dry_run)
        elif strategy == 'round_robin':
            self._round_robin_strategy(nominations_needing_judges, judges, max_judges, min_judges, dry_run)
        elif strategy == 'load_balanced':
            self._load_balanced_strategy(nominations_needing_judges, judges, max_judges, min_judges, dry_run)
        elif strategy == 'expertise_based':
            self._expertise_based_strategy(nominations_needing_judges, judges, max_judges, min_judges, dry_run)
        
        self.stdout.write(
            self.style.SUCCESS('Bulk judge assignment completed successfully')
        )

    def _auto_assign_strategy(self, nominations, judges, max_judges, min_judges, dry_run):
        """Use the existing auto-assignment logic"""
        assigned_count = 0
        
        for nomination in nominations:
            current_judge_count = nomination.jury_scores.count()
            if current_judge_count >= max_judges:
                continue
            
            # Get available judges for this nomination
            available_judges = list(judges.exclude(
                jury_scores__nomination=nomination
            ))
            
            if not available_judges:
                continue
            
            # Use the existing service to select optimal judges
            selected_judges = select_optimal_judges(available_judges, nomination)
            
            # Limit to available slots
            available_slots = max_judges - current_judge_count
            selected_judges = selected_judges[:available_slots]
            
            if not dry_run:
                for judge in selected_judges:
                    JuryScore.objects.create(
                        nomination=nomination,
                        jury_member=judge,
                        criteria_scores={},
                        total_score=None,
                        is_final=False
                    )
                
                # Update assigned_judge if not set
                if not nomination.assigned_judge and selected_judges:
                    nomination.assigned_judge = selected_judges[0]
                    nomination.save()
            
            assigned_count += len(selected_judges)
            self.stdout.write(
                f'{"[DRY RUN] " if dry_run else ""}Assigned {len(selected_judges)} judges to nomination {nomination.id}'
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'{"[DRY RUN] " if dry_run else ""}Auto strategy: {assigned_count} total assignments made'
            )
        )

    def _round_robin_strategy(self, nominations, judges, max_judges, min_judges, dry_run):
        """Assign judges in round-robin fashion"""
        judge_list = list(judges)
        judge_index = 0
        assigned_count = 0
        
        for nomination in nominations:
            current_judge_count = nomination.jury_scores.count()
            if current_judge_count >= max_judges:
                continue
            
            available_slots = max_judges - current_judge_count
            judges_to_assign = []
            
            for _ in range(available_slots):
                # Find next available judge
                attempts = 0
                while attempts < len(judge_list):
                    judge = judge_list[judge_index]
                    judge_index = (judge_index + 1) % len(judge_list)
                    
                    # Check if judge is already assigned to this nomination
                    if not nomination.jury_scores.filter(jury_member=judge).exists():
                        judges_to_assign.append(judge)
                        break
                    
                    attempts += 1
                
                if attempts >= len(judge_list):
                    break  # No more available judges
            
            if not dry_run:
                for judge in judges_to_assign:
                    JuryScore.objects.create(
                        nomination=nomination,
                        jury_member=judge,
                        criteria_scores={},
                        total_score=None,
                        is_final=False
                    )
                
                if not nomination.assigned_judge and judges_to_assign:
                    nomination.assigned_judge = judges_to_assign[0]
                    nomination.save()
            
            assigned_count += len(judges_to_assign)
            self.stdout.write(
                f'{"[DRY RUN] " if dry_run else ""}Round-robin: Assigned {len(judges_to_assign)} judges to nomination {nomination.id}'
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'{"[DRY RUN] " if dry_run else ""}Round-robin strategy: {assigned_count} total assignments made'
            )
        )

    def _load_balanced_strategy(self, nominations, judges, max_judges, min_judges, dry_run):
        """Assign judges based on their current workload"""
        # Get current workload for each judge
        judge_workloads = {}
        for judge in judges:
            workload = judge.jury_scores.filter(is_final=False).count()
            judge_workloads[judge.id] = workload
        
        assigned_count = 0
        
        for nomination in nominations:
            current_judge_count = nomination.jury_scores.count()
            if current_judge_count >= max_judges:
                continue
            
            available_slots = max_judges - current_judge_count
            
            # Get available judges sorted by workload (ascending)
            available_judges = []
            for judge in judges:
                if not nomination.jury_scores.filter(jury_member=judge).exists():
                    available_judges.append((judge, judge_workloads.get(judge.id, 0)))
            
            available_judges.sort(key=lambda x: x[1])  # Sort by workload
            selected_judges = [judge for judge, _ in available_judges[:available_slots]]
            
            if not dry_run:
                for judge in selected_judges:
                    JuryScore.objects.create(
                        nomination=nomination,
                        jury_member=judge,
                        criteria_scores={},
                        total_score=None,
                        is_final=False
                    )
                    # Update workload
                    judge_workloads[judge.id] = judge_workloads.get(judge.id, 0) + 1
                
                if not nomination.assigned_judge and selected_judges:
                    nomination.assigned_judge = selected_judges[0]
                    nomination.save()
            
            assigned_count += len(selected_judges)
            self.stdout.write(
                f'{"[DRY RUN] " if dry_run else ""}Load-balanced: Assigned {len(selected_judges)} judges to nomination {nomination.id}'
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'{"[DRY RUN] " if dry_run else ""}Load-balanced strategy: {assigned_count} total assignments made'
            )
        )

    def _expertise_based_strategy(self, nominations, judges, max_judges, min_judges, dry_run):
        """Assign judges based on their expertise areas"""
        assigned_count = 0
        
        for nomination in nominations:
            current_judge_count = nomination.jury_scores.count()
            if current_judge_count >= max_judges:
                continue
            
            available_slots = max_judges - current_judge_count
            
            # Get judges with expertise in this category
            category_expertise_judges = []
            general_judges = []
            
            for judge in judges:
                if nomination.jury_scores.filter(jury_member=judge).exists():
                    continue
                
                # Check if judge has expertise in this category
                try:
                    judge_profile = judge.judge_profile
                    if nomination.category.id in judge_profile.expertise_areas:
                        category_expertise_judges.append(judge)
                    else:
                        general_judges.append(judge)
                except:
                    # If no judge profile, treat as general judge
                    general_judges.append(judge)
            
            # Prioritize category experts, then general judges
            selected_judges = category_expertise_judges[:available_slots]
            if len(selected_judges) < available_slots:
                remaining_slots = available_slots - len(selected_judges)
                selected_judges.extend(general_judges[:remaining_slots])
            
            if not dry_run:
                for judge in selected_judges:
                    JuryScore.objects.create(
                        nomination=nomination,
                        jury_member=judge,
                        criteria_scores={},
                        total_score=None,
                        is_final=False
                    )
                
                if not nomination.assigned_judge and selected_judges:
                    nomination.assigned_judge = selected_judges[0]
                    nomination.save()
            
            assigned_count += len(selected_judges)
            self.stdout.write(
                f'{"[DRY RUN] " if dry_run else ""}Expertise-based: Assigned {len(selected_judges)} judges to nomination {nomination.id}'
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'{"[DRY RUN] " if dry_run else ""}Expertise-based strategy: {assigned_count} total assignments made'
            )
        ) 
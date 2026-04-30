#!/usr/bin/env python
"""
Script to fix existing nominations that have JuryScore entries but don't have the assigned_judge field set.
"""

import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'awards_ceremony_django.settings')
django.setup()

from nominations.models import Nomination, JuryScore
from django.db.models import Count

def fix_assigned_judges():
    """Fix nominations that have JuryScore entries but don't have assigned_judge set."""
    print("🔍 Fixing assigned_judge field for existing nominations...")
    
    # Find nominations that have JuryScore entries but no assigned_judge
    nominations_with_scores = Nomination.objects.filter(
        jury_scores__isnull=False
    ).distinct()
    
    fixed_count = 0
    
    for nomination in nominations_with_scores:
        # Get the first judge assigned to this nomination
        first_jury_score = nomination.jury_scores.order_by('scored_at').first()
        
        if first_jury_score and nomination.assigned_judge != first_jury_score.jury_member:
            print(f"Fixing nomination {nomination.id}: {nomination.award_name}")
            print(f"  - Current assigned_judge: {nomination.assigned_judge}")
            print(f"  - Setting to: {first_jury_score.jury_member.username}")
            
            nomination.assigned_judge = first_jury_score.jury_member
            nomination.save()
            fixed_count += 1
    
    print(f"✅ Fixed {fixed_count} nominations")
    
    # Show statistics
    total_nominations = Nomination.objects.count()
    nominations_with_judges = Nomination.objects.filter(assigned_judge__isnull=False).count()
    nominations_with_scores = Nomination.objects.filter(jury_scores__isnull=False).distinct().count()
    
    print(f"\n📊 Statistics:")
    print(f"  - Total nominations: {total_nominations}")
    print(f"  - Nominations with assigned_judge: {nominations_with_judges}")
    print(f"  - Nominations with jury scores: {nominations_with_scores}")
    
    return fixed_count

if __name__ == '__main__':
    print("🚀 Starting assigned_judge field fix...\n")
    fix_assigned_judges()
    print("\n✅ Fix completed!") 
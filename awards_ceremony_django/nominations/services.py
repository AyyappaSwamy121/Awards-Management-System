from django.contrib.auth.models import User
from django.db.models import Q
from authentication.models import UserProfile
from .models import Nomination, JuryScore
import logging

logger = logging.getLogger(__name__)


def auto_assign_all_judges_to_approved_nomination(nomination):
    """
    Automatically assign ALL available judges to a nomination when both nomination and payment are approved.
    This function is called when both nomination status and payment status are approved.
    """
    try:
        # Verify that both nomination and payment are approved
        if nomination.status != 'approved':
            logger.warning(f"Nomination {nomination.id} is not approved (status: {nomination.status})")
            return False
        
        # Check payment status
        if hasattr(nomination, 'payment') and nomination.payment:
            payment_status = nomination.get_actual_payment_status()
            if payment_status != 'paid':
                logger.warning(f"Nomination {nomination.id} payment is not paid (status: {payment_status})")
                return False
        else:
            logger.warning(f"Nomination {nomination.id} has no associated payment")
            return False
        
        # Get all judges with role='judge'
        judges = User.objects.filter(
            profile__role='judge'
        ).select_related('profile', 'judge_profile')
        
        # Filter judges who have JudgeProfile and are available
        available_judges = [judge for judge in judges 
                           if hasattr(judge, 'judge_profile') and judge.judge_profile.is_available]
        
        if not available_judges:
            logger.warning(f"No available judges found for nomination {nomination.id}")
            return False
        
        # Get judges who haven't already scored this nomination
        existing_scores = JuryScore.objects.filter(nomination=nomination)
        assigned_judge_ids = existing_scores.values_list('jury_member_id', flat=True)
        
        # Filter out judges who have already been assigned
        unassigned_judges = [judge for judge in available_judges if judge.id not in assigned_judge_ids]
        
        if not unassigned_judges:
            logger.info(f"All available judges already assigned to nomination {nomination.id}")
            return True
        
        # Assign ALL unassigned judges to the nomination
        assignment_count = 0
        for judge in unassigned_judges:
            try:
                # Create jury score entry (this effectively assigns the judge)
                JuryScore.objects.create(
                    nomination=nomination,
                    jury_member=judge,
                    criteria_scores={},  # Empty initially
                    total_score=None,    # Not scored yet
                    is_final=False
                )
                
                # Update the assigned_judge field on the nomination (set to first assigned judge)
                if assignment_count == 0:
                    nomination.assigned_judge = judge
                    nomination.save()
                
                assignment_count += 1
                logger.info(f"Auto-assigned judge {judge.username} to approved nomination {nomination.id}")
                
            except Exception as e:
                logger.error(f"Failed to auto-assign judge {judge.username} to nomination {nomination.id}: {str(e)}")
        
        if assignment_count > 0:
            logger.info(f"Successfully auto-assigned {assignment_count} judges to approved nomination {nomination.id}")
            return True
        else:
            logger.error(f"Failed to auto-assign any judges to nomination {nomination.id}")
            return False
            
    except Exception as e:
        logger.error(f"Error in auto_assign_all_judges_to_approved_nomination for nomination {nomination.id}: {str(e)}")
        return False


def auto_assign_judges_to_nomination(nomination):
    """
    Automatically assign judges to a nomination when payment is completed.
    This function selects available judges based on expertise and workload.
    """
    try:
        # Get all judges with role='judge'
        judges = User.objects.filter(
            profile__role='judge'
        ).select_related('profile', 'judge_profile')
        
        # Filter judges who have JudgeProfile and are available
        available_judges = [judge for judge in judges 
                           if hasattr(judge, 'judge_profile') and judge.judge_profile.is_available]
        
        if not available_judges:
            logger.warning(f"No available judges found for nomination {nomination.id}")
            return False
        
        # Get judges who haven't already scored this nomination
        existing_scores = JuryScore.objects.filter(nomination=nomination)
        assigned_judge_ids = existing_scores.values_list('jury_member_id', flat=True)
        
        # Filter out judges who have already been assigned
        available_judges = [judge for judge in available_judges if judge.id not in assigned_judge_ids]
        
        if not available_judges:
            logger.warning(f"No unassigned judges available for nomination {nomination.id}")
            return False
        
        # Select judges based on criteria (expertise, workload, etc.)
        selected_judges = select_optimal_judges(available_judges, nomination)
        
        if not selected_judges:
            logger.warning(f"No suitable judges found for nomination {nomination.id}")
            return False
        
        # Assign judges to the nomination
        assignment_count = 0
        for judge in selected_judges:
            try:
                # Create jury score entry (this effectively assigns the judge)
                JuryScore.objects.create(
                    nomination=nomination,
                    jury_member=judge,
                    criteria_scores={},  # Empty initially
                    total_score=None,    # Not scored yet
                    is_final=False
                )
                
                # Update the assigned_judge field on the nomination (set to first assigned judge)
                if assignment_count == 0:
                    nomination.assigned_judge = judge
                    nomination.save()
                
                assignment_count += 1
                logger.info(f"Assigned judge {judge.username} to nomination {nomination.id}")
                
            except Exception as e:
                logger.error(f"Failed to assign judge {judge.username} to nomination {nomination.id}: {str(e)}")
        
        if assignment_count > 0:
            logger.info(f"Successfully assigned {assignment_count} judges to nomination {nomination.id}")
            return True
        else:
            logger.error(f"Failed to assign any judges to nomination {nomination.id}")
            return False
            
    except Exception as e:
        logger.error(f"Error in auto_assign_judges_to_nomination for nomination {nomination.id}: {str(e)}")
        return False


def select_optimal_judges(available_judges, nomination):
    """
    Select optimal judges for a nomination based on expertise, workload, and availability.
    """
    try:
        # Get judge profiles with their statistics
        judge_profiles = []
        for judge in available_judges:
            profile = judge.profile
            
            # Calculate workload (number of pending assignments)
            pending_assignments = JuryScore.objects.filter(
                jury_member=judge,
                is_final=False
            ).count()
            
            # Check if judge has expertise in this category (if expertise_areas is implemented)
            has_expertise = True  # Default to True if expertise system not implemented
            if hasattr(profile, 'expertise_areas') and profile.expertise_areas:
                # Check if judge has expertise in this category
                category_id = str(nomination.category.id)
                has_expertise = category_id in profile.expertise_areas
            
            judge_profiles.append({
                'judge': judge,
                'profile': profile,
                'pending_assignments': pending_assignments,
                'has_expertise': has_expertise,
                'total_reviews': getattr(profile, 'total_reviews_completed', 0),
                'average_score': getattr(profile, 'average_score_given', 0) or 0
            })
        
        # Sort judges by priority criteria
        # 1. Has expertise in the category
        # 2. Lower workload (fewer pending assignments)
        # 3. More experience (higher total reviews)
        # 4. Better consistency (higher average score)
        
        judge_profiles.sort(key=lambda x: (
            not x['has_expertise'],  # False first (has expertise)
            x['pending_assignments'],  # Lower first
            -x['total_reviews'],      # Higher first (negative for ascending)
            -x['average_score']       # Higher first (negative for ascending)
        ))
        
        # Select top 3 judges (or fewer if not enough available)
        max_judges = min(3, len(judge_profiles))
        selected_judges = [profile['judge'] for profile in judge_profiles[:max_judges]]
        
        return selected_judges
        
    except Exception as e:
        logger.error(f"Error in select_optimal_judges: {str(e)}")
        return []


def manual_assign_judge_to_nomination(nomination, judge, admin_user=None):
    """
    Manually assign a specific judge to a nomination (admin function).
    """
    try:
        # Check if judge is available
        if not hasattr(judge, 'profile') or judge.profile.role != 'judge':
            logger.error(f"User {judge.username} is not a judge")
            return False, "User is not a judge"
        
        # Check if judge has a JudgeProfile and is available
        if not hasattr(judge, 'judge_profile'):
            logger.error(f"Judge {judge.username} does not have a JudgeProfile")
            return False, "Judge profile not found"
        
        if not judge.judge_profile.is_available:
            logger.error(f"Judge {judge.username} is not available")
            return False, "Judge is not available"
        
        # Check if judge is already assigned
        existing_score = JuryScore.objects.filter(
            nomination=nomination,
            jury_member=judge
        ).first()
        
        if existing_score:
            logger.warning(f"Judge {judge.username} is already assigned to nomination {nomination.id}")
            return False, "Judge is already assigned"
        
        # Create jury score entry
        JuryScore.objects.create(
            nomination=nomination,
            jury_member=judge,
            criteria_scores={},
            total_score=None,
            is_final=False
        )
        
        # Update the assigned_judge field on the nomination
        nomination.assigned_judge = judge
        nomination.save()
        
        logger.info(f"Manually assigned judge {judge.username} to nomination {nomination.id} by {admin_user.username if admin_user else 'system'}")
        return True, "Judge assigned successfully"
        
    except Exception as e:
        logger.error(f"Error in manual_assign_judge_to_nomination: {str(e)}")
        return False, f"Error: {str(e)}"


def get_available_judges_for_nomination(nomination):
    """
    Get list of available judges for a specific nomination.
    """
    try:
        # Get all judges with role='judge'
        judges = User.objects.filter(
            profile__role='judge'
        ).select_related('profile', 'judge_profile')
        
        # Filter judges who have JudgeProfile and are available
        available_judges = [judge for judge in judges 
                           if hasattr(judge, 'judge_profile') and judge.judge_profile.is_available]
        
        # Get already assigned judges
        assigned_judges = JuryScore.objects.filter(
            nomination=nomination
        ).values_list('jury_member_id', flat=True)
        
        # Filter out already assigned judges
        available_judges = [judge for judge in available_judges if judge.id not in assigned_judges]
        
        # Add workload information
        judges_with_workload = []
        for judge in available_judges:
            pending_assignments = JuryScore.objects.filter(
                jury_member=judge,
                is_final=False
            ).count()
            
            judges_with_workload.append({
                'judge': judge,
                'pending_assignments': pending_assignments,
                'total_reviews': getattr(judge.judge_profile, 'total_reviews_completed', 0),
                'average_score': getattr(judge.judge_profile, 'average_score_given', 0) or 0
            })
        
        return judges_with_workload
        
    except Exception as e:
        logger.error(f"Error in get_available_judges_for_nomination: {str(e)}")
        return []


def remove_judge_assignment(nomination, judge, admin_user=None):
    """
    Remove a judge assignment from a nomination (admin function).
    """
    try:
        # Find the jury score entry
        jury_score = JuryScore.objects.filter(
            nomination=nomination,
            jury_member=judge
        ).first()
        
        if not jury_score:
            logger.warning(f"Judge {judge.username} is not assigned to nomination {nomination.id}")
            return False, "Judge is not assigned to this nomination"
        
        # Check if judge has already submitted a final score
        if jury_score.is_final:
            logger.warning(f"Cannot remove judge {judge.username} - final score already submitted")
            return False, "Cannot remove judge - final score already submitted"
        
        # Delete the jury score entry
        jury_score.delete()
        
        # Check if this was the last judge assigned
        remaining_judges = JuryScore.objects.filter(nomination=nomination).count()
        if remaining_judges == 0:
            # Clear the assigned_judge field if no judges are left
            nomination.assigned_judge = None
            nomination.save()
        
        logger.info(f"Removed judge {judge.username} from nomination {nomination.id} by {admin_user.username if admin_user else 'system'}")
        return True, "Judge assignment removed successfully"
        
    except Exception as e:
        logger.error(f"Error in remove_judge_assignment: {str(e)}")
        return False, f"Error: {str(e)}" 
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from .models import Nomination
from .services import auto_assign_all_judges_to_approved_nomination
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Nomination)
def handle_nomination_status_change(sender, instance, created, **kwargs):
    """
    Signal handler to automatically assign judges when nomination status changes to 'approved'
    and payment is also approved.
    """
    if not created:  # Only handle updates, not new creations
        try:
            # Check if nomination was just approved
            if instance.status == 'approved':
                logger.info(f"Nomination {instance.id} status changed to approved, checking for automatic judge assignment")
                
                # Check if payment is also approved/paid
                if hasattr(instance, 'payment') and instance.payment:
                    payment_status = instance.get_actual_payment_status()
                    if payment_status == 'paid':
                        logger.info(f"Nomination {instance.id} and payment are both approved, triggering automatic judge assignment")
                        
                        # Trigger automatic assignment of all judges
                        success = auto_assign_all_judges_to_approved_nomination(instance)
                        
                        if success:
                            logger.info(f"Successfully triggered automatic judge assignment for nomination {instance.id}")
                        else:
                            logger.warning(f"Failed to trigger automatic judge assignment for nomination {instance.id}")
                    else:
                        logger.info(f"Nomination {instance.id} approved but payment status is {payment_status}, skipping automatic judge assignment")
                else:
                    logger.info(f"Nomination {instance.id} approved but no payment found, skipping automatic judge assignment")
                    
        except Exception as e:
            logger.error(f"Error in handle_nomination_status_change for nomination {instance.id}: {str(e)}")


@receiver(post_save, sender='payments.Payment')
def handle_payment_status_change(sender, instance, created, **kwargs):
    """
    Signal handler to automatically assign judges when payment status changes to 'approved'/'completed'
    and nomination is also approved.
    """
    if not created:  # Only handle updates, not new creations
        try:
            # Only handle nomination payments
            if instance.payment_type == 'nomination' and instance.nomination:
                nomination = instance.nomination
                
                # Check if payment was just approved/completed
                if instance.status in ['approved', 'completed']:
                    logger.info(f"Payment {instance.id} status changed to {instance.status}, checking for automatic judge assignment")
                    
                    # Check if nomination is also approved
                    if nomination.status == 'approved':
                        logger.info(f"Payment {instance.id} and nomination {nomination.id} are both approved, triggering automatic judge assignment")
                        
                        # Trigger automatic assignment of all judges
                        success = auto_assign_all_judges_to_approved_nomination(nomination)
                        
                        if success:
                            logger.info(f"Successfully triggered automatic judge assignment for nomination {nomination.id} via payment approval")
                        else:
                            logger.warning(f"Failed to trigger automatic judge assignment for nomination {nomination.id} via payment approval")
                    else:
                        logger.info(f"Payment {instance.id} approved but nomination {nomination.id} status is {nomination.status}, skipping automatic judge assignment")
                        
        except Exception as e:
            logger.error(f"Error in handle_payment_status_change for payment {instance.id}: {str(e)}") 
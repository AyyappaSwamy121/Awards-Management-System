"""
Email utility functions for CSC India Awards platform.
Provides functions to send various types of emails using the new template system.
"""

import logging
from django.template.loader import render_to_string
from django.core.mail import EmailMessage
from django.conf import settings
from django.contrib.sites.shortcuts import get_current_site
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.auth.tokens import default_token_generator
from django.utils import timezone
from datetime import timedelta

logger = logging.getLogger(__name__)


def send_email_with_template(template_name, context, recipient_email, subject, attachments=None):
    """
    Send an email using a specific template.
    
    Args:
        template_name (str): Name of the template file (without .html extension)
        context (dict): Context data for template rendering
        recipient_email (str): Email address of the recipient
        subject (str): Email subject line
        attachments (list): Optional list of attachment tuples (filename, content, mimetype)
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        # Add common context variables
        context.update({
            'site_url': getattr(settings, 'SITE_URL', 'http://localhost:8000'),
            'recipient_email': recipient_email,
        })
        
        # Render the email template
        html_message = render_to_string(f'authentication/email/{template_name}.html', context)
        
        # Create and send the email
        email = EmailMessage(
            subject=subject,
            body=html_message,
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'CSC India Awards <awards@cscindia.org.in>'),
            to=[recipient_email]
        )
        email.content_subtype = "html"
        
        # Add attachments if provided
        if attachments:
            for filename, content, mimetype in attachments:
                email.attach(filename, content, mimetype)
        
        email.send()
        logger.info(f"Email sent successfully to {recipient_email} using template {template_name}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email to {recipient_email} using template {template_name}: {str(e)}")
        return False


def send_account_activation_email(user, request):
    """
    Send account activation email to new user.
    
    Args:
        user: User object
        request: HTTP request object
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        current_site = get_current_site(request)
        context = {
            'user': user,
            'domain': current_site.domain,
            'uid': urlsafe_base64_encode(force_bytes(user.pk)),
            'token': default_token_generator.make_token(user),
        }
        
        return send_email_with_template(
            'account_activation_new',
            context,
            user.email,
            'Complete Your Registration – Activate Your Account'
        )
    except Exception as e:
        logger.error(f"Failed to send activation email to {user.email}: {str(e)}")
        return False


def send_welcome_email(user):
    """
    Send welcome email to newly activated user.
    
    Args:
        user: User object
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        context = {
            'user': user,
        }
        
        return send_email_with_template(
            'welcome_email',
            context,
            user.email,
            'Welcome to CSC India Awards!'
        )
    except Exception as e:
        logger.error(f"Failed to send welcome email to {user.email}: {str(e)}")
        return False


def send_nomination_acknowledgment(nomination):
    """
    Send nomination acknowledgment email.
    
    Args:
        nomination: Nomination object
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        context = {
            'nomination': nomination,
        }
        
        return send_email_with_template(
            'nomination_acknowledgment',
            context,
            nomination.nominee.email,
            f'Nomination Submitted Successfully – Complete Payment to Proceed with Evaluation'
        )
    except Exception as e:
        logger.error(f"Failed to send nomination acknowledgment to {nomination.nominee.email}: {str(e)}")
        return False


def send_payment_confirmation(payment):
    """
    Send payment confirmation email.
    
    Args:
        payment: Payment object
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        context = {
            'payment': payment,
        }
        
        return send_email_with_template(
            'payment_confirmation',
            context,
            payment.user.email,
            f'Payment Confirmation - {payment.nomination.award_name}'
        )
    except Exception as e:
        logger.error(f"Failed to send payment confirmation to {payment.user.email}: {str(e)}")
        return False


def send_nomination_approval(nomination):
    """
    Send nomination approval email.
    
    Args:
        nomination: Nomination object
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        context = {
            'nomination': nomination,
        }
        
        return send_email_with_template(
            'nomination_approved',
            context,
            nomination.nominee.email,
            f'Congratulations! Your nomination for {nomination.award_name} has been approved'
        )
    except Exception as e:
        logger.error(f"Failed to send nomination approval to {nomination.nominee.email}: {str(e)}")
        return False


def send_nomination_rejection(nomination):
    """
    Send nomination rejection email.
    
    Args:
        nomination: Nomination object
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        context = {
            'nomination': nomination,
        }
        
        return send_email_with_template(
            'nomination_rejected',
            context,
            nomination.nominee.email,
            f'Application Status Update - {nomination.award_name}'
        )
    except Exception as e:
        logger.error(f"Failed to send nomination rejection to {nomination.nominee.email}: {str(e)}")
        return False


def send_support_ticket_created(ticket):
    """
    Send support ticket creation confirmation email.
    
    Args:
        ticket: SupportTicket object
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        context = {
            'ticket': ticket,
        }
        
        return send_email_with_template(
            'support_ticket_created',
            context,
            ticket.user.email,
            f'Support Ticket Created - #{ticket.id}'
        )
    except Exception as e:
        logger.error(f"Failed to send support ticket confirmation to {ticket.user.email}: {str(e)}")
        return False


def send_support_ticket_response(ticket, response):
    """
    Send support ticket response email.
    
    Args:
        ticket: SupportTicket object
        response: SupportTicketResponse object
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        context = {
            'ticket': ticket,
            'response': response,
        }
        
        return send_email_with_template(
            'support_ticket_response',
            context,
            ticket.user.email,
            f'Response to Support Ticket #{ticket.id}'
        )
    except Exception as e:
        logger.error(f"Failed to send support ticket response to {ticket.user.email}: {str(e)}")
        return False


def send_password_update_confirmation(user, password_change_time, ip_address=None, location=None):
    """
    Send password update confirmation email.
    
    Args:
        user: User object
        password_change_time: datetime when password was changed
        ip_address: IP address of the change (optional)
        location: Location of the change (optional)
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        context = {
            'user': user,
            'password_change_time': password_change_time,
            'ip_address': ip_address,
            'location': location,
        }
        
        return send_email_with_template(
            'password_update_confirmation',
            context,
            user.email,
            'Your Password Has Been Successfully Updated'
        )
    except Exception as e:
        logger.error(f"Failed to send password update confirmation to {user.email}: {str(e)}")
        return False


def send_user_activity_timeline(user, start_date=None, end_date=None):
    """
    Send user activity timeline email.
    
    Args:
        user: User object
        start_date: Start date for activity period (default: 30 days ago)
        end_date: End date for activity period (default: today)
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        # Set default dates if not provided
        if not end_date:
            end_date = timezone.now().date()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        # Get user activities and data
        from nominations.models import Nomination
        from payments.models import Payment
        from .models import SupportTicket
        
        # Get user nominations
        nominations = Nomination.objects.filter(
            nominee=user,
            submitted_at__date__range=[start_date, end_date]
        ).order_by('-submitted_at')
        
        # Get user payments
        payments = Payment.objects.filter(
            user=user,
            payment_date__date__range=[start_date, end_date]
        ).order_by('-payment_date')
        
        # Get support tickets
        support_tickets = SupportTicket.objects.filter(
            user=user,
            created_at__date__range=[start_date, end_date]
        ).order_by('-created_at')
        
        # Calculate statistics
        total_nominations = Nomination.objects.filter(nominee=user).count()
        active_nominations = Nomination.objects.filter(
            nominee=user, 
            status__in=['pending', 'approved']
        ).count()
        completed_payments = Payment.objects.filter(
            user=user, 
            status='completed'
        ).count()
        support_tickets_count = SupportTicket.objects.filter(user=user).count()
        
        # Create activity timeline
        activities = []
        
        # Add nomination activities
        for nomination in nominations:
            activities.append({
                'type': 'nomination_created',
                'timestamp': nomination.submitted_at,
                'title': f'Nomination submitted for {nomination.award_name}',
                'description': f'Application ID: #{nomination.id}'
            })
        
        # Add payment activities
        for payment in payments:
            activities.append({
                'type': 'payment_completed',
                'timestamp': payment.payment_date,
                'title': f'Payment completed for {payment.nomination.award_name}',
                'description': f'Amount: ₹{payment.amount}'
            })
        
        # Add support ticket activities
        for ticket in support_tickets:
            activities.append({
                'type': 'support_ticket',
                'timestamp': ticket.created_at,
                'title': f'Support ticket created: {ticket.subject}',
                'description': f'Ticket ID: #{ticket.id}'
            })
        
        # Sort activities by timestamp
        activities.sort(key=lambda x: x['timestamp'], reverse=True)
        
        context = {
            'user': user,
            'start_date': start_date,
            'end_date': end_date,
            'total_nominations': total_nominations,
            'active_nominations': active_nominations,
            'completed_payments': completed_payments,
            'support_tickets': support_tickets_count,
            'activities': activities[:10],  # Limit to 10 most recent
            'nominations': nominations[:5],  # Limit to 5 most recent
            'payments': payments[:5],  # Limit to 5 most recent
        }
        
        return send_email_with_template(
            'user_activity_timeline',
            context,
            user.email,
            f'Your CSC India Awards Activity Summary - {start_date.strftime("%B %Y")}'
        )
    except Exception as e:
        logger.error(f"Failed to send activity timeline to {user.email}: {str(e)}")
        return False


def send_bulk_emails(template_name, context_list, subject_template):
    """
    Send bulk emails to multiple recipients.
    
    Args:
        template_name (str): Name of the template to use
        context_list (list): List of context dictionaries for each recipient
        subject_template (str): Subject template with {placeholder} for formatting
    
    Returns:
        dict: Dictionary with success and failure counts
    """
    success_count = 0
    failure_count = 0
    
    for context in context_list:
        recipient_email = context.get('recipient_email')
        if not recipient_email:
            failure_count += 1
            continue
            
        # Generate subject from template
        subject = subject_template.format(**context)
        
        if send_email_with_template(template_name, context, recipient_email, subject):
            success_count += 1
        else:
            failure_count += 1
    
    logger.info(f"Bulk email completed: {success_count} successful, {failure_count} failed")
    return {
        'success_count': success_count,
        'failure_count': failure_count,
        'total_count': success_count + failure_count
    }


def send_nomination_approval_email(nomination):
    """
    Send nomination approval email to the nominee.
    
    Args:
        nomination: Nomination object that was approved
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        # Prepare context data for the email template
        context = {
            'award_name': nomination.get_award_name_display() if nomination.award_name else nomination.category.name,
            'nominee_prefix': nomination.nominee_prefix or '',
            'nominee_full_name': nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username,
            'nominee_designation': nomination.nominee_designation or 'Not specified',
            'proposer_name': nomination.proposer_full_name or nomination.nominator.get_full_name() or nomination.nominator.username,
            'nomination_id': nomination.id,
            'ceremony_name': nomination.ceremony.name,
            'category_name': nomination.category.name,
            'approval_date': nomination.reviewed_at or timezone.now(),
        }
        
        # Get nominee email
        recipient_email = nomination.nominee_email or nomination.nominee.email
        
        # Email subject
        subject = f"🎉 Nomination Accepted – {context['award_name']}"
        
        # Send the email using the template
        success = send_email_with_template(
            template_name='nomination_approved',
            context=context,
            recipient_email=recipient_email,
            subject=subject
        )
        
        if success:
            logger.info(f"Nomination approval email sent successfully to {recipient_email} for nomination {nomination.id}")
        else:
            logger.error(f"Failed to send nomination approval email to {recipient_email} for nomination {nomination.id}")
        
        return success
        
    except Exception as e:
        logger.error(f"Error sending nomination approval email for nomination {nomination.id}: {str(e)}")
        return False


def send_payment_link_notification_email(nomination, payment_url, due_date):
    """
    Send payment link notification email to the nominee after nomination submission.
    Args:
        nomination: Nomination object
        payment_url: Secure payment link (string)
        due_date: Last date for payment (string, formatted DD/MM/YYYY)
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        context = {
            'award_name': nomination.get_award_name_display() if hasattr(nomination, 'get_award_name_display') and nomination.award_name else nomination.category.name,
            'nominee_prefix': getattr(nomination, 'nominee_prefix', ''),
            'nominee_full_name': getattr(nomination, 'nominee_full_name', nomination.nominee.get_full_name() if hasattr(nomination.nominee, 'get_full_name') else nomination.nominee.username),
            'nominee_designation': getattr(nomination, 'nominee_designation', 'Not specified'),
            'proposer_name': getattr(nomination, 'proposer_full_name', nomination.nominator.get_full_name() if hasattr(nomination, 'nominator') and nomination.nominator else ''),
            'application_id': nomination.id,
            'amount': getattr(nomination, 'fee_amount', ''),
            'payment_url': payment_url,
            'due_date': due_date,
        }
        recipient_email = getattr(nomination, 'nominee_email', nomination.nominee.email)
        subject = f"Complete Your Nomination – Payment Required for {context['award_name']}"
        return send_email_with_template(
            template_name='payment_link_notification',
            context=context,
            recipient_email=recipient_email,
            subject=subject
        )
    except Exception as e:
        logger.error(f"Failed to send payment link notification email: {str(e)}")
        return False


# Email template testing function
def test_email_template(template_name, test_context=None):
    """
    Test an email template by rendering it with sample data.
    
    Args:
        template_name (str): Name of the template to test
        test_context (dict): Optional test context data
    
    Returns:
        str: Rendered HTML content
    """
    if test_context is None:
        test_context = {
            'recipient_email': 'test@example.com',
            'site_url': 'http://localhost:8000',
        }
    
    try:
        html_content = render_to_string(f'authentication/email/{template_name}.html', test_context)
        return html_content
    except Exception as e:
        logger.error(f"Failed to test template {template_name}: {str(e)}")
        return f"Error rendering template: {str(e)}" 
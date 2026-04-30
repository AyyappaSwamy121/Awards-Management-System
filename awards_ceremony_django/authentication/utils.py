import os
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from .models import EmailTemplate
import logging

logger = logging.getLogger(__name__)

def send_email_with_template(template_type, recipient_email, context_data, attachments=None):
    """
    Send an email using a template from the database.
    
    Args:
        template_type (str): Type of email template to use
        recipient_email (str): Email address of the recipient
        context_data (dict): Context data for template rendering
        attachments (list): List of attachment tuples (filename, content, mimetype)
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        # Get the email template
        template = EmailTemplate.objects.filter(
            template_type=template_type,
            is_active=True
        ).first()
        
        if not template:
            logger.error(f"Email template not found for type: {template_type}")
            return False
        
        # Render the email content
        subject = template.subject
        body = template.body
        
        # Replace template variables with context data
        for key, value in context_data.items():
            placeholder = f"{{{{{key}}}}}"
            subject = subject.replace(placeholder, str(value))
            body = body.replace(placeholder, str(value))
        
        # Create and send the email
        email = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient_email]
        )
        
        # Add attachments if provided
        if attachments:
            for filename, content, mimetype in attachments:
                email.attach(filename, content, mimetype)
        
        email.send()
        logger.info(f"Email sent successfully to {recipient_email} using template {template_type}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email to {recipient_email}: {str(e)}")
        return False

def send_form_submission_confirmation(user_email, form_data, form_type="nomination"):
    """
    Send confirmation email after successful form submission.
    
    Args:
        user_email (str): Email address of the user
        form_data (dict): Data submitted in the form
        form_type (str): Type of form submitted (e.g., 'nomination', 'registration')
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    context_data = {
        'user_email': user_email,
        'submission_date': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
        'form_type': form_type,
        'form_data': form_data,
        'support_email': settings.DEFAULT_FROM_EMAIL,
    }
    
    return send_email_with_template('form_submission', user_email, context_data)

def send_payment_confirmation(user_email, payment_data, invoice_pdf=None):
    """
    Send payment confirmation email with invoice attachment.
    
    Args:
        user_email (str): Email address of the user
        payment_data (dict): Payment information
        invoice_pdf (bytes): PDF content of the invoice
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    context_data = {
        'user_email': user_email,
        'payment_amount': payment_data.get('amount', ''),
        'payment_method': payment_data.get('payment_method', ''),
        'transaction_id': payment_data.get('transaction_id', ''),
        'payment_date': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
        'service_name': payment_data.get('service_name', 'Awards Ceremony'),
        'support_email': settings.DEFAULT_FROM_EMAIL,
    }
    
    attachments = []
    if invoice_pdf:
        attachments.append(('invoice.pdf', invoice_pdf, 'application/pdf'))
    
    return send_email_with_template('payment_confirmation', user_email, context_data, attachments)

def send_invoice_email(user_email, invoice_data, invoice_pdf):
    """
    Send invoice email with PDF attachment.
    
    Args:
        user_email (str): Email address of the user
        invoice_data (dict): Invoice information
        invoice_pdf (bytes): PDF content of the invoice
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    context_data = {
        'user_email': user_email,
        'invoice_number': invoice_data.get('invoice_number', ''),
        'invoice_amount': invoice_data.get('amount', ''),
        'invoice_date': timezone.now().strftime('%Y-%m-%d'),
        'due_date': invoice_data.get('due_date', ''),
        'service_name': invoice_data.get('service_name', 'Awards Ceremony'),
        'support_email': settings.DEFAULT_FROM_EMAIL,
    }
    
    attachments = [('invoice.pdf', invoice_pdf, 'application/pdf')]
    
    return send_email_with_template('invoice', user_email, context_data, attachments)

def create_default_email_templates():
    """
    Create default email templates if they don't exist.
    """
    templates_data = [
        {
            'name': 'Form Submission Confirmation',
            'template_type': 'form_submission',
            'subject': 'Form Submission Confirmation - {{service_name}}',
            'body': '''
Dear {{user_email}},

Thank you for submitting your {{form_type}} form. We have successfully received your submission.

Submission Details:
- Submission Date: {{submission_date}}
- Form Type: {{form_type}}

We will review your submission and get back to you within 3-5 business days.

If you have any questions, please contact us at {{support_email}}.

Best regards,
{{service_name}} Team
            ''',
            'variables': {'user_email', 'submission_date', 'form_type', 'support_email', 'service_name'}
        },
        {
            'name': 'Payment Confirmation',
            'template_type': 'payment_confirmation',
            'subject': 'Payment Confirmation - {{service_name}}',
            'body': '''
Dear {{user_email}},

Thank you for your payment. Your transaction has been completed successfully.

Payment Details:
- Amount: {{payment_amount}}
- Payment Method: {{payment_method}}
- Transaction ID: {{transaction_id}}
- Payment Date: {{payment_date}}

Your invoice is attached to this email for your records.

If you have any questions about this payment, please contact us at {{support_email}}.

Best regards,
{{service_name}} Team
            ''',
            'variables': {'user_email', 'payment_amount', 'payment_method', 'transaction_id', 'payment_date', 'support_email', 'service_name'}
        },
        {
            'name': 'Invoice',
            'template_type': 'invoice',
            'subject': 'Invoice #{{invoice_number}} - {{service_name}}',
            'body': '''
Dear {{user_email}},

Please find attached your invoice for the services provided.

Invoice Details:
- Invoice Number: {{invoice_number}}
- Amount: {{invoice_amount}}
- Invoice Date: {{invoice_date}}
- Due Date: {{due_date}}

Please review the attached invoice and contact us if you have any questions at {{support_email}}.

Best regards,
{{service_name}} Team
            ''',
            'variables': {'user_email', 'invoice_number', 'invoice_amount', 'invoice_date', 'due_date', 'support_email', 'service_name'}
        }
    ]
    
    for template_data in templates_data:
        EmailTemplate.objects.get_or_create(
            template_type=template_data['template_type'],
            defaults={
                'name': template_data['name'],
                'subject': template_data['subject'],
                'body': template_data['body'],
                'variables': template_data['variables'],
                'is_active': True
            }
        ) 
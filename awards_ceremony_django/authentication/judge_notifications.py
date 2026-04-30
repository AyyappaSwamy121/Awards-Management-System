from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from .models import EmailTemplate, SystemSetting
from nominations.models import Nomination, JuryScore
import logging

logger = logging.getLogger(__name__)

class JudgeNotificationService:
    """Service for sending notifications to judges."""
    
    @staticmethod
    def send_assignment_notification(judge, nomination):
        """Send notification when a judge is assigned a nomination."""
        try:
            # Get or create email template
            template, created = EmailTemplate.objects.get_or_create(
                template_type='judge_assignment',
                defaults={
                    'name': 'Judge Assignment Notification',
                    'subject': 'New Nomination Assignment - {{ nomination.award_name }}',
                    'body': '''
Dear {{ judge.get_full_name }},

You have been assigned a new nomination to review:

**Nomination Details:**
- Award: {{ nomination.award_name }}
- Category: {{ nomination.category.name }}
- Ceremony: {{ nomination.ceremony.name }}
- Nominee: {{ nomination.nominee_full_name }}
- Submitted: {{ nomination.submitted_at|date:"M d, Y" }}

**Next Steps:**
1. Log into your judge dashboard
2. Review the nomination details and supporting documents
3. Submit your score and feedback
4. Finalize your decision

**Deadline:** Please complete your review within 7 days of assignment.

If you have any questions or need assistance, please contact the admin team.

Best regards,
Awards Ceremony Team
                    ''',
                    'variables': {
                        'judge': 'Judge object',
                        'nomination': 'Nomination object',
                        'nomination.award_name': 'Award name',
                        'nomination.category.name': 'Category name',
                        'nomination.ceremony.name': 'Ceremony name',
                        'nomination.nominee_full_name': 'Nominee full name',
                        'nomination.submitted_at': 'Submission date'
                    }
                }
            )
            
            # Prepare context
            context = {
                'judge': judge,
                'nomination': nomination,
                'dashboard_url': f"{settings.SITE_URL}/authentication/judge/dashboard/",
                'nomination_url': f"{settings.SITE_URL}/authentication/judge/nomination/{nomination.id}/"
            }
            
            # Render email content
            subject = template.subject.replace('{{ nomination.award_name }}', nomination.award_name or 'Award')
            body = render_to_string('authentication/email/judge_assignment.html', context)
            
            # Send email
            email = EmailMessage(
                subject=subject,
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[judge.email]
            )
            email.content_subtype = "html"
            email.send()
            
            logger.info(f"Assignment notification sent to judge {judge.email} for nomination {nomination.id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send assignment notification: {str(e)}")
            return False
    
    @staticmethod
    def send_score_submitted_notification(judge, nomination, score):
        """Send notification when a judge submits a score."""
        try:
            template, created = EmailTemplate.objects.get_or_create(
                template_type='judge_score_submitted',
                defaults={
                    'name': 'Judge Score Submitted',
                    'subject': 'Score Submitted - {{ nomination.award_name }}',
                    'body': '''
Dear {{ judge.get_full_name }},

Your score has been successfully submitted for the nomination:

**Nomination Details:**
- Award: {{ nomination.award_name }}
- Nominee: {{ nomination.nominee_full_name }}
- Score: {{ score.total_score }}/10
- Status: {{ score.is_final|yesno:"Finalized,Draft" }}

**Score Breakdown:**
{% for criteria, value in score.criteria_scores.items %}
- {{ criteria|title }}: {{ value }}/10
{% endfor %}

{% if score.comments %}
**Your Comments:**
{{ score.comments }}
{% endif %}

{% if not score.is_final %}
**Note:** This is a draft score. You can still edit it before finalizing.
{% endif %}

Thank you for your contribution to the awards process.

Best regards,
Awards Ceremony Team
                    ''',
                    'variables': {
                        'judge': 'Judge object',
                        'nomination': 'Nomination object',
                        'score': 'JuryScore object'
                    }
                }
            )
            
            context = {
                'judge': judge,
                'nomination': nomination,
                'score': score,
                'dashboard_url': f"{settings.SITE_URL}/authentication/judge/dashboard/"
            }
            
            subject = template.subject.replace('{{ nomination.award_name }}', nomination.award_name or 'Award')
            body = render_to_string('authentication/email/judge_score_submitted.html', context)
            
            email = EmailMessage(
                subject=subject,
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[judge.email]
            )
            email.content_subtype = "html"
            email.send()
            
            logger.info(f"Score submitted notification sent to judge {judge.email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send score submitted notification: {str(e)}")
            return False
    
    @staticmethod
    def send_score_finalized_notification(judge, nomination, score):
        """Send notification when a judge finalizes a score."""
        try:
            template, created = EmailTemplate.objects.get_or_create(
                template_type='judge_score_finalized',
                defaults={
                    'name': 'Judge Score Finalized',
                    'subject': 'Score Finalized - {{ nomination.award_name }}',
                    'body': '''
Dear {{ judge.get_full_name }},

Your score has been finalized for the nomination:

**Nomination Details:**
- Award: {{ nomination.award_name }}
- Nominee: {{ nomination.nominee_full_name }}
- Final Score: {{ score.total_score }}/10
- Finalized: {{ score.signed_at|date:"M d, Y H:i" }}

**Final Score Breakdown:**
{% for criteria, value in score.criteria_scores.items %}
- {{ criteria|title }}: {{ value }}/10
{% endfor %}

{% if score.comments %}
**Your Final Comments:**
{{ score.comments }}
{% endif %}

**Important:** This score is now final and cannot be changed.

Thank you for completing your review. Your contribution helps maintain the integrity of our awards process.

Best regards,
Awards Ceremony Team
                    ''',
                    'variables': {
                        'judge': 'Judge object',
                        'nomination': 'Nomination object',
                        'score': 'JuryScore object'
                    }
                }
            )
            
            context = {
                'judge': judge,
                'nomination': nomination,
                'score': score,
                'dashboard_url': f"{settings.SITE_URL}/authentication/judge/dashboard/"
            }
            
            subject = template.subject.replace('{{ nomination.award_name }}', nomination.award_name or 'Award')
            body = render_to_string('authentication/email/judge_score_finalized.html', context)
            
            email = EmailMessage(
                subject=subject,
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[judge.email]
            )
            email.content_subtype = "html"
            email.send()
            
            logger.info(f"Score finalized notification sent to judge {judge.email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send score finalized notification: {str(e)}")
            return False
    
    @staticmethod
    def send_reminder_notification(judge, pending_nominations):
        """Send reminder notification for pending nominations."""
        try:
            template, created = EmailTemplate.objects.get_or_create(
                template_type='judge_reminder',
                defaults={
                    'name': 'Judge Review Reminder',
                    'subject': 'Reminder: {{ pending_count }} Pending Nominations',
                    'body': '''
Dear {{ judge.get_full_name }},

This is a friendly reminder that you have {{ pending_count }} nomination(s) pending review:

**Pending Nominations:**
{% for nomination in pending_nominations %}
- {{ nomination.award_name }} - {{ nomination.nominee_full_name }} (Submitted: {{ nomination.submitted_at|date:"M d, Y" }})
{% endfor %}

**Action Required:**
Please log into your judge dashboard and complete your reviews as soon as possible.

**Dashboard:** {{ dashboard_url }}

If you have any questions or need assistance, please contact the admin team.

Thank you for your continued contribution to our awards process.

Best regards,
Awards Ceremony Team
                    ''',
                    'variables': {
                        'judge': 'Judge object',
                        'pending_nominations': 'List of pending nominations',
                        'pending_count': 'Number of pending nominations'
                    }
                }
            )
            
            context = {
                'judge': judge,
                'pending_nominations': pending_nominations,
                'pending_count': len(pending_nominations),
                'dashboard_url': f"{settings.SITE_URL}/authentication/judge/dashboard/"
            }
            
            subject = template.subject.replace('{{ pending_count }}', str(len(pending_nominations)))
            body = render_to_string('authentication/email/judge_reminder.html', context)
            
            email = EmailMessage(
                subject=subject,
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[judge.email]
            )
            email.content_subtype = "html"
            email.send()
            
            logger.info(f"Reminder notification sent to judge {judge.email} for {len(pending_nominations)} pending nominations")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send reminder notification: {str(e)}")
            return False
    
    @staticmethod
    def send_deadline_reminder(judge, overdue_nominations):
        """Send deadline reminder for overdue nominations."""
        try:
            template, created = EmailTemplate.objects.get_or_create(
                template_type='judge_reminder',
                defaults={
                    'name': 'Judge Deadline Reminder',
                    'subject': 'URGENT: {{ overdue_count }} Overdue Nominations',
                    'body': '''
Dear {{ judge.get_full_name }},

**URGENT REMINDER:** You have {{ overdue_count }} nomination(s) that are overdue for review:

**Overdue Nominations:**
{% for nomination in overdue_nominations %}
- {{ nomination.award_name }} - {{ nomination.nominee_full_name }} (Submitted: {{ nomination.submitted_at|date:"M d, Y" }})
{% endfor %}

**Action Required Immediately:**
Please complete these reviews as soon as possible to avoid delays in the awards process.

**Dashboard:** {{ dashboard_url }}

If you are unable to complete these reviews, please contact the admin team immediately.

Thank you for your attention to this matter.

Best regards,
Awards Ceremony Team
                    ''',
                    'variables': {
                        'judge': 'Judge object',
                        'overdue_nominations': 'List of overdue nominations',
                        'overdue_count': 'Number of overdue nominations'
                    }
                }
            )
            
            context = {
                'judge': judge,
                'overdue_nominations': overdue_nominations,
                'overdue_count': len(overdue_nominations),
                'dashboard_url': f"{settings.SITE_URL}/authentication/judge/dashboard/"
            }
            
            subject = template.subject.replace('{{ overdue_count }}', str(len(overdue_nominations)))
            body = render_to_string('authentication/email/judge_deadline_reminder.html', context)
            
            email = EmailMessage(
                subject=subject,
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[judge.email]
            )
            email.content_subtype = "html"
            email.send()
            
            logger.info(f"Deadline reminder sent to judge {judge.email} for {len(overdue_nominations)} overdue nominations")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send deadline reminder: {str(e)}")
            return False
    
    @staticmethod
    def send_welcome_notification(judge):
        """Send welcome notification to new judges."""
        try:
            template, created = EmailTemplate.objects.get_or_create(
                template_type='welcome',
                defaults={
                    'name': 'Judge Welcome Email',
                    'subject': 'Welcome to the Awards Ceremony Judging Panel',
                    'body': '''
Dear {{ judge.get_full_name }},

Welcome to the Awards Ceremony Judging Panel! We're excited to have you join our distinguished panel of judges.

**Getting Started:**
1. Log into your judge dashboard: {{ dashboard_url }}
2. Complete your judge profile and preferences
3. Review the judging guidelines and criteria
4. Start reviewing assigned nominations

**Important Information:**
- You will receive notifications when nominations are assigned to you
- Please complete reviews within 7 days of assignment
- Maintain confidentiality of nomination details
- Score based on merit and achievements

**Support:**
If you have any questions or need assistance, please contact the admin team.

Thank you for contributing to our awards process.

Best regards,
Awards Ceremony Team
                    ''',
                    'variables': {
                        'judge': 'Judge object',
                        'dashboard_url': 'Judge dashboard URL'
                    }
                }
            )
            
            context = {
                'judge': judge,
                'dashboard_url': f"{settings.SITE_URL}/authentication/judge/dashboard/"
            }
            
            body = render_to_string('authentication/email/judge_welcome.html', context)
            
            email = EmailMessage(
                subject=template.subject,
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[judge.email]
            )
            email.content_subtype = "html"
            email.send()
            
            logger.info(f"Welcome notification sent to new judge {judge.email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send welcome notification: {str(e)}")
            return False 
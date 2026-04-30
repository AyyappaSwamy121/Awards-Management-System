from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import FileExtensionValidator
import uuid

class UserProfile(models.Model):
    USER_ROLES = [
        ('regular_user', 'Regular User'),
        ('moderator', 'Moderator'),
        ('admin', 'Administrator'),
        ('judge', 'Judge'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=USER_ROLES, default='regular_user')
    organization = models.CharField(max_length=100, blank=True, null=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username}'s Profile ({self.get_role_display()})"
    
    @property
    def is_admin(self):
        return self.role == 'admin'
    
    @property
    def is_moderator(self):
        return self.role in ['moderator', 'admin']
    
    @property
    def is_judge(self):
        return self.role == 'judge'

class UserTask(models.Model):
    TASK_TYPES = [
        ('profile_complete', 'Complete Profile'),
        ('nomination_submitted', 'Submit Nomination'),
        ('documents_uploaded', 'Upload Documents'),
        ('payment_completed', 'Complete Payment'),
        ('email_verified', 'Verify Email'),
        ('first_login', 'First Login'),
        ('profile_picture', 'Add Profile Picture'),
        ('organization_info', 'Add Organization Info'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('skipped', 'Skipped'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    task_type = models.CharField(max_length=50, choices=TASK_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    completed_at = models.DateTimeField(blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'task_type']
        verbose_name = 'User Task'
        verbose_name_plural = 'User Tasks'
    
    def __str__(self):
        return f"{self.user.username} - {self.get_task_type_display()}"
    
    @property
    def is_completed(self):
        return self.status == 'completed'
    
    @property
    def progress_percentage(self):
        if self.status == 'completed':
            return 100
        elif self.status == 'in_progress':
            return 50
        elif self.status == 'skipped':
            return 0
        else:
            return 0

# Enhanced Admin Panel Models

class AuditLog(models.Model):
    """Track all system activities for audit purposes."""
    ACTION_TYPES = [
        ('login', 'User Login'),
        ('logout', 'User Logout'),
        ('create', 'Create'),
        ('update', 'Update'),
        ('delete', 'Delete'),
        ('approve', 'Approve'),
        ('reject', 'Reject'),
        ('export', 'Export'),
        ('import', 'Import'),
        ('impersonate', 'Impersonate'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=20, choices=ACTION_TYPES)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=100, blank=True, null=True)
    object_repr = models.CharField(max_length=200, blank=True, null=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)
    details = models.JSONField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'
    
    def __str__(self):
        return f"{self.user.username if self.user else 'System'} - {self.action} - {self.timestamp}"

class SystemNotification(models.Model):
    """System-wide notifications and announcements."""
    NOTIFICATION_TYPES = [
        ('announcement', 'Announcement'),
        ('reminder', 'Reminder'),
        ('deadline', 'Deadline'),
        ('maintenance', 'Maintenance'),
        ('update', 'Update'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    target_roles = models.JSONField(default=list, blank=True)  # List of roles to target
    target_users = models.ManyToManyField(User, blank=True)  # Specific users to target
    is_active = models.BooleanField(default=True)
    scheduled_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField(blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_notifications')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'System Notification'
        verbose_name_plural = 'System Notifications'
    
    def __str__(self):
        return f"{self.title} - {self.get_notification_type_display()}"

class EmailTemplate(models.Model):
    """Email templates for system communications."""
    TEMPLATE_TYPES = [
        ('welcome', 'Welcome Email'),
        ('confirmation', 'Account Confirmation'),
        ('password_reset', 'Password Reset'),
        ('nomination_submitted', 'Nomination Submitted'),
        ('nomination_approved', 'Nomination Approved'),
        ('nomination_rejected', 'Nomination Rejected'),
        ('reminder', 'Deadline Reminder'),
        ('ceremony_invitation', 'Ceremony Invitation'),
        ('payment_confirmation', 'Payment Confirmation'),
        ('form_submission', 'Form Submission Confirmation'),
        ('invoice', 'Invoice'),
        ('judge_assignment', 'Judge Assignment Notification'),
        ('judge_score_submitted', 'Judge Score Submitted'),
        ('judge_score_finalized', 'Judge Score Finalized'),
        ('judge_reminder', 'Judge Review Reminder'),
        ('custom', 'Custom Template'),
    ]
    
    name = models.CharField(max_length=100)
    template_type = models.CharField(max_length=30, choices=TEMPLATE_TYPES)
    subject = models.CharField(max_length=200)
    body = models.TextField()
    is_active = models.BooleanField(default=True)
    variables = models.JSONField(default=dict, blank=True)  # Available template variables
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Email Template'
        verbose_name_plural = 'Email Templates'
    
    def __str__(self):
        return f"{self.name} - {self.get_template_type_display()}"

class SystemSetting(models.Model):
    """System-wide configuration settings."""
    SETTING_TYPES = [
        ('boolean', 'Boolean'),
        ('string', 'String'),
        ('integer', 'Integer'),
        ('float', 'Float'),
        ('json', 'JSON'),
        ('file', 'File'),
    ]
    
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()
    setting_type = models.CharField(max_length=10, choices=SETTING_TYPES, default='string')
    description = models.TextField(blank=True)
    is_public = models.BooleanField(default=False)  # Whether non-admin users can view
    category = models.CharField(max_length=50, default='general')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['category', 'key']
        verbose_name = 'System Setting'
        verbose_name_plural = 'System Settings'
    
    def __str__(self):
        return f"{self.key} - {self.category}"

class BackupRecord(models.Model):
    """Track system backups."""
    BACKUP_TYPES = [
        ('manual', 'Manual'),
        ('scheduled', 'Scheduled'),
        ('auto', 'Automatic'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    backup_type = models.CharField(max_length=20, choices=BACKUP_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    file_path = models.CharField(max_length=500, blank=True, null=True)
    file_size = models.BigIntegerField(blank=True, null=True)  # Size in bytes
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    error_message = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-started_at']
        verbose_name = 'Backup Record'
        verbose_name_plural = 'Backup Records'
    
    def __str__(self):
        return f"{self.get_backup_type_display()} Backup - {self.started_at}"

class UserSession(models.Model):
    """Track user sessions for security and analytics."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    session_key = models.CharField(max_length=40, unique=True)
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    is_impersonated = models.BooleanField(default=False)
    impersonated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='impersonated_sessions')
    login_time = models.DateTimeField(auto_now_add=True)
    last_activity = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-login_time']
        verbose_name = 'User Session'
        verbose_name_plural = 'User Sessions'
    
    def __str__(self):
        return f"{self.user.username} - {self.login_time}"

class FileUpload(models.Model):
    """Model for file uploads with metadata."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='file_uploads')
    file = models.FileField(upload_to='uploads/')
    filename = models.CharField(max_length=255)
    file_type = models.CharField(max_length=50)
    file_size = models.IntegerField()  # Size in bytes
    uploaded_at = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.filename} - {self.user.username}"

class NominationNotification(models.Model):
    """Model for nomination status notifications and updates."""
    NOTIFICATION_TYPES = [
        ('status_update', 'Status Update'),
        ('feedback_received', 'Feedback Received'),
        ('document_request', 'Document Request'),
        ('reminder', 'Reminder'),
        ('decision', 'Final Decision'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='nomination_notifications')
    nomination = models.ForeignKey('nominations.Nomination', on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.notification_type} - {self.user.username} - {self.created_at.strftime('%Y-%m-%d')}"
    
    def mark_as_read(self):
        """Mark notification as read."""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save()

# Signals to automatically create UserProfile and UserTask instances
def create_user_profile(sender, instance, created, **kwargs):
    """Create UserProfile when a new User is created."""
    if created:
        # Check if UserProfile already exists to avoid duplicate creation
        UserProfile.objects.get_or_create(user=instance)
    else:
        # For existing users, ensure they have a profile
        UserProfile.objects.get_or_create(user=instance)

def create_default_tasks(sender, instance, created, **kwargs):
    """Create default tasks when a new User is created."""
    if created:
        task_types = [choice[0] for choice in UserTask.TASK_TYPES]
        for task_type in task_types:
            # Set email_verified and first_login as completed by default
            status = 'completed' if task_type in ['email_verified', 'first_login'] else 'pending'
            UserTask.objects.create(
                user=instance,
                task_type=task_type,
                status=status
            )

# Connect signals
from django.db.models.signals import post_save
post_save.connect(create_user_profile, sender=User)
post_save.connect(create_default_tasks, sender=User)


class SupportTicket(models.Model):
    """Model for support tickets and inquiries."""
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('normal', 'Normal'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    
    STATUS_CHOICES = [
        ('new', 'New'),
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('waiting_for_user', 'Waiting for User'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    ]
    
    ISSUE_TYPE_CHOICES = [
        ('payment_failure', 'Payment Failure'),
        ('duplicate_payment', 'Duplicate Payment'),
        ('receipt_missing', 'Receipt Missing'),
        ('refund_request', 'Refund Request'),
        ('technical_issue', 'Technical Issue'),
        ('nomination_issue', 'Nomination Issue'),
        ('document_upload', 'Document Upload Issue'),
        ('certificate_issue', 'Certificate Issue'),
        ('other', 'Other'),
    ]
    
    # Ticket identification
    ticket_id = models.CharField(max_length=20, unique=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='support_tickets')
    
    # Contact information
    full_name = models.CharField(max_length=100, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    
    # Issue details
    issue_type = models.CharField(max_length=30, choices=ISSUE_TYPE_CHOICES, default='other')
    subject = models.CharField(max_length=200)
    message = models.TextField()
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='normal')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    
    # Related objects
    payment = models.ForeignKey('payments.Payment', on_delete=models.SET_NULL, null=True, blank=True, related_name='support_tickets')
    nomination = models.ForeignKey('nominations.Nomination', on_delete=models.SET_NULL, null=True, blank=True, related_name='support_tickets')
    
    # Assignment and tracking
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tickets')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Additional metadata
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True)
    is_spam = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Ticket #{self.ticket_id} - {self.subject}"
    
    def save(self, *args, **kwargs):
        if not self.ticket_id:
            # Generate ticket ID: SUP-YYYYMMDD-XXXX
            from datetime import datetime
            today = datetime.now().strftime('%Y%m%d')
            last_ticket = SupportTicket.objects.filter(
                ticket_id__startswith=f'SUP-{today}'
            ).order_by('-ticket_id').first()
            
            if last_ticket:
                last_number = int(last_ticket.ticket_id.split('-')[-1])
                new_number = last_number + 1
            else:
                new_number = 1
            
            self.ticket_id = f'SUP-{today}-{new_number:04d}'
        
        super().save(*args, **kwargs)
    
    def get_priority_color(self):
        """Get Bootstrap color class for priority."""
        colors = {
            'low': 'secondary',
            'normal': 'primary',
            'high': 'warning',
            'urgent': 'danger',
        }
        return colors.get(self.priority, 'primary')
    
    def get_status_color(self):
        """Get Bootstrap color class for status."""
        colors = {
            'new': 'info',
            'open': 'primary',
            'in_progress': 'warning',
            'waiting_for_user': 'info',
            'resolved': 'success',
            'closed': 'secondary',
        }
        return colors.get(self.status, 'primary')
    
    def get_issue_type_icon(self):
        """Get FontAwesome icon for issue type."""
        icons = {
            'payment_failure': 'fa-credit-card',
            'duplicate_payment': 'fa-copy',
            'receipt_missing': 'fa-file-invoice',
            'refund_request': 'fa-undo',
            'technical_issue': 'fa-cog',
            'nomination_issue': 'fa-trophy',
            'document_upload': 'fa-upload',
            'certificate_issue': 'fa-certificate',
            'other': 'fa-question-circle',
        }
        return icons.get(self.issue_type, 'fa-question-circle')
    
    def mark_as_resolved(self):
        """Mark ticket as resolved."""
        self.status = 'resolved'
        self.resolved_at = timezone.now()
        self.save()
    
    def assign_to(self, user):
        """Assign ticket to a user."""
        self.assigned_to = user
        self.status = 'in_progress'
        self.save()
    
    def get_response_time(self):
        """Get time since ticket was created."""
        from datetime import datetime
        return datetime.now() - self.created_at.replace(tzinfo=None)
    
    def is_overdue(self):
        """Check if ticket is overdue based on priority."""
        response_time = self.get_response_time()
        if self.priority == 'urgent' and response_time.days > 1:
            return True
        elif self.priority == 'high' and response_time.days > 3:
            return True
        elif self.priority == 'normal' and response_time.days > 7:
            return True
        elif self.priority == 'low' and response_time.days > 14:
            return True
        return False


class SupportTicketAttachment(models.Model):
    """Model for support ticket file attachments."""
    
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='support_attachments/')
    original_filename = models.CharField(max_length=255)
    file_size = models.IntegerField()  # Size in bytes
    file_type = models.CharField(max_length=50)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.original_filename} - {self.ticket.ticket_id}"
    
    def get_file_size_display(self):
        """Get human-readable file size."""
        if self.file_size < 1024:
            return f"{self.file_size} B"
        elif self.file_size < 1024 * 1024:
            return f"{self.file_size / 1024:.1f} KB"
        else:
            return f"{self.file_size / (1024 * 1024):.1f} MB"
    
    def get_file_icon(self):
        """Get FontAwesome icon based on file type."""
        icons = {
            'pdf': 'fa-file-pdf',
            'doc': 'fa-file-word',
            'docx': 'fa-file-word',
            'jpg': 'fa-file-image',
            'jpeg': 'fa-file-image',
            'png': 'fa-file-image',
            'txt': 'fa-file-text',
        }
        return icons.get(self.file_type.lower(), 'fa-file')


class SupportTicketResponse(models.Model):
    """Model for support ticket responses and follow-ups."""
    
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='responses')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='support_responses')
    message = models.TextField()
    is_internal = models.BooleanField(default=False, help_text='Internal note not visible to user')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"Response to {self.ticket.ticket_id} by {self.author.username}"

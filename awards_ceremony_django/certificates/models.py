from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from nominations.models import Nomination
import uuid
import qrcode
from io import BytesIO
import base64


class CertificateTemplate(models.Model):
    """Model for certificate templates"""
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    template_html = models.TextField()  # HTML template with placeholders
    template_css = models.TextField(blank=True)  # CSS styles
    template_variables = models.JSONField(default=list)  # List of available variables
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_templates')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def get_variables(self):
        """Get template variables as list"""
        return self.template_variables if self.template_variables else []
    
    def add_variable(self, variable_name, description=""):
        """Add a template variable"""
        if not self.template_variables:
            self.template_variables = []
        
        # Check if variable already exists
        for var in self.template_variables:
            if var.get('name') == variable_name:
                return
        
        self.template_variables.append({
            'name': variable_name,
            'description': description
        })
        self.save()
    
    def render_template(self, context_data):
        """Render template with context data"""
        html = self.template_html
        css = self.template_css
        
        # Replace placeholders with actual data
        for key, value in context_data.items():
            placeholder = f"{{{{{key}}}}}"
            html = html.replace(placeholder, str(value))
        
        return f"<style>{css}</style>{html}"


class Certificate(models.Model):
    """Model for generated certificates"""
    
    nomination = models.OneToOneField(Nomination, on_delete=models.CASCADE, related_name='certificate')
    certificate_id = models.CharField(max_length=100, unique=True, db_index=True)
    template = models.ForeignKey(CertificateTemplate, on_delete=models.SET_NULL, null=True)
    
    # Certificate content
    recipient_name = models.CharField(max_length=200)
    award_title = models.CharField(max_length=300)
    ceremony_name = models.CharField(max_length=200)
    ceremony_date = models.DateField()
    
    # Generated files
    pdf_file = models.FileField(upload_to='certificates/pdf/', blank=True)
    thumbnail = models.ImageField(upload_to='certificates/thumbnails/', blank=True)
    
    # QR code for verification
    qr_code_data = models.TextField(blank=True)  # Base64 encoded QR code image
    verification_url = models.URLField(blank=True)
    
    # Status
    is_verified = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Certificate {self.certificate_id} - {self.recipient_name}"
    
    def save(self, *args, **kwargs):
        if not self.certificate_id:
            self.certificate_id = self.generate_certificate_id()
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_certificate_id():
        """Generate unique certificate ID"""
        return f"CERT-{uuid.uuid4().hex[:12].upper()}"
    
    def generate_qr_code(self, base_url=""):
        """Generate QR code for certificate verification"""
        if not self.verification_url and base_url:
            self.verification_url = f"{base_url}/verify/{self.certificate_id}"
        
        # Create QR code
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(self.verification_url)
        qr.make(fit=True)
        
        # Create QR code image
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to base64
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        self.qr_code_data = f"data:image/png;base64,{img_str}"
        self.save()
        
        return self.qr_code_data
    
    def get_verification_details(self):
        """Get certificate verification details"""
        return {
            'is_valid': self.is_verified,
            'certificate_id': self.certificate_id,
            'recipient_name': self.recipient_name,
            'award_title': self.award_title,
            'ceremony_name': self.ceremony_name,
            'ceremony_date': self.ceremony_date.isoformat() if self.ceremony_date else None,
            'issued_date': self.created_at.date().isoformat(),
            'verification_url': self.verification_url,
        }
    
    def get_context_data(self):
        """Get context data for template rendering"""
        return {
            'recipient_name': self.recipient_name,
            'award_title': self.award_title,
            'ceremony_name': self.ceremony_name,
            'ceremony_date': self.ceremony_date.strftime('%B %d, %Y') if self.ceremony_date else '',
            'certificate_id': self.certificate_id,
            'issue_date': self.created_at.strftime('%B %d, %Y'),
            'qr_code': self.qr_code_data,
            'verification_url': self.verification_url,
            'company_name': self.nomination.company_name if self.nomination else '',
            'category_name': self.nomination.category.name if self.nomination else '',
            'description': self.nomination.description if self.nomination else '',
        }


class EmailTemplate(models.Model):
    """Model for email templates"""
    
    TEMPLATE_TYPES = [
        ('nomination_received', 'Nomination Received'),
        ('nomination_approved', 'Nomination Approved'),
        ('nomination_rejected', 'Nomination Rejected'),
        ('payment_received', 'Payment Received'),
        ('certificate_ready', 'Certificate Ready'),
        ('winner_announcement', 'Winner Announcement'),
        ('ceremony_reminder', 'Ceremony Reminder'),
    ]
    
    name = models.CharField(max_length=200)
    template_type = models.CharField(max_length=50, choices=TEMPLATE_TYPES)
    subject = models.CharField(max_length=300)
    html_content = models.TextField()
    text_content = models.TextField(blank=True)
    template_variables = models.JSONField(default=list)
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['template_type', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.get_template_type_display()})"
    
    def get_variables(self):
        """Get template variables as list"""
        return self.template_variables if self.template_variables else []
    
    def render_content(self, context_data, content_type='html'):
        """Render template content with context data"""
        content = self.html_content if content_type == 'html' else self.text_content
        subject = self.subject
        
        # Replace placeholders with actual data
        for key, value in context_data.items():
            placeholder = f"{{{{{key}}}}}"
            content = content.replace(placeholder, str(value))
            subject = subject.replace(placeholder, str(value))
        
        return {
            'subject': subject,
            'content': content
        }


class CertificateGeneration(models.Model):
    """Model to track certificate generation jobs"""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    ceremony = models.ForeignKey('ceremonies.Ceremony', on_delete=models.CASCADE)
    template = models.ForeignKey(CertificateTemplate, on_delete=models.CASCADE)
    initiated_by = models.ForeignKey(User, on_delete=models.CASCADE)
    
    # Job details
    total_certificates = models.PositiveIntegerField(default=0)
    completed_certificates = models.PositiveIntegerField(default=0)
    failed_certificates = models.PositiveIntegerField(default=0)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    error_message = models.TextField(blank=True)
    
    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        return f"Certificate Generation for {self.ceremony.name}"
    
    def get_progress_percentage(self):
        """Get generation progress as percentage"""
        if self.total_certificates == 0:
            return 0
        return (self.completed_certificates / self.total_certificates) * 100
    
    def mark_completed(self):
        """Mark generation job as completed"""
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()
    
    def mark_failed(self, error_message=""):
        """Mark generation job as failed"""
        self.status = 'failed'
        self.error_message = error_message
        self.completed_at = timezone.now()
        self.save()


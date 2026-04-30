from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from .models import Payment, Refund, PaymentAuditTrail
from authentication.models import SupportTicket
import re
from django.conf import settings


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ['payment_method']
        widgets = {
            'payment_method': forms.RadioSelect(attrs={'class': 'form-check-input'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['payment_method'].choices = [
            ('upi', 'UPI (PhonePe, Google Pay, Paytm, etc.)'),
            ('stripe', 'Credit/Debit Card (Stripe)'),
            ('paypal', 'PayPal'),
        ]


class UPIPaymentForm(forms.ModelForm):
    """Enhanced form for UPI payment submission with smart features"""
    
    upi_transaction_id = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter UPI transaction ID (e.g., T2508041810070002767025)',
            'pattern': r'^[A-Za-z0-9]{8,50}$',
            'title': 'Transaction ID should be 8-50 characters long',
            'data-toggle': 'tooltip',
            'data-placement': 'top'
        }),
        help_text='Enter the transaction ID from your UPI payment app'
    )
    
    payment_screenshot = forms.ImageField(
        required=True,
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*,.pdf',
            'id': 'payment_screenshot',
            'data-preview': 'true'
        }),
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png', 'pdf'],
                message='Please upload only JPG, PNG, or PDF files.'
            )
        ],
        help_text='Upload screenshot or PDF of your payment confirmation (max 5MB)'
    )
    
    # Smart Features - New Fields
    # reCAPTCHA removed for simplicity
    
    confirm_submission = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
            'id': 'confirm_submission'
        }),
        help_text='I confirm that the payment details are correct and the screenshot is authentic'
    )
    
    class Meta:
        model = Payment
        fields = ['upi_transaction_id', 'payment_screenshot']
    
    def __init__(self, *args, **kwargs):
        self.payment = kwargs.pop('payment', None)
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
        
        # If editing existing payment, make fields optional
        if self.payment and self.payment.status == 'pending':
            self.fields['payment_screenshot'].required = False
            self.fields['upi_transaction_id'].help_text += ' (Leave unchanged if not updating)'
    
    def clean_upi_transaction_id(self):
        transaction_id = self.cleaned_data['upi_transaction_id'].strip()
        
        # Basic format validation
        if not re.match(r'^[A-Za-z0-9]{8,50}$', transaction_id):
            raise ValidationError('Transaction ID should be 8-50 characters long and contain only letters and numbers.')
        
        # Check for duplicate transaction ID (exclude current payment if editing)
        existing_payment = Payment.objects.filter(upi_transaction_id=transaction_id)
        if self.payment:
            existing_payment = existing_payment.exclude(pk=self.payment.pk)
        
        if existing_payment.exists():
            existing = existing_payment.first()
            
            # Log the duplicate attempt for security monitoring
            self.log_duplicate_attempt(transaction_id, existing)
            
            # Send immediate email notification about duplicate attempt
            if self.request and self.request.user:
                self.send_duplicate_notification_email(transaction_id, existing)
            
            # Raise validation error with detailed information
            raise ValidationError(
                f'⚠️ Duplicate Transaction ID Detected\n\n'
                f'This Transaction ID ({transaction_id}) has already been used for a payment submission and is currently under review.\n\n'
                f'Existing Payment Details:\n'
                f'• Payment ID: {existing.id}\n'
                f'• User: {existing.user.get_full_name() or existing.user.username}\n'
                f'• Status: {existing.get_status_display()}\n'
                f'• Date: {existing.created_at.strftime("%Y-%m-%d %H:%M:%S")}\n\n'
                f'You cannot resubmit the same ID again. If you believe this is an error, please contact our support team.\n\n'
                f'🔔 An alert has been sent to your registered email.'
            )
        
        return transaction_id
    
    def log_duplicate_attempt(self, transaction_id, existing_payment):
        """Log duplicate transaction ID attempt for security monitoring"""
        try:
            from django.utils import timezone
            
            # Log to audit trail if this is for an existing payment
            if self.payment and self.payment.pk:
                PaymentAuditTrail.log_action(
                    payment=self.payment,
                    action='duplicate_transaction_attempt',
                    performed_by=self.request.user if self.request else None,
                    ip_address=self.get_client_ip() if self.request else None,
                    user_agent=self.request.META.get('HTTP_USER_AGENT', '') if self.request else None,
                    notes=f'Duplicate transaction ID attempt: {transaction_id} (existing payment: {existing_payment.id})'
                )
            
            # Log to system log
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(
                f"Duplicate transaction ID attempt detected - "
                f"User: {self.request.user.username if self.request else 'Unknown'} ({self.request.user.email if self.request else 'Unknown'}), "
                f"IP: {self.get_client_ip() if self.request else 'Unknown'}, "
                f"Transaction ID: {transaction_id}, "
                f"Existing Payment: {existing_payment.id} by {existing_payment.user.username}"
            )
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to log duplicate attempt: {e}")
    
    def send_duplicate_notification_email(self, transaction_id, existing_payment):
        """Send immediate email notification about duplicate transaction ID attempt"""
        try:
            from django.core.mail import EmailMessage
            from django.template.loader import render_to_string
            from django.utils import timezone
            from django.conf import settings
            
            context = {
                'user': self.request.user,
                'transaction_id': transaction_id,
                'existing_payment': existing_payment,
                'attempt_time': timezone.now(),
                'ip_address': self.get_client_ip(),
            }
            
            html_content = render_to_string('authentication/email/duplicate_transaction_notification.html', context)
            text_content = render_to_string('authentication/email/duplicate_transaction_notification.txt', context)
            
            email = EmailMessage(
                subject=f'Acknowledgment of Award Application – {existing_payment.get_category_name() or "Award Category"} - Duplicate Transaction ID Detected',
                body=html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[self.request.user.email]
            )
            email.content_subtype = "html"
            email.send()
            
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Duplicate transaction notification email sent to {self.request.user.email} for transaction ID {transaction_id}")
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to send duplicate transaction notification email: {e}")
    
    def clean_payment_screenshot(self):
        screenshot = self.cleaned_data.get('payment_screenshot')
        
        # If editing and no new screenshot provided, return existing one
        if self.payment and self.payment.status == 'pending' and not screenshot:
            return self.payment.payment_screenshot
        
        if not screenshot:
            raise ValidationError('Payment screenshot is required.')
        
        # Check file size (5MB limit)
        if screenshot.size > 5 * 1024 * 1024:
            raise ValidationError('File size must be less than 5MB.')
        
        return screenshot
    
    def clean_confirm_submission(self):
        confirmed = self.cleaned_data.get('confirm_submission')
        if not confirmed:
            raise ValidationError('You must confirm that the payment details are correct.')
        return confirmed
    
    def clean(self):
        cleaned_data = super().clean()
        
        # reCAPTCHA validation removed for simplicity
        
        return cleaned_data
    
    def save(self, commit=True):
        payment = super().save(commit=False)
        
        # Track changes for audit trail
        if self.payment and self.payment.pk:
            old_transaction_id = self.payment.upi_transaction_id
            old_screenshot = self.payment.payment_screenshot
            
            # Log changes
            if old_transaction_id != payment.upi_transaction_id:
                PaymentAuditTrail.log_action(
                    payment=self.payment,
                    action='transaction_id_updated',
                    performed_by=self.request.user if self.request else None,
                    ip_address=self.get_client_ip() if self.request else None,
                    user_agent=self.request.META.get('HTTP_USER_AGENT', '') if self.request else None,
                    details={
                        'old_transaction_id': old_transaction_id,
                        'new_transaction_id': payment.upi_transaction_id
                    }
                )
            
            if old_screenshot != payment.payment_screenshot:
                PaymentAuditTrail.log_action(
                    payment=self.payment,
                    action='screenshot_uploaded',
                    performed_by=self.request.user if self.request else None,
                    ip_address=self.get_client_ip() if self.request else None,
                    user_agent=self.request.META.get('HTTP_USER_AGENT', '') if self.request else None,
                    notes='Payment screenshot updated'
                )
        
        if commit:
            payment.save()
        return payment
    
    def get_client_ip(self):
        """Get client IP address from request"""
        if not self.request:
            return None
        
        x_forwarded_for = self.request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = self.request.META.get('REMOTE_ADDR')
        return ip


class UPIPaymentEditForm(UPIPaymentForm):
    """Form specifically for editing pending UPI payments"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Make fields optional for editing
        self.fields['payment_screenshot'].required = False
        self.fields['upi_transaction_id'].required = False
        
        # Add help text for editing
        self.fields['upi_transaction_id'].help_text = 'Leave unchanged if not updating the transaction ID'
        self.fields['payment_screenshot'].help_text = 'Leave unchanged if not updating the screenshot'
    
    def clean(self):
        cleaned_data = super().clean()
        
        # At least one field must be updated
        transaction_id = cleaned_data.get('upi_transaction_id')
        screenshot = cleaned_data.get('payment_screenshot')
        
        if not transaction_id and not screenshot:
            raise ValidationError('Please update at least one field (transaction ID or screenshot).')
        
        return cleaned_data


class RefundRequestForm(forms.ModelForm):
    class Meta:
        model = Refund
        fields = ['reason']
        widgets = {
            'reason': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Please explain why you are requesting a refund...'
            }),
        }
    
    def clean_reason(self):
        reason = self.cleaned_data['reason']
        if len(reason) < 10:
            raise ValidationError('Refund reason must be at least 10 characters long.')
        return reason


class PaymentFilterForm(forms.Form):
    status = forms.ChoiceField(
        choices=[('', 'All Statuses')] + Payment.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    payment_method = forms.ChoiceField(
        choices=[('', 'All Methods')] + Payment.PAYMENT_METHOD_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    payment_type = forms.ChoiceField(
        choices=[('', 'All Types')] + Payment.PAYMENT_TYPE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by transaction ID, user...'
        })
    )


class SupportTicketForm(forms.ModelForm):
    """Enhanced support ticket form with all required fields."""
    
    # Additional fields for better user experience
    phone_number = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+91 98765 43210',
            'pattern': r'^[\+]?[0-9\s\-\(\)]{10,15}$'
        }),
        help_text='Optional: Include your phone number for faster resolution'
    )
    
    # File upload for evidence - using multiple file fields for better compatibility
    evidence_file_1 = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf,.jpg,.jpeg,.png,.doc,.docx,.txt'
        }),
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'txt'],
                message='Please upload only PDF, image, or document files.'
            )
        ],
        help_text='Upload supporting document 1 (max 5MB)'
    )
    
    evidence_file_2 = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf,.jpg,.jpeg,.png,.doc,.docx,.txt'
        }),
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'txt'],
                message='Please upload only PDF, image, or document files.'
            )
        ],
        help_text='Upload supporting document 2 (max 5MB)'
    )
    
    evidence_file_3 = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf,.jpg,.jpeg,.png,.doc,.docx,.txt'
        }),
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'txt'],
                message='Please upload only PDF, image, or document files.'
            )
        ],
        help_text='Upload supporting document 3 (max 5MB)'
    )
    
    evidence_file_4 = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf,.jpg,.jpeg,.png,.doc,.docx,.txt'
        }),
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'txt'],
                message='Please upload only PDF, image, or document files.'
            )
        ],
        help_text='Upload supporting document 4 (max 5MB)'
    )
    
    evidence_file_5 = forms.FileField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf,.jpg,.jpeg,.png,.doc,.docx,.txt'
        }),
        validators=[
            FileExtensionValidator(
                allowed_extensions=['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'txt'],
                message='Please upload only PDF, image, or document files.'
            )
        ],
        help_text='Upload supporting document 5 (max 5MB)'
    )
    
    # reCAPTCHA field removed for simplicity
    
    class Meta:
        model = SupportTicket
        fields = ['issue_type', 'subject', 'message', 'priority', 'phone_number', 'full_name', 'email']
        widgets = {
            'issue_type': forms.Select(attrs={
                'class': 'form-control',
                'id': 'issue_type'
            }),
            'subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Brief description of your issue',
                'maxlength': 200
            }),
            'message': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 6,
                'placeholder': 'Please provide detailed information about your issue...',
                'maxlength': 2000
            }),
            'priority': forms.RadioSelect(attrs={
                'class': 'form-check-input'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        self.payment = kwargs.pop('payment', None)
        super().__init__(*args, **kwargs)
        
        # Set initial values if user is provided
        if self.user:
            self.fields['full_name'] = forms.CharField(
                initial=self.user.get_full_name(),
                required=False,
                widget=forms.TextInput(attrs={
                    'class': 'form-control',
                    'readonly': True
                })
            )
            self.fields['email'] = forms.EmailField(
                initial=self.user.email,
                required=False,
                widget=forms.EmailInput(attrs={
                    'class': 'form-control',
                    'readonly': True
                })
            )
        
        # Customize priority choices
        self.fields['priority'].choices = [
            ('low', 'Low - General inquiry (24-48 hours)'),
            ('normal', 'Normal - Technical issue (12-24 hours)'),
            ('high', 'High - Urgent matter (2-6 hours)'),
            ('urgent', 'Urgent - Critical issue (1-2 hours)'),
        ]
        
        # Add help text for issue types
        issue_help = {
            'payment_failure': 'Payment was declined or failed to process',
            'duplicate_payment': 'Payment was charged multiple times',
            'receipt_missing': 'Payment receipt or invoice not received',
            'refund_request': 'Request for payment refund',
            'technical_issue': 'Website or system problems',
            'nomination_issue': 'Problems with nomination submission or status',
            'document_upload': 'Issues uploading supporting documents',
            'certificate_issue': 'Certificate generation or verification problems',
            'other': 'Any other issue not listed above',
        }
        
        for value, help_text in issue_help.items():
            self.fields['issue_type'].choices = [
                (choice[0], f"{choice[1]} - {help_text}")
                for choice in self.fields['issue_type'].choices
            ]
    
    def clean_message(self):
        message = self.cleaned_data['message']
        if len(message.strip()) < 20:
            raise ValidationError('Message must be at least 20 characters long.')
        return message
    
    def clean_subject(self):
        subject = self.cleaned_data['subject']
        if len(subject.strip()) < 5:
            raise ValidationError('Subject must be at least 5 characters long.')
        return subject
    
    def clean_phone_number(self):
        phone = self.cleaned_data.get('phone_number', '').strip()
        if phone:
            # Basic phone number validation
            import re
            phone_pattern = r'^[\+]?[0-9\s\-\(\)]{10,15}$'
            if not re.match(phone_pattern, phone):
                raise ValidationError('Please enter a valid phone number.')
        return phone
    
    def clean(self):
        cleaned_data = super().clean()
        
        # Collect all uploaded files
        files = []
        for i in range(1, 6):
            field_name = f'evidence_file_{i}'
            if field_name in self.files:
                files.append(self.files[field_name])
        
        # Validate file count
        if len(files) > 5:
            raise ValidationError('You can upload a maximum of 5 files.')
        
        # Validate total size
        total_size = sum(f.size for f in files)
        if total_size > 25 * 1024 * 1024:  # 25MB total
            raise ValidationError('Total file size must be less than 25MB.')
        
        # Validate each file individually
        for file in files:
            if file.size > 5 * 1024 * 1024:  # 5MB per file
                raise ValidationError(f'File {file.name} is too large. Maximum size is 5MB per file.')
        
        cleaned_data['evidence_files'] = files
        return cleaned_data


class SupportTicketFilterForm(forms.Form):
    """Form for filtering support tickets in admin dashboard."""
    
    status = forms.ChoiceField(
        choices=[('', 'All Statuses')] + SupportTicket.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    priority = forms.ChoiceField(
        choices=[('', 'All Priorities')] + SupportTicket.PRIORITY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    issue_type = forms.ChoiceField(
        choices=[('', 'All Issue Types')] + SupportTicket.ISSUE_TYPE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    assigned_to = forms.ModelChoiceField(
        queryset=None,
        required=False,
        empty_label="All Assignees",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by ticket ID, subject, user...'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from django.contrib.auth.models import User
        self.fields['assigned_to'].queryset = User.objects.filter(is_staff=True)


class UPIPaymentFilterForm(forms.Form):
    """Form for filtering UPI payments in admin dashboard."""
    
    status = forms.ChoiceField(
        choices=[
            ('', 'All Statuses'),
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    payment_type = forms.ChoiceField(
        choices=[('', 'All Types')] + Payment.PAYMENT_TYPE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by transaction ID, user, email...'
        })
    )


class PaymentApprovalFilterForm(forms.Form):
    """Comprehensive filter form for payment approval interface."""
    
    status = forms.ChoiceField(
        choices=[
            ('', 'All Statuses'),
            ('pending', 'Pending Review'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
            ('cancelled', 'Cancelled'),
        ],
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control',
            'placeholder': 'Filter by status'
        })
    )
    
    payment_method = forms.ChoiceField(
        choices=[
            ('', 'All Payment Methods'),
            ('upi', 'UPI'),
            ('stripe', 'Stripe'),
            ('paypal', 'PayPal'),
            ('bank_transfer', 'Bank Transfer'),
            ('cash', 'Cash'),
        ],
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control',
            'placeholder': 'Filter by payment method'
        })
    )
    
    payment_type = forms.ChoiceField(
        choices=[
            ('', 'All Payment Types'),
            ('nomination', 'Nomination Fee'),
            ('ticket', 'Ticket Purchase'),
            ('sponsorship', 'Sponsorship'),
        ],
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control',
            'placeholder': 'Filter by payment type'
        })
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'placeholder': 'From date'
        })
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'placeholder': 'To date'
        })
    )
    
    amount_min = forms.DecimalField(
        required=False,
        min_value=0,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Min amount',
            'step': '0.01'
        })
    )
    
    amount_max = forms.DecimalField(
        required=False,
        min_value=0,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Max amount',
            'step': '0.01'
        })
    )
    
    search = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by transaction ID, user, email...',
            'autocomplete': 'off'
        })
    )
    
    has_screenshot = forms.ChoiceField(
        choices=[
            ('', 'All Payments'),
            ('yes', 'Has Screenshot'),
            ('no', 'No Screenshot'),
        ],
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    admin_decision = forms.ChoiceField(
        choices=[
            ('', 'All Decisions'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
            ('pending', 'No Decision'),
        ],
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Add dynamic category choices if available
        try:
            from nominations.models import Category
            categories = Category.objects.all().order_by('name')
            category_choices = [('', 'All Categories')] + [(cat.id, cat.name) for cat in categories]
            self.fields['category'] = forms.ChoiceField(
                choices=category_choices,
                required=False,
                widget=forms.Select(attrs={
                    'class': 'form-control',
                    'placeholder': 'Filter by category'
                })
            )
        except ImportError:
            # Categories not available
            pass


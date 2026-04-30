from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from nominations.models import Nomination
from ceremonies.models import TicketPurchase
import json
import uuid
import os


class Payment(models.Model):
    """Model for payment transactions"""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    PAYMENT_METHOD_CHOICES = [
        ('upi', 'UPI'),
        ('stripe', 'Stripe'),
        ('stripe_demo', 'Stripe (Demo)'),
        ('paypal', 'PayPal'),
        ('bank_transfer', 'Bank Transfer'),
        ('cash', 'Cash'),
    ]
    
    PAYMENT_TYPE_CHOICES = [
        ('nomination', 'Nomination Fee'),
        ('ticket', 'Ticket Purchase'),
        ('sponsorship', 'Sponsorship'),
    ]
    
    # Basic information
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPE_CHOICES)
    
    # Related objects (nullable to support different payment types)
    nomination = models.OneToOneField(
        Nomination, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='payment'
    )
    ticket_purchase = models.OneToOneField(
        TicketPurchase, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='payment'
    )
    
    # Payment details
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    transaction_id = models.CharField(max_length=100, unique=True, db_index=True)
    
    # UPI-specific fields
    upi_transaction_id = models.CharField(max_length=100, blank=True, null=True, unique=True, db_index=True)
    payment_screenshot = models.ImageField(upload_to='payments/screenshots/', blank=True, null=True)
    admin_notes = models.TextField(blank=True, null=True)
    admin_decision_date = models.DateTimeField(blank=True, null=True)
    admin_decision_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='payment_decisions'
    )
    
    # Smart Features - New Fields
    # Payment deadline and reminders
    payment_deadline = models.DateTimeField(blank=True, null=True)
    reminder_sent = models.BooleanField(default=False)
    reminder_sent_at = models.DateTimeField(blank=True, null=True)
    
    # Edit functionality for pending payments
    can_be_edited = models.BooleanField(default=True)
    edit_count = models.PositiveIntegerField(default=0)
    last_edited_at = models.DateTimeField(blank=True, null=True)
    last_edited_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='payment_edits'
    )
    
    # Audit trail
    created_by_ip = models.GenericIPAddressField(blank=True, null=True)
    created_by_user_agent = models.TextField(blank=True, null=True)
    submission_attempts = models.PositiveIntegerField(default=1)
    
    # Security fields (reCAPTCHA removed for simplicity)
    
    # Status and gateway response
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    gateway_response = models.JSONField(default=dict, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Invoice details
    invoice_number = models.CharField(max_length=50, blank=True)
    invoice_url = models.URLField(blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Payment {self.transaction_id} - {self.user.username}"
    
    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = self.generate_transaction_id()
        if not self.invoice_number:
            self.invoice_number = self.generate_invoice_number()
        
        # Set payment deadline if not set (7 days from creation for nominations)
        if not self.payment_deadline and self.payment_type == 'nomination':
            self.payment_deadline = timezone.now() + timezone.timedelta(days=7)
        
        # Update edit tracking
        if self.pk:  # Only for existing records
            old_instance = Payment.objects.get(pk=self.pk)
            if (old_instance.upi_transaction_id != self.upi_transaction_id or 
                old_instance.payment_screenshot != self.payment_screenshot):
                self.edit_count += 1
                self.last_edited_at = timezone.now()
        
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_transaction_id():
        """Generate unique transaction ID"""
        return f"TXN-{uuid.uuid4().hex[:12].upper()}"
    
    @staticmethod
    def generate_invoice_number():
        """Generate unique invoice number"""
        return f"INV-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    
    def get_gateway_response(self):
        """Get gateway response as dictionary"""
        return self.gateway_response if self.gateway_response else {}
    
    def set_gateway_response(self, response_data):
        """Set gateway response data"""
        self.gateway_response = response_data
        self.save()
    
    def mark_completed(self):
        """Mark payment as completed"""
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save()
        
        # Update related objects
        if self.nomination:
            self.nomination.payment_status = 'paid'
            self.nomination.save()
    
    def mark_failed(self, error_message=""):
        """Mark payment as failed"""
        self.status = 'failed'
        if error_message:
            self.gateway_response['error'] = error_message
        self.save()
        
        # Update related objects
        if self.nomination:
            self.nomination.payment_status = 'failed'
            self.nomination.save()
    
    def mark_approved(self, admin_user=None, notes=""):
        """Mark UPI payment as approved by admin"""
        self.status = 'approved'
        self.completed_at = timezone.now()
        self.admin_decision_date = timezone.now()
        self.admin_decision_by = admin_user
        if notes:
            self.admin_notes = notes
        self.save()
        
        # Update related objects
        if self.nomination:
            self.nomination.payment_status = 'paid'
            self.nomination.save()
            
            # Trigger automatic judge assignment if nomination is also approved
            if self.nomination.status == 'approved':
                try:
                    from nominations.services import auto_assign_all_judges_to_approved_nomination
                    success = auto_assign_all_judges_to_approved_nomination(self.nomination)
                    if success:
                        import logging
                        logger = logging.getLogger(__name__)
                        logger.info(f"Auto-assigned judges to nomination {self.nomination.id} via payment approval")
                except Exception as e:
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"Failed to auto-assign judges to nomination {self.nomination.id} via payment approval: {str(e)}")
            
            # Log the nomination status change
            try:
                from nominations.models import NominationAuditTrail
                NominationAuditTrail.objects.create(
                    nomination=self.nomination,
                    action='payment_approved',
                    performed_by=admin_user,
                    notes=f'Payment approved by admin. Transaction ID: {self.transaction_id}'
                )
            except ImportError:
                # NominationAuditTrail might not exist, continue without logging
                pass
        
        # Update ticket purchase if applicable
        if self.ticket_purchase:
            self.ticket_purchase.status = 'confirmed'
            self.ticket_purchase.save()
        
        # Log the payment approval action
        PaymentAuditTrail.log_action(
            payment=self,
            action='approved',
            performed_by=admin_user,
            notes=f'Payment approved by admin: {notes}' if notes else 'Payment approved by admin'
        )
        
        # Send approval email notification
        self.send_approval_email()
    
    def mark_rejected(self, admin_user=None, notes=""):
        """Mark UPI payment as rejected by admin"""
        self.status = 'rejected'
        self.admin_decision_date = timezone.now()
        self.admin_decision_by = admin_user
        if notes:
            self.admin_notes = notes
        self.save()
        
        # Update related objects
        if self.nomination:
            self.nomination.payment_status = 'failed'
            self.nomination.save()
            
            # Log the nomination status change
            try:
                from nominations.models import NominationAuditTrail
                NominationAuditTrail.objects.create(
                    nomination=self.nomination,
                    action='payment_rejected',
                    performed_by=admin_user,
                    notes=f'Payment rejected by admin. Reason: {notes}'
                )
            except ImportError:
                # NominationAuditTrail might not exist, continue without logging
                pass
        
        # Update ticket purchase if applicable
        if self.ticket_purchase:
            self.ticket_purchase.status = 'cancelled'
            self.ticket_purchase.save()
        
        # Log the payment rejection action
        PaymentAuditTrail.log_action(
            payment=self,
            action='rejected',
            performed_by=admin_user,
            notes=f'Payment rejected by admin: {notes}' if notes else 'Payment rejected by admin'
        )
        
        # Send rejection email notification
        self.send_rejection_email(notes)
    
    def send_approval_email(self):
        """Send approval email notification to user"""
        try:
            from django.core.mail import EmailMessage
            from django.template.loader import render_to_string
            from django.conf import settings
            
            context = {
                'payment': self,
                'user': self.user,
                'nomination': self.nomination if self.payment_type == 'nomination' else None,
                'ticket_purchase': self.ticket_purchase if self.payment_type == 'ticket' else None,
                'approval_date': self.admin_decision_date,
                'admin_user': self.admin_decision_by,
            }
            
            # Send approval email
            html_content = render_to_string('authentication/email/payment_approved.html', context)
            text_content = render_to_string('authentication/email/payment_approved.txt', context)
            
            email = EmailMessage(
                subject=f'Payment Approved - {self.transaction_id}',
                body=html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[self.user.email]
            )
            email.content_subtype = "html"
            email.send()
            
            # Log email sent
            PaymentAuditTrail.log_action(
                payment=self,
                action='approval_email_sent',
                performed_by=self.admin_decision_by,
                notes=f'Approval email sent to {self.user.email}'
            )
            
        except Exception as e:
            # Log email failure but don't fail the approval process
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to send approval email for payment {self.id}: {e}")
    
    def send_rejection_email(self, notes=""):
        """Send rejection email notification to user"""
        try:
            from django.core.mail import EmailMessage
            from django.template.loader import render_to_string
            from django.conf import settings
            
            context = {
                'payment': self,
                'user': self.user,
                'nomination': self.nomination if self.payment_type == 'nomination' else None,
                'ticket_purchase': self.ticket_purchase if self.payment_type == 'ticket' else None,
                'rejection_date': self.admin_decision_date,
                'admin_user': self.admin_decision_by,
                'rejection_notes': notes,
            }
            
            # Send rejection email
            html_content = render_to_string('authentication/email/payment_rejected.html', context)
            text_content = render_to_string('authentication/email/payment_rejected.txt', context)
            
            email = EmailMessage(
                subject=f'Payment Rejected - {self.transaction_id}',
                body=html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[self.user.email]
            )
            email.content_subtype = "html"
            email.send()
            
            # Log email sent
            PaymentAuditTrail.log_action(
                payment=self,
                action='rejection_email_sent',
                performed_by=self.admin_decision_by,
                notes=f'Rejection email sent to {self.user.email}'
            )
            
        except Exception as e:
            # Log email failure but don't fail the rejection process
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to send rejection email for payment {self.id}: {e}")
    
    def get_description(self):
        """Get payment description"""
        if self.payment_type == 'nomination' and self.nomination:
            return f"Nomination fee for {self.nomination.category.name} - {self.nomination.award_name}"
        elif self.payment_type == 'ticket' and self.ticket_purchase:
            return f"Ticket purchase: {self.ticket_purchase.ticket.ticket_type} x{self.ticket_purchase.quantity}"
        else:
            return f"{self.get_payment_type_display()} payment"
    
    def can_be_refunded(self):
        """Check if payment can be refunded"""
        return self.status == 'completed' and self.payment_method in ['stripe', 'paypal']
    
    def get_processing_time(self):
        """Get the processing time as a human-readable string"""
        if self.status == 'completed' and self.completed_at:
            from django.utils import timezone
            from datetime import timedelta
            
            duration = self.completed_at - self.created_at
            
            if duration < timedelta(minutes=1):
                return f"{duration.seconds} seconds"
            elif duration < timedelta(hours=1):
                minutes = duration.seconds // 60
                return f"{minutes} minute{'s' if minutes != 1 else ''}"
            elif duration < timedelta(days=1):
                hours = duration.seconds // 3600
                return f"{hours} hour{'s' if hours != 1 else ''}"
            else:
                days = duration.days
                return f"{days} day{'s' if days != 1 else ''}"
        
        return None
    
    def get_status_display_with_icon(self):
        """Get status display with appropriate icon"""
        status_icons = {
            'pending': 'fas fa-clock text-warning',
            'processing': 'fas fa-cog text-info',
            'completed': 'fas fa-check-circle text-success',
            'failed': 'fas fa-times-circle text-danger',
            'cancelled': 'fas fa-ban text-secondary',
            'refunded': 'fas fa-undo text-info',
            'approved': 'fas fa-check-circle text-success',
            'rejected': 'fas fa-times-circle text-danger',
        }
        icon_class = status_icons.get(self.status, 'fas fa-question-circle text-secondary')
        return f'<i class="{icon_class}"></i> {self.get_status_display()}'
    
    def is_upi_payment(self):
        """Check if this is a UPI payment"""
        return self.payment_method == 'upi'
    
    def get_category_name(self):
        """Get category name for nomination payments"""
        if self.payment_type == 'nomination' and self.nomination:
            return self.nomination.category.name
        return None
    
    # Smart Features Methods
    def can_be_edited_by_user(self):
        """Check if payment can be edited by the user"""
        return (self.status == 'pending' and 
                self.can_be_edited and 
                self.edit_count < 3)  # Allow max 3 edits
    
    def is_deadline_approaching(self):
        """Check if payment deadline is approaching (within 24 hours)"""
        if not self.payment_deadline:
            return False
        return timezone.now() >= (self.payment_deadline - timezone.timedelta(hours=24))
    
    def is_deadline_passed(self):
        """Check if payment deadline has passed"""
        if not self.payment_deadline:
            return False
        return timezone.now() > self.payment_deadline
    
    def get_deadline_status(self):
        """Get deadline status for display"""
        if not self.payment_deadline:
            return 'no_deadline'
        
        now = timezone.now()
        if now > self.payment_deadline:
            return 'passed'
        elif now >= (self.payment_deadline - timezone.timedelta(hours=24)):
            return 'approaching'
        else:
            return 'normal'
    
    def get_screenshot_url(self):
        """Get optimized screenshot URL for different screen sizes"""
        if not self.payment_screenshot:
            return None
        
        # Return different sizes based on context
        base_url = self.payment_screenshot.url
        return {
            'thumbnail': base_url,
            'preview': base_url,
            'full': base_url,
        }
    
    def get_audit_trail(self):
        """Get audit trail information"""
        return {
            'created_at': self.created_at,
            'created_by_ip': self.created_by_ip,
            'submission_attempts': self.submission_attempts,
            'edit_count': self.edit_count,
            'last_edited_at': self.last_edited_at,
            'last_edited_by': self.last_edited_by,
            'admin_decision_date': self.admin_decision_date,
            'admin_decision_by': self.admin_decision_by,
        }


class PaymentIntent(models.Model):
    """Model for payment intents (before actual payment)"""
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    payment_type = models.CharField(max_length=20, choices=Payment.PAYMENT_TYPE_CHOICES)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='INR')
    
    # Related objects
    nomination = models.ForeignKey(Nomination, on_delete=models.CASCADE, null=True, blank=True)
    ticket_purchase = models.ForeignKey(TicketPurchase, on_delete=models.CASCADE, null=True, blank=True)
    
    # Payment gateway data
    stripe_payment_intent_id = models.CharField(max_length=100, blank=True)
    paypal_order_id = models.CharField(max_length=100, blank=True)
    
    # Status
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Payment Intent {self.id} - {self.user.username}"
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            # Payment intent expires in 1 hour
            self.expires_at = timezone.now() + timezone.timedelta(hours=1)
        super().save(*args, **kwargs)
    
    def is_expired(self):
        """Check if payment intent has expired"""
        return timezone.now() > self.expires_at
    
    def get_description(self):
        """Get payment intent description"""
        if self.payment_type == 'nomination' and self.nomination:
            return f"Nomination fee for {self.nomination.category.name}"
        elif self.payment_type == 'ticket' and self.ticket_purchase:
            return f"Ticket purchase: {self.ticket_purchase.ticket.ticket_type}"
        else:
            return f"{self.get_payment_type_display()} payment"


class Refund(models.Model):
    """Model for payment refunds"""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='refunds')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.TextField()
    
    # Gateway information
    gateway_refund_id = models.CharField(max_length=100, blank=True)
    gateway_response = models.JSONField(default=dict, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Timestamps
    requested_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    # Admin information
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='requested_refunds')
    processed_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='processed_refunds'
    )
    
    class Meta:
        ordering = ['-requested_at']
    
    def __str__(self):
        return f"Refund {self.id} - {self.payment.transaction_id}"
    
    def mark_completed(self, processed_by=None):
        """Mark refund as completed"""
        self.status = 'completed'
        self.processed_at = timezone.now()
        if processed_by:
            self.processed_by = processed_by
        self.save()
        
        # Update payment status
        self.payment.status = 'refunded'
        self.payment.save()
    
    def mark_failed(self, error_message="", processed_by=None):
        """Mark refund as failed"""
        self.status = 'failed'
        self.processed_at = timezone.now()
        if processed_by:
            self.processed_by = processed_by
        if error_message:
            self.gateway_response['error'] = error_message
        self.save()


class Invoice(models.Model):
    """Model for payment invoices"""
    
    payment = models.OneToOneField(Payment, on_delete=models.CASCADE, related_name='invoice')
    invoice_number = models.CharField(max_length=50, unique=True)
    
    # Billing information
    billing_name = models.CharField(max_length=200)
    billing_email = models.EmailField()
    billing_address = models.TextField(blank=True)
    
    # Invoice details
    line_items = models.JSONField(default=list)  # List of invoice line items
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Status
    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField()
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Invoice {self.invoice_number}"
    
    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = self.payment.invoice_number
        super().save(*args, **kwargs)
    
    def get_line_items(self):
        """Get invoice line items"""
        return self.line_items if self.line_items else []
    
    def add_line_item(self, description, quantity, unit_price):
        """Add a line item to the invoice"""
        if not self.line_items:
            self.line_items = []
        
        line_total = quantity * unit_price
        self.line_items.append({
            'description': description,
            'quantity': quantity,
            'unit_price': float(unit_price),
            'total': float(line_total)
        })
        
        # Recalculate totals
        self.calculate_totals()
    
    def calculate_totals(self):
        """Calculate invoice totals"""
        self.subtotal = sum(item['total'] for item in self.get_line_items())
        self.total_amount = self.subtotal + self.tax_amount
        self.save()
    
    def mark_sent(self):
        """Mark invoice as sent"""
        self.is_sent = True
        self.sent_at = timezone.now()
        self.save()


class PaymentAuditTrail(models.Model):
    """Model for tracking payment-related actions for audit purposes"""
    
    ACTION_CHOICES = [
        ('created', 'Payment Created'),
        ('submitted', 'Payment Submitted'),
        ('edited', 'Payment Edited'),
        ('approved', 'Payment Approved'),
        ('rejected', 'Payment Rejected'),
        ('cancelled', 'Payment Cancelled'),
        ('reminder_sent', 'Reminder Sent'),
        ('deadline_passed', 'Deadline Passed'),
        ('screenshot_uploaded', 'Screenshot Uploaded'),
        ('transaction_id_updated', 'Transaction ID Updated'),
        ('admin_notes_added', 'Admin Notes Added'),
        ('status_changed', 'Status Changed'),
        ('duplicate_transaction_attempt', 'Duplicate Transaction ID Attempt'),
        ('approval_email_sent', 'Approval Email Sent'),
        ('rejection_email_sent', 'Rejection Email Sent'),
        ('status_synchronized', 'Status Synchronized'),
    ]
    
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name='audit_trail')
    action = models.CharField(max_length=50, choices=ACTION_CHOICES)
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    performed_at = models.DateTimeField(auto_now_add=True)
    
    # Additional details
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)
    details = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-performed_at']
        indexes = [
            models.Index(fields=['payment', 'action']),
            models.Index(fields=['performed_at']),
        ]
    
    def __str__(self):
        return f"{self.get_action_display()} - {self.payment.transaction_id} - {self.performed_at}"
    
    @classmethod
    def log_action(cls, payment, action, performed_by=None, ip_address=None, user_agent=None, details=None, notes=None):
        """Log an action to the audit trail"""
        return cls.objects.create(
            payment=payment,
            action=action,
            performed_by=performed_by,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details or {},
            notes=notes
        )


class PaymentReceipt(models.Model):
    """Model for generating and storing payment receipts"""
    
    payment = models.OneToOneField(Payment, on_delete=models.CASCADE, related_name='receipt')
    receipt_number = models.CharField(max_length=50, unique=True)
    generated_at = models.DateTimeField(auto_now_add=True)
    generated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Receipt details
    receipt_pdf = models.FileField(upload_to='payments/receipts/', blank=True, null=True)
    receipt_data = models.JSONField(default=dict, blank=True)  # Store receipt data for regeneration
    
    # Verification
    verification_code = models.CharField(max_length=20, unique=True, blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    verified_at = models.DateTimeField(blank=True, null=True)
    verified_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='verified_receipts'
    )
    
    class Meta:
        ordering = ['-generated_at']
    
    def __str__(self):
        return f"Receipt {self.receipt_number} - {self.payment.transaction_id}"
    
    def save(self, *args, **kwargs):
        if not self.receipt_number:
            self.receipt_number = self.generate_receipt_number()
        if not self.verification_code:
            self.verification_code = self.generate_verification_code()
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_receipt_number():
        """Generate unique receipt number"""
        return f"RCP-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    
    @staticmethod
    def generate_verification_code():
        """Generate verification code for receipt"""
        return uuid.uuid4().hex[:8].upper()
    
    def get_receipt_data(self):
        """Get receipt data for PDF generation"""
        return {
            'receipt_number': self.receipt_number,
            'payment': self.payment,
            'user': self.payment.user,
            'amount': self.payment.amount,
            'currency': self.payment.currency,
            'payment_method': self.payment.get_payment_method_display(),
            'transaction_id': self.payment.transaction_id,
            'upi_transaction_id': self.payment.upi_transaction_id,
            'created_at': self.payment.created_at,
            'completed_at': self.payment.completed_at,
            'generated_at': self.generated_at,
            'verification_code': self.verification_code,
            'nomination': self.payment.nomination if self.payment.payment_type == 'nomination' else None,
        }


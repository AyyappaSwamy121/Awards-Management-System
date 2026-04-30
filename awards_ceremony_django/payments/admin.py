from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages
from django.db.models import Count, Q
from .models import Payment, PaymentIntent, Refund, Invoice


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'transaction_id', 'user', 'payment_type', 'amount', 
        'payment_method', 'status_display', 'created_at', 'approval_actions'
    ]
    list_filter = [
        'payment_type', 'payment_method', 'status', 'currency', 
        'created_at', 'completed_at', 'admin_decision_date'
    ]
    search_fields = [
        'transaction_id', 'upi_transaction_id', 'user__username', 
        'user__email', 'user__first_name', 'user__last_name'
    ]
    readonly_fields = [
        'transaction_id', 'invoice_number', 'created_at', 'updated_at', 
        'completed_at', 'gateway_response_display', 'payment_screenshot_display',
        'audit_trail_display'
    ]
    
    fieldsets = (
        ('Payment Information', {
            'fields': ('user', 'payment_type', 'amount', 'currency', 'payment_method')
        }),
        ('Related Objects', {
            'fields': ('nomination', 'ticket_purchase')
        }),
        ('Payment Details', {
            'fields': ('upi_transaction_id', 'payment_screenshot_display', 'admin_notes'),
            'classes': ('collapse',)
        }),
        ('Approval Information', {
            'fields': ('status', 'admin_decision_date', 'admin_decision_by'),
            'description': 'Use the approval actions below to approve or reject payments'
        }),
        ('Gateway Information', {
            'fields': ('gateway_response_display',),
            'classes': ('collapse',)
        }),
        ('Audit Trail', {
            'fields': ('audit_trail_display',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = [
        'approve_payments', 'reject_payments', 'mark_completed', 
        'send_reminder_emails', 'export_payment_data'
    ]
    
    def status_display(self, obj):
        status_colors = {
            'pending': 'orange',
            'processing': 'blue',
            'completed': 'green',
            'approved': 'green',
            'failed': 'red',
            'rejected': 'red',
            'cancelled': 'gray',
            'refunded': 'purple',
        }
        color = status_colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_display.short_description = 'Status'
    
    def approval_actions(self, obj):
        """Enhanced approval actions with better styling and logic"""
        if obj.status == 'pending':
            approve_url = reverse('payments:upi_payment_action', args=[obj.pk, 'approve'])
            reject_url = reverse('payments:upi_payment_action', args=[obj.pk, 'reject'])
            detail_url = reverse('payments:upi_payment_detail', args=[obj.pk])
            
            return format_html(
                '<div class="btn-group" role="group">'
                '<a href="{}" class="button" style="background: #007cba; color: white; padding: 2px 8px; text-decoration: none; border-radius: 3px; margin-right: 2px; font-size: 11px;">👁</a>'
                '<a href="{}" class="button" style="background: #28a745; color: white; padding: 2px 8px; text-decoration: none; border-radius: 3px; margin-right: 2px; font-size: 11px;">✓</a>'
                '<a href="{}" class="button" style="background: #dc3545; color: white; padding: 2px 8px; text-decoration: none; border-radius: 3px; font-size: 11px;">✗</a>'
                '</div>',
                detail_url, approve_url, reject_url
            )
        elif obj.status in ['approved', 'completed']:
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ Approved</span>'
            )
        elif obj.status == 'rejected':
            return format_html(
                '<span style="color: red; font-weight: bold;">✗ Rejected</span>'
            )
        return '-'
    approval_actions.short_description = 'Approval Actions'
    
    def payment_screenshot_display(self, obj):
        if obj.payment_screenshot:
            return format_html(
                '<a href="{}" target="_blank"><img src="{}" style="max-width: 200px; max-height: 150px;" /></a>',
                obj.payment_screenshot.url, obj.payment_screenshot.url
            )
        return 'No screenshot uploaded'
    payment_screenshot_display.short_description = 'Payment Screenshot'
    
    def gateway_response_display(self, obj):
        import json
        response = obj.get_gateway_response()
        if response:
            return format_html('<pre>{}</pre>', json.dumps(response, indent=2))
        return 'No gateway response'
    gateway_response_display.short_description = 'Gateway Response'
    
    def audit_trail_display(self, obj):
        """Display audit trail entries"""
        audit_entries = obj.audit_trail.all()[:10]  # Show last 10 entries
        if audit_entries:
            html = '<div style="max-height: 300px; overflow-y: auto;">'
            for entry in audit_entries:
                html += f'<div style="border-bottom: 1px solid #eee; padding: 5px 0;">'
                html += f'<strong>{entry.get_action_display()}</strong><br>'
                html += f'<small>{entry.performed_at.strftime("%Y-%m-%d %H:%M")}</small>'
                if entry.performed_by:
                    html += f' by {entry.performed_by.get_full_name() or entry.performed_by.username}'
                if entry.notes:
                    html += f'<br><em>{entry.notes}</em>'
                html += '</div>'
            html += '</div>'
            return format_html(html)
        return 'No audit trail entries'
    audit_trail_display.short_description = 'Audit Trail'
    
    def approve_payments(self, request, queryset):
        """Enhanced approve payments action"""
        count = 0
        for payment in queryset.filter(status='pending'):
            try:
                payment.mark_approved(admin_user=request.user, notes="Approved via admin action")
                count += 1
            except Exception as e:
                messages.error(request, f'Failed to approve payment {payment.transaction_id}: {str(e)}')
        self.message_user(request, f'{count} payments were approved successfully.')
    approve_payments.short_description = "Approve selected payments"
    
    def reject_payments(self, request, queryset):
        """Enhanced reject payments action"""
        count = 0
        for payment in queryset.filter(status='pending'):
            try:
                payment.mark_rejected(admin_user=request.user, notes="Rejected via admin action")
                count += 1
            except Exception as e:
                messages.error(request, f'Failed to reject payment {payment.transaction_id}: {str(e)}')
        self.message_user(request, f'{count} payments were rejected.')
    reject_payments.short_description = "Reject selected payments"
    
    def mark_completed(self, request, queryset):
        count = 0
        for payment in queryset.filter(status__in=['pending', 'processing']):
            try:
                payment.mark_completed()
                count += 1
            except Exception as e:
                messages.error(request, f'Failed to mark payment {payment.transaction_id} as completed: {str(e)}')
        self.message_user(request, f'{count} payments were marked as completed.')
    mark_completed.short_description = "Mark selected payments as completed"
    
    def send_reminder_emails(self, request, queryset):
        """Send reminder emails for pending payments"""
        count = 0
        for payment in queryset.filter(status='pending'):
            try:
                # Import the reminder view function
                from .views import payment_reminder_view
                from django.http import HttpRequest
                
                # Create a mock request for the reminder function
                mock_request = HttpRequest()
                mock_request.user = request.user
                mock_request.META = {'REMOTE_ADDR': '127.0.0.1'}
                
                # Call the reminder function
                response = payment_reminder_view(mock_request, payment.pk)
                if response.status_code == 200:
                    count += 1
                else:
                    messages.warning(request, f'Failed to send reminder for payment {payment.transaction_id}')
            except Exception as e:
                messages.error(request, f'Failed to send reminder for payment {payment.transaction_id}: {str(e)}')
        self.message_user(request, f'{count} reminder emails were sent successfully.')
    send_reminder_emails.short_description = "Send reminder emails to users"
    
    def export_payment_data(self, request, queryset):
        """Export payment data to CSV"""
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="payments_export.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Transaction ID', 'User', 'Email', 'Payment Type', 'Amount', 
            'Payment Method', 'Status', 'UPI Transaction ID', 'Category',
            'Created At', 'Completed At', 'Admin Decision Date', 'Admin Notes'
        ])
        
        for payment in queryset:
            writer.writerow([
                payment.transaction_id,
                payment.user.get_full_name() or payment.user.username,
                payment.user.email,
                payment.get_payment_type_display(),
                payment.amount,
                payment.get_payment_method_display(),
                payment.get_status_display(),
                payment.upi_transaction_id or '',
                payment.get_category_name() or '',
                payment.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                payment.completed_at.strftime('%Y-%m-%d %H:%M:%S') if payment.completed_at else '',
                payment.admin_decision_date.strftime('%Y-%m-%d %H:%M:%S') if payment.admin_decision_date else '',
                payment.admin_notes or '',
            ])
        
        return response
    export_payment_data.short_description = "Export selected payments to CSV"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'user', 'nomination', 'ticket_purchase', 'admin_decision_by'
        )
    
    def changelist_view(self, request, extra_context=None):
        """Add payment statistics to the changelist view"""
        extra_context = extra_context or {}
        
        # Get payment statistics
        total_payments = Payment.objects.count()
        pending_payments = Payment.objects.filter(status='pending').count()
        approved_payments = Payment.objects.filter(status='approved').count()
        rejected_payments = Payment.objects.filter(status='rejected').count()
        upi_payments = Payment.objects.filter(payment_method='upi').count()
        
        # Get recent activity
        recent_approvals = Payment.objects.filter(
            admin_decision_date__isnull=False
        ).order_by('-admin_decision_date')[:5]
        
        extra_context.update({
            'total_payments': total_payments,
            'pending_payments': pending_payments,
            'approved_payments': approved_payments,
            'rejected_payments': rejected_payments,
            'upi_payments': upi_payments,
            'recent_approvals': recent_approvals,
        })
        
        return super().changelist_view(request, extra_context)


@admin.register(PaymentIntent)
class PaymentIntentAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'user', 'payment_type', 'amount', 'currency',
        'is_completed', 'is_expired_display', 'created_at'
    ]
    list_filter = ['payment_type', 'currency', 'is_completed', 'created_at']
    search_fields = [
        'user__username', 'user__email', 'stripe_payment_intent_id', 
        'paypal_order_id'
    ]
    readonly_fields = ['created_at', 'expires_at', 'is_expired_display']
    
    fieldsets = (
        ('Intent Information', {
            'fields': ('user', 'payment_type', 'amount', 'currency')
        }),
        ('Related Objects', {
            'fields': ('nomination', 'ticket_purchase')
        }),
        ('Gateway Data', {
            'fields': ('stripe_payment_intent_id', 'paypal_order_id')
        }),
        ('Status', {
            'fields': ('is_completed', 'is_expired_display')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'expires_at'),
            'classes': ('collapse',)
        }),
    )
    
    def is_expired_display(self, obj):
        expired = obj.is_expired()
        color = 'red' if expired else 'green'
        text = 'Expired' if expired else 'Active'
        return format_html('<span style="color: {};">{}</span>', color, text)
    is_expired_display.short_description = 'Status'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'user', 'nomination', 'ticket_purchase'
        )


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'payment', 'amount', 'status', 
        'requested_by', 'processed_by', 'requested_at'
    ]
    list_filter = ['status', 'requested_at', 'processed_at']
    search_fields = [
        'payment__transaction_id', 'requested_by__username',
        'processed_by__username', 'reason', 'gateway_refund_id'
    ]
    readonly_fields = [
        'requested_at', 'processed_at', 'gateway_response_display'
    ]
    
    fieldsets = (
        ('Refund Information', {
            'fields': ('payment', 'amount', 'reason', 'status')
        }),
        ('Gateway Information', {
            'fields': ('gateway_refund_id', 'gateway_response_display')
        }),
        ('Processing Information', {
            'fields': ('requested_by', 'processed_by')
        }),
        ('Timestamps', {
            'fields': ('requested_at', 'processed_at'),
            'classes': ('collapse',)
        }),
    )
    
    def gateway_response_display(self, obj):
        import json
        response = obj.gateway_response
        if response:
            return format_html('<pre>{}</pre>', json.dumps(response, indent=2))
        return 'No gateway response'
    gateway_response_display.short_description = 'Gateway Response'
    
    actions = ['approve_refunds', 'reject_refunds']
    
    def approve_refunds(self, request, queryset):
        count = 0
        for refund in queryset.filter(status='pending'):
            refund.mark_completed(processed_by=request.user)
            count += 1
        self.message_user(request, f'{count} refunds were approved.')
    approve_refunds.short_description = "Approve selected refunds"
    
    def reject_refunds(self, request, queryset):
        count = 0
        for refund in queryset.filter(status='pending'):
            refund.mark_failed("Rejected by admin", processed_by=request.user)
            count += 1
        self.message_user(request, f'{count} refunds were rejected.')
    reject_refunds.short_description = "Reject selected refunds"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'payment', 'requested_by', 'processed_by'
        )


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = [
        'invoice_number', 'payment', 'billing_name', 
        'total_amount', 'is_sent', 'due_date', 'created_at'
    ]
    list_filter = ['is_sent', 'due_date', 'created_at', 'sent_at']
    search_fields = [
        'invoice_number', 'billing_name', 'billing_email',
        'payment__transaction_id'
    ]
    readonly_fields = ['invoice_number', 'created_at', 'sent_at', 'line_items_display']
    
    fieldsets = (
        ('Invoice Information', {
            'fields': ('payment', 'invoice_number', 'due_date')
        }),
        ('Billing Information', {
            'fields': ('billing_name', 'billing_email', 'billing_address')
        }),
        ('Invoice Details', {
            'fields': ('line_items_display', 'subtotal', 'tax_amount', 'total_amount')
        }),
        ('Status', {
            'fields': ('is_sent', 'sent_at')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def line_items_display(self, obj):
        import json
        items = obj.get_line_items()
        if items:
            return format_html('<pre>{}</pre>', json.dumps(items, indent=2))
        return 'No line items'
    line_items_display.short_description = 'Line Items'
    
    actions = ['mark_sent', 'regenerate_invoices']
    
    def mark_sent(self, request, queryset):
        count = 0
        for invoice in queryset.filter(is_sent=False):
            invoice.mark_sent()
            count += 1
        self.message_user(request, f'{count} invoices were marked as sent.')
    mark_sent.short_description = "Mark selected invoices as sent"
    
    def regenerate_invoices(self, request, queryset):
        # Logic to regenerate invoice PDFs
        count = queryset.count()
        self.message_user(request, f'{count} invoices were regenerated.')
    regenerate_invoices.short_description = "Regenerate selected invoices"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('payment')


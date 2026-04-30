from django import template

register = template.Library()

@register.filter
def get_issue_icon(choices, value):
    """Get FontAwesome icon for issue type."""
    issue_icons = {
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
    return issue_icons.get(value, 'fa-question-circle')

@register.filter
def split_issue_label(label):
    """Split issue label and return the main part."""
    if '_' in label:
        return label.replace('_', ' ').title()
    return label

@register.filter
def get_issue_description(label):
    """Get description for issue type."""
    issue_descriptions = {
        'Payment Failure': 'Issues with payment processing or declined transactions',
        'Duplicate Payment': 'Accidental duplicate payment or billing issues',
        'Receipt Missing': 'Payment receipt not received or missing',
        'Refund Request': 'Request for refund or payment reversal',
        'Technical Issue': 'Website, app, or system-related problems',
        'Nomination Issue': 'Issues with nomination submission or status',
        'Document Upload': 'Problems uploading supporting documents',
        'Certificate Issue': 'Problems with certificate generation or download',
        'Other': 'Any other issues not covered above',
    }
    return issue_descriptions.get(label, 'General support request')

@register.filter
def get_priority_color(priority):
    """Get Bootstrap color class for priority level."""
    priority_colors = {
        'low': 'secondary',
        'normal': 'primary',
        'high': 'warning',
        'urgent': 'danger',
    }
    return priority_colors.get(priority, 'primary')

@register.filter
def get_priority_description(priority):
    """Get description for priority level."""
    priority_descriptions = {
        'low': 'Non-urgent issue, will be addressed within 3-5 business days',
        'normal': 'Standard priority, will be addressed within 1-2 business days',
        'high': 'Important issue, will be addressed within 24 hours',
        'urgent': 'Critical issue, will be addressed immediately',
    }
    return priority_descriptions.get(priority, 'Standard priority')

@register.filter
def format_currency(amount):
    """Format amount as currency."""
    if amount is None:
        return "₹0.00"
    return f"₹{float(amount):.2f}"

@register.filter
def get_status_badge_class(status):
    """Get Bootstrap badge class for status."""
    status_classes = {
        'pending': 'bg-warning',
        'processing': 'bg-info',
        'completed': 'bg-success',
        'failed': 'bg-danger',
        'cancelled': 'bg-secondary',
        'refunded': 'bg-primary',
    }
    return status_classes.get(status, 'bg-secondary')

@register.filter
def get_payment_method_icon(method):
    """Get icon for payment method."""
    method_icons = {
        'card': 'fa-credit-card',
        'upi': 'fa-mobile-alt',
        'netbanking': 'fa-university',
        'wallet': 'fa-wallet',
        'paypal': 'fa-paypal',
        'stripe': 'fa-credit-card',
    }
    return method_icons.get(method, 'fa-money-bill') 
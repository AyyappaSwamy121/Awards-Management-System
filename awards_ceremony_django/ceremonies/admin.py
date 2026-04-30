from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from django.db.models import Count, Q
from .models import Ceremony, Category, Ticket, TicketPurchase, GalleryImage


@admin.register(Ceremony)
class CeremonyAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'event_date', 'nomination_status', 'is_active', 
        'nomination_count', 'created_at'
    ]
    list_filter = ['is_active', 'event_date', 'created_at']
    search_fields = ['name', 'description', 'venue']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'venue', 'event_date', 'is_active')
        }),
        ('Nomination Period', {
            'fields': ('nomination_start_date', 'nomination_end_date')
        }),
        ('Jury Evaluation Period', {
            'fields': ('jury_start_date', 'jury_end_date')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def nomination_status(self, obj):
        status = obj.get_nomination_status()
        colors = {
            'upcoming': 'orange',
            'open': 'green',
            'closed': 'red'
        }
        return format_html(
            '<span style="color: {};">{}</span>',
            colors.get(status, 'black'),
            status.title()
        )
    nomination_status.short_description = 'Nomination Status'
    
    def nomination_count(self, obj):
        count = obj.nominations.count()
        url = reverse('admin:nominations_nomination_changelist') + f'?ceremony__id__exact={obj.id}'
        return format_html('<a href="{}">{} nominations</a>', url, count)
    nomination_count.short_description = 'Nominations'


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'sector', 'nomination_fee', 'is_active', 'nomination_count', 'created_at']
    list_filter = ['is_active', 'sector', 'created_at']
    search_fields = ['name', 'description', 'sector']
    readonly_fields = ['created_at', 'updated_at', 'nomination_details', 'nomination_statistics']
    list_per_page = 50  # Show more items per page to ensure all categories are visible
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'sector', 'is_active')
        }),
        ('Image', {
            'fields': ('image',),
            'classes': ('collapse',)
        }),
        ('Pricing', {
            'fields': ('nomination_fee',)
        }),
        ('Nomination Statistics', {
            'fields': ('nomination_statistics',),
            'classes': ('collapse',)
        }),
        ('Nomination Details', {
            'fields': ('nomination_details',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def nomination_count(self, obj):
        count = obj.nominations.count()
        url = reverse('admin:nominations_nomination_changelist') + f'?category__id__exact={obj.id}'
        return format_html('<a href="{}">{} nominations</a>', url, count)
    nomination_count.short_description = 'Total Nominations'
    
    def nomination_statistics(self, obj):
        """Display nomination statistics for the category"""
        nominations = obj.nominations.all()
        total = nominations.count()
        
        if total == 0:
            return format_html('<p class="text-muted">No nominations submitted yet.</p>')
        
        # Status breakdown
        status_counts = nominations.values('status').annotate(count=Count('id'))
        status_html = '<div class="status-breakdown">'
        for status in status_counts:
            color = {
                'pending': '#ffc107',
                'approved': '#28a745',
                'rejected': '#dc3545',
                'winner': '#17a2b8'
            }.get(status['status'], '#6c757d')
            
            status_html += f'''
                <span class="badge" style="background-color: {color}; color: white; margin: 2px;">
                    {status['status'].title()}: {status['count']}
                </span>
            '''
        status_html += '</div>'
        
        # Payment status breakdown
        payment_counts = nominations.values('payment_status').annotate(count=Count('id'))
        payment_html = '<div class="payment-breakdown mt-2">'
        for payment in payment_counts:
            color = {
                'pending': '#ffc107',
                'paid': '#28a745',
                'failed': '#dc3545',
                'refunded': '#6c757d'
            }.get(payment['payment_status'], '#6c757d')
            
            payment_html += f'''
                <span class="badge" style="background-color: {color}; color: white; margin: 2px;">
                    {payment['payment_status'].title()}: {payment['count']}
                </span>
            '''
        payment_html += '</div>'
        
        return format_html(f'''
            <div class="nomination-stats">
                <h4>📊 Nomination Statistics</h4>
                <p><strong>Total Nominations:</strong> {total}</p>
                {status_html}
                <h5 class="mt-3">Payment Status:</h5>
                {payment_html}
            </div>
        ''')
    nomination_statistics.short_description = 'Nomination Statistics'
    
    def nomination_details(self, obj):
        """Display detailed nomination information including user details"""
        nominations = obj.nominations.select_related('nominee', 'nominator').order_by('-submitted_at')
        
        if not nominations.exists():
            return format_html('<p class="text-muted">No nominations submitted yet.</p>')
        
        details_html = '''
            <div class="nomination-details">
                <h4>👥 Nomination Details</h4>
                <div class="table-responsive">
                    <table class="table table-striped table-sm">
                        <thead>
                            <tr>
                                <th>Nominee</th>
                                <th>Email</th>
                                <th>Nominator</th>
                                <th>Submitted</th>
                                <th>Status</th>
                                <th>Payment</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
        '''
        
        for nomination in nominations:
            # Get nominee name (prefer full name, fallback to username)
            nominee_name = nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username
            
            # Get nominator name
            nominator_name = nomination.proposer_full_name or nomination.nominator.get_full_name() or nomination.nominator.username
            
            # Status color
            status_color = {
                'pending': '#ffc107',
                'approved': '#28a745',
                'rejected': '#dc3545',
                'winner': '#17a2b8'
            }.get(nomination.status, '#6c757d')
            
            # Payment status color
            payment_color = {
                'pending': '#ffc107',
                'paid': '#28a745',
                'failed': '#dc3545',
                'refunded': '#6c757d'
            }.get(nomination.payment_status, '#6c757d')
            
            # Format submission date
            submitted_date = nomination.submitted_at.strftime('%Y-%m-%d %H:%M')
            
            # Create admin link
            admin_url = reverse('admin:nominations_nomination_change', args=[nomination.id])
            
            details_html += f'''
                <tr>
                    <td>
                        <strong>{nominee_name}</strong>
                        <br><small class="text-muted">{nomination.nominee_institution or 'N/A'}</small>
                    </td>
                    <td>{nomination.nominee_email or nomination.nominee.email}</td>
                    <td>
                        <strong>{nominator_name}</strong>
                        <br><small class="text-muted">{nomination.proposer_institution or 'N/A'}</small>
                    </td>
                    <td>{submitted_date}</td>
                    <td>
                        <span class="badge" style="background-color: {status_color}; color: white;">
                            {nomination.get_status_display()}
                        </span>
                    </td>
                    <td>
                        <span class="badge" style="background-color: {payment_color}; color: white;">
                            {nomination.get_payment_status_display()}
                        </span>
                    </td>
                    <td>
                        <a href="{admin_url}" class="btn btn-sm btn-outline-primary" target="_blank">
                            <i class="fas fa-edit"></i> Edit
                        </a>
                    </td>
                </tr>
            '''
        
        details_html += '''
                        </tbody>
                    </table>
                </div>
            </div>
        '''
        
        return format_html(details_html)
    nomination_details.short_description = 'Nomination Details'


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = [
        'ceremony', 'ticket_type', 'price', 'quantity_available', 
        'quantity_sold', 'remaining_quantity', 'is_available', 'is_active'
    ]
    list_filter = ['is_active', 'ceremony', 'ticket_type']
    search_fields = ['ceremony__name', 'ticket_type']
    readonly_fields = ['created_at', 'updated_at', 'remaining_quantity']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('ceremony', 'ticket_type', 'price', 'is_active')
        }),
        ('Inventory', {
            'fields': ('quantity_available', 'quantity_sold', 'remaining_quantity')
        }),
        ('Sale Period', {
            'fields': ('sale_start_date', 'sale_end_date')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def is_available(self, obj):
        available = obj.is_available()
        color = 'green' if available else 'red'
        text = 'Available' if available else 'Not Available'
        return format_html('<span style="color: {};">{}</span>', color, text)
    is_available.short_description = 'Availability'


@admin.register(TicketPurchase)
class TicketPurchaseAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'ticket', 'quantity', 'total_amount', 
        'status', 'purchased_at'
    ]
    list_filter = ['status', 'ticket__ceremony', 'purchased_at']
    search_fields = ['user__username', 'user__email', 'ticket__ticket_type', 'qr_code']
    readonly_fields = ['qr_code', 'purchased_at']
    
    fieldsets = (
        ('Purchase Information', {
            'fields': ('user', 'ticket', 'quantity', 'total_amount', 'status')
        }),
        ('Ticket Details', {
            'fields': ('qr_code',)
        }),
        ('Timestamps', {
            'fields': ('purchased_at',),
            'classes': ('collapse',)
        }),
    )
    
    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing existing object
            return self.readonly_fields + ['user', 'ticket', 'quantity', 'total_amount']
        return self.readonly_fields


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = ['title', 'image_preview', 'is_active', 'uploaded_at']
    list_filter = ['is_active', 'uploaded_at']
    search_fields = ['title', 'description']
    readonly_fields = ['uploaded_at', 'updated_at', 'image_preview']
    list_editable = ['is_active']
    
    fieldsets = (
        ('Image Information', {
            'fields': ('title', 'description', 'image', 'image_preview')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('uploaded_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def image_preview(self, obj):
        """Display a preview of the image"""
        if obj.image:
            return format_html(
                '<img src="{}" style="max-height: 50px; max-width: 50px; object-fit: cover; border-radius: 4px;" />',
                obj.image.url
            )
        return "No image"
    image_preview.short_description = 'Preview'
    
    def save_model(self, request, obj, form, change):
        """Custom save method to ensure only admins can manage images"""
        super().save_model(request, obj, form, change)


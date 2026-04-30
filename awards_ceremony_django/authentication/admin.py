from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html
from django.urls import reverse
from django.http import HttpResponseRedirect
from django.contrib import messages
from django.utils.safestring import mark_safe
from django.db import models
from django.forms import Textarea
from django.contrib.admin import SimpleListFilter
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from django.contrib.admin.utils import unquote
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
import csv
import json
from datetime import datetime, timedelta

from .models import UserProfile, UserTask, EmailTemplate, SystemSetting, AuditLog, SystemNotification, BackupRecord, UserSession, FileUpload, NominationNotification, SupportTicket, SupportTicketAttachment, SupportTicketResponse

# Enhanced User Profile Inline
class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Profile'
    fk_name = 'user'
    fields = ('role', 'organization', 'phone_number', 'bio', 'address', 'profile_picture')
    readonly_fields = ('profile_picture_preview',)
    extra = 0  # Don't show extra forms
    
    def profile_picture_preview(self, obj):
        if obj.profile_picture:
            return format_html(
                '<img src="{}" style="max-height: 100px; max-width: 100px; border-radius: 5px;" />',
                obj.profile_picture.url
            )
        return "No image"
    profile_picture_preview.short_description = 'Profile Picture Preview'
    
    def get_queryset(self, request):
        """Ensure we only get one profile per user."""
        qs = super().get_queryset(request)
        # For SQLite compatibility, we'll handle duplicates in the save_formset method
        return qs

# Role-based Filter
class RoleFilter(SimpleListFilter):
    title = 'User Role'
    parameter_name = 'role'

    def lookups(self, request, model_admin):
        return (
            ('admin', 'Administrator'),
            ('moderator', 'Moderator'),
            ('regular_user', 'Regular User'),
        )

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(profile__role=self.value())
        return queryset

# Enhanced User Admin
class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ('username', 'email', 'full_name', 'role', 'organization', 'is_active', 'date_joined', 'last_login', 'user_actions')
    list_filter = (RoleFilter, 'is_active', 'is_staff', 'is_superuser', 'date_joined', 'last_login')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'profile__organization')
    ordering = ('-date_joined',)
    list_per_page = 25
    
    class Media:
        css = {
            'all': ('admin/css/custom_admin.css', 'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css')
        }
        js = ('admin/js/custom_admin.js',)
    

    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email')}),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2'),
        }),
    )
    
    def full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip() or "N/A"
    full_name.short_description = 'Full Name'
    
    def role(self, obj):
        if hasattr(obj, 'profile'):
            return obj.profile.get_role_display()
        return "No Role"
    role.short_description = 'Role'
    
    def organization(self, obj):
        if hasattr(obj, 'profile') and obj.profile.organization:
            return obj.profile.organization
        return "N/A"
    organization.short_description = 'Organization'
    
    def save_formset(self, request, form, formset, change):
        """Handle saving of inline formsets to prevent duplicate profiles."""
        if formset.model == UserProfile:
            # Ensure only one profile per user
            instances = formset.save(commit=False)
            for instance in instances:
                if instance.pk is None:  # New instance
                    # Check if profile already exists
                    existing_profile = UserProfile.objects.filter(user=instance.user).first()
                    if existing_profile:
                        # Update existing profile instead of creating new one
                        for field in ['role', 'organization', 'phone_number', 'bio', 'address', 'profile_picture']:
                            if hasattr(instance, field):
                                setattr(existing_profile, field, getattr(instance, field))
                        existing_profile.save()
                        continue
                instance.save()
            formset.save_m2m()
        else:
            super().save_formset(request, form, formset, change)
    
    def user_actions(self, obj):
        actions_html = []
        
        # Create a container div for better organization
        actions_html.append('<div class="admin-actions-container" style="display: flex; flex-direction: column; gap: 6px; min-width: 130px;">')
        
        # Impersonate button - use proper admin URL
        if obj.is_active:
            impersonate_url = f'/admin/auth/user/impersonate/{obj.id}/'
            actions_html.append(
                f'<a href="{impersonate_url}" '
                f'class="admin-action-btn admin-btn-impersonate" '
                f'style="display: inline-flex; align-items: center; justify-content: center; gap: 6px; '
                f'background: linear-gradient(135deg, #28a745, #20c997); color: white; padding: 8px 12px; '
                f'text-decoration: none; border-radius: 6px; font-size: 11px; font-weight: 500; '
                f'border: none; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 2px 4px rgba(40, 167, 69, 0.2); '
                f'white-space: nowrap; margin: 0;" '
                f'onclick="return confirm(\'Are you sure you want to impersonate {obj.username}?\')">'
                f'<i class="fas fa-user-secret" style="font-size: 12px;"></i> Impersonate</a>'
            )
        
        # View profile button - use direct URL
        profile_url = f'/auth/profile/?user_id={obj.id}'
        actions_html.append(
            f'<a href="{profile_url}" '
            f'class="admin-action-btn admin-btn-profile" '
            f'style="display: inline-flex; align-items: center; justify-content: center; gap: 6px; '
            f'background: linear-gradient(135deg, #007bff, #0056b3); color: white; padding: 8px 12px; '
            f'text-decoration: none; border-radius: 6px; font-size: 11px; font-weight: 500; '
            f'border: none; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 2px 4px rgba(0, 123, 255, 0.2); '
            f'white-space: nowrap; margin: 0;">'
            f'<i class="fas fa-eye" style="font-size: 12px;"></i> View Profile</a>'
        )
        
        # Edit profile button - use direct URL
        edit_profile_url = f'/auth/profile/edit/{obj.id}/'
        actions_html.append(
            f'<a href="{edit_profile_url}" '
            f'class="admin-action-btn admin-btn-edit" '
            f'style="display: inline-flex; align-items: center; justify-content: center; gap: 6px; '
            f'background: linear-gradient(135deg, #17a2b8, #138496); color: white; padding: 8px 12px; '
            f'text-decoration: none; border-radius: 6px; font-size: 11px; font-weight: 500; '
            f'border: none; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 2px 4px rgba(23, 162, 184, 0.2); '
            f'white-space: nowrap; margin: 0;">'
            f'<i class="fas fa-edit" style="font-size: 12px;"></i> Edit Profile</a>'
        )
        
        # Task status button - use direct URL
        task_url = f'/auth/task-status/?user_id={obj.id}'
        actions_html.append(
            f'<a href="{task_url}" '
            f'class="admin-action-btn admin-btn-tasks" '
            f'style="display: inline-flex; align-items: center; justify-content: center; gap: 6px; '
            f'background: linear-gradient(135deg, #ffc107, #e0a800); color: #212529; padding: 8px 12px; '
            f'text-decoration: none; border-radius: 6px; font-size: 11px; font-weight: 500; '
            f'border: none; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 2px 4px rgba(255, 193, 7, 0.2); '
            f'white-space: nowrap; margin: 0;">'
            f'<i class="fas fa-tasks" style="font-size: 12px;"></i> Tasks</a>'
        )
        
        actions_html.append('</div>')
        
        return mark_safe(''.join(actions_html))
    user_actions.short_description = 'Actions'
    
    # Bulk Actions
    def activate_users(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} users have been activated.')
    activate_users.short_description = "Activate selected users"
    
    def deactivate_users(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} users have been deactivated.')
    deactivate_users.short_description = "Deactivate selected users"
    
    def export_users_csv(self, request, queryset):
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="users_export.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Username', 'Email', 'First Name', 'Last Name', 'Role', 'Organization', 'Is Active', 'Date Joined'])
        
        for user in queryset:
            role = user.profile.get_role_display() if hasattr(user, 'profile') else 'No Role'
            organization = user.profile.organization if hasattr(user, 'profile') and user.profile.organization else 'N/A'
            writer.writerow([
                user.username,
                user.email,
                user.first_name,
                user.last_name,
                role,
                organization,
                user.is_active,
                user.date_joined.strftime('%Y-%m-%d %H:%M:%S')
            ])
        
        return response
    export_users_csv.short_description = "Export selected users to CSV"
    
    def bulk_role_assignment(self, request, queryset):
        # This would typically redirect to a custom form
        self.message_user(request, f'Bulk role assignment for {queryset.count()} users.')
    bulk_role_assignment.short_description = "Bulk assign roles"
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('impersonate/<int:user_id>/', self.admin_site.admin_view(self.impersonate_user), name='impersonate_user'),
            path('stop-impersonation/', self.admin_site.admin_view(self.stop_impersonation), name='stop_impersonation'),
            path('bulk-import/', self.admin_site.admin_view(self.bulk_import_view), name='bulk_import_users'),
            path('analytics/', self.admin_site.admin_view(self.analytics_view), name='user_analytics'),
        ]
        return custom_urls + urls
    
    def impersonate_user(self, request, user_id):
        if not request.user.is_superuser:
            raise PermissionDenied
        
        user = get_object_or_404(User, id=user_id)
        # Store original user in session
        request.session['original_user_id'] = request.user.id
        request.session['impersonated_user_id'] = user.id
        
        messages.success(request, f'Now impersonating {user.username}')
        return HttpResponseRedirect(reverse('authentication:dashboard'))
    
    def stop_impersonation(self, request):
        """Stop impersonating and return to original user."""
        if 'original_user_id' in request.session:
            original_user_id = request.session.pop('original_user_id')
            request.session.pop('impersonated_user_id', None)
            
            try:
                original_user = User.objects.get(id=original_user_id)
                messages.success(request, f'Stopped impersonating. Back to {original_user.username}')
            except User.DoesNotExist:
                messages.error(request, 'Original user not found.')
            
            return HttpResponseRedirect(reverse('admin:auth_user_changelist'))
        else:
            messages.error(request, 'No active impersonation session.')
            return HttpResponseRedirect(reverse('admin:auth_user_changelist'))
    
    def bulk_import_view(self, request):
        # Custom view for bulk user import
        return HttpResponseRedirect(reverse('admin:auth_user_changelist'))
    
    def analytics_view(self, request):
        # Custom view for user analytics
        return HttpResponseRedirect(reverse('admin:auth_user_changelist'))

# Enhanced User Task Admin
@admin.register(UserTask)
class UserTaskAdmin(admin.ModelAdmin):
    list_display = ('user', 'task_type_display', 'status', 'progress_percentage', 'completed_at', 'created_at')
    list_filter = ('status', 'task_type', 'created_at', 'completed_at')
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('progress_percentage', 'created_at', 'updated_at')
    list_per_page = 50
    
    fieldsets = (
        ('Task Information', {
            'fields': ('user', 'task_type', 'status')
        }),
        ('Progress Details', {
            'fields': ('progress_percentage', 'completed_at', 'notes')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def task_type_display(self, obj):
        return obj.get_task_type_display()
    task_type_display.short_description = 'Task Type'
    
    def progress_percentage(self, obj):
        return f"{obj.progress_percentage}%"
    progress_percentage.short_description = 'Progress'
    
    # Bulk Actions
    def mark_completed(self, request, queryset):
        from django.utils import timezone
        updated = queryset.update(status='completed', completed_at=timezone.now())
        self.message_user(request, f'{updated} tasks have been marked as completed.')
    mark_completed.short_description = "Mark selected tasks as completed"
    
    def mark_pending(self, request, queryset):
        updated = queryset.update(status='pending', completed_at=None)
        self.message_user(request, f'{updated} tasks have been marked as pending.')
    mark_pending.short_description = "Mark selected tasks as pending"
    
    def export_tasks_csv(self, request, queryset):
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="user_tasks_export.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['User', 'Task Type', 'Status', 'Progress', 'Completed At', 'Created At'])
        
        for task in queryset:
            writer.writerow([
                task.user.username,
                task.get_task_type_display(),
                task.get_status_display(),
                f"{task.progress_percentage}%",
                task.completed_at.strftime('%Y-%m-%d %H:%M:%S') if task.completed_at else 'N/A',
                task.created_at.strftime('%Y-%m-%d %H:%M:%S')
            ])
        
        return response
    export_tasks_csv.short_description = "Export selected tasks to CSV"

# Custom Admin Site Configuration
admin.site.site_header = "Awards Ceremony Admin Panel"
admin.site.site_title = "Awards Ceremony Administration"
admin.site.index_title = "Welcome to Awards Ceremony Administration"

# Add custom CSS for better button styling
class Media:
    css = {
        'all': ('admin/css/custom_admin.css', 'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css')
    }

# Re-register User with enhanced admin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)

# Register additional models for enhanced admin panel
from ceremonies.models import Ceremony, Category
from ceremonies.admin import CategoryAdmin  # Import the correct CategoryAdmin
from payments.models import Payment



# Enhanced Ceremony Admin
class CeremonyAdmin(admin.ModelAdmin):
    list_display = ('name', 'event_date', 'venue', 'is_active', 'total_nominations', 'ceremony_actions')
    list_filter = ('is_active', 'event_date', 'created_at')
    search_fields = ('name', 'description', 'venue')
    readonly_fields = ('total_nominations', 'created_at', 'updated_at')
    list_per_page = 25
    
    class Media:
        css = {
            'all': ('admin/css/custom_admin.css', 'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css')
        }
        js = ('admin/js/custom_admin.js',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'event_date', 'venue')
        }),
        ('Nomination Period', {
            'fields': ('nomination_start_date', 'nomination_end_date')
        }),
        ('Jury Period', {
            'fields': ('jury_start_date', 'jury_end_date')
        }),
        ('Status & Settings', {
            'fields': ('is_active', 'created_at', 'updated_at')
        }),
    )
    
    def total_nominations(self, obj):
        return obj.nominations.count()
    total_nominations.short_description = 'Nominations'
    
    def ceremony_actions(self, obj):
        actions_html = []
        
        # Create a container div for better organization
        actions_html.append('<div class="admin-actions-container" style="display: flex; flex-direction: column; gap: 6px; min-width: 110px;">')
        
        actions_html.append(
            f'<a href="?action=view_nominations&ceremony_id={obj.id}" '
            f'class="admin-action-btn admin-btn-nominations" '
            f'style="display: inline-flex; align-items: center; justify-content: center; gap: 6px; '
            f'background: linear-gradient(135deg, #007bff, #0056b3); color: white; padding: 8px 12px; '
            f'text-decoration: none; border-radius: 6px; font-size: 11px; font-weight: 500; '
            f'border: none; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 2px 4px rgba(0, 123, 255, 0.2); '
            f'white-space: nowrap; margin: 0;">'
            f'<i class="fas fa-clipboard-list" style="font-size: 12px;"></i> Nominations</a>'
        )
        
        actions_html.append(
            f'<a href="?action=manage_media&ceremony_id={obj.id}" '
            f'class="admin-action-btn admin-btn-media" '
            f'style="display: inline-flex; align-items: center; justify-content: center; gap: 6px; '
            f'background: linear-gradient(135deg, #28a745, #20c997); color: white; padding: 8px 12px; '
            f'text-decoration: none; border-radius: 6px; font-size: 11px; font-weight: 500; '
            f'border: none; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 2px 4px rgba(40, 167, 69, 0.2); '
            f'white-space: nowrap; margin: 0;">'
            f'<i class="fas fa-folder-open" style="font-size: 12px;"></i> Media</a>'
        )
        
        actions_html.append('</div>')
        
        return mark_safe(''.join(actions_html))
    ceremony_actions.short_description = 'Actions'

# CategoryAdmin is imported from ceremonies.admin to avoid conflicts

# Enhanced Payment Admin
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'payment_method', 'status', 'created_at', 'payment_actions')
    list_filter = ('status', 'payment_method', 'created_at')
    search_fields = ('user__username', 'user__email', 'transaction_id')
    readonly_fields = ('transaction_id', 'created_at', 'updated_at')
    list_per_page = 25
    
    class Media:
        css = {
            'all': ('admin/css/custom_admin.css', 'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css')
        }
        js = ('admin/js/custom_admin.js',)
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('view-receipt/<int:payment_id>/', self.admin_site.admin_view(self.view_receipt), name='view_receipt'),
        ]
        return custom_urls + urls
    
    def changelist_view(self, request, extra_context=None):
        """Override to handle custom actions"""
        if 'action' in request.GET and request.GET['action'] == 'view_receipt':
            payment_id = request.GET.get('payment_id')
            if payment_id:
                return self.view_receipt(request, payment_id)
        return super().changelist_view(request, extra_context)
    
    def view_receipt(self, request, payment_id):
        """Generate and display payment receipt"""
        from django.shortcuts import get_object_or_404
        from django.http import HttpResponse
        from payments.models import Payment
        from authentication.pdf_utils import generate_payment_receipt_pdf
        
        try:
            payment = get_object_or_404(Payment, id=payment_id)
            
            # Prepare payment data for receipt
            payment_data = {
                'receipt_number': f"RCP-{payment.id:06d}",
                'transaction_id': payment.transaction_id,
                'customer_name': payment.user.get_full_name() or payment.user.username,
                'customer_email': payment.user.email,
                'amount': payment.amount,
                'currency': payment.currency,
                'payment_method': payment.get_payment_method_display(),
                'payment_date': payment.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'description': payment.get_description() if hasattr(payment, 'get_description') else f"Payment for {payment.get_payment_type_display()}",
                'status': payment.get_status_display(),
            }
            
            # Generate PDF receipt
            pdf_content = generate_payment_receipt_pdf(payment_data)
            
            # Create HTTP response with PDF
            response = HttpResponse(pdf_content, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="receipt_{payment.transaction_id}.pdf"'
            
            return response
            
        except Exception as e:
            from django.contrib import messages
            messages.error(request, f'Error generating receipt: {str(e)}')
            return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/admin/payments/payment/'))
    
    def payment_actions(self, obj):
        actions_html = []
        
        # Create a container div for better organization
        actions_html.append('<div class="admin-actions-container" style="display: flex; flex-direction: column; gap: 6px; min-width: 110px;">')
        
        if obj.status == 'pending':
            actions_html.append(
                f'<a href="?action=mark_paid&payment_id={obj.id}" '
                f'class="admin-action-btn admin-btn-paid" '
                f'style="display: inline-flex; align-items: center; justify-content: center; gap: 6px; '
                f'background: linear-gradient(135deg, #28a745, #20c997); color: white; padding: 8px 12px; '
                f'text-decoration: none; border-radius: 6px; font-size: 11px; font-weight: 500; '
                f'border: none; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 2px 4px rgba(40, 167, 69, 0.2); '
                f'white-space: nowrap; margin: 0;">'
                f'<i class="fas fa-check-circle" style="font-size: 12px;"></i> Mark Paid</a>'
            )
        
        actions_html.append(
            f'<a href="?action=view_receipt&payment_id={obj.id}" '
            f'class="admin-action-btn admin-btn-receipt" '
            f'style="display: inline-flex; align-items: center; justify-content: center; gap: 6px; '
            f'background: linear-gradient(135deg, #007bff, #0056b3); color: white; padding: 8px 12px; '
            f'text-decoration: none; border-radius: 6px; font-size: 11px; font-weight: 500; '
            f'border: none; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 2px 4px rgba(0, 123, 255, 0.2); '
            f'white-space: nowrap; margin: 0;">'
            f'<i class="fas fa-receipt" style="font-size: 12px;"></i> Receipt</a>'
        )
        
        actions_html.append('</div>')
        
        return mark_safe(''.join(actions_html))
    payment_actions.short_description = 'Actions'
    
    # Bulk Actions
    def mark_paid(self, request, queryset):
        from django.utils import timezone
        updated = queryset.update(status='completed', completed_at=timezone.now())
        self.message_user(request, f'{updated} payments have been marked as paid.')
    mark_paid.short_description = "Mark selected payments as paid"
    
    def mark_failed(self, request, queryset):
        updated = queryset.update(status='failed')
        self.message_user(request, f'{updated} payments have been marked as failed.')
    mark_failed.short_description = "Mark selected payments as failed"
    
    def export_payments_csv(self, request, queryset):
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="payments_export.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['User', 'Amount', 'Payment Method', 'Status', 'Transaction ID', 'Created At'])
        
        for payment in queryset:
            writer.writerow([
                payment.user.username,
                payment.amount,
                payment.get_payment_method_display(),
                payment.get_status_display(),
                payment.transaction_id,
                payment.created_at.strftime('%Y-%m-%d %H:%M:%S')
            ])
        
        return response
    export_payments_csv.short_description = "Export selected payments to CSV"

# Register enhanced admin classes (only if not already registered)
try:
    admin.site.unregister(Ceremony)
    admin.site.register(Ceremony, CeremonyAdmin)
except admin.sites.NotRegistered:
    admin.site.register(Ceremony, CeremonyAdmin)

try:
    admin.site.unregister(Category)
    admin.site.register(Category, CategoryAdmin)
except admin.sites.NotRegistered:
    admin.site.register(Category, CategoryAdmin)

try:
    admin.site.unregister(Payment)
    admin.site.register(Payment, PaymentAdmin)
except admin.sites.NotRegistered:
    admin.site.register(Payment, PaymentAdmin)

# Enhanced Email Template Admin
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'template_type', 'subject', 'is_active', 'created_at')
    list_filter = ('template_type', 'is_active', 'created_at')
    search_fields = ('name', 'subject', 'body')
    readonly_fields = ('created_at', 'updated_at')
    list_per_page = 25
    
    fieldsets = (
        ('Template Information', {
            'fields': ('name', 'template_type', 'subject', 'body')
        }),
        ('Settings', {
            'fields': ('is_active', 'variables')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('preview/<int:template_id>/', self.admin_site.admin_view(self.preview_template), name='preview_template'),
        ]
        return custom_urls + urls
    
    def preview_template(self, request, template_id):
        """Preview email template"""
        from django.shortcuts import get_object_or_404
        from django.http import HttpResponse
        
        template = get_object_or_404(EmailTemplate, id=template_id)
        
        # Create a simple HTML preview
        html_content = f"""
        <html>
        <head>
            <title>Email Template Preview</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .preview-container {{ max-width: 600px; margin: 0 auto; }}
                .subject {{ font-weight: bold; color: #333; margin-bottom: 20px; }}
                .body {{ line-height: 1.6; }}
            </style>
        </head>
        <body>
            <div class="preview-container">
                <h2>Email Template Preview</h2>
                <div class="subject"><strong>Subject:</strong> {template.subject}</div>
                <div class="body">{template.body}</div>
            </div>
        </body>
        </html>
        """
        
        return HttpResponse(html_content, content_type='text/html')

# Enhanced System Setting Admin
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = ('key', 'setting_type', 'category', 'is_public', 'updated_at')
    list_filter = ('setting_type', 'category', 'is_public')
    search_fields = ('key', 'description')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Setting Information', {
            'fields': ('key', 'value', 'setting_type', 'description')
        }),
        ('Access Control', {
            'fields': ('is_public', 'category')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

# Enhanced Audit Log Admin
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'model_name', 'object_repr', 'timestamp')
    list_filter = ('action', 'model_name', 'timestamp')
    search_fields = ('user__username', 'object_repr', 'ip_address')
    readonly_fields = ('user', 'action', 'model_name', 'object_id', 'object_repr', 'ip_address', 'user_agent', 'details', 'timestamp')
    list_per_page = 50
    
    def has_add_permission(self, request):
        return False  # Audit logs should not be manually created
    
    def has_change_permission(self, request, obj=None):
        return False  # Audit logs should not be modified
    
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser  # Only superusers can delete audit logs

# Enhanced System Notification Admin
class SystemNotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'notification_type', 'priority', 'is_active', 'created_at')
    list_filter = ('notification_type', 'priority', 'is_active', 'created_at')
    search_fields = ('title', 'message')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Notification Information', {
            'fields': ('title', 'message', 'notification_type', 'priority')
        }),
        ('Targeting', {
            'fields': ('target_roles', 'target_users')
        }),
        ('Scheduling', {
            'fields': ('is_active', 'scheduled_at', 'expires_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

# Register the new admin classes
# Support Ticket Admin
class SupportTicketAttachmentInline(admin.TabularInline):
    model = SupportTicketAttachment
    extra = 0
    readonly_fields = ('original_filename', 'file_size', 'file_type', 'uploaded_at')
    fields = ('file', 'original_filename', 'file_size', 'file_type', 'uploaded_at')
    
    def has_add_permission(self, request, obj=None):
        return False

class SupportTicketResponseInline(admin.TabularInline):
    model = SupportTicketResponse
    extra = 0
    readonly_fields = ('author', 'created_at')
    fields = ('message', 'is_internal', 'author', 'created_at')
    
    def has_add_permission(self, request, obj=None):
        return True

@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = [
        'ticket_id', 'user', 'subject', 'issue_type', 'priority', 
        'status', 'created_at', 'assigned_to', 'ticket_actions'
    ]
    list_filter = [
        'status', 'priority', 'issue_type', 'created_at', 
        'assigned_to', 'is_spam'
    ]
    search_fields = [
        'ticket_id', 'subject', 'message', 'user__username', 
        'user__email', 'full_name', 'email'
    ]
    readonly_fields = [
        'ticket_id', 'created_at', 'updated_at', 'resolved_at',
        'ip_address', 'user_agent', 'is_spam'
    ]
    list_per_page = 25
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Ticket Information', {
            'fields': ('ticket_id', 'subject', 'message', 'issue_type', 'priority', 'status')
        }),
        ('User Information', {
            'fields': ('user', 'full_name', 'email', 'phone_number')
        }),
        ('Related Objects', {
            'fields': ('payment', 'nomination'),
            'classes': ('collapse',)
        }),
        ('Assignment', {
            'fields': ('assigned_to', 'resolved_at')
        }),
        ('Metadata', {
            'fields': ('ip_address', 'user_agent', 'is_spam'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    inlines = [SupportTicketAttachmentInline, SupportTicketResponseInline]
    
    actions = [
        'mark_open', 'mark_in_progress', 'mark_resolved', 'mark_closed',
        'assign_to_me', 'mark_as_spam', 'export_tickets_csv'
    ]
    
    class Media:
        css = {
            'all': (
                'admin/css/custom_admin.css', 
                'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css',
                'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css'
            )
        }
        js = (
            'admin/js/custom_admin.js',
            'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js'
        )
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('ajax/resolve-ticket/<int:ticket_id>/', self.admin_site.admin_view(self.resolve_ticket_ajax), name='resolve_ticket_ajax'),
            path('ajax/delete-ticket/<int:ticket_id>/', self.admin_site.admin_view(self.delete_ticket_ajax), name='delete_ticket_ajax'),
        ]
        return custom_urls + urls
    
    def ticket_actions(self, obj):
        """Display dropdown action menu for the ticket"""
        view_url = reverse('payments:support_ticket_detail', args=[obj.id])
        reply_url = reverse('admin:authentication_supportticket_change', args=[obj.id])
        resolve_url = reverse('admin:authentication_supportticket_change', args=[obj.id])
        delete_url = reverse('admin:authentication_supportticket_delete', args=[obj.id])
        
        dropdown_html = f'''
        <div class="dropdown">
            <button class="btn btn-sm btn-outline-secondary dropdown-toggle" type="button" 
                    id="dropdownMenu{obj.id}" data-bs-toggle="dropdown" aria-expanded="false">
                <i class="fas fa-cog"></i> Actions
            </button>
            <ul class="dropdown-menu" aria-labelledby="dropdownMenu{obj.id}">
                <li>
                    <a class="dropdown-item action-view" href="{view_url}" target="_blank">
                        <i class="fas fa-eye text-primary tf-bold"></i> 📄 View Ticket
                    </a>
                </li>
                <li>
                    <a class="dropdown-item action-reply" href="{reply_url}">
                        <i class="fas fa-reply text-info tf-bold"></i> ✉️ Reply
                    </a>
                </li>
                <li>
                    <hr class="dropdown-divider">
                </li>
                <li>
                    <a class="dropdown-item resolve-ticket action-resolve" href="#" data-ticket-id="{obj.id}" data-ticket-status="{obj.status}">
                        <i class="fas fa-check text-success tf-bold"></i> ✅ Mark as Resolved
                    </a>
                </li>
                <li>
                    <hr class="dropdown-divider">
                </li>
                <li>
                    <a class="dropdown-item delete-ticket text-danger action-delete" href="#" data-ticket-id="{obj.id}" data-ticket-subject="{obj.subject}">
                        <i class="fas fa-trash tf-bold"></i> 🗑️ Delete
                    </a>
                </li>
            </ul>
        </div>
        '''
        
        return format_html(dropdown_html)
    ticket_actions.short_description = 'Actions'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'user', 'payment', 'nomination', 'assigned_to'
        ).prefetch_related('attachments', 'responses')
    
    def mark_open(self, request, queryset):
        updated = queryset.update(status='open')
        self.message_user(request, f'{updated} ticket(s) marked as open.')
    mark_open.short_description = 'Mark selected tickets as open'
    
    def mark_in_progress(self, request, queryset):
        updated = queryset.update(status='in_progress')
        self.message_user(request, f'{updated} ticket(s) marked as in progress.')
    mark_in_progress.short_description = 'Mark selected tickets as in progress'
    
    def mark_resolved(self, request, queryset):
        from django.utils import timezone
        updated = queryset.update(status='resolved', resolved_at=timezone.now())
        self.message_user(request, f'{updated} ticket(s) marked as resolved.')
    mark_resolved.short_description = 'Mark selected tickets as resolved'
    
    def mark_closed(self, request, queryset):
        updated = queryset.update(status='closed')
        self.message_user(request, f'{updated} ticket(s) marked as closed.')
    mark_closed.short_description = 'Mark selected tickets as closed'
    
    def assign_to_me(self, request, queryset):
        updated = queryset.update(assigned_to=request.user, status='in_progress')
        self.message_user(request, f'{updated} ticket(s) assigned to you.')
    assign_to_me.short_description = 'Assign selected tickets to me'
    
    def mark_as_spam(self, request, queryset):
        updated = queryset.update(is_spam=True, status='closed')
        self.message_user(request, f'{updated} ticket(s) marked as spam.')
    mark_as_spam.short_description = 'Mark selected tickets as spam'
    
    def export_tickets_csv(self, request, queryset):
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="support_tickets.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Ticket ID', 'Subject', 'User', 'Email', 'Issue Type', 'Priority', 
            'Status', 'Created', 'Assigned To', 'Resolved'
        ])
        
        for ticket in queryset:
            writer.writerow([
                ticket.ticket_id,
                ticket.subject,
                ticket.user.username if ticket.user else ticket.full_name,
                ticket.email,
                ticket.get_issue_type_display(),
                ticket.get_priority_display(),
                ticket.get_status_display(),
                ticket.created_at.strftime('%Y-%m-%d %H:%M'),
                ticket.assigned_to.get_full_name() if ticket.assigned_to else 'Unassigned',
                ticket.resolved_at.strftime('%Y-%m-%d %H:%M') if ticket.resolved_at else ''
            ])
        
        return response
    export_tickets_csv.short_description = 'Export selected tickets to CSV'
    
    @method_decorator(csrf_exempt)
    def resolve_ticket_ajax(self, request, ticket_id):
        """AJAX view to resolve a support ticket."""
        if request.method != 'POST':
            return JsonResponse({'success': False, 'error': 'Invalid request method'})
        
        try:
            ticket = SupportTicket.objects.get(id=ticket_id)
            ticket.status = 'resolved'
            ticket.resolved_at = timezone.now()
            ticket.save()
            
            return JsonResponse({
                'success': True, 
                'message': f'Ticket {ticket.ticket_id} marked as resolved',
                'new_status': 'resolved'
            })
        except SupportTicket.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Ticket not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    @method_decorator(csrf_exempt)
    def delete_ticket_ajax(self, request, ticket_id):
        """AJAX view to delete a support ticket."""
        if request.method != 'POST':
            return JsonResponse({'success': False, 'error': 'Invalid request method'})
        
        try:
            ticket = SupportTicket.objects.get(id=ticket_id)
            ticket_id_str = ticket.ticket_id
            ticket.delete()
            
            return JsonResponse({
                'success': True, 
                'message': f'Ticket {ticket_id_str} deleted successfully'
            })
        except SupportTicket.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Ticket not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})

@admin.register(SupportTicketAttachment)
class SupportTicketAttachmentAdmin(admin.ModelAdmin):
    list_display = ['ticket', 'original_filename', 'file_size', 'file_type', 'uploaded_at']
    list_filter = ['file_type', 'uploaded_at']
    search_fields = ['ticket__ticket_id', 'original_filename']
    readonly_fields = ['ticket', 'original_filename', 'file_size', 'file_type', 'uploaded_at']
    
    def has_add_permission(self, request):
        return False

@admin.register(SupportTicketResponse)
class SupportTicketResponseAdmin(admin.ModelAdmin):
    list_display = ['ticket', 'author', 'is_internal', 'created_at']
    list_filter = ['is_internal', 'created_at']
    search_fields = ['ticket__ticket_id', 'author__username', 'message']
    readonly_fields = ['created_at']

admin.site.register(EmailTemplate, EmailTemplateAdmin)
admin.site.register(SystemSetting, SystemSettingAdmin)
admin.site.register(AuditLog, AuditLogAdmin)
admin.site.register(SystemNotification, SystemNotificationAdmin)

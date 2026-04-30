from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import CertificateTemplate, Certificate, EmailTemplate, CertificateGeneration


@admin.register(CertificateTemplate)
class CertificateTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'created_by', 'created_at', 'certificate_count']
    list_filter = ['is_active', 'created_by', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'is_active', 'created_by')
        }),
        ('Template Content', {
            'fields': ('template_html', 'template_css')
        }),
        ('Template Variables', {
            'fields': ('template_variables',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def certificate_count(self, obj):
        count = obj.certificate_set.count()
        if count > 0:
            url = reverse('admin:certificates_certificate_changelist') + f'?template__id__exact={obj.id}'
            return format_html('<a href="{}">{} certificates</a>', url, count)
        return '0 certificates'
    certificate_count.short_description = 'Certificates Generated'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = [
        'certificate_id', 'recipient_name', 'award_title', 
        'ceremony_name', 'is_verified', 'created_at'
    ]
    list_filter = ['is_verified', 'ceremony_date', 'created_at', 'template']
    search_fields = [
        'certificate_id', 'recipient_name', 'award_title', 
        'ceremony_name', 'nomination__award_name'
    ]
    readonly_fields = ['certificate_id', 'created_at', 'qr_code_preview']
    
    fieldsets = (
        ('Certificate Information', {
            'fields': ('certificate_id', 'nomination', 'template')
        }),
        ('Certificate Content', {
            'fields': ('recipient_name', 'award_title', 'ceremony_name', 'ceremony_date')
        }),
        ('Generated Files', {
            'fields': ('pdf_file', 'thumbnail')
        }),
        ('Verification', {
            'fields': ('qr_code_preview', 'verification_url', 'is_verified')
        }),
        ('Timestamps', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def qr_code_preview(self, obj):
        if obj.qr_code_data:
            return format_html('<img src="{}" width="100" height="100" />', obj.qr_code_data)
        return 'No QR code generated'
    qr_code_preview.short_description = 'QR Code'
    
    actions = ['regenerate_qr_codes', 'mark_verified', 'mark_unverified']
    
    def regenerate_qr_codes(self, request, queryset):
        count = 0
        for certificate in queryset:
            certificate.generate_qr_code()
            count += 1
        self.message_user(request, f'QR codes regenerated for {count} certificates.')
    regenerate_qr_codes.short_description = "Regenerate QR codes"
    
    def mark_verified(self, request, queryset):
        updated = queryset.update(is_verified=True)
        self.message_user(request, f'{updated} certificates were marked as verified.')
    mark_verified.short_description = "Mark as verified"
    
    def mark_unverified(self, request, queryset):
        updated = queryset.update(is_verified=False)
        self.message_user(request, f'{updated} certificates were marked as unverified.')
    mark_unverified.short_description = "Mark as unverified"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('nomination', 'template')


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'template_type', 'is_active', 'created_by', 'created_at']
    list_filter = ['template_type', 'is_active', 'created_by', 'created_at']
    search_fields = ['name', 'subject', 'html_content']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'template_type', 'is_active', 'created_by')
        }),
        ('Email Content', {
            'fields': ('subject', 'html_content', 'text_content')
        }),
        ('Template Variables', {
            'fields': ('template_variables',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by')


@admin.register(CertificateGeneration)
class CertificateGenerationAdmin(admin.ModelAdmin):
    list_display = [
        'ceremony', 'template', 'status', 'progress', 
        'initiated_by', 'started_at', 'completed_at'
    ]
    list_filter = ['status', 'ceremony', 'template', 'started_at']
    search_fields = ['ceremony__name', 'template__name', 'initiated_by__username']
    readonly_fields = [
        'started_at', 'completed_at', 'progress', 
        'total_certificates', 'completed_certificates', 'failed_certificates'
    ]
    
    fieldsets = (
        ('Job Information', {
            'fields': ('ceremony', 'template', 'initiated_by', 'status')
        }),
        ('Progress', {
            'fields': (
                'total_certificates', 'completed_certificates', 
                'failed_certificates', 'progress'
            )
        }),
        ('Error Information', {
            'fields': ('error_message',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('started_at', 'completed_at'),
            'classes': ('collapse',)
        }),
    )
    
    def progress(self, obj):
        percentage = obj.get_progress_percentage()
        color = 'green' if obj.status == 'completed' else 'orange'
        if obj.status == 'failed':
            color = 'red'
        
        return format_html(
            '<div style="width: 100px; background-color: #f0f0f0; border-radius: 3px;">'
            '<div style="width: {}%; background-color: {}; height: 20px; border-radius: 3px; text-align: center; color: white; font-size: 12px; line-height: 20px;">'
            '{:.1f}%'
            '</div></div>',
            percentage, color, percentage
        )
    progress.short_description = 'Progress'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'ceremony', 'template', 'initiated_by'
        )


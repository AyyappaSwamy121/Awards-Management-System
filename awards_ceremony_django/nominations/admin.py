from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages
from django.shortcuts import render, redirect
from django.http import HttpResponseRedirect
from django.urls import path
from django import forms
from django.contrib.auth.models import User
from django.db.models import Count, Q
from .models import Nomination, JuryScore, NominationDocument, Archive


class JudgeCountFilter(admin.SimpleListFilter):
    """Filter nominations by number of assigned judges"""
    title = 'Assigned Judges'
    parameter_name = 'assigned_judges_count'
    
    def lookups(self, request, model_admin):
        return (
            ('0', 'No judges assigned'),
            ('1', '1 judge assigned'),
            ('2', '2 judges assigned'),
            ('3', '3 judges assigned'),
            ('4', '4 judges assigned'),
            ('5', '5 judges assigned'),
            ('1-2', '1-2 judges assigned'),
            ('3-5', '3-5 judges assigned'),
        )
    
    def queryset(self, request, queryset):
        if self.value() == '0':
            return queryset.annotate(judge_count=Count('jury_scores')).filter(judge_count=0)
        elif self.value() == '1':
            return queryset.annotate(judge_count=Count('jury_scores')).filter(judge_count=1)
        elif self.value() == '2':
            return queryset.annotate(judge_count=Count('jury_scores')).filter(judge_count=2)
        elif self.value() == '3':
            return queryset.annotate(judge_count=Count('jury_scores')).filter(judge_count=3)
        elif self.value() == '4':
            return queryset.annotate(judge_count=Count('jury_scores')).filter(judge_count=4)
        elif self.value() == '5':
            return queryset.annotate(judge_count=Count('jury_scores')).filter(judge_count=5)
        elif self.value() == '1-2':
            return queryset.annotate(judge_count=Count('jury_scores')).filter(judge_count__in=[1, 2])
        elif self.value() == '3-5':
            return queryset.annotate(judge_count=Count('jury_scores')).filter(judge_count__in=[3, 4, 5])


class BulkJudgeAssignmentForm(forms.Form):
    """Form for bulk judge assignment"""
    judges = forms.ModelMultipleChoiceField(
        queryset=User.objects.filter(profile__role='judge'),
        widget=forms.CheckboxSelectMultiple,
        help_text="Select up to 5 judges to assign"
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Check if there are any judges available
        judge_count = User.objects.filter(profile__role='judge').count()
        if judge_count == 0:
            self.fields['judges'].help_text = "No judges available. Please create users with judge role first."
            self.fields['judges'].widget.attrs['disabled'] = 'disabled'
    
    def clean_judges(self):
        judges = self.cleaned_data['judges']
        if len(judges) > 5:
            raise forms.ValidationError("You can only select up to 5 judges at a time.")
        if len(judges) == 0:
            raise forms.ValidationError("Please select at least one judge.")
        return judges


@admin.register(Nomination)
class NominationAdmin(admin.ModelAdmin):
    list_display = [
        'award_name', 'nominee', 'category', 'ceremony', 
        'status', 'payment_status', 'submitted_at', 'assigned_judges_count'
    ]
    list_filter = [
        'status', 'payment_status', 'ceremony', 'category', 
        'submitted_at', 'reviewed_at', 'proposer_type', 'industry',
        JudgeCountFilter
    ]
    search_fields = [
        'award_name', 'nominee__username', 'nominee__email',
        'nominator__username', 'company_name', 'description',
        'proposer_full_name', 'nominee_full_name'
    ]
    readonly_fields = ['submitted_at', 'reviewed_at', 'assigned_judges_count']
    change_list_template = 'admin/nominations/nomination/change_list.html'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('ceremony', 'category', 'nominee', 'nominator')
        }),
        ('Award Information', {
            'fields': ('industry', 'proposer_type', 'award_name', 'description', 'achievements')
        }),
        ('Award Proposer Details', {
            'fields': (
                'proposer_prefix', 'proposer_full_name', 'proposer_position', 
                'proposer_institution', 'proposer_whatsapp', 'proposer_email'
            )
        }),
        ('Nominee Details', {
            'fields': (
                'nominee_prefix', 'nominee_full_name', 'nominee_gender',
                'nominee_position', 'nominee_designation', 'nominee_institution',
                'nominee_mobile', 'nominee_email', 'nominee_experience_year',
                'nominee_experience_month', 'nominee_address', 'nominee_city',
                'nominee_district', 'nominee_state', 'nominee_pincode'
            )
        }),
        ('Documents', {
            'fields': ('nominee_photo', 'nominee_resume')
        }),
        ('Justification', {
            'fields': ('justification_video_link', 'justification_statement')
        }),
        ('Other Information', {
            'fields': ('other_awards', 'other_achievements'),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('status', 'payment_status', 'reviewer', 'assigned_judges', 'assigned_judge')
        }),
        ('Supporting Documents', {
            'fields': ('supporting_documents',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('submitted_at', 'reviewed_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = [
        'approve_nominations', 'reject_nominations', 'mark_as_winners',
        'assign_multiple_judges', 'bulk_assign_judges', 'remove_all_judges'
    ]
    
    def assigned_judges_count(self, obj):
        """Display count of assigned judges"""
        count = obj.jury_scores.count()
        if count == 0:
            return format_html('<span style="color: red;">0 judges</span>')
        elif count <= 2:
            return format_html('<span style="color: orange;">{} judges</span>', count)
        else:
            return format_html('<span style="color: green;">{} judges</span>', count)
    assigned_judges_count.short_description = 'Assigned Judges'
    
    def approve_nominations(self, request, queryset):
        updated = queryset.update(
            status='approved',
            reviewed_at=timezone.now(),
            reviewer=request.user
        )
        
        # Send approval emails to nominees
        from authentication.email_utils import send_nomination_approval_email
        email_sent_count = 0
        
        for nomination in queryset:
            try:
                if send_nomination_approval_email(nomination):
                    email_sent_count += 1
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to send approval email for nomination {nomination.id}: {str(e)}")
        
        # Prepare success message
        message_parts = [f'{updated} nominations were approved.']
        if email_sent_count > 0:
            message_parts.append(f'{email_sent_count} approval emails sent.')
        
        self.message_user(request, ' '.join(message_parts))
    approve_nominations.short_description = "Approve selected nominations"
    
    def reject_nominations(self, request, queryset):
        updated = queryset.update(
            status='rejected',
            reviewed_at=timezone.now(),
            reviewer=request.user
        )
        self.message_user(request, f'{updated} nominations were rejected.')
    reject_nominations.short_description = "Reject selected nominations"
    
    def mark_as_winners(self, request, queryset):
        updated = queryset.update(
            status='winner',
            reviewed_at=timezone.now(),
            reviewer=request.user
        )
        self.message_user(request, f'{updated} nominations were marked as winners.')
    mark_as_winners.short_description = "Mark selected nominations as winners"
    
    def assign_multiple_judges(self, request, queryset):
        """Assign multiple judges to selected nominations"""
        # Check if any nominations are selected
        if not queryset.exists():
            self.message_user(request, "Please select at least one nomination to perform this action.", level=messages.ERROR)
            return HttpResponseRedirect(request.get_full_path())
        
        # Check if there are any judges available
        judge_count = User.objects.filter(profile__role='judge').count()
        if judge_count == 0:
            self.message_user(request, "No judges available. Please create users with judge role first.", level=messages.ERROR)
            return HttpResponseRedirect(request.get_full_path())
            
        if 'apply' in request.POST:
            form = BulkJudgeAssignmentForm(request.POST)
            if form.is_valid():
                judges = form.cleaned_data['judges']
                nominations = queryset
                assigned_count = 0
                
                for nomination in nominations:
                    # Remove existing judge assignments
                    nomination.jury_scores.all().delete()
                    
                    # Assign new judges
                    for judge in judges:
                        JuryScore.objects.create(
                            nomination=nomination,
                            jury_member=judge,
                            criteria_scores={},
                            total_score=None,
                            is_final=False
                        )
                    
                    # Update the assigned_judge field to the first judge
                    if judges:
                        nomination.assigned_judge = judges[0]
                        nomination.save()
                    
                    assigned_count += 1
                
                self.message_user(
                    request, 
                    f'Successfully assigned {len(judges)} judges to {assigned_count} nominations.'
                )
                return HttpResponseRedirect(request.get_full_path())
        else:
            form = BulkJudgeAssignmentForm()
        
        return render(
            request,
            'admin/nominations/nomination/bulk_judge_assignment.html',
            context={
                'form': form,
                'nominations': queryset,
                'title': 'Assign Multiple Judges',
                'opts': self.model._meta,
            }
        )
    assign_multiple_judges.short_description = "Assign multiple judges to selected nominations"
    
    def bulk_assign_judges(self, request, queryset):
        """Bulk assign judges to multiple nominations"""
        # Check if any nominations are selected
        if not queryset.exists():
            self.message_user(request, "Please select at least one nomination to perform this action.", level=messages.ERROR)
            return HttpResponseRedirect(request.get_full_path())
        
        # Check if there are any judges available
        judge_count = User.objects.filter(profile__role='judge').count()
        if judge_count == 0:
            self.message_user(request, "No judges available. Please create users with judge role first.", level=messages.ERROR)
            return HttpResponseRedirect(request.get_full_path())
            
        if 'apply' in request.POST:
            form = BulkJudgeAssignmentForm(request.POST)
            if form.is_valid():
                judges = form.cleaned_data['judges']
                nominations = queryset
                assigned_count = 0
                
                for nomination in nominations:
                    # Check if nomination already has maximum judges
                    current_judge_count = nomination.jury_scores.count()
                    if current_judge_count >= 5:
                        continue
                    
                    # Calculate how many more judges can be assigned
                    available_slots = 5 - current_judge_count
                    judges_to_assign = list(judges)[:available_slots]
                    
                    # Assign new judges
                    for judge in judges_to_assign:
                        # Check if judge is already assigned
                        if not nomination.jury_scores.filter(jury_member=judge).exists():
                            JuryScore.objects.create(
                                nomination=nomination,
                                jury_member=judge,
                                criteria_scores={},
                                total_score=None,
                                is_final=False
                            )
                    
                    # Update the assigned_judge field if no judge is currently assigned
                    if not nomination.assigned_judge and judges_to_assign:
                        nomination.assigned_judge = judges_to_assign[0]
                        nomination.save()
                    
                    assigned_count += 1
                
                self.message_user(
                    request, 
                    f'Successfully assigned judges to {assigned_count} nominations.'
                )
                return HttpResponseRedirect(request.get_full_path())
        else:
            form = BulkJudgeAssignmentForm()
        
        return render(
            request,
            'admin/nominations/nomination/bulk_judge_assignment.html',
            context={
                'form': form,
                'nominations': queryset,
                'title': 'Bulk Assign Judges',
                'opts': self.model._meta,
                'bulk_mode': True,
            }
        )
    bulk_assign_judges.short_description = "Bulk assign judges to selected nominations"
    
    def remove_all_judges(self, request, queryset):
        """Remove all judge assignments from selected nominations"""
        # Check if any nominations are selected
        if not queryset.exists():
            self.message_user(request, "Please select at least one nomination to perform this action.", level=messages.ERROR)
            return HttpResponseRedirect(request.get_full_path())
            
        removed_count = 0
        for nomination in queryset:
            nomination.jury_scores.all().delete()
            nomination.assigned_judge = None
            nomination.save()
            removed_count += 1
        
        self.message_user(
            request, 
            f'Successfully removed all judge assignments from {removed_count} nominations.'
        )
    remove_all_judges.short_description = "Remove all judge assignments from selected nominations"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'nominee', 'nominator', 'category', 'ceremony', 'assigned_judge'
        ).prefetch_related('jury_scores__jury_member')
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('judge-assignment-dashboard/', 
                 self.admin_site.admin_view(self.judge_assignment_dashboard), 
                 name='nominations_nomination_judge_dashboard'),
        ]
        return custom_urls + urls
    
    def judge_assignment_dashboard(self, request):
        """Custom admin view for managing judge assignments"""
        from django.db.models import Count, Q
        from django.contrib.auth.models import User
        
        # Get statistics
        total_nominations = Nomination.objects.count()
        nominations_with_judges = Nomination.objects.filter(jury_scores__isnull=False).distinct().count()
        nominations_without_judges = total_nominations - nominations_with_judges
        
        # Judge statistics
        judges = User.objects.filter(profile__role='judge')
        judge_stats = []
        
        for judge in judges:
            assigned_count = judge.jury_scores.count()
            pending_count = judge.jury_scores.filter(is_final=False).count()
            completed_count = judge.jury_scores.filter(is_final=True).count()
            
            judge_stats.append({
                'judge': judge,
                'assigned_count': assigned_count,
                'pending_count': pending_count,
                'completed_count': completed_count,
                'completion_rate': (completed_count / assigned_count * 100) if assigned_count > 0 else 0
            })
        
        # Nominations by judge count
        nominations_by_judge_count = Nomination.objects.annotate(
            judge_count=Count('jury_scores')
        ).values('judge_count').annotate(
            count=Count('id')
        ).order_by('judge_count')
        
        # Recent assignments
        recent_assignments = JuryScore.objects.select_related(
            'nomination', 'jury_member'
        ).order_by('-scored_at')[:10]
        
        # Calculate assignment coverage percentage
        assignment_coverage_percentage = (nominations_with_judges / total_nominations * 100) if total_nominations > 0 else 0
        
        context = {
            'title': 'Judge Assignment Dashboard',
            'total_nominations': total_nominations,
            'nominations_with_judges': nominations_with_judges,
            'nominations_without_judges': nominations_without_judges,
            'assignment_coverage_percentage': assignment_coverage_percentage,
            'judge_stats': judge_stats,
            'nominations_by_judge_count': nominations_by_judge_count,
            'recent_assignments': recent_assignments,
            'opts': self.model._meta,
        }
        
        return render(request, 'admin/nominations/nomination/judge_assignment_dashboard.html', context)


@admin.register(JuryScore)
class JuryScoreAdmin(admin.ModelAdmin):
    list_display = [
        'nomination', 'jury_member', 'final_score', 'scored_at', 'is_complete', 'assignment_status'
    ]
    list_filter = [
        'nomination__ceremony', 'nomination__category', 
        'jury_member', 'scored_at'
    ]
    search_fields = [
        'nomination__award_name', 'jury_member__username',
        'nomination__nominee__username', 'comments'
    ]
    readonly_fields = ['scored_at', 'updated_at', 'assignment_status', 'final_score']
    
    fieldsets = (
        ('Assignment Information', {
            'fields': ('nomination', 'jury_member', 'assignment_status')
        }),
        ('4-Parameter Scoring', {
            'fields': (
                'parameter_1_score', 'parameter_2_score', 
                'parameter_3_score', 'parameter_4_score', 'final_score'
            )
        }),
        ('Feedback', {
            'fields': ('comments', 'text_feedback')
        }),
        ('Advanced Features', {
            'fields': (
                'conflict_of_interest_declared', 'conflict_of_interest_details',
                'reviewed_in_blind_mode', 'score_deviation_from_average', 'bias_flag'
            ),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('scored_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['calculate_bias_deviation', 'recalculate_final_scores']
    
    def assignment_status(self, obj):
        """Display assignment status with color coding"""
        if obj.jury_member in obj.nomination.assigned_judges.all():
            return format_html('<span style="color: green;">✓ Assigned</span>')
        else:
            return format_html('<span style="color: red;">✗ Not Assigned</span>')
    assignment_status.short_description = 'Assignment Status'
    
    def calculate_bias_deviation(self, request, queryset):
        """Calculate bias deviation for selected jury scores"""
        updated = 0
        for jury_score in queryset:
            if jury_score.final_score is not None:
                jury_score.calculate_bias_deviation()
                updated += 1
        
        self.message_user(request, f'Bias deviation calculated for {updated} jury scores.')
    calculate_bias_deviation.short_description = "Calculate bias deviation for selected scores"
    
    def recalculate_final_scores(self, request, queryset):
        """Recalculate final scores for selected jury scores"""
        updated = 0
        for jury_score in queryset:
            jury_score.calculate_final_score()
            jury_score.save()
            updated += 1
        
        self.message_user(request, f'Final scores recalculated for {updated} jury scores.')
    recalculate_final_scores.short_description = "Recalculate final scores"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'nomination__nominee', 'nomination__category', 'nomination__ceremony', 'jury_member'
        )


@admin.register(NominationDocument)
class NominationDocumentAdmin(admin.ModelAdmin):
    list_display = [
        'nomination', 'original_name', 'file_size_display', 'uploaded_at'
    ]
    list_filter = ['uploaded_at', 'nomination__ceremony']
    search_fields = ['nomination__award_name', 'original_name']
    readonly_fields = ['file_size', 'uploaded_at', 'file_size_display']
    
    fieldsets = (
        ('Document Information', {
            'fields': ('nomination', 'file', 'original_name')
        }),
        ('File Details', {
            'fields': ('file_size', 'file_size_display'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('uploaded_at',),
            'classes': ('collapse',)
        }),
    )
    
    def file_size_display(self, obj):
        return obj.get_file_size_display()
    file_size_display.short_description = 'File Size'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('nomination')


@admin.register(Archive)
class ArchiveAdmin(admin.ModelAdmin):
    list_display = [
        'ceremony', 'title', 'is_published', 'created_at', 'updated_at'
    ]
    list_filter = ['is_published', 'ceremony', 'created_at']
    search_fields = ['title', 'description', 'ceremony__name']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('ceremony', 'title', 'description', 'is_published')
        }),
        ('Media Content', {
            'fields': ('photos', 'videos'),
            'classes': ('collapse',)
        }),
        ('Winners Data', {
            'fields': ('winners_data',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['publish_archives', 'unpublish_archives']
    
    def publish_archives(self, request, queryset):
        updated = queryset.update(is_published=True)
        self.message_user(request, f'{updated} archives were published.')
    publish_archives.short_description = "Publish selected archives"
    
    def unpublish_archives(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f'{updated} archives were unpublished.')
    unpublish_archives.short_description = "Unpublish selected archives"
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('ceremony')


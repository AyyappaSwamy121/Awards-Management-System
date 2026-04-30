from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.urls import reverse_lazy, reverse
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.core.exceptions import PermissionDenied
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.db import IntegrityError
import csv
import json

from .models import Nomination, NominationDocument, JuryScore
from ceremonies.models import Ceremony, Category
from .forms import NominationForm, DocumentUploadForm, JuryScoreForm
from authentication.utils import send_form_submission_confirmation


@require_http_methods(["GET"])
def get_nomination_details(request, nomination_id):
    """
    AJAX view to get nomination details for modal display
    """
    try:
        print(f"Fetching nomination details for ID: {nomination_id}")  # Debug print
        nomination = get_object_or_404(Nomination, id=nomination_id)
        print(f"Found nomination: {nomination}")  # Debug print
        
        # Check permissions
        if not request.user.is_staff:
            if nomination.nominee != request.user and nomination.status not in ['approved', 'winner']:
                print("Permission denied for user")  # Debug print
                return JsonResponse({'error': 'Permission denied'}, status=403)
        
        # Prepare nomination data
        nomination_data = {
            'id': nomination.id,
            'ceremony': {
                'name': nomination.ceremony.name,
                'description': getattr(nomination.ceremony, 'description', '')
            },
            'category': {
                'name': nomination.category.name,
                'description': getattr(nomination.category, 'description', '')
            },
            'status': nomination.get_status_display(),
            'status_value': nomination.status,
            'submitted_at': nomination.submitted_at.strftime('%B %d, %Y at %I:%M %p'),
            
            'nominator': {
                'name': nomination.nominator.get_full_name() or nomination.nominator.username,
                'email': nomination.nominator.email,
                'username': nomination.nominator.username
            },
            
            'nominee': {
                'name': nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username,
                'position': nomination.nominee_position or 'N/A',
                'designation': nomination.nominee_designation or 'N/A',
                'institution': nomination.nominee_institution or 'N/A',
                'email': nomination.nominee_email or nomination.nominee.email or 'N/A',
                'phone': getattr(nomination.nominee, 'phone', 'N/A') or 'N/A',
                'address': getattr(nomination.nominee, 'address', 'N/A') or 'N/A'
            },
            
            'award_details': {
                'award_name': nomination.award_name or 'N/A',
                'industry': nomination.industry or 'N/A',
                'company_name': nomination.company_name or 'N/A',
                'project_name': getattr(nomination, 'project_name', 'N/A') or 'N/A',
                'project_description': getattr(nomination, 'project_description', 'N/A') or 'N/A'
            },
            
            'documents': {
                'resume': {
                    'url': nomination.nominee_resume.url if nomination.nominee_resume else None,
                    'filename': nomination.nominee_resume.name.split('/')[-1] if nomination.nominee_resume else None
                },
                'photo': {
                    'url': nomination.nominee_photo.url if nomination.nominee_photo else None,
                    'filename': nomination.nominee_photo.name.split('/')[-1] if nomination.nominee_photo else None
                },
                'additional_documents': [
                    {
                        'url': doc.file.url,
                        'filename': doc.original_name,
                        'uploaded_at': doc.uploaded_at.strftime('%B %d, %Y')
                    } for doc in nomination.documents.all()
                ]
            },
            
            'content': {
                'justification_statement': nomination.justification_statement or 'No statement provided.',
                'achievements': nomination.achievements or 'N/A',
                'impact': getattr(nomination, 'impact', 'N/A') or 'N/A',
                'innovation': getattr(nomination, 'innovation', 'N/A') or 'N/A'
            },
            
            'jury_scores': [
                {
                    'judge_name': score.jury_member.get_full_name() or score.jury_member.username,
                    'score': score.total_score or 0,
                    'comments': score.comments or 'No comments',
                    'submitted_at': score.scored_at.strftime('%B %d, %Y'),
                    'is_final': score.is_final
                } for score in nomination.jury_scores.all()
            ],
            
            'permissions': {
                'can_edit': request.user.is_staff or nomination.nominee == request.user,
                'can_delete': request.user.is_staff or nomination.nominee == request.user,
                'can_approve': request.user.is_staff and nomination.status == 'pending',
                'can_reject': request.user.is_staff and nomination.status == 'pending'
            }
        }
        
        print(f"Successfully prepared data for nomination {nomination_id}")  # Debug print
        return JsonResponse(nomination_data)
        
    except Nomination.DoesNotExist:
        print(f"Nomination with ID {nomination_id} not found")  # Debug print
        return JsonResponse({'error': 'Nomination not found'}, status=404)
    except Exception as e:
        print(f"Error processing nomination {nomination_id}: {str(e)}")  # Debug print
        import traceback
        traceback.print_exc()  # Print full traceback
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
@csrf_exempt
def update_nomination_status(request, nomination_id):
    """
    AJAX view to update nomination status (approve/reject)
    """
    try:
        nomination = get_object_or_404(Nomination, id=nomination_id)
        
        # Check if user has permission
        if not request.user.is_staff:
            return JsonResponse({'error': 'Permission denied'}, status=403)
        
        action = request.POST.get('action')
        if action not in ['approve', 'reject']:
            return JsonResponse({'error': 'Invalid action'}, status=400)
        
        if action == 'approve':
            nomination.status = 'approved'
            nomination.reviewer = request.user
            nomination.reviewed_at = timezone.now()
            nomination.save()
            
            # Send approval email to nominee
            from authentication.email_utils import send_nomination_approval_email
            try:
                send_nomination_approval_email(nomination)
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to send approval email for nomination {nomination.id}: {str(e)}")
            
            message = 'Nomination approved successfully'
        else:
            nomination.status = 'rejected'
            message = 'Nomination rejected'
        
        nomination.save()
        
        return JsonResponse({
            'success': True,
            'message': message,
            'new_status': nomination.get_status_display(),
            'new_status_value': nomination.status
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


class NominationListView(ListView):
    model = Nomination
    template_name = 'nominations/nomination_list.html'
    context_object_name = 'nominations'
    paginate_by = 12
    
    def dispatch(self, request, *args, **kwargs):
        # Redirect unauthenticated users to login
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in to view nominations.')
            return redirect('authentication:login')
        
        # Redirect regular users to their own nominations page
        if not request.user.is_staff and not (hasattr(request.user, 'profile') and request.user.profile.role == 'judge'):
            messages.info(request, 'Redirecting to your nominations page.')
            return redirect('nominations:my_nominations')
        
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        queryset = Nomination.objects.all().order_by('-submitted_at')
        
        # Filter by ceremony
        ceremony_id = self.request.GET.get('ceremony')
        if ceremony_id:
            queryset = queryset.filter(ceremony_id=ceremony_id)
        
        # Filter by category
        category_id = self.request.GET.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        # Filter by status
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(award_name__icontains=search) |
                Q(company_name__icontains=search) |
                Q(description__icontains=search) |
                Q(nominee__username__icontains=search) |
                Q(nominee__email__icontains=search)
            )
        
        # If not staff, only show public nominations
        if not self.request.user.is_staff:
            queryset = queryset.filter(status__in=['approved', 'winner'])
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get filter options
        context['ceremonies'] = Ceremony.objects.filter(is_active=True)
        context['categories'] = Category.objects.filter(is_active=True)
        context['status_choices'] = Nomination.STATUS_CHOICES
        
        return context


class NominationDetailView(DetailView):
    model = Nomination
    template_name = 'nominations/nomination_detail.html'
    context_object_name = 'nomination'
    
    def dispatch(self, request, *args, **kwargs):
        # Redirect unauthenticated users to login
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in to view nomination details.')
            return redirect('authentication:login')
        return super().dispatch(request, *args, **kwargs)
    
    def get_object(self):
        obj = super().get_object()
        
        # Check permissions for different user roles
        user = self.request.user
        
        # Admin and Judge can view all nominations
        if user.is_staff or (hasattr(user, 'profile') and user.profile.role == 'judge'):
            return obj
        
        # Regular users can only view their own nominations or approved/winner nominations
        if obj.nominee != user and obj.status not in ['approved', 'winner']:
            raise PermissionDenied("You don't have permission to view this nomination.")
        
        return obj
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        nomination = self.get_object()
        user = self.request.user
        
        # Determine user role and permissions
        is_admin = user.is_staff
        is_judge = hasattr(user, 'profile') and user.profile.role == 'judge'
        is_nominee = nomination.nominee == user
        is_assigned_judge = nomination.assigned_judge == user
        
        # Check if nomination is finalized (locked)
        is_finalized = nomination.status in ['reviewed', 'winner', 'rejected']
        
        # Get documents
        context['documents'] = nomination.documents.all()
        
        # Get jury scores with proper access control
        if is_admin or is_judge or is_nominee:
            context['jury_scores'] = nomination.jury_scores.all()
        else:
            context['jury_scores'] = []
        
        # Add context for template
        context.update({
            'is_admin': is_admin,
            'is_judge': is_judge,
            'is_nominee': is_nominee,
            'is_assigned_judge': is_assigned_judge,
            'is_finalized': is_finalized,
            'can_edit': is_nominee and not is_finalized,
            'can_delete': is_nominee and not is_finalized,
            'can_upload_documents': is_nominee and not is_finalized,
            'can_view_scores': is_admin or is_judge or is_nominee,
            'can_assign_judge': is_admin and not is_finalized,
            'can_approve_reject': is_admin and not is_finalized,
        })
        
        return context


class NominationCreateView(LoginRequiredMixin, CreateView):
    model = Nomination
    form_class = NominationForm
    template_name = 'nominations/nomination_create.html'
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        
        # Handle pre-selection from URL parameters
        if self.request.method == 'GET':
            initial_data = {}
            
            # Handle category pre-selection from URL parameter
            category_id = self.request.GET.get('category')
            if category_id:
                try:
                    from ceremonies.models import Category
                    category = Category.objects.get(id=category_id, is_active=True)
                    initial_data['category'] = category
                except Category.DoesNotExist:
                    pass
            
            # Handle ceremony pre-selection from URL parameter
            ceremony_id = self.request.GET.get('ceremony')
            if ceremony_id:
                try:
                    from ceremonies.models import Ceremony
                    ceremony = Ceremony.objects.get(id=ceremony_id, is_active=True)
                    initial_data['ceremony'] = ceremony
                except Ceremony.DoesNotExist:
                    pass
            
            if initial_data:
                kwargs['initial'] = initial_data
        
        return kwargs
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Get user's existing nominations to show in the template
        context['user_nominations'] = Nomination.objects.filter(
            nominee=self.request.user
        ).select_related('ceremony', 'category').order_by('-submitted_at')
        return context
    
    def form_valid(self, form):
        form.instance.nominee = self.request.user
        form.instance.nominator = self.request.user
        
        # Set default award_name if not provided (since it's removed from form)
        if not form.instance.award_name:
            form.instance.award_name = 'outstanding_leadership'  # Default award
        
        # Check if nominations are open for the selected ceremony
        ceremony = form.instance.ceremony
        if ceremony.get_nomination_status() != 'open':
            messages.error(self.request, 'Nominations are not currently open for this ceremony.')
            return self.form_invalid(form)
        
        # Check if user already has a nomination for this ceremony and category
        existing_nomination = Nomination.objects.filter(
            ceremony=form.instance.ceremony,
            category=form.instance.category,
            nominee=self.request.user
        ).first()
        
        if existing_nomination:
            messages.error(
                self.request, 
                f'You already have a nomination for {form.instance.category.name} in {form.instance.ceremony.name}. '
                f'You can view or edit your existing nomination.'
            )
            return redirect('nominations:nomination_detail', pk=existing_nomination.pk)
        
        try:
            response = super().form_valid(form)
            
            messages.success(self.request, 'Nomination submitted successfully!')
            
            # Add a flag to indicate that the dashboard should be refreshed
            self.request.session['dashboard_refresh_needed'] = True
            
            # Send confirmation email
            try:
                form_data = {
                    'award_name': form.instance.award_name,
                    'category': form.instance.category.name,
                    'ceremony': form.instance.ceremony.name,
                    'company_name': form.instance.company_name,
                    'description': form.instance.description[:100] + '...' if len(form.instance.description) > 100 else form.instance.description,
                }
                send_form_submission_confirmation(
                    user_email=self.request.user.email,
                    form_data=form_data,
                    form_type="nomination"
                )
            except Exception as e:
                # Log the error but don't fail the form submission
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to send confirmation email: {str(e)}")
            
            # Send payment link notification email if nomination fee is required
            if form.instance.category.nomination_fee > 0:
                from authentication.email_utils import send_payment_link_notification_email
                payment_url = self.request.build_absolute_uri(
                    reverse('payments:create_payment', args=['nomination', self.object.id])
                )
                due_date = (timezone.now() + timezone.timedelta(days=7)).strftime('%d/%m/%Y')
                send_payment_link_notification_email(
                    nomination=form.instance,
                    payment_url=payment_url,
                    due_date=due_date
                )
                return redirect('payments:create_payment', 
                               payment_type='nomination', 
                               object_id=self.object.id)
            
            return response
            
        except IntegrityError as e:
            # Handle IntegrityError specifically for duplicate nominations
            if 'UNIQUE constraint failed' in str(e) and 'nominations_nomination.ceremony_id, nominations_nomination.category_id, nominations_nomination.nominee_id' in str(e):
                # Double-check for existing nomination
                existing_nomination = Nomination.objects.filter(
                    ceremony=form.instance.ceremony,
                    category=form.instance.category,
                    nominee=self.request.user
                ).first()
                
                if existing_nomination:
                    messages.error(
                        self.request, 
                        f'You already have a nomination for {form.instance.category.name} in {form.instance.ceremony.name}. '
                        f'You can view or edit your existing nomination.'
                    )
                    return redirect('nominations:nomination_detail', pk=existing_nomination.pk)
                else:
                    messages.error(
                        self.request, 
                        'A nomination with these details already exists. Please check your existing nominations or try again.'
                    )
                    return self.form_invalid(form)
            else:
                # Re-raise other integrity errors
                raise
        except Exception as e:
            # Re-raise other exceptions
            raise
    
    def get_success_url(self):
        return reverse('nominations:nomination_detail', kwargs={'pk': self.object.pk})


class NominationUpdateView(LoginRequiredMixin, UpdateView):
    model = Nomination
    form_class = NominationForm
    template_name = 'nominations/nomination_edit.html'
    
    def get_object(self):
        obj = super().get_object()
        
        # Check permissions
        if not self.request.user.is_staff and obj.nominee != self.request.user:
            raise PermissionDenied("You don't have permission to edit this nomination.")
        
        # Check if nomination can be edited
        if obj.status not in ['pending', 'draft']:
            raise PermissionDenied("This nomination cannot be edited.")
        
        return obj
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs
    
    def form_valid(self, form):
        messages.success(self.request, 'Nomination updated successfully!')
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse('nominations:nomination_detail', kwargs={'pk': self.object.pk})


class NominationDeleteView(LoginRequiredMixin, DeleteView):
    model = Nomination
    template_name = 'nominations/nomination_delete.html'
    success_url = reverse_lazy('nominations:my_nominations')
    
    def get_object(self):
        obj = super().get_object()
        
        # Check permissions
        if not self.request.user.is_staff and obj.nominee != self.request.user:
            raise PermissionDenied("You don't have permission to delete this nomination.")
        
        # Check if nomination can be deleted
        if obj.status not in ['pending', 'draft']:
            raise PermissionDenied("This nomination cannot be deleted.")
        
        return obj
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Nomination deleted successfully!')
        return super().delete(request, *args, **kwargs)


class MyNominationsView(LoginRequiredMixin, ListView):
    model = Nomination
    template_name = 'nominations/my_nominations.html'
    context_object_name = 'nominations'
    paginate_by = 10
    
    def dispatch(self, request, *args, **kwargs):
        # Redirect admin users away from my nominations
        if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.is_admin):
            messages.warning(request, 'My Nominations is not available for admin accounts.')
            return redirect('authentication:dashboard')
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        # Ensure users can only see their own nominations
        return Nomination.objects.filter(
            nominee=self.request.user
        ).order_by('-submitted_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get user's nominations for statistics
        user_nominations = self.get_queryset()
        
        # Calculate comprehensive statistics
        # Total nominations received across the country (starting from 140)
        context['total_nominations'] = 140 + Nomination.objects.count()
        # User's personal nominations
        context['user_nominations_count'] = user_nominations.count()
        context['pending_count'] = user_nominations.filter(status='pending').count()
        context['approved_count'] = user_nominations.filter(status='approved').count()
        context['winner_count'] = user_nominations.filter(status='winner').count()
        context['rejected_count'] = user_nominations.filter(status='rejected').count()
        
        # Payment statistics
        context['paid_count'] = user_nominations.filter(payment_status='paid').count()
        context['payment_pending_count'] = user_nominations.filter(payment_status='pending').count()
        context['payment_failed_count'] = user_nominations.filter(payment_status='failed').count()
        
        # Recent nominations (last 30 days)
        from datetime import timedelta
        thirty_days_ago = timezone.now() - timedelta(days=30)
        context['recent_nominations'] = user_nominations.filter(submitted_at__gte=thirty_days_ago).count()
        
        # Additional statistics
        context['this_month_nominations'] = user_nominations.filter(
            submitted_at__year=timezone.now().year,
            submitted_at__month=timezone.now().month
        ).count()
        
        context['this_year_nominations'] = user_nominations.filter(
            submitted_at__year=timezone.now().year
        ).count()
        
        # Average score (if any jury scores exist)
        from django.db.models import Avg
        jury_scores = JuryScore.objects.filter(nomination__in=user_nominations)
        if jury_scores.exists():
            avg_score = jury_scores.aggregate(Avg('total_score'))['total_score__avg']
            context['average_score'] = round(avg_score, 2) if avg_score is not None else 0
        else:
            context['average_score'] = 0
        
        context['total_jury_scores'] = jury_scores.count()
        
        # Add a flag to indicate if user has any nominations
        context['has_nominations'] = user_nominations.exists()
        
        return context


class DocumentUploadView(LoginRequiredMixin, CreateView):
    model = NominationDocument
    form_class = DocumentUploadForm
    template_name = 'nominations/document_upload.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        nomination_id = self.kwargs.get('pk')
        nomination = get_object_or_404(Nomination, pk=nomination_id)
        
        # Check permissions
        if not self.request.user.is_staff and nomination.nominee != self.request.user:
            raise PermissionDenied("You don't have permission to upload documents for this nomination.")
        
        # Check if nomination is finalized
        if nomination.status in ['reviewed', 'winner', 'rejected']:
            messages.error(self.request, 'This nomination has been finalized and cannot be modified.')
            return redirect('nominations:nomination_detail', pk=nomination.pk)
        
        context['nomination'] = nomination
        return context
    
    def form_valid(self, form):
        nomination_id = self.kwargs.get('pk')
        nomination = get_object_or_404(Nomination, pk=nomination_id)
        
        # Check permissions
        if not self.request.user.is_staff and nomination.nominee != self.request.user:
            raise PermissionDenied("You don't have permission to upload documents for this nomination.")
        
        # Check if nomination is finalized
        if nomination.status in ['reviewed', 'winner', 'rejected']:
            messages.error(self.request, 'This nomination has been finalized and cannot be modified.')
            return redirect('nominations:nomination_detail', pk=nomination.pk)
        
        form.instance.nomination = nomination
        
        # Set file_size and original_name from the uploaded file
        uploaded_file = form.cleaned_data['file']
        form.instance.file_size = uploaded_file.size
        form.instance.original_name = uploaded_file.name
        
        response = super().form_valid(form)
        messages.success(self.request, 'Document uploaded successfully!')
        
        return response
    
    def get_success_url(self):
        return reverse('nominations:nomination_detail', kwargs={'pk': self.kwargs.get('pk')})


class DocumentDeleteView(LoginRequiredMixin, DeleteView):
    model = NominationDocument
    template_name = 'nominations/document_delete.html'
    
    def get_object(self):
        obj = super().get_object()
        
        # Check permissions
        if not self.request.user.is_staff and obj.nomination.nominee != self.request.user:
            raise PermissionDenied("You don't have permission to delete this document.")
        
        return obj
    
    def delete(self, request, *args, **kwargs):
        nomination_id = self.get_object().nomination.id
        messages.success(request, 'Document deleted successfully!')
        response = super().delete(request, *args, **kwargs)
        return response
    
    def get_success_url(self):
        return reverse('nominations:nomination_detail', 
                      kwargs={'pk': self.get_object().nomination.id})


class JuryScoreView(LoginRequiredMixin, CreateView):
    model = JuryScore
    form_class = JuryScoreForm
    template_name = 'nominations/jury_score.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        nomination_id = self.kwargs.get('pk')
        nomination = get_object_or_404(Nomination, pk=nomination_id)
        
        # Check if user is authorized to score (staff or jury member)
        if not self.request.user.is_staff:
            # Add logic here to check if user is a jury member for this ceremony
            raise PermissionDenied("You don't have permission to score this nomination.")
        
        context['nomination'] = nomination
        
        # Check if user has already scored this nomination
        existing_score = JuryScore.objects.filter(
            nomination=nomination,
            jury_member=self.request.user
        ).first()
        
        if existing_score:
            context['existing_score'] = existing_score
        
        return context
    
    def form_valid(self, form):
        nomination_id = self.kwargs.get('pk')
        nomination = get_object_or_404(Nomination, pk=nomination_id)
        
        # Check permissions
        if not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to score this nomination.")
        
        # Check if user has already scored this nomination
        existing_score = JuryScore.objects.filter(
            nomination=nomination,
            jury_member=self.request.user
        ).first()
        
        if existing_score:
            messages.error(self.request, 'You have already scored this nomination.')
            return redirect('nominations:nomination_detail', pk=nomination_id)
        
        form.instance.nomination = nomination
        form.instance.jury_member = self.request.user
        
        response = super().form_valid(form)
        messages.success(self.request, 'Score submitted successfully!')
        
        return response
    
    def get_success_url(self):
        return reverse('nominations:nomination_detail', kwargs={'pk': self.kwargs.get('pk')})


class ExportNominationsView(UserPassesTestMixin, ListView):
    model = Nomination
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get(self, request, *args, **kwargs):
        # Get query parameters for filtering
        ceremony_id = request.GET.get('ceremony')
        category_id = request.GET.get('category')
        status = request.GET.get('status')
        search = request.GET.get('search')
        format_type = request.GET.get('format', 'csv')
        
        # Build queryset
        queryset = Nomination.objects.all().order_by('-submitted_at')
        
        if ceremony_id:
            queryset = queryset.filter(ceremony_id=ceremony_id)
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if status:
            queryset = queryset.filter(status=status)
        if search:
            queryset = queryset.filter(
                Q(award_name__icontains=search) |
                Q(company_name__icontains=search) |
                Q(nominee_full_name__icontains=search) |
                Q(nominee__username__icontains=search) |
                Q(nominee__email__icontains=search)
            )
        
        if format_type == 'csv':
            return self.export_csv(queryset)
        elif format_type == 'xlsx':
            return self.export_xlsx(queryset)
        elif format_type == 'pdf':
            return self.export_pdf(queryset)
        elif format_type == 'json':
            return self.export_json(queryset)
        else:
            return JsonResponse({'error': 'Invalid format. Supported formats: csv, xlsx, pdf, json'}, status=400)
    
    def export_csv(self, queryset):
        import csv
        from django.http import HttpResponse
        from django.utils import timezone
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="nominations_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        writer = csv.writer(response)
        
        # Write header
        writer.writerow([
            'Reference ID', 'Nominee Name', 'Award Title', 'Category', 'Ceremony',
            'Company Name', 'Industry', 'Project Name', 'Nominee Position',
            'Nominee Designation', 'Nominee Institution', 'Nominee Email',
            'Nominator Name', 'Nominator Email', 'Justification Statement',
            'Achievements', 'Impact', 'Innovation', 'Status', 'Payment Status',
            'Submission Date', 'Assigned Judge', 'Documents Count', 'Resume',
            'Photo', 'Additional Documents'
        ])
        
        # Write data
        for nomination in queryset:
            # Get document information
            documents_count = nomination.documents.count()
            resume_status = 'Yes' if nomination.nominee_resume else 'No'
            photo_status = 'Yes' if nomination.nominee_photo else 'No'
            additional_docs = ', '.join([doc.original_name for doc in nomination.documents.all()]) if documents_count > 0 else 'None'
            
            writer.writerow([
                nomination.id,
                nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username,
                nomination.award_name or 'N/A',
                nomination.category.name,
                nomination.ceremony.name,
                nomination.company_name or 'N/A',
                nomination.industry or 'N/A',
                getattr(nomination, 'project_name', 'N/A') or 'N/A',
                nomination.nominee_position or 'N/A',
                nomination.nominee_designation or 'N/A',
                nomination.nominee_institution or 'N/A',
                nomination.nominee_email or nomination.nominee.email or 'N/A',
                nomination.nominator.get_full_name() or nomination.nominator.username,
                nomination.nominator.email,
                nomination.justification_statement or 'N/A',
                nomination.achievements or 'N/A',
                getattr(nomination, 'impact', 'N/A') or 'N/A',
                getattr(nomination, 'innovation', 'N/A') or 'N/A',
                nomination.get_status_display(),
                nomination.get_payment_status_display(),
                nomination.submitted_at.strftime('%Y-%m-%d %H:%M:%S'),
                nomination.assigned_judge.get_full_name() if nomination.assigned_judge else 'Not Assigned',
                documents_count,
                resume_status,
                photo_status,
                additional_docs
            ])
        
        return response
    
    def export_xlsx(self, queryset):
        import xlsxwriter
        from django.http import HttpResponse
        from django.utils import timezone
        import io
        
        # Create a workbook and add a worksheet
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'remove_timezone': True})
        worksheet = workbook.add_worksheet('Nominations')
        
        # Define formats
        header_format = workbook.add_format({
            'bold': True,
            'text_wrap': True,
            'valign': 'top',
            'fg_color': '#D7E4BC',
            'border': 1
        })
        
        cell_format = workbook.add_format({
            'text_wrap': True,
            'valign': 'top',
            'border': 1
        })
        
        date_format = workbook.add_format({
            'num_format': 'yyyy-mm-dd hh:mm:ss',
            'text_wrap': True,
            'valign': 'top',
            'border': 1
        })
        
        # Write headers
        headers = [
            'Reference ID', 'Nominee Name', 'Award Title', 'Category', 'Ceremony',
            'Company Name', 'Industry', 'Project Name', 'Nominee Position',
            'Nominee Designation', 'Nominee Institution', 'Nominee Email',
            'Nominator Name', 'Nominator Email', 'Justification Statement',
            'Achievements', 'Impact', 'Innovation', 'Status', 'Payment Status',
            'Submission Date', 'Assigned Judge', 'Documents Count', 'Resume',
            'Photo', 'Additional Documents'
        ]
        
        for col, header in enumerate(headers):
            worksheet.write(0, col, header, header_format)
        
        # Write data
        for row, nomination in enumerate(queryset, start=1):
            # Get document information
            documents_count = nomination.documents.count()
            resume_status = 'Yes' if nomination.nominee_resume else 'No'
            photo_status = 'Yes' if nomination.nominee_photo else 'No'
            additional_docs = ', '.join([doc.original_name for doc in nomination.documents.all()]) if documents_count > 0 else 'None'
            
            data = [
                nomination.id,
                nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username,
                nomination.award_name or 'N/A',
                nomination.category.name,
                nomination.ceremony.name,
                nomination.company_name or 'N/A',
                nomination.industry or 'N/A',
                getattr(nomination, 'project_name', 'N/A') or 'N/A',
                nomination.nominee_position or 'N/A',
                nomination.nominee_designation or 'N/A',
                nomination.nominee_institution or 'N/A',
                nomination.nominee_email or nomination.nominee.email or 'N/A',
                nomination.nominator.get_full_name() or nomination.nominator.username,
                nomination.nominator.email,
                nomination.justification_statement or 'N/A',
                nomination.achievements or 'N/A',
                getattr(nomination, 'impact', 'N/A') or 'N/A',
                getattr(nomination, 'innovation', 'N/A') or 'N/A',
                nomination.get_status_display(),
                nomination.get_payment_status_display(),
                nomination.submitted_at,
                nomination.assigned_judge.get_full_name() if nomination.assigned_judge else 'Not Assigned',
                documents_count,
                resume_status,
                photo_status,
                additional_docs
            ]
            
            for col, value in enumerate(data):
                if col == 22:  # Submission Date column
                    worksheet.write(row, col, value, date_format)
                else:
                    worksheet.write(row, col, value, cell_format)
        
        # Set column widths
        worksheet.set_column('A:A', 12)  # Reference ID
        worksheet.set_column('B:B', 25)  # Nominee Name
        worksheet.set_column('C:C', 20)  # Award Title
        worksheet.set_column('D:D', 15)  # Category
        worksheet.set_column('E:E', 20)  # Ceremony
        worksheet.set_column('F:F', 20)  # Company Name
        worksheet.set_column('G:G', 15)  # Industry
        worksheet.set_column('H:H', 20)  # Project Name
        worksheet.set_column('I:I', 20)  # Nominee Position
        worksheet.set_column('J:J', 20)  # Nominee Designation
        worksheet.set_column('K:K', 25)  # Nominee Institution
        worksheet.set_column('L:L', 25)  # Nominee Email
        worksheet.set_column('M:M', 20)  # Nominator Name
        worksheet.set_column('N:N', 25)  # Nominator Email
        worksheet.set_column('O:O', 40)  # Justification Statement
        worksheet.set_column('P:P', 30)  # Achievements
        worksheet.set_column('Q:Q', 30)  # Impact
        worksheet.set_column('R:R', 30)  # Innovation
        worksheet.set_column('S:S', 12)  # Status
        worksheet.set_column('T:T', 15)  # Payment Status
        worksheet.set_column('U:U', 20)  # Submission Date
        worksheet.set_column('V:V', 20)  # Assigned Judge
        worksheet.set_column('W:W', 15)  # Documents Count
        worksheet.set_column('X:X', 10)  # Resume
        worksheet.set_column('Y:Y', 10)  # Photo
        worksheet.set_column('Z:Z', 40)  # Additional Documents
        
        workbook.close()
        output.seek(0)
        
        response = HttpResponse(
            output.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="nominations_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.xlsx"'
        
        return response
    
    def export_pdf(self, queryset):
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from django.http import HttpResponse
        from django.utils import timezone
        import io
        
        # Create the HttpResponse object with PDF headers
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="nominations_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
        
        # Create the PDF object
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        
        # Get styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1  # Center alignment
        )
        
        # Add title
        title = Paragraph("Nominations Export Report", title_style)
        elements.append(title)
        
        # Add export info
        info_style = ParagraphStyle(
            'Info',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=20
        )
        export_info = Paragraph(f"Generated on: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>Total Nominations: {queryset.count()}", info_style)
        elements.append(export_info)
        elements.append(Spacer(1, 20))
        
        # Create table data
        table_data = [['ID', 'Nominee', 'Award', 'Category', 'Status', 'Payment', 'Date']]
        
        for nomination in queryset:
            table_data.append([
                str(nomination.id),
                nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username,
                nomination.award_name or 'N/A',
                nomination.category.name,
                nomination.get_status_display(),
                nomination.get_payment_status_display(),
                nomination.submitted_at.strftime('%Y-%m-%d')
            ])
        
        # Create table
        table = Table(table_data, colWidths=[0.5*inch, 1.5*inch, 1.2*inch, 1*inch, 0.8*inch, 0.8*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        elements.append(table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        
        response.write(buffer.getvalue())
        buffer.close()
        
        return response
    
    def export_json(self, queryset):
        import json
        from django.http import JsonResponse
        from django.utils import timezone
        
        data = []
        for nomination in queryset:
            # Get document information
            documents = []
            for doc in nomination.documents.all():
                documents.append({
                    'filename': doc.original_name,
                    'uploaded_at': doc.uploaded_at.isoformat(),
                    'file_size': doc.file.size if doc.file else 0
                })
            
            nomination_data = {
                'reference_id': nomination.id,
                'nominee_name': nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username,
                'award_title': nomination.award_name,
                'category': nomination.category.name,
                'ceremony': nomination.ceremony.name,
                'company_name': nomination.company_name,
                'industry': nomination.industry,
                'project_name': getattr(nomination, 'project_name', None),
                'nominee_position': nomination.nominee_position,
                'nominee_designation': nomination.nominee_designation,
                'nominee_institution': nomination.nominee_institution,
                'nominee_email': nomination.nominee_email or nomination.nominee.email,
                'nominator_name': nomination.nominator.get_full_name() or nomination.nominator.username,
                'nominator_email': nomination.nominator.email,
                'justification_statement': nomination.justification_statement,
                'achievements': nomination.achievements,
                'impact': getattr(nomination, 'impact', None),
                'innovation': getattr(nomination, 'innovation', None),
                'status': nomination.status,
                'status_display': nomination.get_status_display(),
                'payment_status': nomination.payment_status,
                'payment_status_display': nomination.get_payment_status_display(),
                'submission_date': nomination.submitted_at.isoformat(),
                'assigned_judge': nomination.assigned_judge.get_full_name() if nomination.assigned_judge else None,
                'has_resume': bool(nomination.nominee_resume),
                'has_photo': bool(nomination.nominee_photo),
                'documents_count': nomination.documents.count(),
                'documents': documents
            }
            data.append(nomination_data)
        
        response = JsonResponse(data, safe=False)
        response['Content-Disposition'] = f'attachment; filename="nominations_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.json"'
        return response


class ExportUserNominationsView(LoginRequiredMixin, ListView):
    model = Nomination
    template_name = 'nominations/export_user_nominations.html'
    
    def dispatch(self, request, *args, **kwargs):
        # Redirect admin users away from user export
        if request.user.is_staff:
            messages.warning(request, 'User export is not available for admin accounts.')
            return redirect('nominations:nomination_list')
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        # Ensure users can only export their own nominations
        return Nomination.objects.filter(
            nominee=self.request.user
        ).order_by('-submitted_at')
    
    def get(self, request, *args, **kwargs):
        format_type = request.GET.get('format', 'csv')
        
        if format_type == 'csv':
            return self.export_csv()
        elif format_type == 'json':
            return self.export_json()
        else:
            return super().get(request, *args, **kwargs)
    
    def export_csv(self):
        import csv
        from django.http import HttpResponse
        from django.utils import timezone
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="my_nominations_{self.request.user.username}_{timezone.now().strftime("%Y%m%d")}.csv"'
        
        writer = csv.writer(response)
        
        # Write header
        writer.writerow([
            'Nomination ID', 'Ceremony', 'Category', 'Award Name', 'Industry',
            'Company Name', 'Project Name', 'Nominee Full Name', 'Nominee Position',
            'Nominee Designation', 'Nominee Institution', 'Nominee Email',
            'Justification Statement', 'Achievements', 'Impact', 'Innovation',
            'Status', 'Payment Status', 'Submitted Date'
        ])
        
        # Write data
        for nomination in self.get_queryset():
            writer.writerow([
                nomination.id,
                nomination.ceremony.name,
                nomination.category.name,
                nomination.award_name or 'N/A',
                nomination.industry or 'N/A',
                nomination.company_name or 'N/A',
                getattr(nomination, 'project_name', 'N/A') or 'N/A',
                nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username,
                nomination.nominee_position or 'N/A',
                nomination.nominee_designation or 'N/A',
                nomination.nominee_institution or 'N/A',
                nomination.nominee_email or nomination.nominee.email or 'N/A',
                nomination.justification_statement or 'N/A',
                nomination.achievements or 'N/A',
                getattr(nomination, 'impact', 'N/A') or 'N/A',
                getattr(nomination, 'innovation', 'N/A') or 'N/A',
                nomination.get_status_display(),
                nomination.get_payment_status_display(),
                nomination.submitted_at.strftime('%Y-%m-%d %H:%M:%S')
            ])
        
        return response
    
    def export_json(self):
        import json
        from django.http import JsonResponse
        from django.utils import timezone
        
        nominations_data = []
        for nomination in self.get_queryset():
            nominations_data.append({
                'id': nomination.id,
                'ceremony': nomination.ceremony.name,
                'category': nomination.category.name,
                'award_name': nomination.award_name,
                'industry': nomination.industry,
                'company_name': nomination.company_name,
                'project_name': getattr(nomination, 'project_name', None),
                'nominee_full_name': nomination.nominee_full_name,
                'nominee_position': nomination.nominee_position,
                'nominee_designation': nomination.nominee_designation,
                'nominee_institution': nomination.nominee_institution,
                'nominee_email': nomination.nominee_email,
                'justification_statement': nomination.justification_statement,
                'achievements': nomination.achievements,
                'impact': getattr(nomination, 'impact', None),
                'innovation': getattr(nomination, 'innovation', None),
                'status': nomination.status,
                'status_display': nomination.get_status_display(),
                'payment_status': nomination.payment_status,
                'payment_status_display': nomination.get_payment_status_display(),
                'submitted_at': nomination.submitted_at.isoformat()
            })
        
        response = JsonResponse(nominations_data, safe=False)
        response['Content-Disposition'] = f'attachment; filename="my_nominations_{self.request.user.username}_{timezone.now().strftime("%Y%m%d")}.json"'
        return response


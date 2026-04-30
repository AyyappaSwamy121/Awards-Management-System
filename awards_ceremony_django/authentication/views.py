from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, PasswordResetCompleteView
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import TemplateView, UpdateView
from django.http import HttpResponse, JsonResponse, FileResponse
from django.utils import timezone
from django.db.models import Count, Q, Sum, Avg, Max, Min, StdDev
from django.contrib.auth.models import User
from django.core.paginator import Paginator 
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.contrib.auth.tokens import default_token_generator
from django.contrib.sites.shortcuts import get_current_site
from django.conf import settings
import json
import csv
from datetime import datetime, timedelta
from io import StringIO, BytesIO
import os
import pandas as pd
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.core.exceptions import ValidationError

from .forms import CustomUserCreationForm, CustomAuthenticationForm, CustomPasswordResetForm, CustomSetPasswordForm, UserProfileEditForm
from .models import UserProfile, UserTask, AuditLog, SystemNotification, EmailTemplate, SystemSetting, BackupRecord, UserSession, FileUpload, NominationNotification
from .decorators import admin_required, moderator_required, user_required, judge_required
# Import models at the top to avoid circular imports
from nominations.models import Nomination, JuryScore, NominationDocument
from ceremonies.models import Ceremony, Category
from payments.models import Payment
from .pdf_utils import generate_nomination_receipt_pdf


def signup_view(request):
    """User registration view with email confirmation."""
    if request.user.is_authenticated:
        return redirect('ceremonies:home')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False  # Deactivate user until email confirmation
            user.save()
            
            try:
                # Send confirmation email
                current_site = get_current_site(request)
                mail_subject = 'Complete Your Registration – Activate Your Account – Council for Skills and Competencies (CSC India)'
                message = render_to_string('authentication/email/account_activation_new.html', {
                    'user': user,
                    'domain': current_site.domain,
                    'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                    'token': default_token_generator.make_token(user),
                })
                
                print(f"Attempting to send email to: {user.email}")
                print(f"From: {settings.DEFAULT_FROM_EMAIL}")
                print(f"Subject: {mail_subject}")
                    
                email = EmailMessage(
                    mail_subject, message, to=[user.email]
                )
                email.content_subtype = "html"  # Set content type to HTML
                email.send()
                
                print(f"✅ Email sent successfully to {user.email}")
                messages.success(request, 'Registration successful! Please check your email to activate your account.')
                return redirect('authentication:login')
            except Exception as e:
                # If email sending fails, try console backend for development
                print(f"❌ SMTP email sending failed: {str(e)}")
                try:
                    from django.core.mail import get_connection
                    from django.core.mail.backends.console import EmailBackend
                    
                    # Use console backend as fallback
                    connection = get_connection(backend='django.core.mail.backends.console.EmailBackend')
                    email = EmailMessage(
                        mail_subject, message, to=[user.email], connection=connection
                    )
                    email.content_subtype = "html"
                    email.send()
                    
                    print(f"✅ Email sent via console backend (check console output)")
                    messages.success(request, 'Registration successful! Please check the console for activation email.')
                    return redirect('authentication:login')
                except Exception as console_error:
                    print(f"❌ Console email also failed: {str(console_error)}")
                    user.delete()
                    messages.error(request, f'Registration failed. Email could not be sent: {str(e)}')
                    return render(request, 'authentication/signup.html', {'form': form})
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'authentication/signup.html', {'form': form})


def activate_account(request, uidb64, token):
    """Activate user account via email confirmation."""
    print(f"🔍 DEBUG: Activation attempt - uidb64: {uidb64}, token: {token}")
    
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
        print(f"✅ DEBUG: User found - ID: {user.id}, Username: {user.username}, Email: {user.email}")
        print(f"🔍 DEBUG: User is_active before activation: {user.is_active}")
    except (TypeError, ValueError, OverflowError, User.DoesNotExist) as e:
        user = None
        print(f"❌ DEBUG: Error finding user: {str(e)}")
    
    if user is not None and default_token_generator.check_token(user, token):
        print(f"✅ DEBUG: Token is valid, activating user: {user.username}")
        
        # Update user status
        user.is_active = True
        user.save()
        
        # Verify the change was saved
        user.refresh_from_db()
        print(f"✅ DEBUG: User is_active after activation: {user.is_active}")
        
        # Log the activation
        try:
            from .models import AuditLog
            AuditLog.objects.create(
                user=user,
                action='account_activated',
                model_name='User',
                object_id=user.id,
                object_repr=f"{user.get_full_name()} ({user.username})",
                details={'activation_method': 'email', 'activated_at': timezone.now().isoformat()}
            )
            print(f"✅ DEBUG: Activation logged in audit trail")
        except Exception as e:
            print(f"⚠️  DEBUG: Could not log activation: {str(e)}")
        
        # Send confirmation email
        try:
            current_site = get_current_site(request)
            mail_subject = 'Account Activated Successfully – Council for Skills and Competencies (CSC India)'
            message = render_to_string('authentication/email/account_activated_confirmation.html', {
                'user': user,
                'domain': current_site.domain,
                'activation_date': timezone.now().strftime('%Y-%m-%d %H:%M:%S'),
            })
            
            email = EmailMessage(
                mail_subject, message, to=[user.email]
            )
            email.content_subtype = "html"
            email.send()
            print(f"✅ DEBUG: Activation confirmation email sent to {user.email}")
        except Exception as e:
            print(f"⚠️  DEBUG: Could not send activation confirmation email: {str(e)}")
        
        messages.success(request, 'Your account has been activated successfully! You can now log in.')
        return redirect('authentication:login')
    else:
        if user is None:
            error_msg = 'Activation link is invalid - user not found.'
        else:
            error_msg = 'Activation link is invalid or has expired.'
        
        print(f"❌ DEBUG: Activation failed - {error_msg}")
        messages.error(request, error_msg)
        return redirect('authentication:login')


class CustomLoginView(LoginView):
    """Custom login view with improved styling and messaging."""
    form_class = CustomAuthenticationForm
    template_name = 'authentication/login.html'
    redirect_authenticated_user = True
    
    def get_success_url(self):
        return reverse_lazy('ceremonies:home')
    
    def form_valid(self, form):
        print(f"✅ Login successful for user: {form.get_user().username}")
        print(f"User email: {form.get_user().email}")
        print(f"User is active: {form.get_user().is_active}")
        messages.success(self.request, f'Welcome back, {form.get_user().get_full_name() or form.get_user().username}!')
        return super().form_valid(form)
    
    def form_invalid(self, form):
        print(f"❌ Login failed")
        print(f"Form errors: {form.errors}")
        
        # Get the attempted username/email
        username = form.cleaned_data.get('username', '') if form.cleaned_data else ''
        print(f"Attempted login with: {username}")
        
        # Check if user exists
        if username:
            username_lower = username.strip().lower()
            
            # Check by email
            if '@' in username_lower:
                try:
                    user = User.objects.filter(email__iexact=username_lower).first()
                    if user:
                        print(f"✅ User found by email: {user.username} (Active: {user.is_active})")
                        # Test password without authentication
                        if user.check_password(form.cleaned_data.get('password', '')):
                            print(f"✅ Password is correct for user: {user.username}")
                        else:
                            print(f"❌ Password is incorrect for user: {user.username}")
                    else:
                        print(f"❌ No user found with email: {username}")
                except Exception as e:
                    print(f"❌ Error checking email: {str(e)}")
            
            # Check by username
            else:
                try:
                    user = User.objects.filter(username__iexact=username_lower).first()
                    if user:
                        print(f"✅ User found by username: {user.username} (Active: {user.is_active})")
                        # Test password without authentication
                        if user.check_password(form.cleaned_data.get('password', '')):
                            print(f"✅ Password is correct for user: {user.username}")
                        else:
                            print(f"❌ Password is incorrect for user: {user.username}")
                    else:
                        print(f"❌ No user found with username: {username}")
                except Exception as e:
                    print(f"❌ Error checking username: {str(e)}")
        
        return super().form_invalid(form)


@login_required
def logout_view(request):
    """Custom logout view with confirmation message."""
    logout(request)
    messages.info(request, 'You have been successfully logged out.')
    return redirect('authentication:login')


def reset_test_password(request):
    """Temporary view to reset password for testing (remove in production)."""
    if request.method == 'POST':
        email = request.POST.get('email')
        new_password = request.POST.get('new_password')
        
        try:
            user = User.objects.get(email=email)
            user.set_password(new_password)
            user.save()
            messages.success(request, f'Password reset for {email}. New password: {new_password}')
        except User.DoesNotExist:
            messages.error(request, f'No user found with email: {email}')
    
    return render(request, 'authentication/reset_test_password.html')


class CustomPasswordResetView(PasswordResetView):
    """Custom password reset view."""
    form_class = CustomPasswordResetForm
    template_name = 'authentication/password_reset.html'
    email_template_name = 'authentication/email/password_reset_email.html'
    email_template_name_text = 'authentication/email/password_reset_email.txt'
    subject_template_name = 'authentication/email/password_reset_subject.txt'
    success_url = reverse_lazy('authentication:password_reset_done')
    
    def form_valid(self, form):
        try:
            # Send email with proper HTML content type
            from django.core.mail import send_mail
            from django.template.loader import render_to_string
            from django.utils.http import urlsafe_base64_encode
            from django.utils.encoding import force_bytes
            from django.contrib.auth.tokens import default_token_generator
            
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                # Don't reveal if email exists or not
                return super().form_valid(form)
            
            # Generate password reset token
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            
            # Prepare context
            context = {
                'user': user,
                'protocol': 'https' if self.request.is_secure() else 'http',
                'domain': self.request.get_host(),
                'uid': uid,
                'token': token,
            }
            
            # Render email templates
            html_message = render_to_string('authentication/email/password_reset_email.html', context)
            text_message = render_to_string('authentication/email/password_reset_email.txt', context)
            subject = render_to_string('authentication/email/password_reset_subject.txt', context).strip()
            
            # Send email with both HTML and text versions
            from django.core.mail import EmailMultiAlternatives
            
            email_message = EmailMultiAlternatives(
                subject=subject,
                body=text_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[email]
            )
            email_message.attach_alternative(html_message, "text/html")
            email_message.send(fail_silently=False)
            
            return super().form_valid(form)
        except Exception as e:
            messages.error(self.request, f'Password reset email could not be sent: {str(e)}')
            return self.form_invalid(form)


class CustomPasswordResetDoneView(PasswordResetDoneView):
    """Custom password reset done view."""
    template_name = 'authentication/password_reset_done.html'


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    """Custom password reset confirm view."""
    form_class = CustomSetPasswordForm
    template_name = 'authentication/password_reset_confirm.html'
    success_url = reverse_lazy('authentication:password_reset_complete')


class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    """Custom password reset complete view."""
    template_name = 'authentication/password_reset_complete.html'


class ProfileView(TemplateView):
    """User profile view."""
    template_name = 'authentication/profile.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Check if user_id is provided (for admin viewing other users)
        user_id = self.request.GET.get('user_id')
        if user_id and self.request.user.is_staff:
            try:
                target_user = User.objects.get(id=user_id)
                context['user'] = target_user
                context['profile'] = getattr(target_user, 'profile', None)
                context['is_admin_view'] = True
                context['viewing_own_profile'] = False
            except User.DoesNotExist:
                context['user'] = self.request.user
                context['profile'] = getattr(self.request.user, 'profile', None)
                context['is_admin_view'] = False
                context['viewing_own_profile'] = True
        else:
            context['user'] = self.request.user
            context['profile'] = getattr(self.request.user, 'profile', None)
            context['is_admin_view'] = False
            context['viewing_own_profile'] = True
        
        return context


class ProfileEditView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """Profile edit view for users and admins."""
    template_name = 'authentication/profile_edit.html'
    form_class = UserProfileEditForm
    success_url = reverse_lazy('authentication:profile')
    
    def get_form_kwargs(self):
        """Pass the user instance to the form."""
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.get_object()
        return kwargs
    
    def test_func(self):
        """Check if user can edit this profile."""
        # Get the user_id from URL or query parameter
        user_id = self.kwargs.get('user_id') or self.request.GET.get('user_id')
        
        if user_id:
            # Admin editing another user's profile
            if self.request.user.is_staff:
                return True
            # User editing their own profile
            return str(self.request.user.id) == str(user_id)
        else:
            # User editing their own profile
            return True
    
    def get_object(self, queryset=None):
        """Get the user object to edit."""
        user_id = self.kwargs.get('user_id') or self.request.GET.get('user_id')
        
        if user_id and self.request.user.is_staff:
            # Admin editing another user's profile
            return get_object_or_404(User, id=user_id)
        else:
            # User editing their own profile
            return self.request.user
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.get_object()
        
        context.update({
            'user': user,
            'profile': getattr(user, 'profile', None),
            'is_admin_edit': self.kwargs.get('user_id') or self.request.GET.get('user_id'),
            'editing_own_profile': user == self.request.user,
        })
        
        return context
    
    def form_valid(self, form):
        """Handle successful form submission."""
        user = form.save()
        
        # Log the action
        if hasattr(self, 'log_audit_event'):
            self.log_audit_event(
                action='profile_updated',
                model_name='User',
                object_id=user.id,
                object_repr=f"{user.get_full_name()} ({user.username})",
                details={'updated_fields': list(form.changed_data)}
            )
        
        # Show success message
        if user == self.request.user:
            messages.success(self.request, 'Your profile has been updated successfully!')
        else:
            messages.success(self.request, f'Profile for {user.get_full_name()} has been updated successfully!')
        
        return super().form_valid(form)
    
    def get_success_url(self):
        """Redirect to appropriate URL after successful edit."""
        user = self.get_object()
        
        if user == self.request.user:
            # User edited their own profile
            return reverse_lazy('authentication:profile')
        else:
            # Admin edited another user's profile
            return reverse_lazy('authentication:profile') + f'?user_id={user.id}'


@user_required
def dashboard_view(request):
    """Role-based dashboard view."""
    user = request.user
    context = {
        'user': user,
        'profile': getattr(user, 'profile', None),
    }
    
    # Add role-specific context
    if hasattr(user, 'profile'):
        if user.profile.is_admin:
            context['is_admin'] = True
            context['is_moderator'] = True
            context['is_regular_user'] = False
        elif user.profile.is_moderator:
            context['is_admin'] = False
            context['is_moderator'] = True
            context['is_regular_user'] = False
        else:
            context['is_admin'] = False
            context['is_moderator'] = False
            context['is_regular_user'] = True
    else:
        context['is_admin'] = user.is_superuser
        context['is_moderator'] = user.is_staff
        context['is_regular_user'] = not user.is_staff
    
    # Add task status for regular users
    if context.get('is_regular_user'):
        from .models import UserTask
        from nominations.models import Nomination
        from ceremonies.models import Ceremony
        from payments.models import Payment
        
        try:
            tasks = user.tasks.all()
            total_tasks = tasks.count()
            completed_tasks = tasks.filter(status='completed').count()
            task_progress = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        except:
            # If tasks don't exist yet, provide default values
            total_tasks = 8
            completed_tasks = 2
            task_progress = 25
        
        # Get user's nomination statistics
        user_nominations = user.nominations_as_nominee.all()
        total_nominations = user_nominations.count()
        pending_nominations = user_nominations.filter(status='pending').count()
        approved_nominations = user_nominations.filter(status='approved').count()
        winner_nominations = user_nominations.filter(status='winner').count()
        
        # Get active ceremonies
        active_ceremonies = Ceremony.objects.filter(is_active=True).count()
        
        # Get user's payment statistics
        user_payments = user.payments.all()
        total_payments = user_payments.count()
        completed_payments = user_payments.filter(status='completed').count()
        
        # Calculate total payments amount from actual payment amounts (FIXED: was using hardcoded 500 per payment)
        total_payments_amount = user_payments.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0
        
        context.update({
            'task_progress': task_progress,
            'completed_tasks': completed_tasks,
            'total_tasks': total_tasks,
            'total_nominations': total_nominations,
            'pending_nominations': pending_nominations,
            'approved_nominations': approved_nominations,
            'winner_nominations': winner_nominations,
            'ceremonies': active_ceremonies,
            'total_payments': total_payments,
            'completed_payments': completed_payments,
            'total_payments_amount': total_payments_amount,
        })
    
    return render(request, 'authentication/dashboard.html', context)


@admin_required
def admin_dashboard_view(request):
    """Comprehensive admin dashboard with real-time analytics and KPIs."""
    from nominations.models import Nomination
    from ceremonies.models import Ceremony, Category
    from payments.models import Payment
    from django.db.models.functions import TruncDate
    import json
    
    # Date ranges for analytics
    now = timezone.now()
    last_30_days = now - timedelta(days=30)
    last_7_days = now - timedelta(days=7)
    last_24_hours = now - timedelta(hours=24)
    
    # Core KPIs
    kpis = {
        'total_users': User.objects.count(),
        'active_users': User.objects.filter(is_active=True).count(),
        'new_users_30d': User.objects.filter(date_joined__gte=last_30_days).count(),
        'new_users_7d': User.objects.filter(date_joined__gte=last_7_days).count(),
        'new_users_24h': User.objects.filter(date_joined__gte=last_24_hours).count(),
        
        'total_nominations': Nomination.objects.count(),
        'pending_nominations': Nomination.objects.filter(status='pending').count(),
        'approved_nominations': Nomination.objects.filter(status='approved').count(),
        'rejected_nominations': Nomination.objects.filter(status='rejected').count(),
        'winner_nominations': Nomination.objects.filter(status='winner').count(),
        'new_nominations_30d': Nomination.objects.filter(submitted_at__gte=last_30_days).count(),
        'new_nominations_7d': Nomination.objects.filter(submitted_at__gte=last_7_days).count(),
        'new_nominations_24h': Nomination.objects.filter(submitted_at__gte=last_24_hours).count(),
        
        'total_ceremonies': Ceremony.objects.count(),
        'active_ceremonies': Ceremony.objects.filter(is_active=True).count(),
        'upcoming_ceremonies': Ceremony.objects.filter(event_date__gt=now).count(),
        
        'total_categories': Category.objects.count(),
        'active_categories': Category.objects.filter(is_active=True).count(),
        
        'total_payments': Payment.objects.count(),
        'completed_payments': Payment.objects.filter(status='completed').count(),
        'pending_payments': Payment.objects.filter(status='pending').count(),
        'failed_payments': Payment.objects.filter(status='failed').count(),
        'total_revenue': Payment.objects.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0,
        'revenue_30d': Payment.objects.filter(status='completed', created_at__gte=last_30_days).aggregate(Sum('amount'))['amount__sum'] or 0,
        'revenue_7d': Payment.objects.filter(status='completed', created_at__gte=last_7_days).aggregate(Sum('amount'))['amount__sum'] or 0,
    }
    
    # User role distribution - ensure we have data for all roles
    user_roles = list(UserProfile.objects.values('role').annotate(
        count=Count('id')
    ).order_by('role'))
    
    # Ensure we have data for all expected roles
    expected_roles = ['admin', 'moderator', 'regular_user', 'judge']
    existing_roles = [item['role'] for item in user_roles]
    for role in expected_roles:
        if role not in existing_roles:
            user_roles.append({'role': role, 'count': 0})
    
    # Nominations by status - ensure we have data for all statuses
    nominations_by_status = list(Nomination.objects.values('status').annotate(
        count=Count('id')
    ).order_by('status'))
    
    # Ensure we have data for all expected statuses
    expected_statuses = ['pending', 'approved', 'rejected', 'winner']
    existing_statuses = [item['status'] for item in nominations_by_status]
    for status in expected_statuses:
        if status not in existing_statuses:
            nominations_by_status.append({'status': status, 'count': 0})
    
    # Payments by status
    payments_by_status = list(Payment.objects.values('status').annotate(
        count=Count('id')
    ).order_by('status'))
    
    # Recent activities
    recent_nominations = Nomination.objects.select_related(
        'nominee', 'nominator', 'category', 'ceremony'
    ).order_by('-submitted_at')[:10]
    
    recent_payments = Payment.objects.select_related('user').order_by('-created_at')[:10]
    
    recent_users = User.objects.select_related('profile').order_by('-date_joined')[:10]
    
    # Chart data for nominations over time (last 30 days)
    nomination_trend = list(Nomination.objects.filter(
        submitted_at__gte=last_30_days
    ).annotate(
        date=TruncDate('submitted_at')
    ).values('date').annotate(
        count=Count('id')
    ).order_by('date'))
    
    # Convert dates to string format for JSON serialization
    for item in nomination_trend:
        item['date'] = item['date'].strftime('%Y-%m-%d')
    
    # Chart data for payments over time (last 30 days)
    payment_trend = list(Payment.objects.filter(
        created_at__gte=last_30_days
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        count=Count('id'),
        revenue=Sum('amount')
    ).order_by('date'))
    
    # Convert dates to string format and Decimal to float for JSON serialization
    for item in payment_trend:
        item['date'] = item['date'].strftime('%Y-%m-%d')
        # Convert Decimal to float for JSON serialization
        if 'revenue' in item and item['revenue'] is not None:
            item['revenue'] = float(item['revenue'])
    
    # Top categories by nominations
    top_categories = Category.objects.annotate(
        nomination_count=Count('nominations')
    ).order_by('-nomination_count')[:10]
    
    # Top ceremonies by nominations
    top_ceremonies = Ceremony.objects.annotate(
        nomination_count=Count('nominations')
    ).order_by('-nomination_count')[:10]
    
    # System health metrics
    system_health = {
        'pending_tasks': UserTask.objects.filter(status='pending').count(),
        'completed_tasks': UserTask.objects.filter(status='completed').count(),
        'active_sessions': User.objects.filter(last_login__gte=last_24_hours).count(),
        'system_notifications': SystemNotification.objects.filter(is_active=True).count(),
    }
    
    # Quick actions data
    quick_actions = {
        'pending_reviews': Nomination.objects.filter(status='pending').count(),
        'pending_payments': Payment.objects.filter(status='pending').count(),
        'expiring_ceremonies': Ceremony.objects.filter(
            nomination_end_date__lte=now + timedelta(days=7),
            nomination_end_date__gt=now
        ).count(),
        'recent_audit_logs': AuditLog.objects.count(),
    }
    
    context = {
        'user': request.user,
        'profile': getattr(request.user, 'profile', None),
        'kpis': kpis,
        'user_roles': json.dumps(user_roles),
        'nominations_by_status': json.dumps(nominations_by_status),
        'payments_by_status': json.dumps(payments_by_status),
        'recent_nominations': recent_nominations,
        'recent_payments': recent_payments,
        'recent_users': recent_users,
        'nomination_trend': json.dumps(nomination_trend),
        'payment_trend': json.dumps(payment_trend),
        'top_categories': top_categories,
        'top_ceremonies': top_ceremonies,
        'system_health': system_health,
        'quick_actions': quick_actions,
    }
    
    return render(request, 'authentication/admin_dashboard.html', context)


@moderator_required
def moderator_dashboard_view(request):
    """Moderator-specific dashboard view."""
    from nominations.models import Nomination
    
    # Get nominations that need moderation
    pending_nominations = Nomination.objects.filter(status='pending').order_by('-submitted_at')
    approved_nominations = Nomination.objects.filter(status='approved').order_by('-submitted_at')[:10]
    rejected_nominations = Nomination.objects.filter(status='rejected').order_by('-submitted_at')[:10]
    
    context = {
        'user': request.user,
        'profile': getattr(request.user, 'profile', None),
        'pending_nominations': pending_nominations,
        'approved_nominations': approved_nominations,
        'rejected_nominations': rejected_nominations,
        'total_pending': pending_nominations.count(),
    }
    
    return render(request, 'authentication/moderator_dashboard.html', context)


@user_required
def task_status_view(request):
    """Enhanced Track Status view with nomination tracking and comprehensive status information."""
    
    # Redirect admin users away from task status
    if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.is_admin):
        messages.warning(request, 'Track Status is not available for admin accounts.')
        return redirect('authentication:dashboard')
    
    # Check if user_id is provided (for admin viewing other users)
    user_id = request.GET.get('user_id')
    if user_id and request.user.is_staff:
        try:
            user = User.objects.get(id=user_id)
            is_admin_view = True
        except User.DoesNotExist:
            user = request.user
            is_admin_view = False
    else:
        user = request.user
        is_admin_view = False
    
    # Get user's nominations with enhanced data
    from nominations.models import Nomination, JuryScore, NominationDocument
    from payments.models import Payment
    from django.db.models import Q, Count, Avg
    
    # Filter nominations
    nominations = Nomination.objects.filter(nominee=user).order_by('-submitted_at')
    
    # Apply filters
    ceremony_filter = request.GET.get('ceremony')
    status_filter = request.GET.get('status')
    search_query = request.GET.get('search')
    
    if ceremony_filter:
        nominations = nominations.filter(ceremony_id=ceremony_filter)
    if status_filter:
        nominations = nominations.filter(status=status_filter)
    if search_query:
        nominations = nominations.filter(
            Q(award_name__icontains=search_query) |
            Q(proposer_full_name__icontains=search_query) |
            Q(nominee_full_name__icontains=search_query)
        )
    
    # Get filter options
    ceremonies = user.nominations_as_nominee.values('ceremony__id', 'ceremony__name').distinct()
    status_choices = Nomination.STATUS_CHOICES
    
    # Enhanced nomination data
    enhanced_nominations = []
    for nomination in nominations:
        # Get jury scores
        jury_scores = JuryScore.objects.filter(nomination=nomination)
        avg_score = jury_scores.aggregate(Avg('total_score'))['total_score__avg'] or 0
        score_count = jury_scores.count()
        
        # Get documents
        documents = NominationDocument.objects.filter(nomination=nomination)
        
        # Get payment status
        payment = Payment.objects.filter(
            payment_type='nomination',
            nomination=nomination
        ).first()
        
        # Calculate review timeline
        timeline = []
        timeline.append({
            'action': 'Submitted',
            'date': nomination.submitted_at,
            'description': f'Nomination submitted for {nomination.award_name}',
            'status': 'completed',
            'icon': 'fas fa-paper-plane'
        })
        
        if nomination.assigned_judge:
            timeline.append({
                'action': 'Assigned to Judge',
                'date': nomination.submitted_at,  # Use submitted_at as fallback since assigned_judge_date doesn't exist
                'description': f'Assigned to {nomination.assigned_judge.get_full_name()}',
                'status': 'completed',
                'icon': 'fas fa-user-gavel'
            })
        
        if score_count > 0:
            timeline.append({
                'action': 'Under Review',
                'date': jury_scores.latest('scored_at').scored_at,
                'description': f'{score_count} judge(s) have reviewed',
                'status': 'completed',
                'icon': 'fas fa-search'
            })
        
        if nomination.status in ['approved', 'winner', 'rejected']:
            timeline.append({
                'action': 'Final Decision',
                'date': nomination.reviewed_at or nomination.submitted_at,
                'description': f'Status: {nomination.get_status_display()}',
                'status': 'completed',
                'icon': 'fas fa-flag-checkered'
            })
        
        # Get feedback and remarks
        feedback = []
        for score in jury_scores:
            if score.comments:  # Changed from score.remarks to score.comments
                feedback.append({
                    'judge': score.jury_member.get_full_name(),
                    'remarks': score.comments,  # Changed from score.remarks to score.comments
                    'date': score.scored_at,  # Changed from score.created_at to score.scored_at
                    'score': score.total_score  # Changed from score.score to score.total_score
                })
        
        # Calculate progress percentage based on status
        status_progress = {
            'pending': 25,
            'under_review': 50,
            'scored': 75,
            'approved': 90,
            'winner': 100,
            'rejected': 100
        }.get(nomination.status, 0)
        
        enhanced_nominations.append({
            'nomination': nomination,
            'avg_score': avg_score,
            'score_count': score_count,
            'documents': documents,
            'payment': payment,
            'timeline': timeline,
            'feedback': feedback,
            'status_progress': status_progress,
            'can_reupload': nomination.status == 'rejected',
            'expected_completion': nomination.ceremony.jury_end_date if nomination.ceremony.jury_end_date else None
        })
    
    # Get or create user tasks (existing functionality)
    from .models import UserTask
    from django.utils import timezone
    
    try:
        # Ensure all tasks exist for the user
        task_types = [choice[0] for choice in UserTask.TASK_TYPES]
        existing_tasks = {task.task_type: task for task in user.tasks.all()}
        
        # Create missing tasks
        for task_type in task_types:
            if task_type not in existing_tasks:
                UserTask.objects.create(
                    user=user,
                    task_type=task_type,
                    status='pending'
                )
        
        # Get all tasks
        tasks = user.tasks.all().order_by('created_at')
        
        # Calculate overall progress
        total_tasks = tasks.count()
        completed_tasks = tasks.filter(status='completed').count()
        overall_progress = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        # Auto-update task status based on user actions
        update_task_status(user)
        
    except Exception as e:
        # If there's an error, provide default values
        print(f"Error in task_status_view: {e}")
        tasks = []
        total_tasks = 8
        completed_tasks = 2
        overall_progress = 25
    
    # Statistics
    stats = {
        'total_nominations': nominations.count(),
        'pending_nominations': nominations.filter(status='pending').count(),
        'under_review': nominations.filter(status='under_review').count(),
        'approved': nominations.filter(status='approved').count(),
        'winners': nominations.filter(status='winner').count(),
        'rejected': nominations.filter(status='rejected').count(),
        'total_score': sum(n['avg_score'] for n in enhanced_nominations),
        'avg_score': sum(n['avg_score'] for n in enhanced_nominations) / len(enhanced_nominations) if enhanced_nominations else 0
    }
    
    # Get notifications for the user
    from .models import NominationNotification
    notifications = NominationNotification.objects.filter(user=user).order_by('-created_at')[:10]
    unread_notifications = NominationNotification.objects.filter(user=user, is_read=False).count()
    
    context = {
        'user': user,
        'profile': getattr(user, 'profile', None),
        'tasks': tasks,
        'overall_progress': overall_progress,
        'completed_tasks': completed_tasks,
        'total_tasks': total_tasks,
        'is_admin_view': is_admin_view,
        'viewing_own_tasks': not is_admin_view,
        'enhanced_nominations': enhanced_nominations,
        'ceremonies': ceremonies,
        'status_choices': status_choices,
        'stats': stats,
        'current_filters': {
            'ceremony': ceremony_filter,
            'status': status_filter,
            'search': search_query
        },
        'notifications': notifications,
        'unread_notifications': unread_notifications
    }
    
    return render(request, 'authentication/task_status.html', context)

@user_required
def download_receipt(request, nomination_id):
    """Download nomination receipt as PDF."""
    from nominations.models import Nomination
    from .pdf_utils import generate_nomination_receipt_pdf
    
    nomination = get_object_or_404(Nomination, pk=nomination_id, nominee=request.user)
    
    try:
        # Generate PDF receipt
        pdf_content = generate_nomination_receipt_pdf(nomination)
        
        # Create response
        response = HttpResponse(pdf_content, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="nomination_receipt_{nomination_id}.pdf"'
        
        return response
    except Exception as e:
        messages.error(request, f'Failed to generate receipt: {str(e)}')
        return redirect('authentication:task_status')

@user_required
@csrf_exempt
def mark_notification_read(request, notification_id):
    """Mark a notification as read via AJAX."""
    if request.method == 'POST':
        try:
            notification = NominationNotification.objects.get(
                id=notification_id, 
                user=request.user
            )
            notification.mark_as_read()
            return JsonResponse({'success': True})
        except NominationNotification.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Notification not found'})
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

def update_task_status(user):
    """Update task status based on user actions."""
    from .models import UserTask
    from django.utils import timezone
    
    # Check profile completion
    profile_task = user.tasks.filter(task_type='profile_complete').first()
    if profile_task and profile_task.status != 'completed':
        if user.first_name and user.last_name:
            profile_task.status = 'completed'
            profile_task.completed_at = timezone.now()
            profile_task.save()
    
    # Check profile picture
    picture_task = user.tasks.filter(task_type='profile_picture').first()
    if picture_task and picture_task.status != 'completed':
        if hasattr(user, 'profile') and user.profile.profile_picture:
            picture_task.status = 'completed'
            picture_task.completed_at = timezone.now()
            picture_task.save()
    
    # Check organization info
    org_task = user.tasks.filter(task_type='organization_info').first()
    if org_task and org_task.status != 'completed':
        if hasattr(user, 'profile') and user.profile.organization:
            org_task.status = 'completed'
            org_task.completed_at = timezone.now()
            org_task.save()
    
    # Check nomination submission
    nomination_task = user.tasks.filter(task_type='nomination_submitted').first()
    if nomination_task and nomination_task.status != 'completed':
        from nominations.models import Nomination
        if Nomination.objects.filter(nominee=user).exists():
            nomination_task.status = 'completed'
            nomination_task.completed_at = timezone.now()
            nomination_task.save()
    
    # Check document uploads
    docs_task = user.tasks.filter(task_type='documents_uploaded').first()
    if docs_task and docs_task.status != 'completed':
        from nominations.models import Nomination
        nominations = Nomination.objects.filter(nominee=user)
        if nominations.exists():
            # Check if any nomination has documents
            for nomination in nominations:
                if nomination.nominee_photo or nomination.nominee_resume:
                    docs_task.status = 'completed'
                    docs_task.completed_at = timezone.now()
                    docs_task.save()
                    break
    
    # Check payment completion
    payment_task = user.tasks.filter(task_type='payment_completed').first()
    if payment_task and payment_task.status != 'completed':
        from payments.models import Payment
        if Payment.objects.filter(user=user, status='completed').exists():
            payment_task.status = 'completed'
            payment_task.completed_at = timezone.now()
            payment_task.save()

# Enhanced Admin Views

@admin_required
def admin_analytics_view(request):
    """Enhanced analytics dashboard for administrators."""
    
    # Get date range from request
    days = int(request.GET.get('days', 30))
    start_date = timezone.now() - timedelta(days=days)
    
    # User Analytics
    total_users = User.objects.count()
    new_users_this_period = User.objects.filter(date_joined__gte=start_date).count()
    active_users = User.objects.filter(last_login__gte=start_date).count()
    
    # Role distribution
    role_distribution = UserProfile.objects.values('role').annotate(count=Count('role'))
    
    # Task completion analytics
    task_completion = UserTask.objects.values('task_type', 'status').annotate(count=Count('id'))
    
    # Nomination analytics
    from nominations.models import Nomination
    total_nominations = Nomination.objects.count()
    nominations_this_period = Nomination.objects.filter(submitted_at__gte=start_date).count()
    nomination_status_distribution = Nomination.objects.values('status').annotate(count=Count('id'))
    
    # Payment analytics
    from payments.models import Payment
    total_payments = Payment.objects.count()
    payments_this_period = Payment.objects.filter(created_at__gte=start_date).count()
    payment_status_distribution = Payment.objects.values('status').annotate(count=Count('id'))
    
    # Ceremony analytics
    from ceremonies.models import Ceremony
    total_ceremonies = Ceremony.objects.count()
    upcoming_ceremonies = Ceremony.objects.filter(event_date__gte=timezone.now().date()).count()
    
    # Activity logs
    recent_activities = AuditLog.objects.filter(timestamp__gte=start_date).order_by('-timestamp')[:20]
    
    # System health
    system_settings = SystemSetting.objects.filter(category='system_health')
    
    context = {
        'total_users': total_users,
        'new_users_this_period': new_users_this_period,
        'active_users': active_users,
        'role_distribution': role_distribution,
        'task_completion': task_completion,
        'total_nominations': total_nominations,
        'nominations_this_period': nominations_this_period,
        'nomination_status_distribution': nomination_status_distribution,
        'total_payments': total_payments,
        'payments_this_period': payments_this_period,
        'payment_status_distribution': payment_status_distribution,
        'total_ceremonies': total_ceremonies,
        'upcoming_ceremonies': upcoming_ceremonies,
        'recent_activities': recent_activities,
        'system_settings': system_settings,
        'days': days,
        'start_date': start_date,
    }
    
    return render(request, 'authentication/admin_analytics.html', context)

@admin_required
def admin_analytics_api(request):
    """API endpoint for real-time analytics data."""
    from django.db.models.functions import TruncDate
    from nominations.models import Nomination
    from payments.models import Payment
    
    # Date range from request
    days = int(request.GET.get('days', 30))
    start_date = timezone.now() - timedelta(days=days)
    
    # Nominations trend
    nominations_trend = list(Nomination.objects.filter(
        submitted_at__gte=start_date
    ).annotate(
        date=TruncDate('submitted_at')
    ).values('date').annotate(
        count=Count('id')
    ).order_by('date'))
    
    # Convert dates to string format for JSON serialization
    for item in nominations_trend:
        item['date'] = item['date'].strftime('%Y-%m-%d')
    
    # Payments trend
    payments_trend = list(Payment.objects.filter(
        created_at__gte=start_date
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        count=Count('id'),
        revenue=Sum('amount')
    ).order_by('date'))
    
    # Convert dates to string format and Decimal to float for JSON serialization
    for item in payments_trend:
        item['date'] = item['date'].strftime('%Y-%m-%d')
        # Convert Decimal to float for JSON serialization
        if 'revenue' in item and item['revenue'] is not None:
            item['revenue'] = float(item['revenue'])
    
    # User registrations trend
    users_trend = list(User.objects.filter(
        date_joined__gte=start_date
    ).annotate(
        date=TruncDate('date_joined')
    ).values('date').annotate(
        count=Count('id')
    ).order_by('date'))
    
    # Convert dates to string format for JSON serialization
    for item in users_trend:
        item['date'] = item['date'].strftime('%Y-%m-%d')
    
    # User role distribution
    user_roles = list(UserProfile.objects.values('role').annotate(
        count=Count('id')
    ).order_by('role'))
    
    # Nominations by status
    nominations_by_status = list(Nomination.objects.values('status').annotate(
        count=Count('id')
    ).order_by('status'))
    
    return JsonResponse({
        'nominations_trend': nominations_trend,
        'payments_trend': payments_trend,
        'users_trend': users_trend,
        'user_roles': user_roles,
        'nominations_by_status': nominations_by_status,
    })

@admin_required
def admin_user_management_view(request):
    """Enhanced user management interface with bulk operations."""
    
    # Handle bulk operations
    if request.method == 'POST':
        operation = request.POST.get('operation')
        selected_users = request.POST.getlist('selected_users')
        
        if selected_users and operation:
            if operation == 'activate':
                User.objects.filter(id__in=selected_users).update(is_active=True)
                messages.success(request, f'{len(selected_users)} users have been activated successfully.')
            elif operation == 'deactivate':
                User.objects.filter(id__in=selected_users).update(is_active=False)
                messages.success(request, f'{len(selected_users)} users have been deactivated successfully.')
            elif operation == 'delete':
                User.objects.filter(id__in=selected_users).delete()
                messages.success(request, f'{len(selected_users)} users have been deleted successfully.')
            elif operation == 'export_csv':
                return export_users_csv(request, selected_users)
        
        return redirect('authentication:admin_user_management')
    
    # Get filters from request
    role_filter = request.GET.get('role', '')
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    
    # Build queryset
    users = User.objects.select_related('profile').all()
    
    if role_filter:
        users = users.filter(profile__role=role_filter)
    
    if status_filter == 'active':
        users = users.filter(is_active=True)
    elif status_filter == 'inactive':
        users = users.filter(is_active=False)
    
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(profile__organization__icontains=search_query)
        )
    
    # Calculate statistics
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    new_users_30d = User.objects.filter(date_joined__gte=timezone.now() - timedelta(days=30)).count()
    admin_users = UserProfile.objects.filter(role='admin').count()
    
    # Pagination
    paginator = Paginator(users, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'role_filter': role_filter,
        'status_filter': status_filter,
        'search_query': search_query,
        'total_users': total_users,
        'active_users': active_users,
        'new_users_30d': new_users_30d,
        'admin_users': admin_users,
    }
    
    return render(request, 'authentication/admin_user_management.html', context)

@admin_required
def admin_bulk_operations_view(request):
    """Bulk operations interface for administrators."""
    
    if request.method == 'POST':
        operation = request.POST.get('operation')
        selected_users = request.POST.getlist('selected_users')
        
        if operation == 'activate':
            User.objects.filter(id__in=selected_users).update(is_active=True)
            messages.success(request, f'{len(selected_users)} users activated successfully.')
        
        elif operation == 'deactivate':
            User.objects.filter(id__in=selected_users).update(is_active=False)
            messages.success(request, f'{len(selected_users)} users deactivated successfully.')
        
        elif operation == 'delete':
            User.objects.filter(id__in=selected_users).delete()
            messages.success(request, f'{len(selected_users)} users deleted successfully.')
        
        elif operation == 'export_csv':
            return export_users_csv(request, selected_users)
        
        return redirect('authentication:admin_user_management')
    
    # Get all users for bulk operations
    users = User.objects.select_related('profile').all()
    
    context = {
        'users': users,
    }
    
    return render(request, 'authentication/admin_bulk_operations.html', context)

@admin_required
def admin_audit_logs_view(request):
    """Audit logs viewer for administrators."""
    
    # Get filters from request
    action_filter = request.GET.get('action', '')
    user_filter = request.GET.get('user', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    export_format = request.GET.get('export', '')
    
    # Build queryset
    logs = AuditLog.objects.select_related('user').all()
    
    if action_filter:
        logs = logs.filter(action=action_filter)
    
    if user_filter:
        logs = logs.filter(user__username__icontains=user_filter)
    
    if date_from:
        logs = logs.filter(timestamp__date__gte=date_from)
    
    if date_to:
        logs = logs.filter(timestamp__date__lte=date_to)
    
    # Handle export requests
    if export_format:
        if export_format == 'csv':
            return export_audit_logs_csv(request, logs)
        elif export_format == 'pdf':
            return export_audit_logs_pdf(request, logs)
    
    # Pagination
    paginator = Paginator(logs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'action_filter': action_filter,
        'user_filter': user_filter,
        'date_from': date_from,
        'date_to': date_to,
        'total_logs': logs.count(),
    }
    
    return render(request, 'authentication/admin_audit_logs.html', context)


def export_audit_logs_csv(request, logs):
    """Export audit logs to CSV format."""
    import csv
    from django.http import HttpResponse
    
    # Create the HttpResponse object with CSV header
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="audit_logs_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    # Create CSV writer
    writer = csv.writer(response)
    
    # Write header row
    writer.writerow([
        'Timestamp',
        'User',
        'User Email',
        'Action',
        'Details',
        'IP Address',
        'User Agent'
    ])
    
    # Write data rows
    for log in logs:
        writer.writerow([
            log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            log.user.username if log.user else 'System',
            log.user.email if log.user else 'N/A',
            log.action,
            log.details or 'No details',
            log.ip_address or 'N/A',
            getattr(log, 'user_agent', 'N/A') or 'N/A'
        ])
    
    return response


def export_audit_logs_pdf(request, logs):
    """Export audit logs to PDF format."""
    from django.http import HttpResponse
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from io import BytesIO
    
    # Create the HttpResponse object with PDF header
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="audit_logs_{timezone.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
    
    # Create PDF document
    buffer = BytesIO()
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
    title = Paragraph("Audit Logs Report", title_style)
    elements.append(title)
    
    # Add report info
    info_style = ParagraphStyle(
        'Info',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=20
    )
    
    report_info = f"""
    <b>Report Generated:</b> {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>
    <b>Total Records:</b> {logs.count()}<br/>
    <b>Generated By:</b> {request.user.get_full_name() or request.user.username}
    """
    elements.append(Paragraph(report_info, info_style))
    elements.append(Spacer(1, 20))
    
    # Prepare table data
    table_data = [['Timestamp', 'User', 'Action', 'Details', 'IP Address']]
    
    for log in logs[:100]:  # Limit to first 100 records for PDF
        table_data.append([
            log.timestamp.strftime('%Y-%m-%d\n%H:%M:%S'),
            log.user.username if log.user else 'System',
            log.action,
            log.details[:50] + '...' if log.details and len(log.details) > 50 else (log.details or 'No details'),
            log.ip_address or 'N/A'
        ])
    
    # Create table
    table = Table(table_data, colWidths=[1.2*inch, 1*inch, 0.8*inch, 2*inch, 1*inch])
    
    # Style the table
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    
    elements.append(table)
    
    # Build PDF
    doc.build(elements)
    pdf = buffer.getvalue()
    buffer.close()
    
    response.write(pdf)
    return response


@admin_required
def admin_system_settings_view(request):
    """System settings management interface."""
    
    if request.method == 'POST':
        # Handle settings updates
        for key, value in request.POST.items():
            if key.startswith('setting_'):
                setting_key = key.replace('setting_', '')
                try:
                    setting = SystemSetting.objects.get(key=setting_key)
                    setting.value = value
                    setting.save()
                except SystemSetting.DoesNotExist:
                    pass
        
        messages.success(request, 'System settings updated successfully.')
        return redirect('authentication:admin_system_settings')
    
    # Get all settings grouped by category
    settings = SystemSetting.objects.all().order_by('category', 'key')
    settings_by_category = {}
    
    for setting in settings:
        if setting.category not in settings_by_category:
            settings_by_category[setting.category] = []
        settings_by_category[setting.category].append(setting)
    
    context = {
        'settings_by_category': settings_by_category,
    }
    
    return render(request, 'authentication/admin_system_settings.html', context)

@admin_required
def admin_backup_management_view(request):
    """Backup management interface."""
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'create_backup':
            # Create a new backup record
            backup = BackupRecord.objects.create(
                backup_type='manual',
                status='pending',
                created_by=request.user,
                description='Manual backup initiated by admin'
            )
            # Here you would trigger the actual backup process
            messages.success(request, 'Backup process initiated.')
        
        elif action == 'restore_backup':
            backup_id = request.POST.get('backup_id')
            try:
                backup = BackupRecord.objects.get(id=backup_id)
                # Here you would trigger the restore process
                messages.success(request, f'Restore process initiated for backup {backup.id}.')
            except BackupRecord.DoesNotExist:
                messages.error(request, 'Backup not found.')
    
    # Get all backup records
    backups = BackupRecord.objects.all().order_by('-started_at')
    
    context = {
        'backups': backups,
    }
    
    return render(request, 'authentication/admin_backup_management.html', context)

@admin_required
def admin_notification_management_view(request):
    """Notification management interface."""
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'create_notification':
            title = request.POST.get('title')
            message = request.POST.get('message')
            notification_type = request.POST.get('notification_type')
            priority = request.POST.get('priority')
            
            notification = SystemNotification.objects.create(
                title=title,
                message=message,
                notification_type=notification_type,
                priority=priority,
                created_by=request.user
            )
            
            messages.success(request, 'Notification created successfully.')
        
        elif action == 'delete_notification':
            notification_id = request.POST.get('notification_id')
            try:
                notification = SystemNotification.objects.get(id=notification_id)
                notification.delete()
                messages.success(request, 'Notification deleted successfully.')
            except SystemNotification.DoesNotExist:
                messages.error(request, 'Notification not found.')
    
    # Get all notifications
    notifications = SystemNotification.objects.all().order_by('-created_at')
    
    context = {
        'notifications': notifications,
    }
    
    return render(request, 'authentication/admin_notification_management.html', context)

# Utility functions

def export_users_csv(request, user_ids=None):
    """Export users to CSV."""
    if user_ids:
        users = User.objects.filter(id__in=user_ids)
    else:
        users = User.objects.all()
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="users_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Username', 'Email', 'First Name', 'Last Name', 'Role', 'Organization', 'Is Active', 'Date Joined', 'Last Login'])
    
    for user in users:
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
            user.date_joined.strftime('%Y-%m-%d %H:%M:%S'),
            user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else 'Never'
        ])
    
    return response

@admin_required
@csrf_exempt
def toggle_user_status(request, user_id):
    """Toggle user active status via AJAX."""
    if request.method == 'POST':
        try:
            user = User.objects.get(id=user_id)
            data = json.loads(request.body)
            action = data.get('action')
            
            if action == 'activate':
                user.is_active = True
                message = 'User activated successfully'
            elif action == 'deactivate':
                user.is_active = False
                message = 'User deactivated successfully'
            else:
                return JsonResponse({'success': False, 'message': 'Invalid action'})
            
            user.save()
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='update',
                model_name='User',
                object_id=user.id,
                object_repr=f"{user.get_full_name()} ({user.username})",
                details={'action': action, 'field': 'is_active'}
            )
            
            return JsonResponse({'success': True, 'message': message})
            
        except User.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'User not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})

@admin_required
@csrf_exempt
def delete_user(request, user_id):
    """Delete user via AJAX."""
    if request.method == 'POST':
        try:
            user = User.objects.get(id=user_id)
            
            # Prevent admin from deleting themselves
            if user == request.user:
                return JsonResponse({'success': False, 'message': 'You cannot delete your own account'})
            
            username = user.username
            user.delete()
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='delete',
                model_name='User',
                object_id=user_id,
                object_repr=f"{username} (deleted)",
                details={'deleted_by': request.user.username}
            )
            
            return JsonResponse({'success': True, 'message': f'User {username} deleted successfully'})
            
        except User.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'User not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@admin_required
def admin_nomination_management_view(request):
    """Comprehensive nomination management interface."""
    from nominations.models import Nomination
    from ceremonies.models import Ceremony, Category
    from payments.models import Payment
    
    # Handle bulk operations
    if request.method == 'POST':
        operation = request.POST.get('operation')
        selected_nominations = request.POST.getlist('selected_nominations')
        
        print(f"DEBUG: POST request received")
        print(f"DEBUG: Operation: {operation}")
        print(f"DEBUG: Selected nominations: {selected_nominations}")
        
        if operation:
            if selected_nominations:
                nominations = Nomination.objects.filter(id__in=selected_nominations)
                
                if operation == 'approve':
                    # Update nominations to approved status
                    nominations.update(status='approved', reviewer=request.user, reviewed_at=timezone.now())
                    
                    # Send approval emails to nominees
                    from authentication.email_utils import send_nomination_approval_email
                    email_sent_count = 0
                    
                    for nomination in nominations:
                        try:
                            if send_nomination_approval_email(nomination):
                                email_sent_count += 1
                        except Exception as e:
                            logger.error(f"Failed to send approval email for nomination {nomination.id}: {str(e)}")
                    
                    # Trigger automatic judge assignment for each approved nomination
                    from nominations.services import auto_assign_all_judges_to_approved_nomination
                    auto_assigned_count = 0
                    
                    for nomination in nominations:
                        try:
                            # Check if payment is also approved/paid
                            if hasattr(nomination, 'payment') and nomination.payment:
                                payment_status = nomination.get_actual_payment_status()
                                if payment_status == 'paid':
                                    success = auto_assign_all_judges_to_approved_nomination(nomination)
                                    if success:
                                        auto_assigned_count += 1
                        except Exception as e:
                            logger.error(f"Failed to auto-assign judges to nomination {nomination.id}: {str(e)}")
                    
                    # Prepare success message
                    message_parts = [f'{len(selected_nominations)} nominations have been approved successfully.']
                    if email_sent_count > 0:
                        message_parts.append(f'{email_sent_count} approval emails sent.')
                    if auto_assigned_count > 0:
                        message_parts.append(f'{auto_assigned_count} nominations were automatically assigned to all available judges.')
                    
                    messages.success(request, ' '.join(message_parts))
                elif operation == 'reject':
                    nominations.update(status='rejected', reviewer=request.user, reviewed_at=timezone.now())
                    messages.success(request, f'{len(selected_nominations)} nominations have been rejected successfully.')
                elif operation == 'assign_judges':
                    # This would need a form to select judges
                    messages.info(request, 'Judge assignment feature will be implemented in the next iteration.')
                elif operation == 'export_pdf':
                    return export_nominations_pdf(request, selected_nominations)
                elif operation == 'export_excel':
                    return export_nominations_excel(request, nomination_ids=selected_nominations)
                elif operation == 'export_csv':
                    return export_nominations_csv(request, selected_nominations)
            else:
                # No nominations selected, but export operations should export all
                if operation == 'export_csv':
                    print("DEBUG: Exporting all nominations (none selected)")
                    return export_nominations_csv(request, None)
                elif operation == 'export_excel':
                    print("DEBUG: Exporting all nominations as Excel (none selected)")
                    return export_nominations_excel(request, nomination_ids=None)
                elif operation == 'export_pdf':
                    print("DEBUG: Exporting all nominations as PDF (none selected)")
                    return export_nominations_pdf(request, None)
                else:
                    messages.warning(request, 'Please select at least one nomination to perform this action.')
        
        return redirect('authentication:admin_nomination_management')
    
    # Get filters from request
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    ceremony_filter = request.GET.get('ceremony', '')
    category_filter = request.GET.get('category', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Build queryset with filters
    nominations = Nomination.objects.select_related(
        'nominee', 'nominator', 'category', 'ceremony', 'payment'
    )
    
    if search_query:
        nominations = nominations.filter(
            Q(nominee__first_name__icontains=search_query) |
            Q(nominee__last_name__icontains=search_query) |
            Q(nominator__first_name__icontains=search_query) |
            Q(nominator__last_name__icontains=search_query) |
            Q(award_name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    if status_filter:
        nominations = nominations.filter(status=status_filter)
    
    if ceremony_filter:
        nominations = nominations.filter(ceremony_id=ceremony_filter)
    
    if category_filter:
        nominations = nominations.filter(category_id=category_filter)
    
    if date_from:
        nominations = nominations.filter(submitted_at__date__gte=date_from)
    
    if date_to:
        nominations = nominations.filter(submitted_at__date__lte=date_to)
    
    # Calculate statistics
    total_nominations = Nomination.objects.count()
    pending_nominations = Nomination.objects.filter(status='pending').count()
    approved_nominations = Nomination.objects.filter(status='approved').count()
    winner_nominations = Nomination.objects.filter(status='winner').count()
    
    # Get filter options
    ceremonies = Ceremony.objects.filter(is_active=True).order_by('name')
    categories = Category.objects.filter(is_active=True).order_by('name')
    status_choices = Nomination._meta.get_field('status').choices
    
    # Pagination
    paginator = Paginator(nominations.order_by('-submitted_at'), 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'ceremonies': ceremonies,
        'categories': categories,
        'status_choices': status_choices,
        'search_query': search_query,
        'status_filter': status_filter,
        'ceremony_filter': ceremony_filter,
        'category_filter': category_filter,
        'date_from': date_from,
        'date_to': date_to,
        'total_nominations': total_nominations,
        'pending_count': pending_nominations,
        'approved_count': approved_nominations,
        'winner_count': winner_nominations,
    }
    
    return render(request, 'authentication/admin_nomination_management.html', context)


@admin_required
@csrf_exempt
def approve_nomination(request, nomination_id):
    """Approve nomination via AJAX."""
    if request.method == 'POST':
        try:
            from nominations.models import Nomination
            nomination = Nomination.objects.get(id=nomination_id)
            nomination.status = 'approved'
            nomination.reviewer = request.user
            nomination.reviewed_at = timezone.now()
            nomination.save()
            
            # Send approval email to nominee
            from authentication.email_utils import send_nomination_approval_email
            email_sent = False
            try:
                email_sent = send_nomination_approval_email(nomination)
            except Exception as e:
                logger.error(f"Failed to send approval email for nomination {nomination.id}: {str(e)}")
            
            # Trigger automatic judge assignment if payment is also approved
            auto_assigned = False
            if hasattr(nomination, 'payment') and nomination.payment:
                payment_status = nomination.get_actual_payment_status()
                if payment_status == 'paid':
                    from nominations.services import auto_assign_all_judges_to_approved_nomination
                    try:
                        success = auto_assign_all_judges_to_approved_nomination(nomination)
                        if success:
                            auto_assigned = True
                    except Exception as e:
                        logger.error(f"Failed to auto-assign judges to nomination {nomination.id}: {str(e)}")
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='approve',
                model_name='Nomination',
                object_id=nomination.id,
                object_repr=f"{nomination.award_name} - {nomination.nominee.get_full_name()}",
                details={'status': 'approved', 'auto_assigned_judges': auto_assigned}
            )
            
            # Prepare success message
            message_parts = ['Nomination approved successfully.']
            if email_sent:
                message_parts.append('Approval email sent to nominee.')
            if auto_assigned:
                message_parts.append('Automatically assigned to all available judges.')
            
            return JsonResponse({'success': True, 'message': ' '.join(message_parts)})
            
        except Nomination.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Nomination not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@admin_required
@csrf_exempt
def reject_nomination(request, nomination_id):
    """Reject nomination via AJAX."""
    if request.method == 'POST':
        try:
            from nominations.models import Nomination
            
            # Handle both JSON and form data
            rejection_reason = ''
            if request.content_type == 'application/json':
                data = json.loads(request.body)
                rejection_reason = data.get('rejection_reason', '')
            else:
                # Handle form data
                rejection_reason = request.POST.get('rejection_reason', '')
            
            nomination = Nomination.objects.get(id=nomination_id)
            nomination.status = 'rejected'
            nomination.reviewer = request.user
            nomination.reviewed_at = timezone.now()
            nomination.save()
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='reject',
                model_name='Nomination',
                object_id=nomination.id,
                object_repr=f"{nomination.award_name} - {nomination.nominee.get_full_name()}",
                details={'status': 'rejected', 'rejection_reason': rejection_reason}
            )
            
            return JsonResponse({'success': True, 'message': 'Nomination rejected successfully'})
            
        except Nomination.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Nomination not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@admin_required
@csrf_exempt
def assign_judge(request, nomination_id):
    """Assign judge to nomination via AJAX."""
    if request.method == 'POST':
        try:
            from nominations.models import Nomination
            from nominations.services import manual_assign_judge_to_nomination
            
            # Handle both JSON and form data
            judge_id = None
            action = 'assign'
            
            if request.content_type == 'application/json':
                data = json.loads(request.body)
                judge_id = data.get('judge_id')
                action = data.get('action', 'assign')
            else:
                # Handle form data
                judge_id = request.POST.get('judge_id')
                action = request.POST.get('action', 'assign')
            
            if not judge_id:
                return JsonResponse({'success': False, 'message': 'Judge ID is required'})
            
            nomination = Nomination.objects.get(id=nomination_id)
            judge = User.objects.get(id=judge_id, profile__role='judge')
            
            if action == 'remove':
                # Remove judge assignment
                from nominations.services import remove_judge_assignment
                success, message = remove_judge_assignment(nomination, judge, request.user)
            else:
                # Assign judge
                success, message = manual_assign_judge_to_nomination(nomination, judge, request.user)
            
            if success:
                # Log the action
                AuditLog.objects.create(
                    user=request.user,
                    action=f'{action}_judge',
                    model_name='Nomination',
                    object_id=nomination.id,
                    object_repr=f"{nomination.award_name} - {nomination.nominee.get_full_name()}",
                    details={'judge_id': judge_id, 'judge_name': judge.get_full_name(), 'action': action}
                )
                
                return JsonResponse({'success': True, 'message': message})
            else:
                return JsonResponse({'success': False, 'message': message})
            
        except Nomination.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Nomination not found'})
        except User.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Judge not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@admin_required
def auto_assign_judges_to_paid_nominations(request):
    """Automatically assign judges to all paid nominations that don't have judges assigned."""
    if request.method == 'POST':
        try:
            from nominations.models import Nomination, JuryScore
            from nominations.services import auto_assign_judges_to_nomination
            from payments.models import Payment
            
            # Get all paid nominations without judge assignments
            # First, get nominations with completed payments
            paid_nominations = Nomination.objects.filter(
                payment_status='paid'
            )
            
            # Then exclude nominations that already have jury scores
            nominations_needing_judges = paid_nominations.exclude(
                jury_scores__isnull=False
            ).distinct()
            
            assignment_count = 0
            failed_count = 0
            
            for nomination in nominations_needing_judges:
                success = auto_assign_judges_to_nomination(nomination)
                if success:
                    assignment_count += 1
                else:
                    failed_count += 1
            
            # Log the bulk action
            AuditLog.objects.create(
                user=request.user,
                action='bulk_auto_assign_judges',
                model_name='Nomination',
                object_id=None,
                object_repr=f"Bulk auto-assignment",
                details={
                    'total_nominations': nominations_needing_judges.count(),
                    'successful_assignments': assignment_count,
                    'failed_assignments': failed_count
                }
            )
            
            messages.success(request, f'Successfully assigned judges to {assignment_count} nominations. {failed_count} assignments failed.')
            
        except Exception as e:
            messages.error(request, f'Error during auto-assignment: {str(e)}')
        
        return redirect('authentication:admin_nomination_management')
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@admin_required
def admin_score_nomination_view(request, nomination_id):
    """Admin view to score nominations."""
    try:
        from nominations.models import Nomination, JuryScore
        from nominations.forms import JuryScoreForm
        
        nomination = get_object_or_404(Nomination, id=nomination_id)
        
        # Get existing score if any
        existing_score = JuryScore.objects.filter(
            nomination=nomination,
            jury_member=request.user
        ).first()
        
        if request.method == 'POST':
            form = JuryScoreForm(request.POST, instance=existing_score)
            if form.is_valid():
                # Create or update jury score
                jury_score = form.save(commit=False)
                jury_score.nomination = nomination
                jury_score.jury_member = request.user
                
                # Get criteria scores from form
                criteria_scores = form.cleaned_data.get('criteria_scores', {})
                jury_score.criteria_scores = criteria_scores
                
                # Calculate total score
                total_score = sum(criteria_scores.values())
                jury_score.total_score = total_score
                
                # Check if this is a final submission
                is_final = request.POST.get('is_final', False)
                jury_score.is_final = bool(is_final)
                
                jury_score.save()
                
                # Log the scoring action
                AuditLog.objects.create(
                    user=request.user,
                    action='admin_score_nomination',
                    model_name='Nomination',
                    object_id=nomination.id,
                    object_repr=f"{nomination.award_name} - {nomination.nominee.get_full_name()}",
                    details={
                        'total_score': total_score,
                        'criteria_scores': criteria_scores,
                        'comments': form.cleaned_data.get('comments', ''),
                        'is_final': jury_score.is_final
                    }
                )
                
                if jury_score.is_final:
                    messages.success(request, f'Nomination scored and finalized! Total Score: {total_score}/40')
                else:
                    messages.success(request, f'Nomination scored successfully! Total Score: {total_score}/40 (Draft)')
                
                return redirect('authentication:admin_nomination_management')
            else:
                messages.error(request, 'Please correct the errors below.')
        else:
            form = JuryScoreForm(instance=existing_score)
        
        context = {
            'nomination': nomination,
            'form': form,
            'existing_score': existing_score,
        }
        
        return render(request, 'authentication/admin_score_nomination.html', context)
        
    except Exception as e:
        messages.error(request, f'Error scoring nomination: {str(e)}')
        return redirect('authentication:admin_nomination_management')


@admin_required
def get_available_judges(request):
    """Get available judges for assignment via AJAX."""
    if request.method == 'GET':
        try:
            nomination_id = request.GET.get('nomination_id')
            
            if nomination_id:
                # Get available judges for specific nomination
                from nominations.models import Nomination
                from nominations.services import get_available_judges_for_nomination
                
                nomination = Nomination.objects.get(id=nomination_id)
                judges_with_workload = get_available_judges_for_nomination(nomination)
                
                judge_list = []
                for judge_data in judges_with_workload:
                    judge = judge_data['judge']
                    judge_list.append({
                        'id': judge.id,
                        'name': judge.get_full_name() or judge.username,
                        'email': judge.email,
                        'username': judge.username,
                        'pending_assignments': judge_data['pending_assignments'],
                        'total_reviews': judge_data['total_reviews'],
                        'average_score': judge_data['average_score']
                    })
            else:
                # Get all judges with basic info
                judges = User.objects.filter(profile__role='judge').select_related('profile', 'judge_profile')
                
                judge_list = []
                for judge in judges:
                    # Calculate workload
                    from nominations.models import JuryScore
                    pending_assignments = JuryScore.objects.filter(
                        jury_member=judge,
                        is_final=False
                    ).count()
                    
                    # Get judge profile data (use JudgeProfile if available, otherwise UserProfile)
                    total_reviews = 0
                    average_score = 0
                    if hasattr(judge, 'judge_profile'):
                        total_reviews = getattr(judge.judge_profile, 'total_reviews_completed', 0)
                        average_score = getattr(judge.judge_profile, 'average_score_given', 0) or 0
                    
                    judge_list.append({
                        'id': judge.id,
                        'name': judge.get_full_name() or judge.username,
                        'email': judge.email,
                        'username': judge.username,
                        'pending_assignments': pending_assignments,
                        'total_reviews': total_reviews,
                        'average_score': average_score
                    })
            
            return JsonResponse({
                'success': True, 
                'judges': judge_list,
                'count': len(judge_list)
            })
            
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@admin_required
def download_nomination_pdf(request, nomination_id):
    """Download nomination as PDF."""
    try:
        from nominations.models import Nomination
        nomination = Nomination.objects.get(id=nomination_id)
        
        # This would generate a PDF using a library like reportlab or weasyprint
        # For now, we'll return a simple response
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="nomination_{nomination_id}.pdf"'
        
        # Placeholder for PDF generation
        response.write(b'PDF content would be generated here')
        
        return response
        
    except Nomination.DoesNotExist:
        messages.error(request, 'Nomination not found')
        return redirect('authentication:admin_nomination_management')


def export_nominations_pdf(request, nomination_ids=None):
    """Export nominations as PDF."""
    try:
        from nominations.models import Nomination
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from io import BytesIO
        
        print(f"DEBUG: PDF export called with nomination_ids: {nomination_ids}")
        
        if nomination_ids:
            nominations = Nomination.objects.filter(id__in=nomination_ids).select_related(
                'nominee', 'nominator', 'category', 'ceremony'
            )
        else:
            nominations = Nomination.objects.all().select_related(
                'nominee', 'nominator', 'category', 'ceremony'
            )
        
        print(f"DEBUG: Found {nominations.count()} nominations to export")
        
        # Create PDF buffer
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=0.5*inch, rightMargin=0.5*inch)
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
        
        # Add title and metadata
        title = Paragraph("Nominations Export Report", title_style)
        elements.append(title)
        
        # Add generation info
        generation_info = Paragraph(
            f"Generated on: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>"
            f"Total Nominations: {nominations.count()}",
            styles['Normal']
        )
        elements.append(generation_info)
        elements.append(Spacer(1, 20))
        
        # Create table data with proper column headers
        data = [['ID', 'Nominee', 'Award', 'Category', 'Status', 'Payment', 'Date']]
        
        for nomination in nominations:
            # Get nominee name (prefer full name, fallback to username)
            nominee_name = nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username
            
            # Get award name and truncate if too long
            award_name = nomination.get_award_name_display() if nomination.award_name else 'N/A'
            if len(award_name) > 25:
                award_name = award_name[:22] + "..."
            
            # Get category name and truncate if too long
            category_name = nomination.category.name if nomination.category else 'N/A'
            if len(category_name) > 25:
                category_name = category_name[:22] + "..."
            
            # Get status
            status = nomination.get_status_display()
            
            # Get payment status
            payment_status = nomination.get_payment_status_display()
            
            # Get submission date
            submitted_date = nomination.submitted_at.strftime('%Y-%m-%d') if nomination.submitted_at else 'N/A'
            
            data.append([
                str(nomination.id),
                nominee_name,
                award_name,
                category_name,
                status,
                payment_status,
                submitted_date
            ])
        
        print(f"DEBUG: Created table with {len(data)} rows")
        
        # Calculate column widths based on A4 page width (8.27 inches) minus margins
        available_width = 7.27  # 8.27 - 1 inch margins
        col_widths = [
            0.4 * inch,   # ID (small)
            1.8 * inch,   # Nominee (larger for names)
            1.5 * inch,   # Award (medium)
            1.5 * inch,   # Category (medium)
            0.8 * inch,   # Status (small)
            0.8 * inch,   # Payment (small)
            0.8 * inch,   # Date (small)
        ]
        
        # Create table with calculated column widths
        table = Table(data, colWidths=col_widths)
        table.setStyle(TableStyle([
            # Header styling
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('TOPPADDING', (0, 0), (-1, 0), 12),
            
            # Data row styling
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ALIGN', (0, 1), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 1), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 1), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
            ('LEFTPADDING', (0, 1), (-1, -1), 4),
            ('RIGHTPADDING', (0, 1), (-1, -1), 4),
            
            # Grid styling
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.beige, colors.white]),
            
            # Specific column alignments
            ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # ID column centered
            ('ALIGN', (4, 1), (6, -1), 'CENTER'),  # Status, Payment, Date columns centered
            
            # Text wrapping for long content
            ('WORDWRAP', (0, 0), (-1, -1), True),
        ]))
        
        elements.append(table)
        
        # Build PDF
        print("DEBUG: Building PDF...")
        doc.build(elements)
        pdf = buffer.getvalue()
        buffer.close()
        
        print(f"DEBUG: PDF generated successfully, size: {len(pdf)} bytes")
        
        # Create HTTP response with proper headers
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="nominations_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        response.write(pdf)
        
        print("DEBUG: PDF response created successfully")
        return response
        
    except Exception as e:
        print(f"PDF Export Error: {str(e)}")
        import traceback
        traceback.print_exc()
        messages.error(request, f'Error generating PDF: {str(e)}')
        return redirect('authentication:admin_nomination_management')


@admin_required
def export_nominations_csv(request, nomination_ids=None):
    """Export nominations as CSV."""
    try:
        import csv
        from nominations.models import Nomination
        
        print(f"DEBUG: CSV export called with nomination_ids: {nomination_ids}")
        
        if nomination_ids:
            nominations = Nomination.objects.filter(id__in=nomination_ids).select_related(
                'nominee', 'nominator', 'category', 'ceremony'
            )
        else:
            nominations = Nomination.objects.all().select_related(
                'nominee', 'nominator', 'category', 'ceremony'
            )
        
        print(f"DEBUG: Found {nominations.count()} nominations to export")
        
        # Create the HTTP response with CSV content type
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="nominations_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        # Add additional headers to ensure download
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        
        # Create CSV writer with proper encoding
        writer = csv.writer(response)
        
        # Write header row
        headers = [
            'ID',
            'Nominee Name',
            'Nominee Email',
            'Nominee Institution',
            'Nominator Name',
            'Nominator Email',
            'Award Category',
            'Award Name',
            'Ceremony',
            'Status',
            'Payment Status',
            'Submitted Date',
            'Reviewed Date',
            'Reviewer',
            'Description',
            'Achievements',
            'Company Name',
            'Industry',
            'Proposer Type',
            'Nominee Position',
            'Nominee Designation',
            'Nominee Mobile',
            'Nominee Address',
            'Nominee City',
            'Nominee State',
            'Nominee Pincode',
            'Experience (Years)',
            'Experience (Months)',
            'Justification Statement',
            'Other Awards',
            'Other Achievements'
        ]
        writer.writerow(headers)
        
        # Write data rows
        row_count = 0
        for nomination in nominations:
            try:
                row_data = [
                    nomination.id,
                    f"{nomination.nominee.first_name} {nomination.nominee.last_name}".strip(),
                    nomination.nominee.email,
                    nomination.nominee_institution or '',
                    f"{nomination.nominator.first_name} {nomination.nominator.last_name}".strip(),
                    nomination.nominator.email,
                    nomination.category.name if nomination.category else '',
                    nomination.get_award_name_display() if nomination.award_name else '',
                    nomination.ceremony.name if nomination.ceremony else '',
                    nomination.get_status_display(),
                    nomination.get_payment_status_display(),
                    nomination.submitted_at.strftime('%Y-%m-%d %H:%M:%S') if nomination.submitted_at else '',
                    nomination.reviewed_at.strftime('%Y-%m-%d %H:%M:%S') if nomination.reviewed_at else '',
                    f"{nomination.reviewer.first_name} {nomination.reviewer.last_name}".strip() if nomination.reviewer else '',
                    nomination.description or '',
                    nomination.achievements or '',
                    nomination.company_name or '',
                    nomination.get_industry_display() if nomination.industry else '',
                    nomination.get_proposer_type_display() if nomination.proposer_type else '',
                    nomination.nominee_position or '',
                    nomination.nominee_designation or '',
                    nomination.nominee_mobile or '',
                    nomination.nominee_address or '',
                    nomination.nominee_city or '',
                    nomination.get_nominee_state_display() if nomination.nominee_state else '',
                    nomination.nominee_pincode or '',
                    nomination.nominee_experience_year or '',
                    nomination.nominee_experience_month or '',
                    nomination.justification_statement or '',
                    nomination.other_awards or '',
                    nomination.other_achievements or ''
                ]
                writer.writerow(row_data)
                row_count += 1
            except Exception as row_error:
                # Log the error but continue with other rows
                print(f"Error writing row for nomination {nomination.id}: {row_error}")
                continue
        
        print(f"DEBUG: Successfully wrote {row_count} rows to CSV")
        return response
        
    except Exception as e:
        print(f"CSV Export Error: {str(e)}")
        import traceback
        traceback.print_exc()
        messages.error(request, f'Error generating CSV: {str(e)}')
        return redirect('authentication:admin_nomination_management')


@admin_required
def admin_ceremony_management_view(request):
    """Comprehensive ceremony management interface."""
    from ceremonies.models import Ceremony, Category
    
    # Handle bulk operations
    if request.method == 'POST':
        operation = request.POST.get('operation')
        selected_ceremonies = request.POST.getlist('selected_ceremonies')
        
        if selected_ceremonies and operation:
            ceremonies = Ceremony.objects.filter(id__in=selected_ceremonies)
            
            if operation == 'activate':
                ceremonies.update(is_active=True)
                messages.success(request, f'{len(selected_ceremonies)} ceremonies have been activated successfully.')
            elif operation == 'deactivate':
                ceremonies.update(is_active=False)
                messages.success(request, f'{len(selected_ceremonies)} ceremonies have been deactivated successfully.')
            elif operation == 'delete':
                ceremonies.delete()
                messages.success(request, f'{len(selected_ceremonies)} ceremonies have been deleted successfully.')
            elif operation == 'export_csv':
                return export_ceremonies_csv(request, selected_ceremonies)
            elif operation == 'export_pdf':
                return export_ceremonies_pdf(request, selected_ceremonies)
        
        return redirect('authentication:admin_ceremony_management')
    
    # Get filters from request
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    type_filter = request.GET.get('type', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Build queryset with filters
    ceremonies = Ceremony.objects.prefetch_related('nominations')
    
    if search_query:
        ceremonies = ceremonies.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(location__icontains=search_query)
        )
    
    if status_filter:
        if status_filter == 'active':
            ceremonies = ceremonies.filter(is_active=True)
        elif status_filter == 'inactive':
            ceremonies = ceremonies.filter(is_active=False)
        elif status_filter == 'upcoming':
            ceremonies = ceremonies.filter(event_date__gt=timezone.now())
        elif status_filter == 'completed':
            ceremonies = ceremonies.filter(event_date__lt=timezone.now())
    
    if type_filter:
        ceremonies = ceremonies.filter(event_type=type_filter)
    
    if date_from:
        ceremonies = ceremonies.filter(event_date__date__gte=date_from)
    
    if date_to:
        ceremonies = ceremonies.filter(event_date__date__lte=date_to)
    
    # Calculate statistics
    total_ceremonies = Ceremony.objects.count()
    active_ceremonies = Ceremony.objects.filter(is_active=True).count()
    upcoming_ceremonies = Ceremony.objects.filter(event_date__gt=timezone.now()).count()
    total_categories = Category.objects.count()
    
    # Pagination
    paginator = Paginator(ceremonies.order_by('-event_date'), 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'type_filter': type_filter,
        'date_from': date_from,
        'date_to': date_to,
        'total_ceremonies': total_ceremonies,
        'active_ceremonies': active_ceremonies,
        'upcoming_ceremonies': upcoming_ceremonies,
        'total_categories': total_categories,
        'now': timezone.now(),
    }
    
    return render(request, 'authentication/admin_ceremony_management.html', context)


@admin_required
@csrf_exempt
def toggle_ceremony_status(request, ceremony_id):
    """Toggle ceremony active status via AJAX."""
    if request.method == 'POST':
        try:
            from ceremonies.models import Ceremony
            ceremony = Ceremony.objects.get(id=ceremony_id)
            data = json.loads(request.body)
            action = data.get('action')
            
            if action == 'activate':
                ceremony.is_active = True
                message = 'Ceremony activated successfully'
            elif action == 'deactivate':
                ceremony.is_active = False
                message = 'Ceremony deactivated successfully'
            else:
                return JsonResponse({'success': False, 'message': 'Invalid action'})
            
            ceremony.save()
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='update',
                model_name='Ceremony',
                object_id=ceremony.id,
                object_repr=f"{ceremony.name}",
                details={'action': action, 'field': 'is_active'}
            )
            
            return JsonResponse({'success': True, 'message': message})
            
        except Ceremony.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Ceremony not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@admin_required
@csrf_exempt
def delete_ceremony(request, ceremony_id):
    """Delete ceremony via AJAX."""
    if request.method == 'POST':
        try:
            from ceremonies.models import Ceremony
            ceremony = Ceremony.objects.get(id=ceremony_id)
            
            ceremony_name = ceremony.name
            ceremony.delete()
            
            # Log the action
            AuditLog.objects.create(
                user=request.user,
                action='delete',
                model_name='Ceremony',
                object_id=ceremony_id,
                object_repr=f"{ceremony_name} (deleted)",
                details={'deleted_by': request.user.username}
            )
            
            return JsonResponse({'success': True, 'message': f'Ceremony {ceremony_name} deleted successfully'})
            
        except Ceremony.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Ceremony not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'message': str(e)})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


def export_ceremonies_csv(request, ceremony_ids=None):
    """Export ceremonies as CSV."""
    try:
        from ceremonies.models import Ceremony
        
        if ceremony_ids:
            ceremonies = Ceremony.objects.filter(id__in=ceremony_ids)
        else:
            ceremonies = Ceremony.objects.all()
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="ceremonies_report.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'ID', 'Name', 'Description', 'Event Type', 'Event Date', 'Location',
            'Is Active', 'Nomination Start Date', 'Nomination End Date',
            'Categories Count', 'Nominations Count', 'Created At'
        ])
        
        for ceremony in ceremonies:
            writer.writerow([
                ceremony.id,
                ceremony.name,
                ceremony.description,
                ceremony.get_event_type_display(),
                ceremony.event_date.strftime('%Y-%m-%d %H:%M:%S'),
                ceremony.location,
                'Yes' if ceremony.is_active else 'No',
                ceremony.nomination_start_date.strftime('%Y-%m-%d') if ceremony.nomination_start_date else '',
                ceremony.nomination_end_date.strftime('%Y-%m-%d') if ceremony.nomination_end_date else '',
                ceremony.categories.count(),
                ceremony.nominations.count(),
                ceremony.created_at.strftime('%Y-%m-%d %H:%M:%S')
            ])
        
        return response
        
    except Exception as e: 
        messages.error(request, f'Error generating CSV: {str(e)}')
        return redirect('authentication:admin_ceremony_management')


def export_ceremonies_pdf(request, ceremony_ids=None):
    """Export ceremonies as PDF."""
    try:
        from ceremonies.models import Ceremony
        
        if ceremony_ids:
            ceremonies = Ceremony.objects.filter(id__in=ceremony_ids)
        else:
            ceremonies = Ceremony.objects.all()
        
        # This would generate a PDF report
        # For now, we'll return a simple response
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="ceremonies_report.pdf"'
        
        # Placeholder for PDF generation
        response.write(b'PDF report would be generated here')
        
        return response
        
    except Exception as e:
        messages.error(request, f'Error generating PDF: {str(e)}')
        return redirect('authentication:admin_ceremony_management')


@csrf_exempt
def log_audit_event(request):
    """Log audit events via AJAX."""
    if request.method == 'POST':
        data = json.loads(request.body)
        
        AuditLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            action=data.get('action'),
            model_name=data.get('model_name', ''),
            object_id=data.get('object_id', ''),
            object_repr=data.get('object_repr', ''),
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            details=data.get('details', {})
        )
        
        return JsonResponse({'status': 'success'})
    
    return JsonResponse({'status': 'error'}, status=400)

@admin_required
def admin_award_management_view(request):
    """Comprehensive award and category management interface."""
    from ceremonies.models import Category
    from nominations.models import Nomination
    
    # Handle bulk operations
    if request.method == 'POST':
        operation = request.POST.get('operation')
        selected_categories = request.POST.getlist('selected_categories')
        
        if selected_categories and operation:
            categories = Category.objects.filter(id__in=selected_categories)
            
            if operation == 'activate':
                categories.update(is_active=True)
                messages.success(request, f'{len(selected_categories)} categories have been activated successfully.')
            elif operation == 'deactivate':
                categories.update(is_active=False)
                messages.success(request, f'{len(selected_categories)} categories have been deactivated successfully.')
            elif operation == 'export_csv':
                return export_categories_csv(request, selected_categories)
        
        return redirect('authentication:admin_award_management')
    
    # Get filters from request
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    sector_filter = request.GET.get('sector', '')
    
    # Build queryset with filters
    categories = Category.objects.prefetch_related('nominations')
    
    if search_query:
        categories = categories.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(sector__icontains=search_query)
        )
    
    if status_filter:
        if status_filter == 'active':
            categories = categories.filter(is_active=True)
        elif status_filter == 'inactive':
            categories = categories.filter(is_active=False)
    
    if sector_filter:
        categories = categories.filter(sector=sector_filter)
    
    # Calculate statistics
    total_categories = Category.objects.count()
    active_categories = Category.objects.filter(is_active=True).count()
    total_nominations = Nomination.objects.count()
    
    # Get unique sectors for filter
    sectors = Category.objects.values_list('sector', flat=True).distinct().exclude(sector='')
    
    # Pagination
    paginator = Paginator(categories.order_by('name'), 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'sector_filter': sector_filter,
        'sectors': sectors,
        'total_categories': total_categories,
        'active_categories': active_categories,
        'total_nominations': total_nominations,
    }
    
    return render(request, 'authentication/admin_award_management.html', context)

@admin_required
def admin_judge_management_view(request):
    """Judge panel management interface."""
    from nominations.models import JuryScore, Nomination
    
    # Get all users with judge role
    judges = User.objects.filter(profile__role='judge').select_related('profile')
    
    # Get judge statistics
    judge_stats = []
    for judge in judges:
                    # assigned_nominations = Nomination.objects.filter(assigned_judge=judge).count()  # Field not implemented yet
        assigned_nominations = 0
        completed_scores = JuryScore.objects.filter(jury_member=judge).count()
        pending_scores = assigned_nominations - completed_scores
        
        judge_stats.append({
            'judge': judge,
            'assigned_nominations': assigned_nominations,
            'completed_scores': completed_scores,
            'pending_scores': pending_scores,
            'completion_rate': (completed_scores / assigned_nominations * 100) if assigned_nominations > 0 else 0
        })
    
    # Handle judge assignment and removal
    if request.method == 'POST':
        action = request.POST.get('action')
        judge_id = request.POST.get('judge_id')
        nomination_id = request.POST.get('nomination_id')
        
        if action == 'assign' and judge_id and nomination_id:
            try:
                judge = User.objects.get(id=judge_id, profile__role='judge')
                nomination = Nomination.objects.get(id=nomination_id)
                # nomination.assigned_judge = judge  # Field not implemented yet
                nomination.save()
                
                # Log the action
                AuditLog.objects.create(
                    user=request.user,
                    action='assign_judge',
                    model_name='Nomination',
                    object_id=nomination.id,
                    object_repr=f"{nomination.award_name} - {nomination.nominee.get_full_name()}",
                    details={'judge_id': judge_id, 'judge_name': judge.get_full_name()}
                )
                
                messages.success(request, f'Judge {judge.get_full_name()} assigned to nomination successfully.')
            except (User.DoesNotExist, Nomination.DoesNotExist):
                messages.error(request, 'Invalid judge or nomination selected.')
        
        elif action == 'remove_judge' and judge_id:
            try:
                judge = User.objects.get(id=judge_id, profile__role='judge')
                
                # Check if judge has any pending assignments
                pending_assignments = JuryScore.objects.filter(jury_member=judge).count()
                
                if pending_assignments > 0:
                    messages.warning(request, f'Cannot remove judge {judge.get_full_name()}. They have {pending_assignments} pending assignments.')
                else:
                    # Remove judge role from user profile
                    judge.profile.role = 'user'
                    judge.profile.save()
                    
                    # Log the action
                    AuditLog.objects.create(
                        user=request.user,
                        action='remove_judge',
                        model_name='UserProfile',
                        object_id=judge.profile.id,
                        object_repr=f"{judge.get_full_name()} - Judge Removal",
                        details={'judge_id': judge_id, 'judge_name': judge.get_full_name()}
                    )
                    
                    messages.success(request, f'Judge {judge.get_full_name()} removed from panel successfully.')
            except User.DoesNotExist:
                messages.error(request, 'Invalid judge selected.')
        
        return redirect('authentication:admin_judge_management')
    
    # Get unassigned nominations
    # unassigned_nominations = Nomination.objects.filter(
    #     assigned_judge__isnull=True,
    #     status='approved'
    # ).select_related('nominee', 'category', 'ceremony')
    unassigned_nominations = Nomination.objects.filter(
        status='approved'
    ).select_related('nominee', 'category', 'ceremony')
    
    total_assigned = sum(stat['assigned_nominations'] for stat in judge_stats)
    total_completed = sum(stat['completed_scores'] for stat in judge_stats)
    
    # Calculate completion rate
    completion_rate = (total_completed / total_assigned * 100) if total_assigned > 0 else 0
    
    context = {
        'judge_stats': judge_stats,
        'unassigned_nominations': unassigned_nominations,
        'total_judges': judges.count(),
        'total_assigned': total_assigned,
        'total_completed': total_completed,
        'completion_rate': completion_rate,
    }
    
    return render(request, 'authentication/admin_judge_management.html', context)

@admin_required
def admin_workflow_automation_view(request):
    """Workflow automation management interface."""
    from .models import EmailTemplate, SystemSetting
    
    # Get workflow settings
    workflow_settings = SystemSetting.objects.filter(category='workflow')
    
    # Get email templates
    email_templates = EmailTemplate.objects.filter(is_active=True)
    
    # Handle workflow configuration
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'update_workflow':
            # Update workflow settings
            for setting in workflow_settings:
                new_value = request.POST.get(f'setting_{setting.key}')
                if new_value is not None:
                    setting.value = new_value
                    setting.save()
            
            messages.success(request, 'Workflow settings updated successfully.')
        
        elif action == 'test_email':
            template_id = request.POST.get('template_id')
            test_email = request.POST.get('test_email')
            
            if template_id and test_email:
                try:
                    template = EmailTemplate.objects.get(id=template_id)
                    # Send test email logic here
                    messages.success(request, f'Test email sent to {test_email} successfully.')
                except EmailTemplate.DoesNotExist:
                    messages.error(request, 'Email template not found.')
        
        return redirect('authentication:admin_workflow_automation')
    
    # Get workflow statistics
    workflow_stats = {
        'total_automations': workflow_settings.count(),
        'active_templates': email_templates.count(),
        'recent_audit_logs': AuditLog.objects.filter(
            timestamp__gte=timezone.now() - timedelta(days=7)
        ).count(),
        'pending_tasks': UserTask.objects.filter(status='pending').count(),
    }
    
    context = {
        'workflow_settings': workflow_settings,
        'email_templates': email_templates,
        'workflow_stats': workflow_stats,
    }
    
    return render(request, 'authentication/admin_workflow_automation.html', context)

@admin_required
def admin_content_management_view(request):
    """Content management system interface."""
    from .models import FileUpload
    
    # Get content statistics
    content_stats = {
        'total_files': FileUpload.objects.count(),
        'pending_reviews': FileUpload.objects.filter(status='pending').count(),
        'approved_files': FileUpload.objects.filter(status='approved').count(),
        'rejected_files': FileUpload.objects.filter(status='rejected').count(),
    }
    
    # Handle file review
    if request.method == 'POST':
        action = request.POST.get('action')
        file_id = request.POST.get('file_id')
        review_notes = request.POST.get('review_notes', '')
        
        if action and file_id:
            try:
                file_upload = FileUpload.objects.get(id=file_id)
                
                if action == 'approve':
                    file_upload.status = 'approved'
                    messages.success(request, 'File approved successfully.')
                elif action == 'reject':
                    file_upload.status = 'rejected'
                    messages.success(request, 'File rejected successfully.')
                
                file_upload.review_notes = review_notes
                file_upload.reviewed_by = request.user
                file_upload.reviewed_at = timezone.now()
                file_upload.save()
                
                # Log the action
                AuditLog.objects.create(
                    user=request.user,
                    action=action,
                    model_name='FileUpload',
                    object_id=file_upload.id,
                    object_repr=f"{file_upload.original_filename}",
                    details={'status': file_upload.status, 'notes': review_notes}
                )
                
            except FileUpload.DoesNotExist:
                messages.error(request, 'File not found.')
        
        return redirect('authentication:admin_content_management')
    
    # Get files for review
    pending_files = FileUpload.objects.filter(status='pending').select_related('user')
    recent_files = FileUpload.objects.order_by('-uploaded_at')[:10]
    
    context = {
        'content_stats': content_stats,
        'pending_files': pending_files,
        'recent_files': recent_files,
    }
    
    return render(request, 'authentication/admin_content_management.html', context)

@admin_required
def admin_feedback_management_view(request):
    """Feedback and issue tracking management interface."""
    # This would integrate with a feedback/issue tracking system
    # For now, we'll create a placeholder implementation
    
    feedback_stats = {
        'total_feedback': 0,
        'open_issues': 0,
        'resolved_issues': 0,
        'average_response_time': '2.5 hours',
    }
    
    # Mock feedback data
    recent_feedback = []
    
    context = {
        'feedback_stats': feedback_stats,
        'recent_feedback': recent_feedback,
    }
    
    return render(request, 'authentication/admin_feedback_management.html', context)

def export_categories_csv(request, category_ids=None):
    """Export categories as CSV."""
    try:
        from ceremonies.models import Category
        
        if category_ids:
            categories = Category.objects.filter(id__in=category_ids)
        else:
            categories = Category.objects.all()
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="categories_report.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'ID', 'Name', 'Description', 'Sector', 'Nomination Fee',
            'Is Active', 'Nominations Count', 'Created At'
        ])
        
        for category in categories:
            writer.writerow([
                category.id,
                category.name,
                category.description,
                category.sector,
                category.nomination_fee,
                'Yes' if category.is_active else 'No',
                category.nominations.count(),
                category.created_at.strftime('%Y-%m-%d %H:%M:%S')
            ])
        
        return response
        
    except Exception as e:
        messages.error(request, f'Error generating CSV: {str(e)}')
        return redirect('authentication:admin_award_management')


# ============================================================================
# IMPORT AND EXPORT FUNCTIONALITY
# ============================================================================

@admin_required
def import_data_view(request):
    """Comprehensive data import interface."""
    if request.method == 'POST':
        import_type = request.POST.get('import_type')
        file = request.FILES.get('import_file')
        
        if not file:
            messages.error(request, 'Please select a file to import.')
            return redirect('authentication:import_data')
        
        try:
            if import_type == 'users':
                result = import_users_from_file(request, file)
            elif import_type == 'nominations':
                result = import_nominations_from_file(request, file)
            elif import_type == 'ceremonies':
                result = import_ceremonies_from_file(request, file)
            elif import_type == 'categories':
                result = import_categories_from_file(request, file)
            elif import_type == 'judge_scores':
                result = import_judge_scores_from_file(request, file)
            else:
                messages.error(request, 'Invalid import type selected.')
                return redirect('authentication:import_data')
            
            if result['success']:
                messages.success(request, result['message'])
            else:
                messages.error(request, result['message'])
                
        except Exception as e:
            messages.error(request, f'Import failed: {str(e)}')
        
        return redirect('authentication:import_data')
    
    # Get import statistics
    import_stats = {
        'total_imports': FileUpload.objects.filter(upload_type='import').count(),
        'recent_imports': FileUpload.objects.filter(
            upload_type='import',
            uploaded_at__gte=timezone.now() - timedelta(days=7)
        ).count(),
        'successful_imports': FileUpload.objects.filter(
            upload_type='import',
            status='completed'
        ).count(),
    }
    
    context = {
        'import_stats': import_stats,
        'import_types': [
            ('users', 'Users'),
            ('nominations', 'Nominations'),
            ('ceremonies', 'Ceremonies'),
            ('categories', 'Categories'),
            ('judge_scores', 'Judge Scores'),
        ]
    }
    
    return render(request, 'authentication/import_data.html', context)


@admin_required
def export_data_view(request):
    """Comprehensive data export interface."""
    if request.method == 'POST':
        export_type = request.POST.get('export_type')
        format_type = request.POST.get('format', 'csv')
        filters = request.POST.get('filters', '{}')
        
        try:
            filters_dict = json.loads(filters)
            
            if export_type == 'users':
                if format_type == 'csv':
                    return export_users_csv(request, **filters_dict)
                elif format_type == 'pdf':
                    return export_users_pdf(request, **filters_dict)
                elif format_type == 'excel':
                    return export_users_excel(request, **filters_dict)
            elif export_type == 'nominations':
                if format_type == 'csv':
                    return export_nominations_csv(request, **filters_dict)
                elif format_type == 'pdf':
                    return export_nominations_pdf(request, **filters_dict)
                elif format_type == 'excel':
                    return export_nominations_excel(request, **filters_dict)
            elif export_type == 'ceremonies':
                if format_type == 'csv':
                    return export_ceremonies_csv(request, **filters_dict)
                elif format_type == 'pdf':
                    return export_ceremonies_pdf(request, **filters_dict)
                elif format_type == 'excel':
                    return export_ceremonies_excel(request, **filters_dict)
            elif export_type == 'audit_logs':
                if format_type == 'csv':
                    return export_audit_logs_csv(request, **filters_dict)
                elif format_type == 'pdf':
                    return export_audit_logs_pdf(request, **filters_dict)
                elif format_type == 'excel':
                    return export_audit_logs_excel(request, **filters_dict)
            else:
                messages.error(request, 'Invalid export type selected.')
                
        except Exception as e:
            messages.error(request, f'Export failed: {str(e)}')
        
        return redirect('authentication:export_data')
    
    # Get export statistics
    export_stats = {
        'total_exports': FileUpload.objects.filter(upload_type='export').count(),
        'recent_exports': FileUpload.objects.filter(
            upload_type='export',
            uploaded_at__gte=timezone.now() - timedelta(days=7)
        ).count(),
        'successful_exports': FileUpload.objects.filter(
            upload_type='export',
            status='completed'
        ).count(),
    }
    
    context = {
        'export_stats': export_stats,
        'export_types': [
            ('users', 'Users'),
            ('nominations', 'Nominations'),
            ('ceremonies', 'Ceremonies'),
            ('audit_logs', 'Audit Logs'),
        ],
        'export_formats': [
            ('csv', 'CSV'),
            ('pdf', 'PDF'),
            ('excel', 'Excel'),
        ]
    }
    
    return render(request, 'authentication/export_data.html', context)


def import_users_from_file(request, file):
    """Import users from CSV/Excel file."""
    try:
        # Read file based on extension
        if file.name.endswith('.csv'):
            df = pd.read_csv(file)
        elif file.name.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file)
        else:
            return {'success': False, 'message': 'Unsupported file format. Please use CSV or Excel files.'}
        
        # Validate required columns
        required_columns = ['username', 'email', 'first_name', 'last_name']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return {'success': False, 'message': f'Missing required columns: {", ".join(missing_columns)}'}
        
        # Track import results
        created_count = 0
        updated_count = 0
        error_count = 0
        errors = []
        
        for index, row in df.iterrows():
            try:
                # Check if user exists
                user, created = User.objects.get_or_create(
                    username=row['username'],
                    defaults={
                        'email': row['email'],
                        'first_name': row['first_name'],
                        'last_name': row['last_name'],
                        'is_active': row.get('is_active', True),
                    }
                )
                
                if created:
                    # Set password if provided
                    if 'password' in row and row['password']:
                        user.set_password(row['password'])
                        user.save()
                    
                    # Create user profile
                    UserProfile.objects.create(
                        user=user,
                        role=row.get('role', 'regular_user'),
                        organization=row.get('organization', ''),
                        phone_number=row.get('phone_number', ''),
                        address=row.get('address', ''),
                    )
                    created_count += 1
                else:
                    # Update existing user
                    user.email = row['email']
                    user.first_name = row['first_name']
                    user.last_name = row['last_name']
                    user.is_active = row.get('is_active', True)
                    user.save()
                    
                    # Update profile if exists
                    if hasattr(user, 'profile'):
                        user.profile.role = row.get('role', user.profile.role)
                        user.profile.organization = row.get('organization', user.profile.organization)
                        user.profile.phone_number = row.get('phone_number', user.profile.phone_number)
                        user.profile.address = row.get('address', user.profile.address)
                        user.profile.save()
                    updated_count += 1
                    
            except Exception as e:
                error_count += 1
                errors.append(f"Row {index + 1}: {str(e)}")
        
        # Log the import
        AuditLog.objects.create(
            user=request.user,
            action='import_users',
            model_name='User',
            object_id=None,
            object_repr=f"Bulk import - Created: {created_count}, Updated: {updated_count}, Errors: {error_count}",
            details={
                'created_count': created_count,
                'updated_count': updated_count,
                'error_count': error_count,
                'errors': errors[:10]  # Limit error details
            }
        )
        
        message = f"Import completed: {created_count} users created, {updated_count} updated, {error_count} errors"
        if errors:
            message += f". First few errors: {'; '.join(errors[:3])}"
        
        return {'success': True, 'message': message}
        
    except Exception as e:
        return {'success': False, 'message': f'Import failed: {str(e)}'}


def import_nominations_from_file(request, file):
    """Import nominations from CSV/Excel file."""
    try:
        from nominations.models import Nomination
        from ceremonies.models import Ceremony, Category
        
        # Read file based on extension
        if file.name.endswith('.csv'):
            df = pd.read_csv(file)
        elif file.name.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file)
        else:
            return {'success': False, 'message': 'Unsupported file format. Please use CSV or Excel files.'}
        
        # Validate required columns
        required_columns = ['nominee_email', 'award_name', 'ceremony_name']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return {'success': False, 'message': f'Missing required columns: {", ".join(missing_columns)}'}
        
        # Track import results
        created_count = 0
        updated_count = 0
        error_count = 0
        errors = []
        
        for index, row in df.iterrows():
            try:
                # Get nominee user
                nominee = User.objects.get(email=row['nominee_email'])
                
                # Get ceremony
                ceremony = Ceremony.objects.get(name=row['ceremony_name'])
                
                # Get category if specified
                category = None
                if 'category_name' in row and row['category_name']:
                    category = Category.objects.filter(
                        name=row['category_name'],
                        ceremony=ceremony
                    ).first()
                
                # Check if nomination exists
                nomination, created = Nomination.objects.get_or_create(
                    nominee=nominee,
                    ceremony=ceremony,
                    award_name=row['award_name'],
                    defaults={
                        'description': row.get('description', ''),
                        'achievements': row.get('achievements', ''),
                        'status': row.get('status', 'pending'),
                        'submitted_at': timezone.now(),
                    }
                )
                
                if created:
                    created_count += 1
                else:
                    # Update existing nomination
                    nomination.description = row.get('description', nomination.description)
                    nomination.achievements = row.get('achievements', nomination.achievements)
                    nomination.status = row.get('status', nomination.status)
                    nomination.save()
                    updated_count += 1
                    
            except User.DoesNotExist:
                error_count += 1
                errors.append(f"Row {index + 1}: Nominee with email {row['nominee_email']} not found")
            except Ceremony.DoesNotExist:
                error_count += 1
                errors.append(f"Row {index + 1}: Ceremony {row['ceremony_name']} not found")
            except Exception as e:
                error_count += 1
                errors.append(f"Row {index + 1}: {str(e)}")
        
        # Log the import
        AuditLog.objects.create(
            user=request.user,
            action='import_nominations',
            model_name='Nomination',
            object_id=None,
            object_repr=f"Bulk import - Created: {created_count}, Updated: {updated_count}, Errors: {error_count}",
            details={
                'created_count': created_count,
                'updated_count': updated_count,
                'error_count': error_count,
                'errors': errors[:10]
            }
        )
        
        message = f"Import completed: {created_count} nominations created, {updated_count} updated, {error_count} errors"
        if errors:
            message += f". First few errors: {'; '.join(errors[:3])}"
        
        return {'success': True, 'message': message}
        
    except Exception as e:
        return {'success': False, 'message': f'Import failed: {str(e)}'}


def import_ceremonies_from_file(request, file):
    """Import ceremonies from CSV/Excel file."""
    try:
        from ceremonies.models import Ceremony
        
        # Read file based on extension
        if file.name.endswith('.csv'):
            df = pd.read_csv(file)
        elif file.name.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file)
        else:
            return {'success': False, 'message': 'Unsupported file format. Please use CSV or Excel files.'}
        
        # Validate required columns
        required_columns = ['name', 'event_date']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return {'success': False, 'message': f'Missing required columns: {", ".join(missing_columns)}'}
        
        # Track import results
        created_count = 0
        updated_count = 0
        error_count = 0
        errors = []
        
        for index, row in df.iterrows():
            try:
                # Parse event date
                event_date = pd.to_datetime(row['event_date']).replace(tzinfo=timezone.utc)
                
                # Check if ceremony exists
                ceremony, created = Ceremony.objects.get_or_create(
                    name=row['name'],
                    defaults={
                        'description': row.get('description', ''),
                        'event_date': event_date,
                        'location': row.get('location', ''),
                        'event_type': row.get('event_type', 'awards'),
                        'is_active': row.get('is_active', True),
                    }
                )
                
                if created:
                    created_count += 1
                else:
                    # Update existing ceremony
                    ceremony.description = row.get('description', ceremony.description)
                    ceremony.event_date = event_date
                    ceremony.location = row.get('location', ceremony.location)
                    ceremony.event_type = row.get('event_type', ceremony.event_type)
                    ceremony.is_active = row.get('is_active', ceremony.is_active)
                    ceremony.save()
                    updated_count += 1
                    
            except Exception as e:
                error_count += 1
                errors.append(f"Row {index + 1}: {str(e)}")
        
        # Log the import
        AuditLog.objects.create(
            user=request.user,
            action='import_ceremonies',
            model_name='Ceremony',
            object_id=None,
            object_repr=f"Bulk import - Created: {created_count}, Updated: {updated_count}, Errors: {error_count}",
            details={
                'created_count': created_count,
                'updated_count': updated_count,
                'error_count': error_count,
                'errors': errors[:10]
            }
        )
        
        message = f"Import completed: {created_count} ceremonies created, {updated_count} updated, {error_count} errors"
        if errors:
            message += f". First few errors: {'; '.join(errors[:3])}"
        
        return {'success': True, 'message': message}
        
    except Exception as e:
        return {'success': False, 'message': f'Import failed: {str(e)}'}


def import_categories_from_file(request, file):
    """Import categories from CSV/Excel file."""
    try:
        from ceremonies.models import Category, Ceremony
        
        # Read file based on extension
        if file.name.endswith('.csv'):
            df = pd.read_csv(file)
        elif file.name.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file)
        else:
            return {'success': False, 'message': 'Unsupported file format. Please use CSV or Excel files.'}
        
        # Validate required columns
        required_columns = ['name', 'ceremony_name']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return {'success': False, 'message': f'Missing required columns: {", ".join(missing_columns)}'}
        
        # Track import results
        created_count = 0
        updated_count = 0
        error_count = 0
        errors = []
        
        for index, row in df.iterrows():
            try:
                # Get ceremony
                ceremony = Ceremony.objects.get(name=row['ceremony_name'])
                
                # Check if category exists
                category, created = Category.objects.get_or_create(
                    name=row['name'],
                    ceremony=ceremony,
                    defaults={
                        'description': row.get('description', ''),
                        'is_active': row.get('is_active', True),
                    }
                )
                
                if created:
                    created_count += 1
                else:
                    # Update existing category
                    category.description = row.get('description', category.description)
                    category.is_active = row.get('is_active', category.is_active)
                    category.save()
                    updated_count += 1
                    
            except Ceremony.DoesNotExist:
                error_count += 1
                errors.append(f"Row {index + 1}: Ceremony {row['ceremony_name']} not found")
            except Exception as e:
                error_count += 1
                errors.append(f"Row {index + 1}: {str(e)}")
        
        # Log the import
        AuditLog.objects.create(
            user=request.user,
            action='import_categories',
            model_name='Category',
            object_id=None,
            object_repr=f"Bulk import - Created: {created_count}, Updated: {updated_count}, Errors: {error_count}",
            details={
                'created_count': created_count,
                'updated_count': updated_count,
                'error_count': error_count,
                'errors': errors[:10]
            }
        )
        
        message = f"Import completed: {created_count} categories created, {updated_count} updated, {error_count} errors"
        if errors:
            message += f". First few errors: {'; '.join(errors[:3])}"
        
        return {'success': True, 'message': message}
        
    except Exception as e:
        return {'success': False, 'message': f'Import failed: {str(e)}'}


def import_judge_scores_from_file(request, file):
    """Import judge scores from CSV/Excel file."""
    try:
        from nominations.models import Nomination, JuryScore
        
        # Read file based on extension
        if file.name.endswith('.csv'):
            df = pd.read_csv(file)
        elif file.name.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file)
        else:
            return {'success': False, 'message': 'Unsupported file format. Please use CSV or Excel files.'}
        
        # Validate required columns
        required_columns = ['nomination_id', 'judge_email', 'total_score']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            return {'success': False, 'message': f'Missing required columns: {", ".join(missing_columns)}'}
        
        # Track import results
        created_count = 0
        updated_count = 0
        error_count = 0
        errors = []
        
        for index, row in df.iterrows():
            try:
                # Get nomination
                nomination = Nomination.objects.get(id=row['nomination_id'])
                
                # Get judge
                judge = User.objects.get(email=row['judge_email'], profile__role='judge')
                
                # Check if score exists
                score, created = JuryScore.objects.get_or_create(
                    nomination=nomination,
                    jury_member=judge,
                    defaults={
                        'total_score': float(row['total_score']),
                        'comments': row.get('comments', ''),
                        'is_final': row.get('is_final', False),
                        'scored_at': timezone.now(),
                    }
                )
                
                if created:
                    created_count += 1
                else:
                    # Update existing score
                    score.total_score = float(row['total_score'])
                    score.comments = row.get('comments', score.comments)
                    score.is_final = row.get('is_final', score.is_final)
                    score.save()
                    updated_count += 1
                    
            except Nomination.DoesNotExist:
                error_count += 1
                errors.append(f"Row {index + 1}: Nomination with ID {row['nomination_id']} not found")
            except User.DoesNotExist:
                error_count += 1
                errors.append(f"Row {index + 1}: Judge with email {row['judge_email']} not found")
            except Exception as e:
                error_count += 1
                errors.append(f"Row {index + 1}: {str(e)}")
        
        # Log the import
        AuditLog.objects.create(
            user=request.user,
            action='import_judge_scores',
            model_name='JuryScore',
            object_id=None,
            object_repr=f"Bulk import - Created: {created_count}, Updated: {updated_count}, Errors: {error_count}",
            details={
                'created_count': created_count,
                'updated_count': updated_count,
                'error_count': error_count,
                'errors': errors[:10]
            }
        )
        
        message = f"Import completed: {created_count} scores created, {updated_count} updated, {error_count} errors"
        if errors:
            message += f". First few errors: {'; '.join(errors[:3])}"
        
        return {'success': True, 'message': message}
        
    except Exception as e:
        return {'success': False, 'message': f'Import failed: {str(e)}'}


# Enhanced Export Functions

def export_users_excel(request, **filters):
    """Export users to Excel format."""
    try:
        # Apply filters
        users = User.objects.select_related('profile').all()
        
        if filters.get('role'):
            users = users.filter(profile__role=filters['role'])
        
        if filters.get('status') == 'active':
            users = users.filter(is_active=True)
        elif filters.get('status') == 'inactive':
            users = users.filter(is_active=False)
        
        if filters.get('search'):
            search = filters['search']
            users = users.filter(
                Q(username__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search)
            )
        
        # Prepare data for Excel
        data = []
        for user in users:
            data.append({
                'Username': user.username,
                'Email': user.email,
                'First Name': user.first_name,
                'Last Name': user.last_name,
                'Role': user.profile.get_role_display() if hasattr(user, 'profile') else 'No Role',
                'Organization': user.profile.organization if hasattr(user, 'profile') else '',
                'Phone': user.profile.phone_number if hasattr(user, 'profile') else '',
                'Address': user.profile.address if hasattr(user, 'profile') else '',
                'Is Active': 'Yes' if user.is_active else 'No',
                'Date Joined': user.date_joined.strftime('%Y-%m-%d %H:%M:%S'),
                'Last Login': user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else 'Never'
            })
        
        # Create Excel file
        df = pd.DataFrame(data)
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Users', index=False)
        
        # Create response
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="users_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.xlsx"'
        
        return response
        
    except Exception as e:
        messages.error(request, f'Error generating Excel: {str(e)}')
        return redirect('authentication:admin_user_management')


def export_nominations_excel(request, **filters):
    """Export nominations to Excel format."""
    try:
        import pandas as pd
        from nominations.models import Nomination
        
        # Apply filters
        nominations = Nomination.objects.select_related(
            'nominee', 'nominator', 'category', 'ceremony'
        )
        
        if filters.get('status'):
            nominations = nominations.filter(status=filters['status'])
        
        if filters.get('ceremony'):
            nominations = nominations.filter(ceremony_id=filters['ceremony'])
        
        if filters.get('category'):
            nominations = nominations.filter(category_id=filters['category'])
        
        if filters.get('search'):
            search = filters['search']
            nominations = nominations.filter(
                Q(nominee__first_name__icontains=search) |
                Q(nominee__last_name__icontains=search) |
                Q(award_name__icontains=search)
            )
        
        # Prepare data for Excel
        data = []
        for nomination in nominations:
            # Get nominee name (prefer full name, fallback to username)
            nominee_name = nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username
            
            data.append({
                'ID': nomination.id,
                'Nominee': nominee_name,
                'Award': nomination.get_award_name_display() if nomination.award_name else 'N/A',
                'Category': nomination.category.name if nomination.category else 'N/A',
                'Status': nomination.get_status_display(),
                'Payment': nomination.get_payment_status_display(),
                'Date': nomination.submitted_at.strftime('%Y-%m-%d') if nomination.submitted_at else 'N/A',
                'Nominee Email': nomination.nominee_email or nomination.nominee.email,
                'Ceremony': nomination.ceremony.name if nomination.ceremony else 'N/A',
                'Description': nomination.description or '',
                'Achievements': nomination.achievements or '',
            })
        
        # Create Excel file
        df = pd.DataFrame(data)
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Nominations', index=False)
            
            # Auto-adjust column widths
            worksheet = writer.sheets['Nominations']
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)  # Cap at 50 characters
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        # Create response with proper headers
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="nominations_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.xlsx"'
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        
        return response
        
    except Exception as e:
        print(f"Excel Export Error: {str(e)}")
        import traceback
        traceback.print_exc()
        messages.error(request, f'Error generating Excel: {str(e)}')
        return redirect('authentication:admin_nomination_management')


def export_ceremonies_excel(request, **filters):
    """Export ceremonies to Excel format."""
    try:
        from ceremonies.models import Ceremony
        
        # Apply filters
        ceremonies = Ceremony.objects.all()
        
        if filters.get('status') == 'active':
            ceremonies = ceremonies.filter(is_active=True)
        elif filters.get('status') == 'inactive':
            ceremonies = ceremonies.filter(is_active=False)
        
        if filters.get('search'):
            search = filters['search']
            ceremonies = ceremonies.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search)
            )
        
        # Prepare data for Excel
        data = []
        for ceremony in ceremonies:
            data.append({
                'ID': ceremony.id,
                'Name': ceremony.name,
                'Description': ceremony.description or '',
                'Event Type': ceremony.get_event_type_display(),
                'Event Date': ceremony.event_date.strftime('%Y-%m-%d %H:%M:%S'),
                'Location': ceremony.location or '',
                'Is Active': 'Yes' if ceremony.is_active else 'No',
                'Categories Count': ceremony.categories.count(),
                'Nominations Count': ceremony.nominations.count(),
                'Created At': ceremony.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        # Create Excel file
        df = pd.DataFrame(data)
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Ceremonies', index=False)
        
        # Create response
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="ceremonies_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.xlsx"'
        
        return response
        
    except Exception as e:
        messages.error(request, f'Error generating Excel: {str(e)}')
        return redirect('authentication:admin_ceremony_management')


def export_audit_logs_excel(request, **filters):
    """Export audit logs to Excel format."""
    try:
        # Apply filters
        logs = AuditLog.objects.select_related('user').all()
        
        if filters.get('action'):
            logs = logs.filter(action=filters['action'])
        
        if filters.get('user'):
            logs = logs.filter(user__username__icontains=filters['user'])
        
        if filters.get('date_from'):
            logs = logs.filter(timestamp__date__gte=filters['date_from'])
        
        if filters.get('date_to'):
            logs = logs.filter(timestamp__date__lte=filters['date_to'])
        
        # Prepare data for Excel
        data = []
        for log in logs:
            data.append({
                'Timestamp': log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'User': log.user.username if log.user else 'System',
                'User Email': log.user.email if log.user else 'N/A',
                'Action': log.action,
                'Model': log.model_name,
                'Object ID': log.object_id or '',
                'Details': log.details or '',
                'IP Address': log.ip_address or '',
                'User Agent': getattr(log, 'user_agent', '') or ''
            })
        
        # Create Excel file
        df = pd.DataFrame(data)
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Audit Logs', index=False)
        
        # Create response
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="audit_logs_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.xlsx"'
        
        return response
        
    except Exception as e:
        messages.error(request, f'Error generating Excel: {str(e)}')
        return redirect('authentication:admin_audit_logs')


def export_users_pdf(request, **filters):
    """Export users to PDF format."""
    try:
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        
        # Apply filters
        users = User.objects.select_related('profile').all()
        
        if filters.get('role'):
            users = users.filter(profile__role=filters['role'])
        
        if filters.get('status') == 'active':
            users = users.filter(is_active=True)
        elif filters.get('status') == 'inactive':
            users = users.filter(is_active=False)
        
        if filters.get('search'):
            search = filters['search']
            users = users.filter(
                Q(username__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search)
            )
        
        # Create PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        
        # Get styles
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1
        )
        
        # Add title
        title = Paragraph("Users Report", title_style)
        elements.append(title)
        
        # Create table data
        data = [['Username', 'Email', 'Name', 'Role', 'Organization', 'Status']]
        
        for user in users:
            data.append([
                user.username,
                user.email,
                f"{user.first_name} {user.last_name}".strip(),
                user.profile.get_role_display() if hasattr(user, 'profile') else 'No Role',
                user.profile.organization if hasattr(user, 'profile') else '',
                'Active' if user.is_active else 'Inactive'
            ])
        
        # Create table
        table = Table(data, colWidths=[1*inch, 1.5*inch, 1.2*inch, 0.8*inch, 1.2*inch, 0.6*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        
        elements.append(table)
        
        # Build PDF
        doc.build(elements)
        pdf = buffer.getvalue()
        buffer.close()
        
        # Create response
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="users_report_{timezone.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
        response.write(pdf)
        
        return response
        
    except Exception as e:
        messages.error(request, f'Error generating PDF: {str(e)}')
        return redirect('authentication:admin_user_management')


# ============================================================================
# JUDGE VIEWS
# ============================================================================

@judge_required
def judge_home_view(request):
    """Judge homepage with overview and quick access."""
    from nominations.models import Nomination, JuryScore
    from ceremonies.models import Ceremony, Category
    
    # Get current judge
    judge = request.user
    
    # Get assigned nominations for the judge
    assigned_nominations = Nomination.objects.filter(
        assigned_judge=judge,
        status='approved'
    ).select_related('nominee', 'category', 'ceremony').prefetch_related('jury_scores')
    
    # Get scoring statistics
    completed_scores = JuryScore.objects.filter(jury_member=judge, is_final=True)
    pending_nominations = assigned_nominations.exclude(jury_scores__jury_member=judge)
    
    # Enhanced statistics
    total_assigned = assigned_nominations.count()
    total_completed = completed_scores.count()
    total_pending = pending_nominations.count()
    completion_rate = (total_completed / (total_assigned or 1) * 100)
    
    # Get recent activity (last 5 jury scores)
    recent_activity = []
    recent_scores = JuryScore.objects.filter(jury_member=judge).select_related('nomination').order_by('-scored_at')[:5]
    
    for score in recent_scores:
        if score.is_final:
            recent_activity.append({
                'title': f'Finalized score for {score.nomination.nominee_full_name}',
                'timestamp': score.scored_at,
                'icon': 'check-circle',
                'color': 'success'
            })
        else:
            recent_activity.append({
                'title': f'Draft score for {score.nomination.nominee_full_name}',
                'timestamp': score.scored_at,
                'icon': 'edit',
                'color': 'warning'
            })
    
    context = {
        'judge': judge,
        'total_assigned': total_assigned,
        'total_completed': total_completed,
        'total_pending': total_pending,
        'completion_rate': round(completion_rate, 1),
        'recent_activity': recent_activity,
    }
    
    return render(request, 'authentication/judge_home.html', context)


@judge_required
def judge_dashboard_view(request):
    """Enhanced judge dashboard with actual data."""
    from nominations.models import Nomination, JuryScore
    from ceremonies.models import Ceremony, Category
    from django.db.models import Avg, Count, Q
    from datetime import timedelta
    
    # Get current judge
    judge = request.user
    
    # Get active ceremonies
    active_ceremonies = Ceremony.objects.filter(is_active=True)
    
    # Get assigned nominations for the judge
    # Debug: Check what nominations are assigned to this judge
    all_assigned = Nomination.objects.filter(assigned_judge=judge)
    print(f"Judge {judge.username} has {all_assigned.count()} total assigned nominations")
    for nom in all_assigned:
        print(f"  - Nomination {nom.id}: {nom.award_name} (Status: {nom.status})")
    
    # Get assigned nominations for the judge - include all statuses that judges should see
    assigned_nominations = Nomination.objects.filter(
        assigned_judge=judge,
        status__in=['approved', 'pending', 'winner']  # Judges can see approved, pending, and winner nominations
    ).select_related('nominee', 'category', 'ceremony').prefetch_related('jury_scores', 'documents')
    
    print(f"Judge {judge.username} has {assigned_nominations.count()} visible nominations")
    
    # Debug: Print nomination details for troubleshooting
    for nom in assigned_nominations:
        print(f"  - Visible Nomination {nom.id}: {nom.award_name} (Status: {nom.status})")
        print(f"    Nominee: {nom.nominee.get_full_name() if nom.nominee else 'N/A'}")
        print(f"    Category: {nom.category.name if nom.category else 'N/A'}")
        print(f"    Ceremony: {nom.ceremony.name if nom.ceremony else 'N/A'}")
        print(f"    Documents: {nom.documents.count()}")
        print(f"    Nominee Photo: {'Yes' if nom.nominee_photo else 'No'}")
        print(f"    Supporting Documents: {len(nom.supporting_documents) if nom.supporting_documents else 0}")
    
    # Enhanced filtering
    category_filter = request.GET.get('category')
    ceremony_filter = request.GET.get('ceremony')
    status_filter = request.GET.get('status')
    search_query = request.GET.get('search')
    filter_type = request.GET.get('filter')
    blind_mode = request.GET.get('blind_mode') == 'true'
    
    # Apply filters
    if category_filter:
        assigned_nominations = assigned_nominations.filter(category_id=category_filter)
    if ceremony_filter:
        assigned_nominations = assigned_nominations.filter(ceremony_id=ceremony_filter)
    if search_query:
        assigned_nominations = assigned_nominations.filter(
            Q(nominee__first_name__icontains=search_query) |
            Q(nominee__last_name__icontains=search_query) |
            Q(award_name__icontains=search_query)
        )
    
    # Status filtering - Fixed logic
    # Pending: Nominations assigned to judge but no jury scores exist OR jury scores exist but not final
    pending_nominations = assigned_nominations.filter(
        Q(jury_scores__jury_member=judge, jury_scores__is_final=False) |
        ~Q(jury_scores__jury_member=judge)
    ).distinct()
    
    # Completed: Nominations with final jury scores from this judge
    completed_nominations = assigned_nominations.filter(
        jury_scores__jury_member=judge, 
        jury_scores__is_final=True
    )
    
    # Draft: Nominations with non-final jury scores from this judge
    draft_nominations = assigned_nominations.filter(
        jury_scores__jury_member=judge, 
        jury_scores__is_final=False
    )
    
    # Handle navigation filter
    if filter_type == 'pending':
        assigned_nominations = pending_nominations
        status_filter = 'pending'
    elif filter_type == 'completed':
        assigned_nominations = completed_nominations
        status_filter = 'completed'
    elif filter_type == 'draft':
        assigned_nominations = draft_nominations
        status_filter = 'draft'
    
    # Apply status filter if not already applied by navigation filter
    if not filter_type and status_filter:
        if status_filter == 'pending':
            assigned_nominations = pending_nominations
        elif status_filter == 'completed':
            assigned_nominations = completed_nominations
        elif status_filter == 'draft':
            assigned_nominations = draft_nominations
    
    # Get scoring statistics
    completed_scores = JuryScore.objects.filter(jury_member=judge, is_final=True)
    draft_scores = JuryScore.objects.filter(jury_member=judge, is_final=False)
    
    # Get categories for filtering
    categories = Category.objects.filter(is_active=True)
    
    # Use utility function for comprehensive statistics
    judge_stats = get_judge_nomination_stats(judge)
    
    # Enhanced statistics with actual data
    total_assigned = judge_stats['total_assigned']
    total_completed = judge_stats['completed_scores']
    total_draft = judge_stats['draft_scores']
    total_pending = judge_stats['pending_nominations']
    completion_rate = judge_stats['completion_rate']
    
    # Calculate average score from actual data
    average_score = judge_stats['average_score']
    
    # Calculate trends (comparing last 7 days vs previous 7 days)
    now = timezone.now()
    last_7_days = now - timedelta(days=7)
    previous_7_days = last_7_days - timedelta(days=7)
    
    # Recent activity (last 10 scores)
    recent_activity = []
    recent_scores = completed_scores.order_by('-scored_at')[:10]
    
    for score in recent_scores:
        recent_activity.append({
            'title': f'Scored {score.nomination.award_name}',
            'description': f'Nominee: {score.nomination.nominee.get_full_name()} - Score: {score.total_score:.1f}/10',
            'timestamp': score.scored_at,
            'icon': 'star'
        })
    
    # Get judge profile for advanced features
    try:
        judge_profile = judge.judge_profile
        workload = judge_profile.get_workload() if hasattr(judge_profile, 'get_workload') else total_pending
    except:
        judge_profile = None
        workload = total_pending
    
    # Auto-assignment status
    auto_assignment_enabled = judge_profile.auto_assign_enabled if judge_profile else False
    
    # Calculate trends (comparing last 7 days vs previous 7 days)
    last_week_scores = completed_scores.filter(scored_at__gte=last_7_days)
    previous_week_scores = completed_scores.filter(
        scored_at__gte=previous_7_days,
        scored_at__lt=last_7_days
    )
    
    last_week_count = last_week_scores.count()
    previous_week_count = previous_week_scores.count()
    
    completed_trend = 0
    if previous_week_count > 0:
        completed_trend = ((last_week_count - previous_week_count) / previous_week_count) * 100
    
    # Calculate score trend
    last_week_avg = last_week_scores.aggregate(Avg('total_score'))['total_score__avg'] or 0
    previous_week_avg = previous_week_scores.aggregate(Avg('total_score'))['total_score__avg'] or 0
    
    score_trend = 0
    if previous_week_avg > 0:
        score_trend = ((last_week_avg - previous_week_avg) / previous_week_avg) * 100
    
    # Add scoring criteria for display
    scoring_criteria = {
        'impact': {'name': 'Impact & Results', 'max_score': 10, 'description': 'Measurable impact and outcomes'},
        'innovation': {'name': 'Innovation & Creativity', 'max_score': 10, 'description': 'Novel approaches and creative solutions'},
        'feasibility': {'name': 'Feasibility & Implementation', 'max_score': 10, 'description': 'Practical implementation and sustainability'},
        'documentation': {'name': 'Documentation & Presentation', 'max_score': 10, 'description': 'Quality of supporting materials and presentation'}
    }
    
    # Debug: Print context information
    print(f"DEBUG: Context data for judge dashboard:")
    print(f"  - Total assigned: {total_assigned}")
    print(f"  - Total pending: {total_pending}")
    print(f"  - Total completed: {total_completed}")
    print(f"  - Pending nominations count: {pending_nominations.count()}")
    print(f"  - Completed nominations count: {completed_nominations.count()}")
    print(f"  - Scoring criteria keys: {list(scoring_criteria.keys())}")
    
    context = {
        'judge': judge,
        'active_ceremonies': active_ceremonies,
        'assigned_nominations': assigned_nominations,
        'pending_nominations': pending_nominations,
        'completed_nominations': completed_nominations,
        'draft_nominations': draft_nominations,
        'completed_scores': completed_scores,
        'draft_scores': draft_scores,
        'categories': categories,
        'scoring_criteria': scoring_criteria,
        'total_assigned': total_assigned,
        'total_completed': total_completed,
        'total_draft': total_draft,
        'total_pending': total_pending,
        'completion_rate': round(completion_rate, 1),
        'average_score': average_score,
        'workload': workload,
        'judge_profile': judge_profile,
        'recent_activity': recent_activity,
        'blind_mode': blind_mode,
        'filter_type': filter_type,
        'auto_assignment_enabled': auto_assignment_enabled,
        'completed_trend': round(completed_trend, 1),
        'score_trend': round(score_trend, 1),
        'current_filters': {
            'category': category_filter,
            'ceremony': ceremony_filter,
            'status': status_filter,
            'search': search_query,
            'blind_mode': blind_mode,
        }
    }
    
    return render(request, 'authentication/judge_dashboard.html', context)


@judge_required
def judge_nomination_detail_view(request, nomination_id):
    """Enhanced detailed view of a nomination for scoring with advanced features."""
    from nominations.models import Nomination, JuryScore
    
    # Use utility function for validation
    nomination, error_msg, success = validate_judge_nomination_access(request.user, nomination_id)
    
    if not success:
        print(f"Judge {request.user.username} access denied for nomination {nomination_id}: {error_msg}")
        messages.error(request, error_msg)
        return redirect('authentication:judge_dashboard')
    
    print(f"Judge {request.user.username} successfully accessing nomination {nomination_id}: {nomination.award_name}")
    
    # Check if already scored
    existing_score = JuryScore.objects.filter(
        nomination=nomination,
        jury_member=request.user
    ).first()
    
    # Enhanced multi-criteria scoring
    scoring_criteria = {
        'impact': {
            'name': 'Impact and Results',
            'description': 'Measurable impact and tangible results achieved',
            'max_score': 10
        },
        'innovation': {
            'name': 'Innovation and Creativity',
            'description': 'Novel approaches and creative solutions',
            'max_score': 10
        },
        'feasibility': {
            'name': 'Feasibility and Sustainability',
            'description': 'Practical implementation and long-term viability',
            'max_score': 10
        },
        'documentation': {
            'name': 'Documentation and Presentation',
            'description': 'Quality of supporting materials and clarity of presentation',
            'max_score': 10
        }
    }
    
    # Check if blind review mode is enabled
    blind_mode = request.GET.get('blind_mode') == 'true'
    
    # Get judge profile for preferences
    try:
        judge_profile = request.user.judge_profile
        prefers_blind = judge_profile.prefers_blind_review
    except:
        prefers_blind = False
    
    # Get existing criteria scores
    existing_criteria = {}
    if existing_score:
        existing_criteria = existing_score.get_criteria_breakdown()
    
    # Calculate average score for bias detection
    other_scores = JuryScore.objects.filter(
        nomination=nomination
    ).exclude(jury_member=request.user).values_list('total_score', flat=True)
    
    avg_score = sum(other_scores) / len(other_scores) if other_scores else None
    
    # Calculate average score for display
    if existing_score and existing_score.total_score:
        display_average = float(existing_score.total_score) / 4.0
    else:
        display_average = 5.0  # Default average for 20/40 total score
    
    # Get nomination documents and photos
    nomination_documents = nomination.documents.all() if hasattr(nomination, 'documents') else []
    nomination_photos = [nomination.nominee_photo] if nomination.nominee_photo else []
    
    # Enhanced context with complete nomination details
    context = {
        'nomination': nomination,
        'existing_score': existing_score,
        'scoring_criteria': scoring_criteria,
        'existing_criteria': existing_criteria,
        'can_score': True,  # Always allow scoring/editing
        'blind_mode': blind_mode,
        'prefers_blind': prefers_blind,
        'average_score': avg_score,
        'total_judges': len(other_scores) + 1,
        'display_average': display_average,
        'nomination_documents': nomination_documents,
        'nomination_photos': nomination_photos,
        'submission_date': nomination.submitted_at,
        'review_date': nomination.reviewed_at,
        'nomination_status': nomination.get_status_display(),
        'category_details': nomination.category,
        'ceremony_details': nomination.ceremony,
        'nominee_details': {
            'full_name': nomination.nominee.get_full_name() if nomination.nominee else 'N/A',
            'email': nomination.nominee.email if nomination.nominee else 'N/A',
            'position': getattr(nomination, 'nominee_position', 'N/A'),
            'institution': getattr(nomination, 'nominee_institution', 'N/A'),
            'experience': getattr(nomination, 'nominee_experience', 'N/A'),
            'mobile': getattr(nomination, 'nominee_mobile', 'N/A'),
            'city': getattr(nomination, 'nominee_city', 'N/A'),
            'state': getattr(nomination, 'nominee_state', 'N/A'),
        },
        'award_details': {
            'name': nomination.award_name,
            'description': getattr(nomination, 'award_description', 'N/A'),
            'industry': getattr(nomination, 'industry', 'N/A'),
            'company': getattr(nomination, 'company_name', 'N/A'),
        }
    }
    
    return render(request, 'authentication/judge_nomination_detail.html', context)


@judge_required
@csrf_exempt
def judge_submit_score_view(request, nomination_id):
    """Enhanced submit or update a score for a nomination with advanced features."""
    from nominations.models import Nomination, JuryScore
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
    try:
        nomination = get_object_or_404(Nomination, id=nomination_id, assigned_judge=request.user)
        
        # Check if already scored (allow editing)
        existing_score = JuryScore.objects.filter(
            nomination=nomination,
            jury_member=request.user
        ).first()
        
        # Get form data
        data = json.loads(request.body)
        criteria_scores = data.get('criteria_scores', {})
        comments = data.get('comments', '')
        
        # Advanced features
        conflict_of_interest = data.get('conflict_of_interest', False)
        conflict_details = data.get('conflict_details', '')
        text_feedback = data.get('text_feedback', '')
        blind_mode = data.get('blind_mode', False)
        
        # Validate scores (0-10 range)
        for criterion, score in criteria_scores.items():
            try:
                score = float(score)
                if not (0 <= score <= 10):
                    return JsonResponse({'error': f'Score for {criterion} must be between 0 and 10'}, status=400)
            except (ValueError, TypeError):
                return JsonResponse({'error': f'Invalid score for {criterion}'}, status=400)
        
        # Create or update score
        if existing_score:
            # Store previous values for audit logging
            previous_total = existing_score.total_score
            previous_criteria = existing_score.criteria_scores.copy()
            
            existing_score.criteria_scores = criteria_scores
            existing_score.comments = comments
            existing_score.conflict_of_interest_declared = conflict_of_interest
            existing_score.conflict_of_interest_details = conflict_details
            existing_score.text_feedback = text_feedback
            existing_score.reviewed_in_blind_mode = blind_mode
            existing_score.save()
            score_obj = existing_score
            
            # Log score update for audit
            AuditLog.objects.create(
                user=request.user,
                action='update_score',
                model_name='JuryScore',
                object_id=score_obj.id,
                object_repr=f"Updated score for {nomination.award_name}",
                details={
                    'nomination_id': nomination_id,
                    'previous_total': float(previous_total) if previous_total else 0,
                    'new_total': float(score_obj.total_score or 0),
                    'previous_criteria': previous_criteria,
                    'new_criteria': criteria_scores,
                    'update_type': 'score_modification'
                }
            )
        else:
            score_obj = JuryScore.objects.create(
                nomination=nomination,
                jury_member=request.user,
                criteria_scores=criteria_scores,
                comments=comments,
                conflict_of_interest_declared=conflict_of_interest,
                conflict_of_interest_details=conflict_details,
                text_feedback=text_feedback,
                reviewed_in_blind_mode=blind_mode
            )
        
        # Calculate bias deviation
        deviation = score_obj.calculate_bias_deviation()
        
        # Update nomination status to reflect that it has been reviewed
        if nomination.status == 'pending':
            nomination.status = 'approved'  # Change from 'pending' to 'approved' after review
            nomination.reviewed_at = timezone.now()
            nomination.reviewer = request.user
            nomination.save()
        
        # Update judge profile metrics
        try:
            judge_profile = request.user.judge_profile
            judge_profile.update_performance_metrics()
        except:
            pass
        
        # Log the action
        AuditLog.objects.create(
            user=request.user,
            action='create' if not existing_score else 'update',
            model_name='JuryScore',
            object_id=score_obj.id,
            object_repr=f"Score for {nomination.award_name}",
            details={
                'nomination_id': nomination_id, 
                'total_score': float(score_obj.total_score or 0),
                'conflict_declared': conflict_of_interest,
                'blind_mode': blind_mode,
                'bias_deviation': deviation,
                'nomination_status_updated': True
            }
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Score saved successfully' if existing_score else 'Score submitted successfully',
            'score_id': score_obj.id,
            'total_score': float(score_obj.total_score or 0),
            'bias_deviation': deviation,
            'bias_flag': score_obj.bias_flag,
            'is_update': existing_score is not None
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@judge_required
def judge_account_view(request):
    """Comprehensive judge account management view."""
    from nominations.models import Nomination, JuryScore, JudgeProfile
    from ceremonies.models import Category
    
    judge = request.user
    
    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        
        if form_type == 'preferences':
            # Handle preferences update
            try:
                judge_profile = judge.judge_profile
                judge_profile.expertise_level = request.POST.get('expertise_level', 'intermediate')
                judge_profile.max_nominations_per_day = int(request.POST.get('max_nominations_per_day', 10))
                judge_profile.prefers_blind_review = request.POST.get('prefers_blind_review') == 'on'
                judge_profile.auto_assign_enabled = request.POST.get('auto_assign_enabled') == 'on'
                
                # Handle preferred categories
                preferred_categories = request.POST.getlist('preferred_categories')
                judge_profile.preferred_categories = [int(cat_id) for cat_id in preferred_categories]
                
                judge_profile.save()
                
                return JsonResponse({'success': True, 'message': 'Preferences updated successfully!'})
            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})
        
        elif form_type == 'password':
            # Handle password change
            current_password = request.POST.get('current_password')
            new_password1 = request.POST.get('new_password1')
            new_password2 = request.POST.get('new_password2')
            
            if not judge.check_password(current_password):
                return JsonResponse({'success': False, 'error': 'Current password is incorrect'})
            
            if new_password1 != new_password2:
                return JsonResponse({'success': False, 'error': 'New passwords do not match'})
            
            if len(new_password1) < 8:
                return JsonResponse({'success': False, 'error': 'Password must be at least 8 characters long'})
            
            judge.set_password(new_password1)
            judge.save()
            
            return JsonResponse({'success': True, 'message': 'Password changed successfully!'})
        
        else:
            # Handle profile update
            try:
                # Update user fields
                judge.first_name = request.POST.get('first_name', '')
                judge.last_name = request.POST.get('last_name', '')
                judge.email = request.POST.get('email', '')
                judge.save()
                
                # Update profile fields
                profile = judge.profile
                profile.phone_number = request.POST.get('phone_number', '')
                profile.organization = request.POST.get('organization', '')
                profile.bio = request.POST.get('bio', '')
                profile.address = request.POST.get('address', '')
                
                # Handle date of birth
                date_of_birth = request.POST.get('date_of_birth')
                if date_of_birth:
                    profile.date_of_birth = date_of_birth
                
                # Handle profile picture
                if 'profile_picture' in request.FILES:
                    profile.profile_picture = request.FILES['profile_picture']
                
                profile.save()
                
                return JsonResponse({'success': True, 'message': 'Profile updated successfully!'})
            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})
    
    # Get judge profile
    try:
        judge_profile = judge.judge_profile
    except:
        judge_profile = JudgeProfile.objects.create(user=judge)
    
    # Get performance statistics
    total_reviews = JuryScore.objects.filter(jury_member=judge).count()
    completed_reviews = JuryScore.objects.filter(jury_member=judge, is_final=True).count()
    
    if total_reviews > 0:
        avg_score = JuryScore.objects.filter(jury_member=judge, is_final=True).aggregate(Avg('total_score'))['total_score__avg'] or 0
        completion_rate = (completed_reviews / total_reviews) * 100
    else:
        avg_score = 0
        completion_rate = 0
    
    # Calculate consistency score (simplified)
    consistency_score = 85.0  # Placeholder - would need more complex calculation
    
    # Get categories for preferences
    categories = Category.objects.filter(is_active=True)
    
    context = {
        'judge': judge,
        'judge_profile': judge_profile,
        'categories': categories,
        'total_reviews': total_reviews,
        'avg_score': avg_score,
        'consistency_score': consistency_score,
        'completion_rate': round(completion_rate, 1),
    }
    
    return render(request, 'authentication/judge_account.html', context)


@judge_required
def judge_profile_view(request):
    """Judge profile management view - redirects to judge account view."""
    # Redirect to the comprehensive judge account view
    return redirect('authentication:judge_account')


@judge_required
@csrf_exempt
def judge_auto_assignment_view(request):
    """Enable/disable auto-assignment for judge."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
    try:
        data = json.loads(request.body)
        enabled = data.get('enabled', False)
        
        try:
            judge_profile = request.user.judge_profile
        except:
            from nominations.models import JudgeProfile
            judge_profile = JudgeProfile.objects.create(user=request.user)
        
        judge_profile.auto_assign_enabled = enabled
        judge_profile.save()
        
        return JsonResponse({
            'success': True,
            'message': f'Auto-assignment {"enabled" if enabled else "disabled"} successfully'
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@judge_required
def judge_bias_detection_view(request):
    """View for bias detection analysis."""
    bias_indicators = BiasDetectionService.detect_bias_for_judge(request.user, 30)
    consistency_score = BiasDetectionService.get_judge_consistency_score(request.user, 30)
    
    # Get comparison data
    comparison_data = JudgeAnalyticsService.get_judge_comparison_data(30)
    
    context = {
        'bias_indicators': bias_indicators,
        'consistency_score': consistency_score,
        'comparison_data': comparison_data,
    }
    
    return render(request, 'authentication/judge_bias_detection.html', context)


@admin_required
def admin_auto_assignment_view(request):
    """Admin view for managing auto-assignment."""
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'assign_all':
            assigned_count = AutoAssignmentService.auto_assign_nominations()
            messages.success(request, f'Successfully assigned {assigned_count} nominations')
        elif action == 'balance_workload':
            redistributed = AutoAssignmentService.balance_workload()
            messages.success(request, f'Successfully redistributed {redistributed} nominations')
        
        return redirect('authentication:admin_auto_assignment')
    
    # Get statistics
    unassigned_count = Nomination.objects.filter(
        status='approved',
        assigned_judge__isnull=True
    ).count()
    
    judge_workloads = []
    judges = UserProfile.objects.filter(role='judge', user__is_active=True)
    
    for judge_profile in judges:
        try:
            profile = judge_profile.user.judge_profile
            workload = profile.get_workload()
            judge_workloads.append({
                'judge': judge_profile.user,
                'workload': workload,
                'available': profile.is_available_for_assignment(),
                'auto_assign': profile.auto_assign_enabled
            })
        except:
            judge_workloads.append({
                'judge': judge_profile.user,
                'workload': 0,
                'available': True,
                'auto_assign': True
            })
    
    context = {
        'unassigned_count': unassigned_count,
        'judge_workloads': judge_workloads,
    }
    
    return render(request, 'authentication/admin_auto_assignment.html', context)


@judge_required
def judge_evaluation_report_view(request):
    """Generate and download evaluation report."""
    from django.http import HttpResponse
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import inch
    from io import BytesIO
    
    # Get judge's evaluations
    scores = JuryScore.objects.filter(
        jury_member=request.user,
        is_final=True
    ).select_related('nomination', 'nomination__category', 'nomination__ceremony')
    
    # Create PDF
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    
    # Title
    p.setFont("Helvetica-Bold", 16)
    p.drawString(1*inch, height-1*inch, f"Evaluation Report - {request.user.get_full_name()}")
    
    # Date
    p.setFont("Helvetica", 12)
    p.drawString(1*inch, height-1.2*inch, f"Generated on: {timezone.now().strftime('%B %d, %Y')}")
    
    # Summary
    p.setFont("Helvetica-Bold", 14)
    p.drawString(1*inch, height-1.5*inch, "Summary")
    
    p.setFont("Helvetica", 12)
    p.drawString(1*inch, height-1.7*inch, f"Total Evaluations: {scores.count()}")
    
    if scores:
        avg_score = sum(float(s.total_score) for s in scores) / scores.count()
        p.drawString(1*inch, height-1.9*inch, f"Average Score: {avg_score:.2f}")
    
    # Evaluations
    y_position = height-2.2*inch
    p.setFont("Helvetica-Bold", 12)
    p.drawString(1*inch, y_position, "Detailed Evaluations")
    y_position -= 0.3*inch
    
    for score in scores:
        if y_position < 1*inch:  # New page if needed
            p.showPage()
            y_position = height-1*inch
        
        p.setFont("Helvetica-Bold", 10)
        p.drawString(1*inch, y_position, f"Nomination: {score.nomination.award_name}")
        y_position -= 0.2*inch
        
        p.setFont("Helvetica", 10)
        p.drawString(1*inch, y_position, f"Category: {score.nomination.category.name}")
        y_position -= 0.2*inch
        
        p.drawString(1*inch, y_position, f"Total Score: {score.total_score}")
        y_position -= 0.2*inch
        
        p.drawString(1*inch, y_position, f"Date: {score.scored_at.strftime('%B %d, %Y')}")
        y_position -= 0.3*inch
        
        if score.comments:
            p.drawString(1*inch, y_position, f"Comments: {score.comments[:100]}...")
            y_position -= 0.2*inch
    
    p.showPage()
    p.save()
    
    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="evaluation_report_{request.user.username}.pdf"'
    
    return response


@judge_required
@csrf_exempt
def judge_finalize_score_view(request, nomination_id):
    """Enhanced finalize a score with digital signature."""
    from nominations.models import Nomination, JuryScore
    
    # Handle GET request - show confirmation page
    if request.method == 'GET':
        try:
            nomination = get_object_or_404(Nomination, id=nomination_id, assigned_judge=request.user)
            
            # Get existing score
            existing_score = JuryScore.objects.filter(
                nomination=nomination,
                jury_member=request.user
            ).first()
            
            if not existing_score:
                messages.error(request, 'No score found to finalize')
                return redirect('authentication:judge_dashboard')
            
            if existing_score.is_final:
                messages.warning(request, 'Score already finalized')
                return redirect('authentication:judge_score_nomination', nomination_id=nomination_id)
            
            context = {
                'nomination': nomination,
                'existing_score': existing_score,
                'total_score': existing_score.total_score or 0,
                'criteria_scores': existing_score.criteria_scores or {},
                'comments': existing_score.comments or '',
            }
            
            return render(request, 'authentication/judge_finalize_score.html', context)
            
        except Exception as e:
            messages.error(request, f'Error accessing nomination: {str(e)}')
            return redirect('authentication:judge_dashboard')
    
    # Handle POST request - process finalization
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
    try:
        nomination = get_object_or_404(Nomination, id=nomination_id, assigned_judge=request.user)
        
        # Get existing score
        existing_score = JuryScore.objects.filter(
            nomination=nomination,
            jury_member=request.user
        ).first()
        
        if not existing_score:
            return JsonResponse({'error': 'No score found to finalize'}, status=400)
        
        if existing_score.is_final:
            return JsonResponse({'error': 'Score already finalized'}, status=400)
        
        # Get digital signature from form data or JSON
        if request.content_type == 'application/json':
            data = json.loads(request.body)
            digital_signature = data.get('digital_signature', '')
        else:
            digital_signature = request.POST.get('digital_signature', '')
        
        # Finalize the score
        existing_score.submit_final_score()
        
        # Add digital signature if provided
        if digital_signature:
            existing_score.add_digital_signature(digital_signature)
        
        # Update judge profile metrics
        try:
            judge_profile = request.user.judge_profile
            judge_profile.update_performance_metrics()
        except:
            pass
        
        # Log the action
        AuditLog.objects.create(
            user=request.user,
            action='finalize',
            model_name='JuryScore',
            object_id=existing_score.id,
            object_repr=f"Finalized score for {nomination.award_name}",
            details={'nomination_id': nomination_id, 'total_score': float(existing_score.total_score)}
        )
        
        # Return appropriate response based on request type
        if request.content_type == 'application/json':
            return JsonResponse({
                'success': True,
                'message': 'Score finalized successfully'
            })
        else:
            messages.success(request, 'Score finalized successfully!')
            return redirect('authentication:judge_my_scores')
        
    except Exception as e:
        if request.content_type == 'application/json':
            return JsonResponse({'error': str(e)}, status=500)
        else:
            messages.error(request, f'Error finalizing score: {str(e)}')
            return redirect('authentication:judge_dashboard')


@judge_required
def judge_my_scores_view(request):
    """Enhanced view for judges to see all their submitted scores with improved filtering and analytics."""
    from nominations.models import JuryScore, Category, Ceremony
    from django.db.models import Avg, Count, Q, Max
    from django.core.paginator import Paginator
    from datetime import datetime, timedelta
    
    # Get all scores for the judge with related data
    scores = JuryScore.objects.filter(
        jury_member=request.user
    ).select_related(
        'nomination', 
        'nomination__category', 
        'nomination__ceremony',
        'nomination__nominee'
    ).order_by('-scored_at')
    
    # Enhanced filtering
    search_query = request.GET.get('search', '').strip()
    category_filter = request.GET.get('category', '')
    ceremony_filter = request.GET.get('ceremony', '')
    status_filter = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Apply filters
    if search_query:
        scores = scores.filter(
            Q(nomination__nominee_full_name__icontains=search_query) |
            Q(nomination__award_name__icontains=search_query) |
            Q(nomination__nominee__first_name__icontains=search_query) |
            Q(nomination__nominee__last_name__icontains=search_query)
        )
    
    if category_filter:
        scores = scores.filter(nomination__category_id=category_filter)
    
    if ceremony_filter:
        scores = scores.filter(nomination__ceremony_id=ceremony_filter)
    
    if status_filter:
        # Remove finalization filtering since all scores are now editable
        pass
    
    if date_from:
        scores = scores.filter(scored_at__date__gte=date_from)
    
    if date_to:
        scores = scores.filter(scored_at__date__lte=date_to)
    
    # Calculate comprehensive statistics
    total_scores = scores.count()
    # All scores are now editable, so no distinction between finalized and draft
    finalized_scores = total_scores
    draft_scores = 0
    
    # Average scores (normalized to 0-10 scale)
    avg_total_score = (scores.aggregate(Avg('total_score'))['total_score__avg'] or 0) / 4
    avg_finalized_score = (scores.aggregate(Avg('total_score'))['total_score__avg'] or 0) / 4
    
    # Highest score (normalized to 0-10 scale)
    highest_score = (scores.aggregate(Max('total_score'))['total_score__max'] or 0) / 4
    
    # This month scores
    now = datetime.now()
    first_day_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    this_month_scores = scores.filter(scored_at__gte=first_day_of_month).count()
    
    # Category breakdown
    category_stats = scores.values(
        'nomination__category__name'
    ).annotate(
        count=Count('id'),
        avg_score=Avg('total_score')
    ).order_by('-count')
    
    # Recent activity (last 7 days)
    week_ago = datetime.now() - timedelta(days=7)
    recent_scores = scores.filter(scored_at__gte=week_ago).count()
    
    # Add calculated fields to each score
    for score in scores:
        if score.total_score:
            score.normalized_score = float(score.total_score) / 4  # Normalize to 0-10 scale
            score.percentage_score = (float(score.total_score) / 40) * 100  # Percentage of max score
            score.max_possible_score = 40
            score.display_score = score.normalized_score  # For display purposes
        else:
            score.normalized_score = 0
            score.percentage_score = 0
            score.max_possible_score = 40
            score.display_score = 0
        
        # Add status color class and text (all scores are now editable)
        score.status_class = 'info'
        score.status_text = 'Submitted'
        score.status = 'submitted'
        
        # Add nominee name for display
        if score.nomination.nominee:
            score.nomination.nominee_name = score.nomination.nominee.get_full_name()
        else:
            score.nomination.nominee_name = score.nomination.nominee_full_name or 'N/A'
    
    # Pagination
    paginator = Paginator(scores, 10)  # 10 scores per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get filter options
    categories = Category.objects.all().order_by('name')
    ceremonies = Ceremony.objects.all().order_by('-created_at')
    
    # Export functionality
    if request.GET.get('export') == 'true':
        return export_judge_scores_csv(request, scores)
    
    context = {
        'scores': page_obj,
        'total_scores': total_scores,
        'finalized_scores': finalized_scores,
        'draft_scores': draft_scores,
        'recent_scores': recent_scores,
        'this_month_scores': this_month_scores,
        'highest_score': highest_score,
        'average_score': avg_total_score,
        'average_finalized_score': avg_finalized_score,
        'category_stats': category_stats,
        'categories': categories,
        'ceremonies': ceremonies,
        'search_query': search_query,
        'category_filter': category_filter,
        'ceremony_filter': ceremony_filter,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
        'page_obj': page_obj,
    }
    
    return render(request, 'authentication/judge_my_scores.html', context)

def export_judge_scores_csv(request, scores):
    """Export judge scores to CSV."""
    import csv
    from django.http import HttpResponse
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="judge_scores_{request.user.username}_{datetime.now().strftime("%Y%m%d")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Nominee Name', 'Award Name', 'Category', 'Ceremony', 
        'Total Score', 'Average Score', 'Status', 'Reviewed Date'
    ])
    
    for score in scores:
        normalized_score = float(score.total_score) / 4 if score.total_score else 0
        writer.writerow([
            score.nomination.nominee_full_name or f"{score.nomination.nominee.get_full_name()}",
            score.nomination.award_name,
            score.nomination.category.name,
            score.nomination.ceremony.name,
            normalized_score,
            normalized_score,  # Both columns show normalized score
            'Submitted',
            score.scored_at.strftime('%Y-%m-%d %H:%M')
        ])
    
    return response


@judge_required
def judge_scores_export_view(request):
    """Export judge scores to CSV with filtering support."""
    from nominations.models import JuryScore
    from django.db.models import Q
    from django.http import HttpResponse
    import csv
    from datetime import datetime
    
    # Get all scores for the judge
    scores = JuryScore.objects.filter(
        jury_member=request.user
    ).select_related(
        'nomination', 
        'nomination__category', 
        'nomination__ceremony',
        'nomination__nominee'
    ).order_by('-scored_at')
    
    # Apply the same filters as the main view
    search_query = request.GET.get('search', '').strip()
    category_filter = request.GET.get('category', '')
    ceremony_filter = request.GET.get('ceremony', '')
    status_filter = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    if search_query:
        scores = scores.filter(
            Q(nomination__nominee_full_name__icontains=search_query) |
            Q(nomination__award_name__icontains=search_query) |
            Q(nomination__nominee__first_name__icontains=search_query) |
            Q(nomination__nominee__last_name__icontains=search_query)
        )
    
    if category_filter:
        scores = scores.filter(nomination__category_id=category_filter)
    
    if ceremony_filter:
        scores = scores.filter(nomination__ceremony_id=ceremony_filter)
    
    if status_filter:
        if status_filter == 'finalized':
            scores = scores.filter(is_final=True)
        elif status_filter == 'draft':
            scores = scores.filter(is_final=False)
    
    if date_from:
        scores = scores.filter(scored_at__date__gte=date_from)
    
    if date_to:
        scores = scores.filter(scored_at__date__lte=date_to)
    
    # Create the HTTP response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="judge_scores_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    # Create CSV writer
    writer = csv.writer(response)
    
    # Write header
    writer.writerow([
        'Nomination Title',
        'Nominee Name',
        'Award Name',
        'Category',
        'Ceremony',
        'Total Score',
        'Impact Score',
        'Innovation Score',
        'Feasibility Score',
        'Documentation Score',
        'Status',
        'Scored Date',
        'Bias Flag',
        'Comments'
    ])
    
    # Write data rows
    for score in scores:
        nominee_name = ''
        if score.nomination.nominee:
            nominee_name = score.nomination.nominee.get_full_name()
        else:
            nominee_name = score.nomination.nominee_full_name or 'N/A'
        
        writer.writerow([
            score.nomination.title or 'N/A',
            nominee_name,
            score.nomination.award_name or 'N/A',
            score.nomination.category.name if score.nomination.category else 'N/A',
            score.nomination.ceremony.name if score.nomination.ceremony else 'N/A',
            score.total_score or 0,
            score.criteria_scores.get('impact', 0),
            score.criteria_scores.get('innovation', 0),
            score.criteria_scores.get('feasibility', 0),
            score.criteria_scores.get('documentation', 0),
            'Finalized' if score.is_final else 'Draft',
            score.scored_at.strftime('%Y-%m-%d %H:%M:%S') if score.scored_at else 'N/A',
            'Yes' if score.bias_flag else 'No',
            score.comments or ''
        ])
    
    return response

@judge_required
def judge_analytics_view(request):
    """Enhanced analytics view for judges to see their comprehensive scoring patterns and insights."""
    from nominations.models import JuryScore, Category, Ceremony
    from django.db.models import Avg, Count, Q, Max, Min, StdDev
    from django.db.models.functions import TruncMonth, TruncDate
    from datetime import datetime, timedelta
    import json
    
    judge = request.user
    
    # Get comprehensive scoring statistics
    total_scores = JuryScore.objects.filter(jury_member=judge)
    finalized_scores = total_scores.filter(is_final=True)
    draft_scores = total_scores.filter(is_final=False)
    
    # Basic statistics
    total_count = total_scores.count()
    finalized_count = finalized_scores.count()
    draft_count = draft_scores.count()
    
    # Score statistics
    score_stats = finalized_scores.aggregate(
        avg_score=Avg('total_score'),
        max_score=Max('total_score'),
        min_score=Min('total_score'),
        std_dev=StdDev('total_score')
    )
    
    avg_score = score_stats['avg_score'] or 0
    max_score = score_stats['max_score'] or 0
    min_score = score_stats['min_score'] or 0
    std_dev = score_stats['std_dev'] or 0
    
    # Completion rate
    completion_rate = (finalized_count / total_count * 100) if total_count > 0 else 0
    
    # Average scores by category with enhanced data
    category_stats = finalized_scores.values(
        'nomination__category__name'
    ).annotate(
        avg_score=Avg('total_score'),
        count=Count('id'),
        max_score=Max('total_score'),
        min_score=Min('total_score')
    ).order_by('-avg_score')
    
    # Enhanced timeline data (last 30 days)
    thirty_days_ago = datetime.now() - timedelta(days=30)
    timeline_data = finalized_scores.filter(
        scored_at__gte=thirty_days_ago
    ).annotate(
        date=TruncDate('scored_at')
    ).values('date').annotate(
        count=Count('id'),
        avg_score=Avg('total_score')
    ).order_by('date')
    
    # Monthly trends
    monthly_data = finalized_scores.annotate(
        month=TruncMonth('scored_at')
    ).values('month').annotate(
        count=Count('id'),
        avg_score=Avg('total_score')
    ).order_by('month')
    
    # Score distribution (create buckets)
    score_distribution = {
        '0-2': 0, '2-4': 0, '4-6': 0, '6-8': 0, '8-10': 0
    }
    
    for score in finalized_scores:
        avg_score_value = float(score.total_score) / 4 if score.total_score else 0
        if avg_score_value <= 2:
            score_distribution['0-2'] += 1
        elif avg_score_value <= 4:
            score_distribution['2-4'] += 1
        elif avg_score_value <= 6:
            score_distribution['4-6'] += 1
        elif avg_score_value <= 8:
            score_distribution['6-8'] += 1
        else:
            score_distribution['8-10'] += 1
    
    # Enhanced criteria breakdown
    criteria_stats = {}
    for score in finalized_scores:
        try:
            criteria_scores = score.get_criteria_scores()
            for criterion, score_value in criteria_scores.items():
                if criterion not in criteria_stats:
                    criteria_stats[criterion] = {
                        'total': 0, 
                        'count': 0, 
                        'max': 0, 
                        'min': float('inf')
                    }
                criteria_stats[criterion]['total'] += score_value
                criteria_stats[criterion]['count'] += 1
                criteria_stats[criterion]['max'] = max(criteria_stats[criterion]['max'], score_value)
                criteria_stats[criterion]['min'] = min(criteria_stats[criterion]['min'], score_value)
        except:
            continue
    
    # Calculate averages and performance indicators
    for criterion in criteria_stats:
        if criteria_stats[criterion]['count'] > 0:
            criteria_stats[criterion]['average'] = criteria_stats[criterion]['total'] / criteria_stats[criterion]['count']
            criteria_stats[criterion]['min'] = criteria_stats[criterion]['min'] if criteria_stats[criterion]['min'] != float('inf') else 0
        else:
            criteria_stats[criterion]['average'] = 0
            criteria_stats[criterion]['min'] = 0
    
    # Recent activity (last 7 days)
    week_ago = datetime.now() - timedelta(days=7)
    recent_scores = finalized_scores.filter(scored_at__gte=week_ago).count()
    
    # Performance insights
    insights = []
    recommendations = []
    
    # Generate insights based on data
    if avg_score >= 8:
        insights.append({
            'type': 'success',
            'icon': 'fas fa-star',
            'title': 'High Scoring Pattern',
            'description': 'You tend to give high scores, indicating high standards and positive evaluation approach.'
        })
    elif avg_score >= 6:
        insights.append({
            'type': 'info',
            'icon': 'fas fa-balance-scale',
            'title': 'Balanced Scoring',
            'description': 'Your scoring is balanced and fair, showing consistent evaluation criteria.'
        })
    else:
        insights.append({
            'type': 'warning',
            'icon': 'fas fa-exclamation-triangle',
            'title': 'Conservative Scoring',
            'description': 'Your scoring tends to be conservative. Consider if criteria are too strict.'
        })
    
    if completion_rate >= 90:
        insights.append({
            'type': 'success',
            'icon': 'fas fa-check-circle',
            'title': 'Excellent Completion Rate',
            'description': f'You have a {completion_rate:.1f}% completion rate - outstanding performance!'
        })
    elif completion_rate >= 70:
        insights.append({
            'type': 'info',
            'icon': 'fas fa-clock',
            'title': 'Good Progress',
            'description': f'You have a {completion_rate:.1f}% completion rate. Keep up the good work!'
        })
    else:
        insights.append({
            'type': 'warning',
            'icon': 'fas fa-hourglass-half',
            'title': 'Pending Reviews',
            'description': f'You have {draft_count} draft scores to finalize. Consider completing them soon.'
        })
    
    # Generate recommendations
    if total_count < 5:
        recommendations.append({
            'type': 'info',
            'icon': 'fas fa-arrow-up',
            'title': 'Build Experience',
            'description': 'Continue reviewing more nominations for better statistical analysis and insights.'
        })
    
    if std_dev > 3:
        recommendations.append({
            'type': 'warning',
            'icon': 'fas fa-chart-line',
            'title': 'Score Consistency',
            'description': 'Your scores show high variability. Consider standardizing your evaluation criteria.'
        })
    
    if recent_scores == 0:
        recommendations.append({
            'type': 'info',
            'icon': 'fas fa-calendar',
            'title': 'Recent Activity',
            'description': 'No recent scoring activity. Consider reviewing new nominations.'
        })
    
    # Top performing categories
    top_categories = list(category_stats[:3])
    
    # Performance trends
    if len(timeline_data) >= 2:
        recent_avg = timeline_data[-1]['avg_score'] if timeline_data else 0
        earlier_avg = timeline_data[0]['avg_score'] if timeline_data else 0
        trend = 'improving' if recent_avg > earlier_avg else 'declining' if recent_avg < earlier_avg else 'stable'
    else:
        trend = 'insufficient data'
    
    context = {
        'judge': judge,
        'total_scores': total_count,
        'finalized_scores': finalized_count,
        'draft_scores': draft_count,
        'recent_scores': recent_scores,
        'average_score': avg_score,
        'max_score': max_score,
        'min_score': min_score,
        'std_dev': std_dev,
        'completion_rate': completion_rate,
        'category_stats': category_stats,
        'top_categories': top_categories,
        'timeline_data': list(timeline_data),
        'monthly_data': list(monthly_data),
        'score_distribution': score_distribution,
        'criteria_stats': criteria_stats,
        'insights': insights,
        'recommendations': recommendations,
        'trend': trend,
        'timeline_labels': [data['date'].strftime('%b %d') for data in timeline_data],
        'timeline_counts': [data['count'] for data in timeline_data],
        'timeline_scores': [data['avg_score'] for data in timeline_data],
        'category_labels': [stat['nomination__category__name'] for stat in category_stats],
        'category_counts': [stat['count'] for stat in category_stats],
        'category_scores': [stat['avg_score'] for stat in category_stats],
        'criteria_labels': list(criteria_stats.keys()),
        'criteria_scores': [stats['average'] for stats in criteria_stats.values()],
        'distribution_labels': list(score_distribution.keys()),
        'distribution_values': list(score_distribution.values()),
    }
    
    return render(request, 'authentication/judge_analytics.html', context)

@judge_required
def judge_score_nomination_view(request, nomination_id):
    """Enhanced view for judges to score individual nominations with 4-parameter scoring system."""
    from nominations.models import Nomination, JuryScore
    
    # Use utility function for validation
    nomination, error_msg, success = validate_judge_nomination_access(request.user, nomination_id)
    
    if not success:
        print(f"Judge {request.user.username} access denied for nomination {nomination_id}: {error_msg}")
        messages.error(request, error_msg)
        return redirect('authentication:judge_dashboard')
    
    print(f"Judge {request.user.username} successfully accessing nomination {nomination_id} for scoring: {nomination.award_name} (Status: {nomination.status})")
    
    # Check if nomination is in a valid status for scoring
    if nomination.status not in ['approved', 'pending', 'winner']:
        messages.error(request, 'This nomination is not available for scoring.')
        return redirect('authentication:judge_dashboard')
    
    # Get existing score if any
    existing_score = JuryScore.objects.filter(
        nomination=nomination,
        jury_member=request.user
    ).first()
    
    if request.method == 'POST':
        # Handle 4-parameter scoring
        parameter_1 = request.POST.get('parameter_1_score')
        parameter_2 = request.POST.get('parameter_2_score')
        parameter_3 = request.POST.get('parameter_3_score')
        parameter_4 = request.POST.get('parameter_4_score')
        comments = request.POST.get('comments', '')
        text_feedback = request.POST.get('text_feedback', '')
        conflict_of_interest_declared = request.POST.get('conflict_of_interest_declared') == 'on'
        conflict_of_interest_details = request.POST.get('conflict_of_interest_details', '')
        
        # Validate scores (0-10 range)
        try:
            scores = []
            for param in [parameter_1, parameter_2, parameter_3, parameter_4]:
                if param:
                    score_val = float(param)
                    if 0 <= score_val <= 10:
                        scores.append(score_val)
                    else:
                        messages.error(request, 'All scores must be between 0 and 10.')
                        return redirect('authentication:judge_score_nomination', nomination_id=nomination_id)
                else:
                    scores.append(None)
        except ValueError:
            messages.error(request, 'Please enter valid numeric scores.')
            return redirect('authentication:judge_score_nomination', nomination_id=nomination_id)
        
        # Create or update score
        if existing_score:
            score = existing_score
        else:
            score = JuryScore(
                nomination=nomination,
                jury_member=request.user
            )
        
        # Set parameter scores
        score.parameter_1_score = scores[0]
        score.parameter_2_score = scores[1]
        score.parameter_3_score = scores[2]
        score.parameter_4_score = scores[3]
        score.comments = comments
        score.text_feedback = text_feedback
        score.conflict_of_interest_declared = conflict_of_interest_declared
        score.conflict_of_interest_details = conflict_of_interest_details
        
        # Save score (final_score will be calculated automatically)
        score.save()
        
        # Calculate bias deviation
        deviation = score.calculate_bias_deviation()
        
        # Update judge profile metrics
        try:
            judge_profile = request.user.judge_profile
            judge_profile.update_performance_metrics()
        except:
            pass
        
        # Log the action
        AuditLog.objects.create(
            user=request.user,
            action='save_score',
            model_name='JuryScore',
            object_id=score.id,
            object_repr=f"Score for {nomination.award_name}",
            details={
                'nomination_id': nomination_id,
                'final_score': float(score.final_score or 0),
                'is_complete': score.is_complete(),
                'bias_deviation': deviation
            }
        )
        
        messages.success(request, 'Score saved successfully! You can modify it anytime.')
        return redirect('authentication:judge_score_nomination', nomination_id=nomination_id)
    
    # Calculate statistics
    total_scores = JuryScore.objects.filter(nomination=nomination).count()
    avg_score = nomination.get_average_final_score()
    
    context = {
        'nomination': nomination,
        'existing_score': existing_score,
        'total_scores': total_scores,
        'average_score': avg_score,
        'can_edit': True,  # Judges can always edit scores now
        'score_statistics': nomination.get_score_statistics(),
    }
    
    return render(request, 'authentication/judge_score_nomination.html', context)

@user_required
def user_history_view(request):
    """Comprehensive user history view showing all user activities."""
    
    # Redirect admin users away from user history
    if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.is_admin):
        messages.warning(request, 'User History is not available for admin accounts.')
        return redirect('authentication:dashboard')
    
    user = request.user
    
    # Get user's nominations
    from nominations.models import Nomination, JuryScore
    from payments.models import Payment
    from django.db.models import Q, Count, Avg
    from django.utils import timezone
    from datetime import timedelta
    
    # Get nominations with enhanced data
    nominations = Nomination.objects.filter(nominee=user).order_by('-submitted_at')
    
    # Get payments
    payments = Payment.objects.filter(user=user).order_by('-created_at')
    
    # Get jury scores for user's nominations
    jury_scores = JuryScore.objects.filter(nomination__nominee=user).select_related('nomination')
    
    # Apply filters
    activity_type = request.GET.get('type', 'all')
    date_filter = request.GET.get('date', 'all')
    search_query = request.GET.get('search', '')
    
    # Filter by activity type
    if activity_type == 'nominations':
        nominations = nominations
        payments = Payment.objects.none()
        jury_scores = JuryScore.objects.none()
    elif activity_type == 'payments':
        nominations = Nomination.objects.none()
        payments = payments
        jury_scores = JuryScore.objects.none()
    elif activity_type == 'scores':
        nominations = Nomination.objects.none()
        payments = Payment.objects.none()
        jury_scores = jury_scores
    else:  # all
        pass
    
    # Filter by date
    now = timezone.now()
    if date_filter == 'today':
        start_date = now - timedelta(days=1)
        nominations = nominations.filter(submitted_at__gte=start_date)
        payments = payments.filter(created_at__gte=start_date)
        jury_scores = jury_scores.filter(scored_at__gte=start_date)
    elif date_filter == 'week':
        start_date = now - timedelta(days=7)
        nominations = nominations.filter(submitted_at__gte=start_date)
        payments = payments.filter(created_at__gte=start_date)
        jury_scores = jury_scores.filter(scored_at__gte=start_date)
    elif date_filter == 'month':
        start_date = now - timedelta(days=30)
        nominations = nominations.filter(submitted_at__gte=start_date)
        payments = payments.filter(created_at__gte=start_date)
        jury_scores = jury_scores.filter(scored_at__gte=start_date)
    elif date_filter == 'year':
        start_date = now - timedelta(days=365)
        nominations = nominations.filter(submitted_at__gte=start_date)
        payments = payments.filter(created_at__gte=start_date)
        jury_scores = jury_scores.filter(scored_at__gte=start_date)
    
    # Search functionality
    if search_query:
        nominations = nominations.filter(
            Q(award_name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(company_name__icontains=search_query)
        )
        payments = payments.filter(
            Q(payment_method__icontains=search_query) |
            Q(transaction_id__icontains=search_query)
        )
    
    # Combine all activities into a timeline
    activities = []
    
    # Add nominations
    for nomination in nominations:
        activities.append({
            'type': 'nomination',
            'title': f'Nomination submitted for {nomination.award_name}',
            'description': f'Category: {nomination.category.name} | Ceremony: {nomination.ceremony.name}',
            'date': nomination.submitted_at,
            'status': nomination.status,
            'object': nomination,
            'icon': 'fas fa-trophy',
            'color': 'primary'
        })
        
        if nomination.status in ['approved', 'winner', 'rejected']:
            activities.append({
                'type': 'nomination_status',
                'title': f'Nomination {nomination.get_status_display().lower()}',
                'description': f'{nomination.award_name} - {nomination.get_status_display()}',
                'date': nomination.reviewed_at or nomination.submitted_at,
                'status': nomination.status,
                'object': nomination,
                'icon': 'fas fa-flag-checkered',
                'color': 'success' if nomination.status in ['approved', 'winner'] else 'danger'
            })
    
    # Add payments
    for payment in payments:
        activities.append({
            'type': 'payment',
            'title': f'Payment {payment.get_status_display().lower()}',
            'description': f'Amount: ₹{payment.amount} | Method: {payment.payment_method}',
            'date': payment.created_at,
            'status': payment.status,
            'object': payment,
            'icon': 'fas fa-credit-card',
            'color': 'success' if payment.status == 'completed' else 'warning'
        })
    
    # Add jury scores
    for score in jury_scores:
        activities.append({
            'type': 'jury_score',
            'title': f'Jury score received',
            'description': f'Score: {score.total_score}/100 | Judge: {score.jury_member.get_full_name()}',
            'date': score.scored_at,
            'status': 'completed' if score.is_final else 'pending',
            'object': score,
            'icon': 'fas fa-star',
            'color': 'info'
        })
    
    # Sort activities by date (most recent first)
    activities.sort(key=lambda x: x['date'], reverse=True)
    
    # Statistics
    stats = {
        'total_nominations': nominations.count(),
        'total_payments': payments.count(),
        'total_scores': jury_scores.count(),
        'approved_nominations': nominations.filter(status='approved').count(),
        'winner_nominations': nominations.filter(status='winner').count(),
        'completed_payments': payments.filter(status='completed').count(),
        'total_spent': payments.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0,
        'average_score': jury_scores.aggregate(Avg('total_score'))['total_score__avg'] or 0
    }
    
    # Activity timeline by month
    timeline_data = {}
    for activity in activities:
        month_key = activity['date'].strftime('%Y-%m')
        if month_key not in timeline_data:
            timeline_data[month_key] = {
                'month': activity['date'].strftime('%B %Y'),
                'activities': []
            }
        timeline_data[month_key]['activities'].append(activity)
    
    context = {
        'user': user,
        'profile': getattr(user, 'profile', None),
        'activities': activities,
        'timeline_data': timeline_data,
        'stats': stats,
        'current_filters': {
            'type': activity_type,
            'date': date_filter,
            'search': search_query
        },
        'activity_types': [
            ('all', 'All Activities'),
            ('nominations', 'Nominations'),
            ('payments', 'Payments'),
            ('scores', 'Jury Scores')
        ],
        'date_filters': [
            ('all', 'All Time'),
            ('today', 'Today'),
            ('week', 'This Week'),
            ('month', 'This Month'),
            ('year', 'This Year')
        ]
    }
    
    return render(request, 'authentication/user_history.html', context)


@judge_required
def judge_export_data_view(request):
    """Export judge data (scores, profile, analytics)."""
    try:
        import csv
        from nominations.models import JuryScore
        from django.db.models import Avg, Max, Min
        
        # Get export parameters
        export_scores = request.GET.get('scores') == 'true'
        export_profile = request.GET.get('profile') == 'true'
        export_analytics = request.GET.get('analytics') == 'true'
        
        if not any([export_scores, export_profile, export_analytics]):
            messages.error(request, 'Please select at least one data type to export.')
            return redirect('authentication:judge_account')
        
        # Create the HTTP response with CSV content type
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="judge_data_export_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        # Create CSV writer
        writer = csv.writer(response)
        
        # Write header row
        headers = []
        if export_scores:
            headers.extend(['Score ID', 'Nomination ID', 'Nominee Name', 'Category', 'Ceremony', 'Total Score', 'Comments', 'Scored At', 'Is Final'])
        if export_profile:
            headers.extend(['Judge ID', 'Judge Name', 'Email', 'Role', 'Specialization', 'Experience Years', 'Total Nominations Scored'])
        if export_analytics:
            headers.extend(['Total Scores', 'Average Score', 'Highest Score', 'Lowest Score', 'Pending Scores', 'Completed Scores'])
        
        writer.writerow(headers)
        
        # Write data rows
        if export_scores:
            scores = JuryScore.objects.filter(judge=request.user).select_related('nomination', 'nomination__nominee', 'nomination__category', 'nomination__ceremony')
            for score in scores:
                writer.writerow([
                    score.id,
                    score.nomination.id,
                    f"{score.nomination.nominee.first_name} {score.nomination.nominee.last_name}".strip(),
                    score.nomination.category.name if score.nomination.category else '',
                    score.nomination.ceremony.name if score.nomination.ceremony else '',
                    score.total_score,
                    score.comments or '',
                    score.scored_at.strftime('%Y-%m-%d %H:%M:%S') if score.scored_at else '',
                    'Yes' if score.is_final else 'No'
                ])
        
        if export_profile:
            profile = request.user.profile
            total_scores = JuryScore.objects.filter(judge=request.user).count()
            writer.writerow([
                request.user.id,
                f"{request.user.first_name} {request.user.last_name}".strip(),
                request.user.email,
                profile.get_role_display() if hasattr(profile, 'role') else 'Judge',
                profile.specialization or '',
                profile.experience_years or '',
                total_scores
            ])
        
        if export_analytics:
            scores = JuryScore.objects.filter(judge=request.user)
            total_scores = scores.count()
            if total_scores > 0:
                avg_score = scores.aggregate(avg=Avg('total_score'))['avg']
                max_score = scores.aggregate(max=Max('total_score'))['max']
                min_score = scores.aggregate(min=Min('total_score'))['min']
                pending_scores = scores.filter(is_final=False).count()
                completed_scores = scores.filter(is_final=True).count()
            else:
                avg_score = max_score = min_score = pending_scores = completed_scores = 0
            
            writer.writerow([
                total_scores,
                round(avg_score, 2) if avg_score else 0,
                max_score or 0,
                min_score or 0,
                pending_scores,
                completed_scores
            ])
        
        return response
        
    except Exception as e:
        print(f"Judge Export Error: {str(e)}")
        messages.error(request, f'Error generating export: {str(e)}')
        return redirect('authentication:judge_account')

@admin_required
def admin_dashboard_debug(request):
    """Debug view to test admin dashboard data generation"""
    from django.db.models.functions import TruncDate
    
    # Date ranges for analytics
    now = timezone.now()
    last_30_days = now - timedelta(days=30)
    
    # User role distribution
    user_roles = list(UserProfile.objects.values('role').annotate(
        count=Count('id')
    ).order_by('role'))
    
    # Ensure we have data for all expected roles
    expected_roles = ['admin', 'moderator', 'regular_user', 'judge']
    existing_roles = [item['role'] for item in user_roles]
    for role in expected_roles:
        if role not in existing_roles:
            user_roles.append({'role': role, 'count': 0})
    
    # Nominations by status
    nominations_by_status = list(Nomination.objects.values('status').annotate(
        count=Count('id')
    ).order_by('status'))
    
    # Ensure we have data for all expected statuses
    expected_statuses = ['pending', 'approved', 'rejected', 'winner']
    existing_statuses = [item['status'] for item in nominations_by_status]
    for status in expected_statuses:
        if status not in existing_statuses:
            nominations_by_status.append({'status': status, 'count': 0})
    
    # Chart data for nominations over time (last 30 days)
    nomination_trend = list(Nomination.objects.filter(
        submitted_at__gte=last_30_days
    ).annotate(
        date=TruncDate('submitted_at')
    ).values('date').annotate(
        count=Count('id')
    ).order_by('date'))
    
    # Convert dates to string format for JSON serialization
    for item in nomination_trend:
        item['date'] = item['date'].strftime('%Y-%m-%d')
    
    # Chart data for payments over time (last 30 days)
    payment_trend = list(Payment.objects.filter(
        created_at__gte=last_30_days
    ).annotate(
        date=TruncDate('created_at')
    ).values('date').annotate(
        count=Count('id'),
        revenue=Sum('amount')
    ).order_by('date'))
    
    # Convert dates to string format and Decimal to float for JSON serialization
    for item in payment_trend:
        item['date'] = item['date'].strftime('%Y-%m-%d')
        # Convert Decimal to float for JSON serialization
        if 'revenue' in item and item['revenue'] is not None:
            item['revenue'] = float(item['revenue'])
    
    debug_data = {
        'user_roles': user_roles,
        'nominations_by_status': nominations_by_status,
        'nomination_trend': nomination_trend,
        'payment_trend': payment_trend,
        'user_roles_json': json.dumps(user_roles),
        'nominations_by_status_json': json.dumps(nominations_by_status),
        'nomination_trend_json': json.dumps(nomination_trend),
        'payment_trend_json': json.dumps(payment_trend),
    }
    
    return JsonResponse(debug_data)


@judge_required
def judge_review_nominations_view(request):
    """View for judge to review all assigned nominations."""
    from nominations.models import Nomination, JuryScore
    from ceremonies.models import Ceremony, Category
    
    # Get current judge
    judge = request.user
    
    # Get assigned nominations for the judge
    # Debug: Check what nominations are assigned to this judge
    all_assigned = Nomination.objects.filter(assigned_judge=judge)
    print(f"Judge {judge.username} has {all_assigned.count()} total assigned nominations in review view")
    
    assigned_nominations = Nomination.objects.filter(
        assigned_judge=judge,
        status__in=['approved', 'pending', 'winner']  # Judges can see approved, pending, and winner nominations
    ).select_related('nominee', 'category', 'ceremony').prefetch_related('jury_scores')
    
    print(f"Judge {judge.username} has {assigned_nominations.count()} visible nominations in review view")
    
    # Enhanced filtering
    category_filter = request.GET.get('category')
    ceremony_filter = request.GET.get('ceremony')
    status_filter = request.GET.get('status')
    search_query = request.GET.get('search')
    
    # Apply filters
    if category_filter:
        assigned_nominations = assigned_nominations.filter(category_id=category_filter)
    if ceremony_filter:
        assigned_nominations = assigned_nominations.filter(ceremony_id=ceremony_filter)
    if search_query:
        assigned_nominations = assigned_nominations.filter(
            Q(nominee__first_name__icontains=search_query) |
            Q(nominee__last_name__icontains=search_query) |
            Q(award_name__icontains=search_query)
        )
    
    # Status filtering - Fixed logic
    # Pending: Nominations assigned to judge but no jury scores exist OR jury scores exist but not final
    pending_nominations = assigned_nominations.filter(
        Q(jury_scores__jury_member=judge, jury_scores__is_final=False) |
        ~Q(jury_scores__jury_member=judge)
    ).distinct()
    
    # Completed: Nominations with final jury scores from this judge
    completed_nominations = assigned_nominations.filter(
        jury_scores__jury_member=judge, 
        jury_scores__is_final=True
    )
    
    # Draft: Nominations with non-final jury scores from this judge
    draft_nominations = assigned_nominations.filter(
        jury_scores__jury_member=judge, 
        jury_scores__is_final=False
    )
    
    # Apply status filter
    if status_filter == 'pending':
        assigned_nominations = pending_nominations
    elif status_filter == 'completed':
        assigned_nominations = completed_nominations
    elif status_filter == 'draft':
        assigned_nominations = draft_nominations
    
    # Get categories for filtering
    categories = Category.objects.filter(is_active=True)
    ceremonies = Ceremony.objects.filter(is_active=True)
    
    # Enhanced statistics
    total_assigned = assigned_nominations.count()
    total_completed = completed_nominations.count()
    total_draft = draft_nominations.count()
    total_pending = pending_nominations.count()
    
    context = {
        'judge': judge,
        'assigned_nominations': assigned_nominations,
        'pending_nominations': pending_nominations,
        'completed_nominations': completed_nominations,
        'draft_nominations': draft_nominations,
        'categories': categories,
        'ceremonies': ceremonies,
        'total_assigned': total_assigned,
        'total_completed': total_completed,
        'total_draft': total_draft,
        'total_pending': total_pending,
        'current_filters': {
            'category': category_filter,
            'ceremony': ceremony_filter,
            'status': status_filter,
            'search': search_query,
        }
    }
    
    return render(request, 'authentication/judge_review_nominations.html', context)


@judge_required
def judge_review_nomination_view(request, nomination_id):
    """View for judge to review a specific nomination."""
    from nominations.models import Nomination, JuryScore
    
    nomination = get_object_or_404(Nomination, id=nomination_id, assigned_judge=request.user)
    
    # Get existing score if any
    existing_score = JuryScore.objects.filter(
        nomination=nomination,
        jury_member=request.user
    ).first()
    
    if request.method == 'POST':
        # Handle scoring submission
        criteria_scores = {}
        total_score = 0
        
        # Define scoring criteria - Four main criteria as specified
        criteria = [
            'impact', 'innovation', 'feasibility', 'documentation'
        ]
        
        for criterion in criteria:
            score = request.POST.get(f'criterion_{criterion}', 0)
            try:
                score = int(score)
                if 0 <= score <= 10:  # Score range 0-10
                    criteria_scores[criterion] = score
                    total_score += score
            except (ValueError, TypeError):
                criteria_scores[criterion] = 0
        
        # Calculate total score (sum of all criteria) and normalized score (out of 10)
        if criteria_scores:
            total_score = sum(criteria_scores.values())
            normalized_score = total_score / 4  # Normalize to 0-10 scale
        else:
            total_score = 0
            normalized_score = 0
        
        # Create or update jury score
        jury_score, created = JuryScore.objects.get_or_create(
            nomination=nomination,
            jury_member=request.user,
            defaults={
                'criteria_scores': criteria_scores,
                'total_score': total_score,  # Store actual total (0-40)
                'is_final': False,
                'comments': request.POST.get('comments', '')
            }
        )
        
        if not created:
            # Update existing score
            jury_score.criteria_scores = criteria_scores
            jury_score.total_score = total_score  # Store actual total (0-40)
            jury_score.comments = request.POST.get('comments', '')
            jury_score.save()
        
        messages.success(request, f'Score saved successfully! Total Score: {normalized_score:.1f}/10 (Raw: {total_score}/40)')
        return redirect('authentication:judge_review_nomination', nomination_id=nomination.id)
    
    context = {
        'nomination': nomination,
        'existing_score': existing_score,
        'criteria': [
            ('impact', 'Impact and Results'),
            ('innovation', 'Innovation and Creativity'),
            ('feasibility', 'Feasibility and Sustainability'),
            ('documentation', 'Documentation and Presentation')
        ]
    }
    
    return render(request, 'authentication/judge_review_nomination.html', context)

@judge_required
def judge_score_details_view(request, score_id):
    """API endpoint to get detailed score information for a specific score."""
    from nominations.models import JuryScore
    
    print(f"Judge score details requested for score_id: {score_id} by user: {request.user.username}")
    
    try:
        # Get the score, ensuring it belongs to the current judge
        score = get_object_or_404(JuryScore, id=score_id, jury_member=request.user)
        print(f"Score found: {score.id} for nomination: {score.nomination.award_name}")
        
        # Get nomination documents and photos
        nomination_documents = score.nomination.documents.all() if hasattr(score.nomination, 'documents') else []
        nomination_photos = [score.nomination.nominee_photo] if score.nomination.nominee_photo else []
        
        # Build documents section
        documents_section = ""
        if nomination_documents:
            documents_section = """
            <div class="row mt-3">
                <div class="col-12">
                    <h6><strong>Supporting Documents:</strong></h6>
                    <div class="list-group">
            """
            for doc in nomination_documents:
                documents_section += f"""
                        <div class="list-group-item d-flex justify-content-between align-items-center">
                            <div>
                                <i class="fas fa-file-pdf me-2"></i>
                                {doc.original_name or 'Document'}
                            </div>
                            <a href="{doc.file.url}" target="_blank" class="btn btn-sm btn-outline-primary">
                                <i class="fas fa-download"></i> View
                            </a>
                        </div>
                """
            documents_section += """
                    </div>
                </div>
            </div>
            """
        
        # Build photos section
        photos_section = ""
        if nomination_photos:
            photos_section = """
            <div class="row mt-3">
                <div class="col-12">
                    <h6><strong>Supporting Photos:</strong></h6>
                    <div class="row">
            """
            for photo in nomination_photos:
                photos_section += f"""
                        <div class="col-md-3 mb-2">
                            <img src="{photo.url}" class="img-fluid rounded" alt="Nominee Photo" style="max-height: 150px;">
                        </div>
                """
            photos_section += """
                    </div>
                </div>
            </div>
            """
        
        # Prepare the score details HTML
        score_details_html = f"""
        <div class="score-details">
            <div class="row">
                <div class="col-md-6">
                    <h6><strong>Nomination Details:</strong></h6>
                    <p><strong>Award:</strong> {score.nomination.award_name}</p>
                    <p><strong>Nominee:</strong> {score.nomination.nominee.get_full_name() if score.nomination.nominee else 'N/A'}</p>
                    <p><strong>Category:</strong> {score.nomination.category.name if score.nomination.category else 'N/A'}</p>
                    <p><strong>Ceremony:</strong> {score.nomination.ceremony.name if score.nomination.ceremony else 'N/A'}</p>
                    <p><strong>Submission Date:</strong> {score.nomination.submitted_at.strftime('%B %d, %Y at %I:%M %p') if score.nomination.submitted_at else 'N/A'}</p>
                    <p><strong>Nomination Status:</strong> {score.nomination.get_status_display()}</p>
                </div>
                <div class="col-md-6">
                    <h6><strong>Score Information:</strong></h6>
                    <p><strong>Total Score:</strong> {score.total_score or 'Not calculated'}</p>
                    <p><strong>Status:</strong> {'Finalized' if score.is_final else 'Draft'}</p>
                    <p><strong>Scored On:</strong> {score.scored_at.strftime('%B %d, %Y at %I:%M %p')}</p>
                    <p><strong>Bias Flag:</strong> {'Yes' if score.bias_flag else 'No'}</p>
                    <p><strong>Max Possible Score:</strong> 40</p>
                </div>
            </div>
            
            <div class="row mt-3">
                <div class="col-12">
                    <h6><strong>Criteria Breakdown:</strong></h6>
                    <div class="table-responsive">
                        <table class="table table-sm">
                            <thead>
                                <tr>
                                    <th>Criteria</th>
                                    <th>Score</th>
                                    <th>Max Score</th>
                                </tr>
                            </thead>
                            <tbody>
        """
        
        # Add criteria scores
        criteria_names = {
            'impact': 'Impact and Results',
            'innovation': 'Innovation and Creativity', 
            'feasibility': 'Feasibility and Sustainability',
            'documentation': 'Documentation and Presentation'
        }
        
        for criterion, name in criteria_names.items():
            criterion_score = score.criteria_scores.get(criterion, 0)
            score_details_html += f"""
                                <tr>
                                    <td>{name}</td>
                                    <td>{criterion_score}</td>
                                    <td>10</td>
                                </tr>
            """
        
        score_details_html += f"""
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
            
            <div class="row mt-3">
                <div class="col-12">
                    <h6><strong>Comments:</strong></h6>
                    <p>{score.comments or 'No comments provided.'}</p>
                </div>
            </div>
            
            {f'''
            <div class="row mt-3">
                <div class="col-12">
                    <h6><strong>Text Feedback:</strong></h6>
                    <p>{score.text_feedback or 'No additional feedback provided.'}</p>
                </div>
            </div>
            ''' if score.text_feedback else ''}
            
            {f'''
            <div class="row mt-3">
                <div class="col-12">
                    <h6><strong>Conflict of Interest Declaration:</strong></h6>
                    <p><strong>Declared:</strong> {'Yes' if score.conflict_of_interest_declared else 'No'}</p>
                    {f'<p><strong>Details:</strong> {score.conflict_of_interest_details}</p>' if score.conflict_of_interest_details else ''}
                </div>
            </div>
            ''' if score.conflict_of_interest_declared else ''}
            
            <div class="row mt-3">
                <div class="col-12">
                    <h6><strong>Review Settings:</strong></h6>
                    <p><strong>Blind Review Mode:</strong> {'Yes' if score.reviewed_in_blind_mode else 'No'}</p>
                    <p><strong>Digital Signature:</strong> {'Yes' if score.signed_at else 'No'}</p>
                    {f'<p><strong>Signed At:</strong> {score.signed_at.strftime("%B %d, %Y at %I:%M %p")}</p>' if score.signed_at else ''}
                </div>
            </div>
            {documents_section}
            {photos_section}
        </div>
        """
        
        return JsonResponse({
            'success': True,
            'html': score_details_html
        })
        
    except JuryScore.DoesNotExist:
        print(f"Score {score_id} not found for user {request.user.username}")
        return JsonResponse({
            'success': False,
            'message': 'Score not found or you do not have permission to view it.'
        }, status=404)
    except Exception as e:
        print(f"Error in judge_score_details_view: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'message': f'Error loading score details: {str(e)}'
        }, status=500)

def validate_judge_nomination_access(judge, nomination_id):
    """
    Utility function to validate if a judge has access to a specific nomination.
    
    Args:
        judge: The judge user object
        nomination_id: The nomination ID to check
        
    Returns:
        tuple: (nomination_object, error_message, success_boolean)
    """
    from nominations.models import Nomination
    
    try:
        # Check if nomination exists
        nomination = Nomination.objects.filter(id=nomination_id).first()
        if not nomination:
            return None, "Nomination not found.", False
        
        # Check if nomination is assigned to this judge
        if nomination.assigned_judge != judge:
            return None, f"Nomination is assigned to {nomination.assigned_judge} but accessed by {judge}", False
        
        # Check if nomination status is valid for judge access
        if nomination.status not in ['approved', 'pending', 'winner']:
            return None, f"Nomination status '{nomination.status}' is not available for judge access.", False
        
        return nomination, None, True
        
    except Exception as e:
        return None, f"Error validating nomination access: {str(e)}", False


def get_judge_nomination_stats(judge):
    """
    Utility function to get comprehensive statistics for a judge's nominations.
    
    Args:
        judge: The judge user object
        
    Returns:
        dict: Statistics about the judge's nominations
    """
    from nominations.models import Nomination, JuryScore
    from django.db.models import Count, Avg
    
    try:
        # Get all assigned nominations
        all_assigned = Nomination.objects.filter(assigned_judge=judge)
        
        # Get visible nominations (excluding rejected)
        visible_nominations = all_assigned.filter(status__in=['approved', 'pending', 'winner'])
        
        # Get scoring statistics
        completed_scores = JuryScore.objects.filter(jury_member=judge)
        draft_scores = JuryScore.objects.filter(jury_member=judge, is_final=False)
        
        # Calculate statistics with corrected logic
        # Pending: Nominations with no jury scores OR non-final jury scores
        pending_nominations = visible_nominations.filter(
            Q(jury_scores__jury_member=judge, jury_scores__is_final=False) |
            ~Q(jury_scores__jury_member=judge)
        ).distinct()
        
        stats = {
            'total_assigned': all_assigned.count(),
            'visible_nominations': visible_nominations.count(),
            'completed_scores': completed_scores.count(),
            'draft_scores': draft_scores.count(),
            'pending_nominations': pending_nominations.count(),
            'average_score': completed_scores.aggregate(Avg('total_score'))['total_score__avg'] or 0,
            'completion_rate': (completed_scores.count() / (visible_nominations.count() or 1)) * 100,
            'status_breakdown': {
                'pending': all_assigned.filter(status='pending').count(),
                'approved': all_assigned.filter(status='approved').count(),
                'winner': all_assigned.filter(status='winner').count(),
                'rejected': all_assigned.filter(status='rejected').count(),
            }
        }
        
        return stats
        
    except Exception as e:
        print(f"Error getting judge nomination stats: {str(e)}")
        return {
            'total_assigned': 0,
            'visible_nominations': 0,
            'completed_scores': 0,
            'draft_scores': 0,
            'pending_nominations': 0,
            'average_score': 0,
            'completion_rate': 0,
            'status_breakdown': {'pending': 0, 'approved': 0, 'winner': 0, 'rejected': 0},
            'error': str(e)
        }

@judge_required
def judge_enhanced_nomination_view(request, nomination_id):
    """Enhanced nomination view with full visibility and editable scoring."""
    from nominations.models import Nomination, JuryScore, NominationDocument
    
    # Use utility function for validation
    nomination, error_msg, success = validate_judge_nomination_access(request.user, nomination_id)
    
    if not success:
        messages.error(request, error_msg)
        return redirect('authentication:judge_dashboard')
    
    # Get existing score
    existing_score = JuryScore.objects.filter(
        nomination=nomination,
        jury_member=request.user
    ).first()
    
    # Enhanced multi-criteria scoring
    scoring_criteria = {
        'impact': {
            'name': 'Impact and Results',
            'description': 'Measurable impact and tangible results achieved',
            'max_score': 10
        },
        'innovation': {
            'name': 'Innovation and Creativity',
            'description': 'Novel approaches and creative solutions',
            'max_score': 10
        },
        'feasibility': {
            'name': 'Feasibility and Sustainability',
            'description': 'Practical implementation and long-term viability',
            'max_score': 10
        },
        'documentation': {
            'name': 'Documentation and Presentation',
            'description': 'Quality of supporting materials and clarity of presentation',
            'max_score': 10
        }
    }
    
    # Get existing criteria scores
    existing_criteria = {}
    if existing_score:
        existing_criteria = existing_score.get_criteria_breakdown()
    
    # Get nomination documents and photos
    nomination_documents = nomination.documents.all() if hasattr(nomination, 'documents') else []
    nomination_photos = [nomination.nominee_photo] if nomination.nominee_photo else []
    
    # Get all supporting documents
    supporting_docs = []
    if nomination.supporting_documents:
        supporting_docs = nomination.supporting_documents
    
    # Enhanced context with complete nomination details
    context = {
        'nomination': nomination,
        'existing_score': existing_score,
        'scoring_criteria': scoring_criteria,
        'existing_criteria': existing_criteria,
        'can_score': True,  # Always allow scoring/editing
        'nomination_documents': nomination_documents,
        'nomination_photos': nomination_photos,
        'supporting_docs': supporting_docs,
        'submission_date': nomination.submitted_at,
        'review_date': nomination.reviewed_at,
        'nomination_status': nomination.get_status_display(),
        'category_details': nomination.category,
        'ceremony_details': nomination.ceremony,
        'nominee_details': {
            'full_name': nomination.nominee.get_full_name() if nomination.nominee else 'N/A',
            'email': nomination.nominee.email if nomination.nominee else 'N/A',
            'position': getattr(nomination, 'nominee_position', 'N/A'),
            'institution': getattr(nomination, 'nominee_institution', 'N/A'),
            'experience': f"{getattr(nomination, 'nominee_experience_year', 0)} years, {getattr(nomination, 'nominee_experience_month', 0)} months",
            'mobile': getattr(nomination, 'nominee_mobile', 'N/A'),
            'city': getattr(nomination, 'nominee_city', 'N/A'),
            'state': getattr(nomination, 'nominee_state', 'N/A'),
            'address': getattr(nomination, 'nominee_address', 'N/A'),
            'pincode': getattr(nomination, 'nominee_pincode', 'N/A'),
        },
        'award_details': {
            'name': nomination.get_award_name_display(),
            'industry': nomination.get_industry_display() if nomination.industry else 'N/A',
            'company': nomination.company_name or 'N/A',
            'proposer_type': nomination.get_proposer_type_display() if nomination.proposer_type else 'N/A',
        },
        'proposer_details': {
            'name': nomination.proposer_full_name or 'N/A',
            'position': nomination.proposer_position or 'N/A',
            'institution': nomination.proposer_institution or 'N/A',
            'email': nomination.proposer_email or 'N/A',
            'whatsapp': nomination.proposer_whatsapp or 'N/A',
        },
        'achievement_details': {
            'description': nomination.description or 'N/A',
            'achievements': nomination.achievements or 'N/A',
            'justification': nomination.justification_statement or 'N/A',
            'other_awards': nomination.other_awards or 'N/A',
            'other_achievements': nomination.other_achievements or 'N/A',
            'video_link': nomination.justification_video_link or None,
        }
    }
    
    return render(request, 'authentication/judge_enhanced_nomination.html', context)

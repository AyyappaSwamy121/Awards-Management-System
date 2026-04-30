from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import ListView, DetailView, TemplateView, CreateView, UpdateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.db.models import Count, Sum, Q, Avg
from django.utils import timezone
from django.http import JsonResponse, Http404
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from datetime import timedelta
from django.db.models.functions import Length
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
import csv
from io import StringIO
from django.http import HttpResponse

from .models import Ceremony, Category, Ticket, TicketPurchase
from nominations.models import Nomination, Archive
from certificates.models import Certificate
from payments.models import Payment
from .forms import TicketPurchaseForm, ContactForm, ArchiveModelForm
from .models import GalleryImage


class HomeView(TemplateView):
    template_name = 'ceremonies/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get active ceremonies
        active_ceremonies = Ceremony.objects.filter(is_active=True).order_by('event_date')
        
        # Get upcoming ceremony for countdown
        upcoming_ceremony = active_ceremonies.filter(
            event_date__gte=timezone.now()
        ).first()
        
        # Get recent archives
        recent_archives = Archive.objects.filter(
            is_published=True
        ).order_by('-created_at')[:3]
        
        # Get statistics
        stats = {
            'total_ceremonies': Ceremony.objects.count(),
            'total_nominations': 140 + Nomination.objects.count(),
            'total_certificates': Certificate.objects.count(),
            'active_categories': Category.objects.filter(is_active=True).count(),
        }
        
        context.update({
            'active_ceremonies': active_ceremonies[:3],
            'upcoming_ceremony': upcoming_ceremony,
            'recent_archives': recent_archives,
            'stats': stats,
        })
        
        return context


class CeremonyListView(ListView):
    model = Ceremony
    template_name = 'ceremonies/ceremony_list.html'
    context_object_name = 'ceremonies'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = Ceremony.objects.all().order_by('-event_date')
        
        # Filter by active status
        is_active = self.request.GET.get('active')
        if is_active:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search) |
                Q(venue__icontains=search)
            )
        
        return queryset


class CeremonyDetailView(DetailView):
    model = Ceremony
    template_name = 'ceremonies/ceremony_detail.html'
    context_object_name = 'ceremony'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        ceremony = self.get_object()
        
        # Get categories for this ceremony (via nominations)
        from ceremonies.models import Category
        categories = Category.objects.filter(nominations__ceremony=ceremony, is_active=True).distinct()
        
        # Get comprehensive nominations statistics
        nominations = ceremony.nominations.all()
        
        # Basic statistics
        nominations_stats = nominations.aggregate(
            total=Count('id'),
            pending=Count('id', filter=Q(status='pending')),
            approved=Count('id', filter=Q(status='approved')),
            rejected=Count('id', filter=Q(status='rejected')),
            winners=Count('id', filter=Q(status='winner')),
        )
        
        # Enhanced statistics
        enhanced_stats = {
            'total_categories': ceremony.get_categories().count(),
            'total_states': nominations.exclude(nominee_state='').values('nominee_state').distinct().count(),
            'total_industries': nominations.exclude(industry='').values('industry').distinct().count(),
            'total_judges': nominations.exclude(assigned_judge__isnull=True).values('assigned_judge').distinct().count(),
            'avg_experience': nominations.exclude(nominee_experience_year__isnull=True).aggregate(
                avg=Avg('nominee_experience_year')
            )['avg'] or 0,
        }
        
        # Gender distribution
        gender_stats = nominations.exclude(nominee_gender='').values('nominee_gender').annotate(
            count=Count('id')
        ).order_by('nominee_gender')
        
        # Top categories
        top_categories = nominations.values('category__name').annotate(
            count=Count('id')
        ).order_by('-count')[:5]
        
        # Top states
        top_states = nominations.exclude(nominee_state='').values('nominee_state').annotate(
            count=Count('id')
        ).order_by('-count')[:5]
        
        # Recent activity (last 7 days)
        seven_days_ago = timezone.now() - timedelta(days=7)
        recent_activity = {
            'new_nominations': nominations.filter(submitted_at__gte=seven_days_ago).count(),
            'approved_nominations': nominations.filter(
                status='approved', 
                reviewed_at__gte=seven_days_ago
            ).count(),
            'rejected_nominations': nominations.filter(
                status='rejected', 
                reviewed_at__gte=seven_days_ago
            ).count(),
        }
        
        # Get available tickets
        tickets = ceremony.tickets.filter(is_active=True)
        
        context.update({
            'categories': categories,
            'nominations_stats': nominations_stats,
            'enhanced_stats': enhanced_stats,
            'gender_stats': gender_stats,
            'top_categories': top_categories,
            'top_states': top_states,
            'recent_activity': recent_activity,
            'tickets': tickets,
            'nomination_status': ceremony.get_nomination_status(),
        })
        
        return context


class CategoryListView(ListView):
    model = Category
    template_name = 'ceremonies/category_list.html'
    context_object_name = 'categories'
    paginate_by = 20  # Increased to show all categories on one page
    
    def get_queryset(self):
        queryset = Category.objects.filter(is_active=True).annotate(name_length=Length('name')).order_by('name_length', 'name')
        
        # Filter by sector
        sector = self.request.GET.get('sector')
        if sector:
            queryset = queryset.filter(sector=sector)
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get unique sectors for filtering
        sectors = Category.objects.filter(is_active=True).values_list(
            'sector', flat=True
        ).distinct()
        
        context['sectors'] = sectors
        return context


class CategoryDetailView(DetailView):
    model = Category
    template_name = 'ceremonies/category_detail.html'
    context_object_name = 'category'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category = self.get_object()
        
        # Get ALL nominations for this category (not just recent ones)
        all_nominations = category.nominations.select_related('nominee', 'nominator').order_by('-submitted_at')
        
        # Get recent nominations for this category (for backward compatibility)
        recent_nominations = all_nominations.filter(
            status__in=['approved', 'winner']
        )[:5]
        
        # Get comprehensive nomination statistics
        nominations_stats = category.nominations.aggregate(
            total=Count('id'),
            pending=Count('id', filter=Q(status='pending')),
            approved=Count('id', filter=Q(status='approved')),
            rejected=Count('id', filter=Q(status='rejected')),
            winners=Count('id', filter=Q(status='winner')),
        )
        
        # Get payment status statistics
        payment_stats = category.nominations.aggregate(
            pending_payment=Count('id', filter=Q(payment_status='pending')),
            paid=Count('id', filter=Q(payment_status='paid')),
            failed=Count('id', filter=Q(payment_status='failed')),
            refunded=Count('id', filter=Q(payment_status='refunded')),
        )
        
        # Prepare detailed nomination data for the template
        nomination_details = []
        for nomination in all_nominations:
            # Get nominee name (prefer full name, fallback to username)
            nominee_name = nomination.nominee_full_name or nomination.nominee.get_full_name() or nomination.nominee.username
            
            # Get nominator name
            nominator_name = nomination.proposer_full_name or nomination.nominator.get_full_name() or nomination.nominator.username
            
            # Get nominee email
            nominee_email = nomination.nominee_email or nomination.nominee.email
            
            nomination_details.append({
                'id': nomination.id,
                'nominee_name': nominee_name,
                'nominee_email': nominee_email,
                'nominator_name': nominator_name,
                'submitted_at': nomination.submitted_at,
                'status': nomination.status,
                'status_display': nomination.get_status_display(),
                'payment_status': nomination.payment_status,
                'payment_status_display': nomination.get_payment_status_display(),
                'award_name': nomination.get_award_name_display() if nomination.award_name else 'N/A',
                'institution': nomination.nominee_institution or 'N/A',
            })
        
        context.update({
            'recent_nominations': recent_nominations,
            'all_nominations': nomination_details,
            'nominations_stats': nominations_stats,
            'payment_stats': payment_stats,
            'total_nominations': nominations_stats['total'],
        })
        
        return context


class ArchiveListView(ListView):
    model = Archive
    template_name = 'ceremonies/archive_list.html'
    context_object_name = 'archives'
    paginate_by = 12
    
    def get_queryset(self):
        return Archive.objects.filter(is_published=True).order_by('-created_at')


class ArchiveDetailView(DetailView):
    model = Archive
    template_name = 'ceremonies/archive_detail.html'
    context_object_name = 'archive'
    
    def get_queryset(self):
        return Archive.objects.filter(is_published=True)


class ArchiveUpdateView(LoginRequiredMixin, UpdateView):
    model = Archive
    form_class = ArchiveModelForm
    template_name = 'ceremonies/archive_edit.html'
    context_object_name = 'archive'
    
    def get_queryset(self):
        return Archive.objects.filter(is_published=True)
    
    def get_success_url(self):
        return reverse('ceremonies:archive_detail', kwargs={'pk': self.object.pk})
    
    def form_valid(self, form):
        messages.success(self.request, 'Archive updated successfully!')
        return super().form_valid(form)


@require_http_methods(["POST"])
@login_required
def archive_update_image(request, pk):
    """Update archive featured image via AJAX"""
    try:
        archive = get_object_or_404(Archive, pk=pk, is_published=True)
        
        if 'featured_image' not in request.FILES:
            return JsonResponse({
                'success': False,
                'error': 'No image file provided'
            })
        
        image_file = request.FILES['featured_image']
        
        # Validate file type
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif']
        if image_file.content_type not in allowed_types:
            return JsonResponse({
                'success': False,
                'error': 'Invalid file type. Please upload JPG, PNG, or GIF images only.'
            })
        
        # Validate file size (max 5MB)
        if image_file.size > 5 * 1024 * 1024:
            return JsonResponse({
                'success': False,
                'error': 'File size too large. Please upload images smaller than 5MB.'
            })
        
        # Update the image
        archive.featured_image = image_file
        archive.save()
        
        return JsonResponse({
            'success': True,
            'image_url': archive.featured_image.url,
            'message': 'Image updated successfully!'
        })
        
    except Archive.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Archive not found'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@require_http_methods(["POST"])
@login_required
def ceremony_update_image(request, pk):
    """Update ceremony image via AJAX"""
    try:
        ceremony = get_object_or_404(Ceremony, pk=pk)
        
        if 'image' not in request.FILES:
            return JsonResponse({
                'success': False,
                'error': 'No image file provided'
            })
        
        image_file = request.FILES['image']
        
        # Validate file type
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif']
        if image_file.content_type not in allowed_types:
            return JsonResponse({
                'success': False,
                'error': 'Invalid file type. Please upload JPG, PNG, or GIF images only.'
            })
        
        # Validate file size (max 10MB for ceremony images)
        if image_file.size > 10 * 1024 * 1024:
            return JsonResponse({
                'success': False,
                'error': 'File size too large. Please upload images smaller than 10MB.'
            })
        
        # Update the image
        ceremony.image = image_file
        ceremony.save()
        
        return JsonResponse({
            'success': True,
            'image_url': ceremony.image.url,
            'message': 'Ceremony image updated successfully!'
        })
        
    except Ceremony.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Ceremony not found'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


class TicketListView(ListView):
    model = Ticket
    template_name = 'ceremonies/ticket_list.html'
    context_object_name = 'tickets'
    
    def get_queryset(self):
        return Ticket.objects.filter(
            is_active=True,
            ceremony__is_active=True
        ).order_by('ceremony__event_date', 'price')


class TicketPurchaseView(LoginRequiredMixin, CreateView):
    model = TicketPurchase
    form_class = TicketPurchaseForm
    template_name = 'ceremonies/ticket_purchase.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        ticket_id = self.kwargs.get('pk')
        ticket = get_object_or_404(Ticket, pk=ticket_id, is_active=True)
        context['ticket'] = ticket
        return context
    
    def form_valid(self, form):
        ticket_id = self.kwargs.get('pk')
        ticket = get_object_or_404(Ticket, pk=ticket_id, is_active=True)
        
        form.instance.user = self.request.user
        form.instance.ticket = ticket
        form.instance.total_amount = ticket.price * form.instance.quantity
        
        # Check availability
        if not ticket.is_available() or ticket.remaining_quantity() < form.instance.quantity:
            messages.error(self.request, 'Not enough tickets available.')
            return self.form_invalid(form)
        
        response = super().form_valid(form)
        
        # Redirect to payment
        return redirect('payments:create_payment', 
                       payment_type='ticket', 
                       object_id=self.object.id)


class DashboardView(UserPassesTestMixin, TemplateView):
    template_name = 'ceremonies/dashboard.html'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Date ranges
        now = timezone.now()
        last_30_days = now - timedelta(days=30)
        last_7_days = now - timedelta(days=7)
        
        # Overall statistics
        stats = {
            'total_ceremonies': Ceremony.objects.count(),
            'active_ceremonies': Ceremony.objects.filter(is_active=True).count(),
            'total_categories': Category.objects.count(),
            'active_categories': Category.objects.filter(is_active=True).count(),
            'total_nominations': Nomination.objects.count(),
            'recent_nominations': Nomination.objects.filter(
                submitted_at__gte=last_30_days
            ).count(),
            'total_certificates': Certificate.objects.count(),
            'total_payments': Payment.objects.count(),
            'completed_payments': Payment.objects.filter(status='completed').count(),
            'total_revenue': Payment.objects.filter(
                status='completed'
            ).aggregate(Sum('amount'))['amount__sum'] or 0,
        }
        
        # Nominations by status
        nominations_by_status = dict(
            Nomination.objects.values('status').annotate(
                count=Count('id')
            ).values_list('status', 'count')
        )
        
        # Payments by status
        payments_by_status = dict(
            Payment.objects.values('status').annotate(
                count=Count('id')
            ).values_list('status', 'count')
        )
        
        # Recent activities
        recent_nominations = Nomination.objects.order_by('-submitted_at')[:10]
        recent_payments = Payment.objects.order_by('-created_at')[:10]
        
        context.update({
            'stats': stats,
            'nominations_by_status': nominations_by_status,
            'payments_by_status': payments_by_status,
            'recent_nominations': recent_nominations,
            'recent_payments': recent_payments,
        })
        
        return context


class AboutView(TemplateView):
    template_name = 'ceremonies/about.html'


class ContactView(TemplateView):
    template_name = 'ceremonies/contact.html'
    
    def post(self, request, *args, **kwargs):
        form = ContactForm(request.POST)
        if form.is_valid():
            # Process contact form (send email, save to database, etc.)
            messages.success(request, 'Thank you for your message. We will get back to you soon.')
            return redirect('ceremonies:contact')
        else:
            return self.render_to_response(self.get_context_data(form=form))
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if 'form' not in context:
            context['form'] = ContactForm()
        return context


class HelpCenterView(TemplateView):
    template_name = 'ceremonies/help_center.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Help categories and their content
        help_categories = {
            'general': {
                'title': 'General Information',
                'icon': 'fas fa-info-circle',
                'items': [
                    {
                        'question': 'What is the CSC India Award System?',
                        'answer': 'The CSC India Award System is a comprehensive platform for managing professional awards ceremonies, nominations, and certificate generation. It provides a streamlined process for submitting nominations, managing ceremonies, and generating certificates.'
                    },
                    {
                        'question': 'How do I get started?',
                        'answer': 'To get started, you can browse available ceremonies and categories, submit nominations, or register for an account to access additional features. Visit our homepage to explore current opportunities.'
                    },
                    {
                        'question': 'What types of awards are available?',
                        'answer': 'We offer awards across various sectors including technology, healthcare, education, business, and more. Each ceremony may have different categories and criteria.'
                    }
                ]
            },
            'nominations': {
                'title': 'Nominations',
                'icon': 'fas fa-award',
                'items': [
                    {
                        'question': 'How do I submit a nomination?',
                        'answer': 'To submit a nomination, navigate to the "Submit Nomination" page, fill out the required form with nominee details, upload necessary documents, and submit. Make sure to review all information before submission.'
                    },
                    {
                        'question': 'What documents do I need to upload?',
                        'answer': 'Required documents typically include a photo of the nominee, resume/CV, and any supporting documents that demonstrate achievements. Specific requirements may vary by category.'
                    },
                    {
                        'question': 'Can I edit my nomination after submission?',
                        'answer': 'Yes, you can edit your nomination before the submission deadline. Go to "My Nominations" to view and edit your submitted nominations.'
                    },
                    {
                        'question': 'How is my nomination evaluated?',
                        'answer': 'Nominations are reviewed by qualified judges who evaluate based on established criteria. The evaluation process includes document review, scoring, and final selection.'
                    }
                ]
            },
            'ceremonies': {
                'title': 'Ceremonies & Events',
                'icon': 'fas fa-calendar-alt',
                'items': [
                    {
                        'question': 'How do I attend a ceremony?',
                        'answer': 'To attend a ceremony, you can purchase tickets through our ticket system. Visit the ceremony details page to view available tickets and purchase options.'
                    },
                    {
                        'question': 'What happens at the ceremony?',
                        'answer': 'Ceremonies typically include award presentations, networking opportunities, and recognition of nominees and winners. Specific details are provided for each ceremony.'
                    },
                    {
                        'question': 'Can I watch ceremonies online?',
                        'answer': 'Some ceremonies may offer virtual attendance options. Check the specific ceremony details for available viewing options.'
                    }
                ]
            },
            'certificates': {
                'title': 'Certificates',
                'icon': 'fas fa-certificate',
                'items': [
                    {
                        'question': 'How do I get my certificate?',
                        'answer': 'Certificates are automatically generated for winners and can be downloaded from your account. You can also verify certificates using our certificate verification system.'
                    },
                    {
                        'question': 'How do I verify a certificate?',
                        'answer': 'Use our certificate verification tool by entering the certificate ID or scanning the QR code on the certificate to verify its authenticity.'
                    },
                    {
                        'question': 'What if I lost my certificate?',
                        'answer': 'If you lost your certificate, you can request a replacement through your account or contact our support team for assistance.'
                    }
                ]
            },
            'payments': {
                'title': 'Payments & Fees',
                'icon': 'fas fa-credit-card',
                'items': [
                    {
                        'question': 'What payment methods are accepted?',
                        'answer': 'We accept various payment methods including credit cards, debit cards, and online payment gateways. All payments are processed securely.'
                    },
                    {
                        'question': 'Are there fees for nominations?',
                        'answer': 'Some categories may have nomination fees. Check the specific category details for any applicable fees before submitting.'
                    },
                    {
                        'question': 'Can I get a refund?',
                        'answer': 'Refund policies vary by service. Contact our support team for specific refund inquiries.'
                    }
                ]
            },
            'technical': {
                'title': 'Technical Support',
                'icon': 'fas fa-tools',
                'items': [
                    {
                        'question': 'I forgot my password. What should I do?',
                        'answer': 'Use the "Forgot Password" link on the login page to reset your password. You will receive instructions via email.'
                    },
                    {
                        'question': 'The website is not loading properly.',
                        'answer': 'Try clearing your browser cache and cookies, or try a different browser. If the problem persists, contact our technical support team.'
                    },
                    {
                        'question': 'How do I update my profile information?',
                        'answer': 'Go to your profile page to update personal information, contact details, and preferences.'
                    }
                ]
            }
        }
        
        context['help_categories'] = help_categories
        return context


class PrivacyPolicyView(TemplateView):
    template_name = 'ceremonies/privacy_policy.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Privacy policy sections
        privacy_sections = {
            'introduction': {
                'title': 'Introduction',
                'content': 'This Privacy Policy describes how the CSC India Award System ("we," "us," or "our") collects, uses, and protects your personal information when you use our awards ceremony management platform.'
            },
            'information_collection': {
                'title': 'Information We Collect',
                'subsections': [
                    {
                        'title': 'Personal Information',
                        'content': 'We collect personal information such as name, email address, phone number, and professional details when you register for an account, submit nominations, or participate in our services.'
                    },
                    {
                        'title': 'Nomination Information',
                        'content': 'When you submit nominations, we collect information about nominees including photos, resumes, and supporting documents as required by the nomination process.'
                    },
                    {
                        'title': 'Usage Information',
                        'content': 'We automatically collect information about how you use our platform, including pages visited, time spent, and interactions with features.'
                    },
                    {
                        'title': 'Technical Information',
                        'content': 'We collect technical information such as IP address, browser type, device information, and cookies to improve our services and security.'
                    }
                ]
            },
            'information_use': {
                'title': 'How We Use Your Information',
                'subsections': [
                    {
                        'title': 'Service Provision',
                        'content': 'We use your information to provide our services, process nominations, manage ceremonies, and generate certificates.'
                    },
                    {
                        'title': 'Communication',
                        'content': 'We use your contact information to send important updates, notifications, and respond to your inquiries.'
                    },
                    {
                        'title': 'Improvement',
                        'content': 'We analyze usage patterns to improve our platform, develop new features, and enhance user experience.'
                    },
                    {
                        'title': 'Legal Compliance',
                        'content': 'We use information to comply with legal obligations, resolve disputes, and enforce our terms of service.'
                    }
                ]
            },
            'information_sharing': {
                'title': 'Information Sharing',
                'subsections': [
                    {
                        'title': 'Judges and Evaluators',
                        'content': 'Nomination information may be shared with qualified judges and evaluators for the purpose of reviewing and scoring nominations.'
                    },
                    {
                        'title': 'Service Providers',
                        'content': 'We may share information with trusted service providers who assist in operating our platform, such as hosting, payment processing, and email services.'
                    },
                    {
                        'title': 'Legal Requirements',
                        'content': 'We may disclose information when required by law, court order, or to protect our rights, property, or safety.'
                    },
                    {
                        'title': 'Consent',
                        'content': 'We will not share your personal information with third parties for marketing purposes without your explicit consent.'
                    }
                ]
            },
            'data_security': {
                'title': 'Data Security',
                'content': 'We implement appropriate technical and organizational measures to protect your personal information against unauthorized access, alteration, disclosure, or destruction. This includes encryption, secure servers, and regular security assessments.'
            },
            'data_retention': {
                'title': 'Data Retention',
                'content': 'We retain your personal information for as long as necessary to provide our services, comply with legal obligations, resolve disputes, and enforce our agreements. You may request deletion of your data subject to legal requirements.'
            },
            'your_rights': {
                'title': 'Your Rights',
                'subsections': [
                    {
                        'title': 'Access and Correction',
                        'content': 'You have the right to access, correct, or update your personal information through your account settings or by contacting us.'
                    },
                    {
                        'title': 'Deletion',
                        'content': 'You may request deletion of your personal information, subject to legal and contractual obligations.'
                    },
                    {
                        'title': 'Data Portability',
                        'content': 'You have the right to receive your personal information in a structured, machine-readable format.'
                    },
                    {
                        'title': 'Objection',
                        'content': 'You may object to certain processing of your personal information, such as for marketing purposes.'
                    }
                ]
            },
            'cookies': {
                'title': 'Cookies and Tracking',
                'content': 'We use cookies and similar technologies to enhance your experience, analyze usage patterns, and provide personalized content. You can control cookie settings through your browser preferences.'
            },
            'third_party_links': {
                'title': 'Third-Party Links',
                'content': 'Our platform may contain links to third-party websites. We are not responsible for the privacy practices of these external sites. We encourage you to review their privacy policies.'
            },
            'children_privacy': {
                'title': 'Children\'s Privacy',
                'content': 'Our services are not intended for children under 13 years of age. We do not knowingly collect personal information from children under 13. If we become aware of such collection, we will take steps to delete it.'
            },
            'international_transfers': {
                'title': 'International Data Transfers',
                'content': 'Your information may be transferred to and processed in countries other than your own. We ensure appropriate safeguards are in place to protect your information in accordance with this Privacy Policy.'
            },
            'changes': {
                'title': 'Changes to This Policy',
                'content': 'We may update this Privacy Policy from time to time. We will notify you of any material changes by posting the new policy on our platform and updating the effective date.'
            },
            'contact': {
                'title': 'Contact Us',
                'content': 'If you have questions about this Privacy Policy or our privacy practices, please contact us at privacy@awards.com or through our contact form.'
            }
        }
        
        context['privacy_sections'] = privacy_sections
        return context


class MediaGalleryView(TemplateView):
    """View for displaying gallery images that only admins can manage"""
    template_name = 'ceremonies/media_gallery.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get only active gallery images
        gallery_images = GalleryImage.objects.filter(is_active=True).order_by('-uploaded_at')
        
        context.update({
            'gallery_images': gallery_images,
            'total_images': gallery_images.count(),
        })
        
        return context
    
    def post(self, request, *args, **kwargs):
        """Handle image upload from the media gallery page"""
        if not request.user.is_authenticated or not request.user.is_staff:
            messages.error(request, "You don't have permission to upload images.")
            return redirect('ceremonies:media_gallery')
        
        # Handle image upload
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        image_file = request.FILES.get('image')
        
        if not title:
            messages.error(request, "Title is required.")
            return redirect('ceremonies:media_gallery')
        
        if not image_file:
            messages.error(request, "Please select an image to upload.")
            return redirect('ceremonies:media_gallery')
        
        # Validate file type
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif']
        if image_file.content_type not in allowed_types:
            messages.error(request, "Please upload a valid image file (JPEG, PNG, or GIF).")
            return redirect('ceremonies:media_gallery')
        
        # Validate file size (max 5MB)
        if image_file.size > 5 * 1024 * 1024:
            messages.error(request, "Image file size must be less than 5MB.")
            return redirect('ceremonies:media_gallery')
        
        try:
            # Create new gallery image
            gallery_image = GalleryImage.objects.create(
                title=title,
                description=description,
                image=image_file,
                is_active=True
            )
            messages.success(request, f"Image '{title}' uploaded successfully!")
        except Exception as e:
            messages.error(request, f"Error uploading image: {str(e)}")
        
        return redirect('ceremonies:media_gallery')


@require_http_methods(["POST"])
@login_required
def delete_gallery_image(request, pk):
    """Delete a gallery image (admin only)"""
    if not request.user.is_staff:
        messages.error(request, "You don't have permission to delete images.")
        return redirect('ceremonies:media_gallery')
    
    try:
        image = get_object_or_404(GalleryImage, pk=pk)
        image_title = image.title
        image.delete()
        messages.success(request, f"Image '{image_title}' deleted successfully!")
    except Exception as e:
        messages.error(request, f"Error deleting image: {str(e)}")
    
    return redirect('ceremonies:media_gallery')


# Custom error handlers
def custom_404(request, exception):
    return render(request, 'errors/404.html', status=404)


def custom_500(request):
    return render(request, 'errors/500.html', status=500)


@method_decorator(csrf_exempt, name='dispatch')
class CeremonyStatisticsAPIView(DetailView):
    """API endpoint for real-time ceremony statistics"""
    model = Ceremony
    
    def get(self, request, *args, **kwargs):
        ceremony = self.get_object()
        
        # Basic nomination statistics
        nominations = ceremony.nominations.all()
        
        # Status breakdown
        status_stats = nominations.values('status').annotate(
            count=Count('id')
        ).order_by('status')
        
        # Category breakdown
        category_stats = nominations.values(
            'category__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')
        
        # State breakdown
        state_stats = nominations.exclude(
            nominee_state=''
        ).values('nominee_state').annotate(
            count=Count('id')
        ).order_by('-count')[:10]  # Top 10 states
        
        # Industry breakdown
        industry_stats = nominations.exclude(
            industry=''
        ).values('industry').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Gender breakdown
        gender_stats = nominations.exclude(
            nominee_gender=''
        ).values('nominee_gender').annotate(
            count=Count('id')
        ).order_by('nominee_gender')
        
        # Payment status breakdown
        payment_stats = nominations.values('payment_status').annotate(
            count=Count('id')
        ).order_by('payment_status')
        
        # Monthly submission trend
        monthly_stats = nominations.extra(
            select={'month': "EXTRACT(month FROM submitted_at)"}
        ).values('month').annotate(
            count=Count('id')
        ).order_by('month')
        
        # Judge assignment statistics
        judge_stats = nominations.exclude(
            assigned_judge__isnull=True
        ).values(
            'assigned_judge__first_name', 
            'assigned_judge__last_name'
        ).annotate(
            assigned_count=Count('id'),
            completed_count=Count('id', filter=Q(status__in=['approved', 'rejected', 'winner']))
        ).order_by('-assigned_count')
        
        # Experience level breakdown
        experience_stats = {
            'entry_level': nominations.filter(nominee_experience_year__lt=5).count(),
            'mid_level': nominations.filter(nominee_experience_year__gte=5, nominee_experience_year__lt=15).count(),
            'senior_level': nominations.filter(nominee_experience_year__gte=15, nominee_experience_year__lt=25).count(),
            'expert_level': nominations.filter(nominee_experience_year__gte=25).count(),
        }
        
        # Award type breakdown
        award_stats = nominations.exclude(
            award_name=''
        ).values('award_name').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Recent activity (last 30 days)
        thirty_days_ago = timezone.now() - timedelta(days=30)
        recent_activity = {
            'new_nominations': nominations.filter(submitted_at__gte=thirty_days_ago).count(),
            'approved_nominations': nominations.filter(
                status='approved', 
                reviewed_at__gte=thirty_days_ago
            ).count(),
            'rejected_nominations': nominations.filter(
                status='rejected', 
                reviewed_at__gte=thirty_days_ago
            ).count(),
        }
        
        # Calculate percentages
        total_nominations = nominations.count()
        if total_nominations > 0:
            status_percentages = {
                'pending': (nominations.filter(status='pending').count() / total_nominations) * 100,
                'approved': (nominations.filter(status='approved').count() / total_nominations) * 100,
                'rejected': (nominations.filter(status='rejected').count() / total_nominations) * 100,
                'winner': (nominations.filter(status='winner').count() / total_nominations) * 100,
            }
        else:
            status_percentages = {'pending': 0, 'approved': 0, 'rejected': 0, 'winner': 0}
        
        # Compile comprehensive statistics
        comprehensive_stats = {
            'basic_stats': {
                'total_nominations': total_nominations,
                'pending': nominations.filter(status='pending').count(),
                'approved': nominations.filter(status='approved').count(),
                'rejected': nominations.filter(status='rejected').count(),
                'winners': nominations.filter(status='winner').count(),
                'total_categories': ceremony.get_categories().count(),
                'total_judges': nominations.exclude(assigned_judge__isnull=True).values('assigned_judge').distinct().count(),
            },
            'status_breakdown': list(status_stats),
            'status_percentages': status_percentages,
            'category_breakdown': list(category_stats),
            'state_breakdown': list(state_stats),
            'industry_breakdown': list(industry_stats),
            'gender_breakdown': list(gender_stats),
            'payment_breakdown': list(payment_stats),
            'monthly_trend': list(monthly_stats),
            'judge_assignments': list(judge_stats),
            'experience_breakdown': experience_stats,
            'award_breakdown': list(award_stats),
            'recent_activity': recent_activity,
            'last_updated': timezone.now().isoformat(),
        }
        
        return JsonResponse(comprehensive_stats)


@method_decorator(csrf_exempt, name='dispatch')
class CeremonyStatisticsDebugView(DetailView):
    """Debug view for ceremony statistics (admin only)"""
    model = Ceremony
    
    def get(self, request, *args, **kwargs):
        if not request.user.is_staff:
            return JsonResponse({'error': 'Access denied'}, status=403)
        
        ceremony = self.get_object()
        nominations = ceremony.nominations.all()
        
        # Get raw statistics for debugging
        debug_stats = {
            'ceremony_id': ceremony.id,
            'ceremony_name': ceremony.name,
            'total_nominations': nominations.count(),
            'status_breakdown': list(nominations.values('status').annotate(count=Count('id'))),
            'approved_count': nominations.filter(status='approved').count(),
            'pending_count': nominations.filter(status='pending').count(),
            'rejected_count': nominations.filter(status='rejected').count(),
            'winner_count': nominations.filter(status='winner').count(),
            'all_nominations': list(nominations.values('id', 'status', 'submitted_at')),
        }
        
        return JsonResponse(debug_stats, json_dumps_params={'indent': 2})


@method_decorator(csrf_exempt, name='dispatch')
class CeremonyStatisticsCSVView(DetailView):
    """CSV export for ceremony statistics (admin only)"""
    model = Ceremony
    
    def get(self, request, *args, **kwargs):
        if not request.user.is_staff:
            return JsonResponse({'error': 'Access denied'}, status=403)
        
        ceremony = self.get_object()
        nominations = ceremony.nominations.all()
        
        # Create CSV response
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{ceremony.name}_statistics_{timezone.now().strftime("%Y%m%d")}.csv"'
        
        writer = csv.writer(response)
        
        # Write headers
        writer.writerow(['Ceremony Statistics Report'])
        writer.writerow([f'Ceremony: {ceremony.name}'])
        writer.writerow([f'Generated: {timezone.now().strftime("%Y-%m-%d %H:%M:%S")}'])
        writer.writerow([])
        
        # Basic statistics
        writer.writerow(['Basic Statistics'])
        writer.writerow(['Metric', 'Count'])
        writer.writerow(['Total Nominations', nominations.count()])
        writer.writerow(['Pending Nominations', nominations.filter(status='pending').count()])
        writer.writerow(['Approved Nominations', nominations.filter(status='approved').count()])
        writer.writerow(['Rejected Nominations', nominations.filter(status='rejected').count()])
        writer.writerow(['Winners', nominations.filter(status='winner').count()])
        writer.writerow([])
        
        # Category breakdown
        writer.writerow(['Category Breakdown'])
        writer.writerow(['Category', 'Count'])
        for category in nominations.values('category__name').annotate(count=Count('id')).order_by('-count'):
            writer.writerow([category['category__name'], category['count']])
        writer.writerow([])
        
        # State breakdown
        writer.writerow(['State Breakdown'])
        writer.writerow(['State', 'Count'])
        for state in nominations.exclude(nominee_state='').values('nominee_state').annotate(count=Count('id')).order_by('-count'):
            writer.writerow([state['nominee_state'], state['count']])
        writer.writerow([])
        
        # Industry breakdown
        writer.writerow(['Industry Breakdown'])
        writer.writerow(['Industry', 'Count'])
        for industry in nominations.exclude(industry='').values('industry').annotate(count=Count('id')).order_by('-count'):
            writer.writerow([industry['industry'], industry['count']])
        writer.writerow([])
        
        # Gender breakdown
        writer.writerow(['Gender Breakdown'])
        writer.writerow(['Gender', 'Count'])
        for gender in nominations.exclude(nominee_gender='').values('nominee_gender').annotate(count=Count('id')).order_by('nominee_gender'):
            writer.writerow([gender['nominee_gender'], gender['count']])
        
        return response


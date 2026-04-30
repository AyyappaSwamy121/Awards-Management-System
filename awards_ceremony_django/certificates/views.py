from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, TemplateView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.http import HttpResponse, JsonResponse, Http404, FileResponse
from django.urls import reverse_lazy
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from django.db.models import Q
import csv
import json
import os

from .models import Certificate, CertificateTemplate, EmailTemplate, CertificateGeneration
from nominations.models import Nomination
from ceremonies.models import Ceremony
from .forms import CertificateGenerationForm, CertificateVerifyForm


class CertificateVerifyView(TemplateView):
    """Certificate verification view that supports both logged-in and guest users"""
    template_name = 'certificates/verify.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = CertificateVerifyForm()
        context['is_authenticated'] = self.request.user.is_authenticated
        return context
    
    def post(self, request, *args, **kwargs):
        form = CertificateVerifyForm(request.POST)
        if form.is_valid():
            verification_method = form.cleaned_data['verification_method']
            
            # Search for certificate based on verification method
            certificate = None
            
            if verification_method == 'certificate_id':
                certificate_id = form.cleaned_data['certificate_id']
                try:
                    certificate = Certificate.objects.get(certificate_id=certificate_id)
                except Certificate.DoesNotExist:
                    pass  
            
            elif verification_method == 'email':
                email = form.cleaned_data['email']
                try:
                    # Search through nominations to find certificate
                    nomination = Nomination.objects.get(nominee_email=email, status='winner')
                    certificate = Certificate.objects.get(nomination=nomination)
                except (Nomination.DoesNotExist, Certificate.DoesNotExist):
                    pass
            
            elif verification_method == 'phone':
                phone = form.cleaned_data['phone']
                try:
                    # Search through nominations to find certificate
                    nomination = Nomination.objects.get(nominee_mobile=phone, status='winner')
                    certificate = Certificate.objects.get(nomination=nomination)
                except (Nomination.DoesNotExist, Certificate.DoesNotExist):
                    pass
            
            elif verification_method == 'nominee_name':
                nominee_name = form.cleaned_data['nominee_name']
                try:
                    # Search through nominations to find certificate
                    nomination = Nomination.objects.get(
                        Q(nominee_name__icontains=nominee_name) | 
                        Q(nominee_full_name__icontains=nominee_name),
                        status='winner'
                    )
                    certificate = Certificate.objects.get(nomination=nomination)
                except (Nomination.DoesNotExist, Certificate.DoesNotExist):
                    pass
            
            if certificate:
                # For guest users, show verification result directly
                if not request.user.is_authenticated:
                    return self.render_guest_verification_result(request, certificate)
                else:
                    # For logged-in users, redirect to detail page
                    return redirect('certificates:verify_detail', certificate_id=certificate.certificate_id)
            else:
                messages.error(request, f'No certificate found with the provided {verification_method.replace("_", " ")}.')
        
        return self.render_to_response(self.get_context_data(form=form))
    
    def render_guest_verification_result(self, request, certificate):
        """Render verification result for guest users"""
        context = self.get_context_data()
        context['verification_result'] = {
            'is_valid': certificate.is_verified,
            'certificate': certificate,
            'message': 'Certificate verified successfully!'
        }
        context['is_guest_user'] = True
        return self.render_to_response(context)


class CertificateVerifyDetailView(DetailView):
    """Certificate verification detail view - requires login for enhanced features"""
    model = Certificate
    template_name = 'certificates/verify_detail.html'
    context_object_name = 'certificate'
    slug_field = 'certificate_id'
    slug_url_kwarg = 'certificate_id'
    
    def get_object(self):
        try:
            return Certificate.objects.get(
                certificate_id=self.kwargs['certificate_id']
            )
        except Certificate.DoesNotExist:
            raise Http404("Certificate not found")
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        certificate = self.get_object()
        
        context.update({
            'is_valid': certificate.is_verified,
            'is_authenticated': self.request.user.is_authenticated,
            'verification_data': {
                'certificate_id': certificate.certificate_id,
                'recipient_name': certificate.recipient_name,
                'award_title': certificate.award_title,
                'ceremony_name': certificate.ceremony_name,
                'ceremony_date': certificate.ceremony_date,
                'issued_date': certificate.created_at,
                'verification_url': certificate.verification_url,
            }
        })
        
        return context


class CertificateDownloadView(LoginRequiredMixin, DetailView):
    model = Certificate
    
    def get_object(self):
        obj = super().get_object()
        
        # Check permissions
        if not self.request.user.is_staff:
            if obj.nomination and obj.nomination.nominee != self.request.user:
                raise PermissionDenied("You don't have permission to download this certificate.")
        
        return obj
    
    def get(self, request, *args, **kwargs):
        certificate = self.get_object()
        
        if not certificate.pdf_file:
            messages.error(request, 'Certificate PDF not available.')
            return redirect('certificates:verify_detail', 
                          certificate_id=certificate.certificate_id)
        
        try:
            response = FileResponse(
                certificate.pdf_file.open('rb'),
                content_type='application/pdf'
            )
            response['Content-Disposition'] = f'attachment; filename="{certificate.certificate_id}.pdf"'
            return response
        except FileNotFoundError:
            messages.error(request, 'Certificate file not found.')
            return redirect('certificates:verify_detail', 
                          certificate_id=certificate.certificate_id)


class CertificateThumbnailView(DetailView):
    model = Certificate
    
    def get(self, request, *args, **kwargs):
        certificate = self.get_object()
        
        if not certificate.thumbnail:
            raise Http404("Thumbnail not available")
        
        try:
            response = FileResponse(
                certificate.thumbnail.open('rb'),
                content_type='image/jpeg'
            )
            return response
        except FileNotFoundError:
            raise Http404("Thumbnail file not found")


class CertificateGenerateView(UserPassesTestMixin, CreateView):
    model = CertificateGeneration
    form_class = CertificateGenerationForm
    template_name = 'certificates/generate.html'
    success_url = reverse_lazy('certificates:template_list')
    
    def test_func(self):
        return self.request.user.is_staff
    
    def form_valid(self, form):
        form.instance.initiated_by = self.request.user
        response = super().form_valid(form)
        
        # Start certificate generation process
        # This would typically be handled by a background task (Celery)
        messages.success(
            self.request, 
            f'Certificate generation started for {form.instance.ceremony.name}'
        )
        
        return response


class CertificateGenerateByCeremonyView(UserPassesTestMixin, TemplateView):
    template_name = 'certificates/generate_ceremony.html'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        ceremony_id = self.kwargs.get('ceremony_id')
        ceremony = get_object_or_404(Ceremony, pk=ceremony_id)
        
        # Get winner nominations for this ceremony
        winner_nominations = ceremony.nominations.filter(status='winner')
        
        # Get available templates
        templates = CertificateTemplate.objects.filter(is_active=True)
        
        context.update({
            'ceremony': ceremony,
            'winner_nominations': winner_nominations,
            'templates': templates,
        })
        
        return context
    
    def post(self, request, *args, **kwargs):
        ceremony_id = self.kwargs.get('ceremony_id')
        ceremony = get_object_or_404(Ceremony, pk=ceremony_id)
        template_id = request.POST.get('template')
        
        if not template_id:
            messages.error(request, 'Please select a certificate template.')
            return self.get(request, *args, **kwargs)
        
        template = get_object_or_404(CertificateTemplate, pk=template_id, is_active=True)
        
        # Create certificate generation job
        generation = CertificateGeneration.objects.create(
            ceremony=ceremony,
            template=template,
            initiated_by=request.user,
            status='pending'
        )
        
        # Start generation process (would be handled by background task)
        messages.success(
            request, 
            f'Certificate generation started for {ceremony.name} using template "{template.name}"'
        )
        
        return redirect('certificates:generation_detail', pk=generation.pk)


class CertificateGenerationDetailView(UserPassesTestMixin, DetailView):
    model = CertificateGeneration
    template_name = 'certificates/generation_detail.html'
    context_object_name = 'generation'
    
    def test_func(self):
        return self.request.user.is_staff


class CertificateTemplateListView(UserPassesTestMixin, ListView):
    model = CertificateTemplate
    template_name = 'certificates/template_list.html'
    context_object_name = 'templates'
    paginate_by = 12
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_queryset(self):
        return CertificateTemplate.objects.all().order_by('-created_at')


class CertificateTemplateDetailView(UserPassesTestMixin, DetailView):
    model = CertificateTemplate
    template_name = 'certificates/template_detail.html'
    context_object_name = 'template'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        template = self.get_object()
        
        # Get certificates generated using this template
        certificates = template.certificate_set.all()[:10]
        
        context.update({
            'certificates': certificates,
            'certificate_count': template.certificate_set.count(),
        })
        
        return context


class CertificateTemplatePreviewView(UserPassesTestMixin, DetailView):
    model = CertificateTemplate
    template_name = 'certificates/template_preview.html'
    context_object_name = 'template'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        template = self.get_object()
        
        # Sample data for preview
        sample_data = {
            'recipient_name': 'John Doe',
            'award_title': 'Excellence in Innovation',
            'ceremony_name': 'Annual Awards 2024',
            'ceremony_date': timezone.now().date(),
            'certificate_id': 'CERT-2024-001',
        }
        
        context['sample_data'] = sample_data
        
        return context


class EmailTemplateListView(UserPassesTestMixin, ListView):
    model = EmailTemplate
    template_name = 'certificates/email_template_list.html'
    context_object_name = 'email_templates'
    paginate_by = 12
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_queryset(self):
        return EmailTemplate.objects.all().order_by('-created_at')


class EmailTemplateDetailView(UserPassesTestMixin, DetailView):
    model = EmailTemplate
    template_name = 'certificates/email_template_detail.html'
    context_object_name = 'email_template'
    
    def test_func(self):
        return self.request.user.is_staff


class ExportCertificatesView(UserPassesTestMixin, ListView):
    model = Certificate
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get(self, request, *args, **kwargs):
        # Get query parameters for filtering
        ceremony_id = request.GET.get('ceremony')
        template_id = request.GET.get('template')
        is_verified = request.GET.get('verified')
        format_type = request.GET.get('format', 'csv')
        
        # Build queryset
        queryset = Certificate.objects.all().order_by('-created_at')
        
        if ceremony_id:
            queryset = queryset.filter(nomination__ceremony_id=ceremony_id)
        if template_id:
            queryset = queryset.filter(template_id=template_id)
        if is_verified is not None:
            queryset = queryset.filter(is_verified=is_verified.lower() == 'true')
        
        if format_type == 'csv':
            return self.export_csv(queryset)
        elif format_type == 'json':
            return self.export_json(queryset)
        else:
            return JsonResponse({'error': 'Invalid format'}, status=400)
    
    def export_csv(self, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="certificates.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Certificate ID', 'Recipient Name', 'Award Title', 'Ceremony Name',
            'Ceremony Date', 'Template', 'Is Verified', 'Created At'
        ])
        
        for certificate in queryset:
            writer.writerow([
                certificate.certificate_id,
                certificate.recipient_name,
                certificate.award_title,
                certificate.ceremony_name,
                certificate.ceremony_date,
                certificate.template.name if certificate.template else '',
                certificate.is_verified,
                certificate.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            ])
        
        return response
    
    def export_json(self, queryset):
        data = []
        for certificate in queryset:
            data.append({
                'certificate_id': certificate.certificate_id,
                'recipient_name': certificate.recipient_name,
                'award_title': certificate.award_title,
                'ceremony_name': certificate.ceremony_name,
                'ceremony_date': certificate.ceremony_date.isoformat() if certificate.ceremony_date else None,
                'template': certificate.template.name if certificate.template else None,
                'is_verified': certificate.is_verified,
                'created_at': certificate.created_at.isoformat(),
                'verification_url': certificate.verification_url,
            })
        
        response = JsonResponse(data, safe=False)
        response['Content-Disposition'] = 'attachment; filename="certificates.json"'
        return response


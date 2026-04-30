from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, TemplateView, CreateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse, JsonResponse, Http404
from django.urls import reverse_lazy, reverse
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.db.models import Sum, Count, Q
from django.db import IntegrityError
from datetime import timedelta
import csv
import json
import stripe
import logging
import os
from django.conf import settings

from .models import Payment, PaymentIntent, Refund, Invoice, PaymentAuditTrail, PaymentReceipt
from .forms import PaymentForm, UPIPaymentForm, UPIPaymentEditForm, RefundRequestForm
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
import json
import logging

logger = logging.getLogger(__name__)
from nominations.models import Nomination
from ceremonies.models import TicketPurchase
from django.conf import settings
from authentication.utils import send_payment_confirmation, send_invoice_email
from authentication.pdf_utils import generate_invoice_pdf, generate_payment_receipt_pdf

# Configure Stripe only if key is available
if settings.STRIPE_SECRET_KEY:
    stripe.api_key = settings.STRIPE_SECRET_KEY

logger = logging.getLogger(__name__)


class CreatePaymentView(LoginRequiredMixin, TemplateView):
    template_name = 'payments/create_payment.html'
    
    def get(self, request, *args, **kwargs):
        payment_type = self.kwargs.get('payment_type')
        object_id = self.kwargs.get('object_id')
        
        # Get the object being paid for
        if payment_type == 'nomination':
            obj = get_object_or_404(Nomination, pk=object_id)
        elif payment_type == 'ticket':
            obj = get_object_or_404(TicketPurchase, pk=object_id)
        else:
            raise Http404("Invalid payment type")
        
        # Check if payment already exists
        existing_payment = Payment.objects.filter(
            user=self.request.user,
            payment_type=payment_type,
            **{payment_type: obj}
        ).first()
        
        if existing_payment:
            if existing_payment.status == 'completed':
                messages.info(self.request, 'Payment has already been completed.')
                return redirect('payments:payment_detail', pk=existing_payment.pk)
            elif existing_payment.status in ['pending', 'processing']:
                messages.info(self.request, 'A payment is already in progress.')
                return redirect('payments:payment_detail', pk=existing_payment.pk)
            elif existing_payment.status in ['failed', 'cancelled']:
                messages.warning(self.request, 'Previous payment failed. You can try again.')
        
        return super().get(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment_type = self.kwargs.get('payment_type')
        object_id = self.kwargs.get('object_id')
        
        # Get the object being paid for
        if payment_type == 'nomination':
            obj = get_object_or_404(Nomination, pk=object_id)
            amount = obj.category.nomination_fee
            title = obj.award_name or obj.category.name
            description = f"Nomination fee for {obj.category.name} - {title}"
        elif payment_type == 'ticket':
            obj = get_object_or_404(TicketPurchase, pk=object_id)
            amount = obj.total_amount
            description = f"Ticket purchase: {obj.ticket.ticket_type} x{obj.quantity}"
        else:
            raise Http404("Invalid payment type")
        
        # Check if payment already exists
        existing_payment = Payment.objects.filter(
            user=self.request.user,
            payment_type=payment_type,
            **{payment_type: obj}
        ).first()
        
        context.update({
            'payment_type': payment_type,
            'object': obj,
            'amount': amount,
            'description': description,
            'stripe_publishable_key': settings.STRIPE_PUBLISHABLE_KEY,
            'existing_payment': existing_payment,
        })
        
        return context
    
    def post(self, request, *args, **kwargs):
        payment_type = self.kwargs.get('payment_type')
        object_id = self.kwargs.get('object_id')
        payment_method = request.POST.get('payment_method')
        
        # Get the object being paid for
        if payment_type == 'nomination':
            obj = get_object_or_404(Nomination, pk=object_id)
            amount = obj.category.nomination_fee
            
            # Check if payment already exists for this nomination
            existing_payment = Payment.objects.filter(nomination=obj).first()
            if existing_payment:
                if existing_payment.status == 'completed':
                    messages.warning(request, 'Payment for this nomination has already been completed.')
                    return redirect('payments:payment_detail', pk=existing_payment.pk)
                elif existing_payment.status in ['pending', 'processing']:
                    messages.info(request, 'A payment is already in progress for this nomination.')
                    return redirect('payments:payment_detail', pk=existing_payment.pk)
                else:
                    # If payment failed or was cancelled, we can create a new one
                    pass
                    
        elif payment_type == 'ticket':
            obj = get_object_or_404(TicketPurchase, pk=object_id)
            amount = obj.total_amount
            
            # Check if payment already exists for this ticket purchase
            existing_payment = Payment.objects.filter(ticket_purchase=obj).first()
            if existing_payment:
                if existing_payment.status == 'completed':
                    messages.warning(request, 'Payment for this ticket has already been completed.')
                    return redirect('payments:payment_detail', pk=existing_payment.pk)
                elif existing_payment.status in ['pending', 'processing']:
                    messages.info(request, 'A payment is already in progress for this ticket.')
                    return redirect('payments:payment_detail', pk=existing_payment.pk)
                else:
                    # If payment failed or was cancelled, we can create a new one
                    pass
        else:
            raise Http404("Invalid payment type")
        
        # Create payment record
        payment_data = {
            'user': request.user,
            'payment_type': payment_type,
            'amount': amount,
            'payment_method': payment_method,
        }
        payment_data[payment_type] = obj
        
        try:
            payment = Payment.objects.create(**payment_data)
        except IntegrityError:
            # Handle race condition where payment was created by another request
            existing_payment = Payment.objects.filter(**{payment_type: obj}).first()
            if existing_payment:
                messages.info(request, 'A payment already exists for this item.')
                return redirect('payments:payment_detail', pk=existing_payment.pk)
            else:
                messages.error(request, 'An error occurred while creating the payment. Please try again.')
                return self.get(request, *args, **kwargs)
        
        # Process payment based on method
        if payment_method == 'upi':
            return redirect('payments:upi_payment_submission', pk=payment.pk)
        elif payment_method == 'stripe':
            return self.process_stripe_payment(payment)
        elif payment_method == 'paypal':
            return self.process_paypal_payment(payment)
        else:
            messages.error(request, 'Invalid payment method.')
            return self.get(request, *args, **kwargs)
    
    def process_stripe_payment(self, payment):
        # Check if Stripe is properly configured
        if not settings.STRIPE_SECRET_KEY or settings.STRIPE_SECRET_KEY == '':
            # Demo mode - simulate successful payment
            payment.status = 'completed'
            payment.payment_method = 'stripe_demo'
            payment.completed_at = timezone.now()
            payment.save()
            
            # Update nomination status if this is a nomination payment
            if payment.payment_type == 'nomination' and hasattr(payment, 'nomination'):
                nomination = payment.nomination
                nomination.payment_status = 'paid'
                nomination.save()
            
            messages.success(self.request, 'Demo payment completed successfully! This is a test payment.')
            return redirect('payments:payment_success', pk=payment.pk)
        
        try:
            # Create Stripe payment intent
            intent = stripe.PaymentIntent.create(
                amount=int(payment.amount * 100),  # Convert to cents
                currency='inr',
                metadata={
                    'payment_id': payment.id,
                    'user_id': payment.user.id,
                }
            )
            
            # Create payment intent record
            PaymentIntent.objects.create(
                user=payment.user,
                payment_type=payment.payment_type,
                amount=payment.amount,
                stripe_payment_intent_id=intent.id,
                **{payment.payment_type: getattr(payment, payment.payment_type)}
            )
            
            return redirect('payments:process_payment', pk=payment.pk)
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error: {e}")
            messages.error(self.request, 'Payment processing error. Please try again.')
            return redirect('payments:payment_detail', pk=payment.pk)
    
    def process_paypal_payment(self, payment):
        # PayPal integration would go here
        messages.info(self.request, 'PayPal integration coming soon.')
        return redirect('payments:payment_detail', pk=payment.pk)


class UPIPaymentSubmissionView(LoginRequiredMixin, TemplateView):
    """Enhanced view for UPI payment submission with smart features"""
    template_name = 'payments/upi_payment_submission.html'
    
    def get_object(self):
        payment_id = self.kwargs.get('pk')
        payment = get_object_or_404(Payment, pk=payment_id)
        if payment.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to view this payment.")
        return payment
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = self.get_object()
        
        # Check if payment is already submitted
        if payment.upi_transaction_id and payment.payment_screenshot and payment.status != 'pending':
            messages.info(self.request, 'UPI payment details have already been submitted.')
            return redirect('payments:payment_detail', pk=payment.pk)
        
        # Initialize form with payment instance
        form = UPIPaymentForm(payment=payment, request=self.request)
        
        # Add smart features context
        context.update({
            'payment': payment,
            'form': form,
            'category_name': payment.get_category_name(),
            'can_edit': payment.can_be_edited_by_user(),
            'deadline_status': payment.get_deadline_status(),
            'deadline_approaching': payment.is_deadline_approaching(),
            'deadline_passed': payment.is_deadline_passed(),
            'edit_count': payment.edit_count,
            'max_edits': 3,
        })
        
        return context
    
    def post(self, request, *args, **kwargs):
        payment = self.get_object()
        
        # Check if payment can be edited
        if not payment.can_be_edited_by_user():
            messages.error(request, 'This payment cannot be edited.')
            return redirect('payments:payment_detail', pk=payment.pk)
        
        # Use appropriate form based on whether this is initial submission or edit
        if payment.status == 'pending' and (payment.upi_transaction_id or payment.payment_screenshot):
            form = UPIPaymentEditForm(request.POST, request.FILES, instance=payment, payment=payment, request=request)
        else:
            form = UPIPaymentForm(request.POST, request.FILES, instance=payment, payment=payment, request=request)
        
        if form.is_valid():
            try:
                # Save the UPI payment details
                payment = form.save(commit=False)
                
                # Set status and track submission
                if payment.status != 'pending':
                    payment.status = 'pending'
                
                # Track submission attempt
                payment.submission_attempts += 1
                payment.created_by_ip = self.get_client_ip(request)
                payment.created_by_user_agent = request.META.get('HTTP_USER_AGENT', '')
                
                payment.save()
                
                # Log action
                PaymentAuditTrail.log_action(
                    payment=payment,
                    action='submitted' if payment.submission_attempts == 1 else 'edited',
                    performed_by=request.user,
                    ip_address=self.get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', ''),
                    notes=f'Payment details submitted (attempt {payment.submission_attempts})'
                )
                
                # Send confirmation email
                self.send_upi_payment_confirmation_email(payment)
                
                messages.success(
                    request, 
                    'UPI payment details submitted successfully! Your payment will be verified within 24-48 hours. Once approved, the correct amount will be displayed in your dashboard under the "My Payments" section.'
                )
                return redirect('payments:payment_detail', pk=payment.pk)
                
            except Exception as e:
                logger.error(f"Failed to save UPI payment: {e}")
                messages.error(request, 'Failed to submit payment details. Please try again.')
        else:
            messages.error(request, 'Please correct the errors below.')
        
        context = self.get_context_data(**kwargs)
        context['form'] = form
        return self.render_to_response(context)
    
    def get_client_ip(self, request):
        """Get client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def send_upi_payment_confirmation_email(self, payment):
        """Send confirmation email for UPI payment submission"""
        try:
            from django.core.mail import EmailMessage
            from django.template.loader import render_to_string
            
            context = {
                'payment': payment,
                'user': payment.user,
                'category_name': payment.get_category_name(),
                'deadline': payment.payment_deadline,
            }
            
            html_content = render_to_string('authentication/email/upi_payment_confirmation.html', context)
            text_content = render_to_string('authentication/email/upi_payment_confirmation.txt', context)
            
            email = EmailMessage(
                subject=f'UPI Payment Submitted - {payment.transaction_id}',
                body=html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[payment.user.email]
            )
            email.content_subtype = "html"
            email.send()
            
            logger.info(f"UPI payment confirmation email sent for payment {payment.id}")
            
        except Exception as e:
            logger.error(f"Failed to send UPI payment confirmation email: {e}")


class PaymentEditView(LoginRequiredMixin, TemplateView):
    """View for editing pending UPI payments"""
    template_name = 'payments/payment_edit.html'
    
    def get_object(self):
        payment_id = self.kwargs.get('pk')
        payment = get_object_or_404(Payment, pk=payment_id)
        if payment.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to edit this payment.")
        return payment
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = self.get_object()
        
        # Check if payment can be edited
        if not payment.can_be_edited_by_user():
            messages.error(self.request, 'This payment cannot be edited.')
            return redirect('payments:payment_detail', pk=payment.pk)
        
        form = UPIPaymentEditForm(instance=payment, payment=payment, request=self.request)
        
        context.update({
            'payment': payment,
            'form': form,
            'category_name': payment.get_category_name(),
            'edit_count': payment.edit_count,
            'max_edits': 3,
            'remaining_edits': 3 - payment.edit_count,
        })
        
        return context
    
    def post(self, request, *args, **kwargs):
        payment = self.get_object()
        
        # Check if payment can be edited
        if not payment.can_be_edited_by_user():
            messages.error(request, 'This payment cannot be edited.')
            return redirect('payments:payment_detail', pk=payment.pk)
        
        form = UPIPaymentEditForm(request.POST, request.FILES, instance=payment, payment=payment, request=request)
        
        if form.is_valid():
            try:
                # Save the updated payment details
                payment = form.save(commit=False)
                payment.last_edited_by = request.user
                payment.save()
                
                # Log edit action
                PaymentAuditTrail.log_action(
                    payment=payment,
                    action='edited',
                    performed_by=request.user,
                    ip_address=self.get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', ''),
                    notes=f'Payment edited (edit #{payment.edit_count})'
                )
                
                messages.success(request, 'Payment details updated successfully! The correct amount is now displayed in your dashboard under the "My Payments" section.')
                return redirect('payments:payment_detail', pk=payment.pk)
                
            except Exception as e:
                logger.error(f"Failed to update payment: {e}")
                messages.error(request, 'Failed to update payment details. Please try again.')
        else:
            messages.error(request, 'Please correct the errors below.')
        
        context = self.get_context_data(**kwargs)
        context['form'] = form
        return self.render_to_response(context)
    
    def get_client_ip(self, request):
        """Get client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class PaymentReceiptView(LoginRequiredMixin, DetailView):
    """View for generating and displaying payment receipts"""
    model = Payment
    template_name = 'payments/payment_receipt.html'
    context_object_name = 'payment'
    
    def get_object(self):
        obj = super().get_object()
        if obj.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to view this receipt.")
        return obj
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = self.get_object()
        
        # Get or create receipt
        receipt, created = PaymentReceipt.objects.get_or_create(
            payment=payment,
            defaults={'generated_by': self.request.user}
        )
        
        if created:
            # Generate receipt PDF
            try:
                from authentication.pdf_utils import generate_payment_receipt_pdf
                receipt_data = receipt.get_receipt_data()
                pdf_content = generate_payment_receipt_pdf(receipt_data)
                
                # Save PDF to receipt
                import os
                from django.core.files.base import ContentFile
                filename = f"receipt_{receipt.receipt_number}.pdf"
                receipt.receipt_pdf.save(filename, ContentFile(pdf_content), save=True)
                
                # Log receipt generation
                PaymentAuditTrail.log_action(
                    payment=payment,
                    action='receipt_generated',
                    performed_by=self.request.user,
                    notes=f'Receipt {receipt.receipt_number} generated'
                )
                
            except Exception as e:
                logger.error(f"Failed to generate receipt PDF: {e}")
                messages.warning(self.request, 'Receipt generated but PDF creation failed.')
        
        context['receipt'] = receipt
        return context


class PaymentReceiptDownloadView(LoginRequiredMixin, DetailView):
    """Download payment receipt as PDF"""
    model = Payment
    
    def get_object(self):
        obj = super().get_object()
        if obj.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to download this receipt.")
        return obj
    
    def get(self, request, *args, **kwargs):
        payment = self.get_object()
        
        try:
            # Get or create receipt
            receipt, created = PaymentReceipt.objects.get_or_create(
                payment=payment,
                defaults={'generated_by': request.user}
            )
            
            # Generate PDF if not exists
            if not receipt.receipt_pdf:
                from authentication.pdf_utils import generate_payment_receipt_pdf
                receipt_data = receipt.get_receipt_data()
                pdf_content = generate_payment_receipt_pdf(receipt_data)
                
                import os
                from django.core.files.base import ContentFile
                filename = f"receipt_{receipt.receipt_number}.pdf"
                receipt.receipt_pdf.save(filename, ContentFile(pdf_content), save=True)
            
            # Return PDF file
            response = HttpResponse(receipt.receipt_pdf.read(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="receipt_{receipt.receipt_number}.pdf"'
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to download receipt: {e}")
            messages.error(request, 'Failed to download receipt. Please try again.')
            return redirect('payments:payment_receipt', pk=payment.pk)


class ProcessPaymentView(LoginRequiredMixin, DetailView):
    model = Payment
    template_name = 'payments/process_payment.html'
    context_object_name = 'payment'
    
    def get_object(self):
        obj = super().get_object()
        if obj.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to view this payment.")
        return obj


class PaymentDetailView(LoginRequiredMixin, DetailView):
    model = Payment
    template_name = 'payments/payment_detail.html'
    context_object_name = 'payment'
    
    def get_object(self):
        obj = super().get_object()
        if obj.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to view this payment.")
        return obj
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = self.get_object()
        
        # Handle payment cancellation
        if self.request.GET.get('cancel') == 'true' and payment.status == 'pending':
            try:
                payment.status = 'cancelled'
                payment.save()
                
                # Log cancellation
                PaymentAuditTrail.log_action(
                    payment=payment,
                    action='cancelled',
                    performed_by=self.request.user,
                    ip_address=self.get_client_ip(self.request),
                    user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
                    notes='Payment cancelled by user'
                )
                
                messages.success(self.request, 'Payment has been cancelled successfully.')
                return redirect('payments:payment_detail', pk=payment.pk)
                
            except Exception as e:
                logger.error(f"Failed to cancel payment {payment.id}: {e}")
                messages.error(self.request, 'Failed to cancel payment. Please try again.')
        
        # Get related invoice if exists
        if hasattr(payment, 'invoice'):
            context['invoice'] = payment.invoice
        
        # Get refunds if any
        context['refunds'] = payment.refunds.all()
        
        # Get nomination details if this is a nomination payment
        if payment.payment_type == 'nomination' and payment.nomination:
            nomination = payment.nomination
            context['nomination'] = nomination
            context['nomination_documents'] = nomination.documents.all()
            context['jury_scores'] = nomination.jury_scores.all()
            context['can_edit'] = nomination.can_be_edited()
            
            # Get timeline data
            context['timeline'] = self.get_nomination_timeline(nomination)
        
        # Add payment-specific context
        context['can_cancel'] = payment.status == 'pending'
        context['can_continue'] = payment.status == 'pending'
        context['show_receipt'] = payment.status in ['completed', 'approved']
        
        return context
    
    def get_client_ip(self, request):
        """Get client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def get_nomination_timeline(self, nomination):
        """Generate timeline data for nomination progress"""
        timeline = []
        
        # Submission
        timeline.append({
            'date': nomination.submitted_at,
            'title': 'Nomination Submitted',
            'description': 'Your nomination has been successfully submitted',
            'icon': 'fas fa-file-alt',
            'status': 'completed'
        })
        
        # Payment
        if nomination.get_actual_payment_status() == 'paid':
            timeline.append({
                'date': nomination.payment.completed_at if nomination.payment and nomination.payment.completed_at else nomination.submitted_at,
                'title': 'Payment Completed',
                'description': 'Nomination fee has been paid successfully',
                'icon': 'fas fa-credit-card',
                'status': 'completed'
            })
        
        # Judge Assignment
        if nomination.assigned_judge:
            timeline.append({
                'date': nomination.submitted_at,  # Approximate date
                'title': 'Judge Assigned',
                'description': f'Judge {nomination.assigned_judge.get_full_name()} assigned for review',
                'icon': 'fas fa-user-tie',
                'status': 'completed'
            })
        
        # Review
        if nomination.status in ['approved', 'rejected', 'winner']:
            timeline.append({
                'date': nomination.reviewed_at if nomination.reviewed_at else nomination.submitted_at,
                'title': f'Nomination {nomination.get_status_display()}',
                'description': f'Your nomination has been {nomination.status}',
                'icon': 'fas fa-check-circle' if nomination.status == 'approved' else 'fas fa-times-circle',
                'status': 'completed'
            })
        
        # Certificate (if applicable)
        if nomination.status == 'winner':
            timeline.append({
                'date': nomination.reviewed_at if nomination.reviewed_at else nomination.submitted_at,
                'title': 'Certificate Generated',
                'description': 'Your winner certificate is ready for download',
                'icon': 'fas fa-certificate',
                'status': 'completed'
            })
        
        return timeline


class NominationPDFDownloadView(LoginRequiredMixin, DetailView):
    """Download nomination as PDF"""
    model = Payment
    template_name = 'payments/payment_detail.html'  # Not used for PDF
    
    def get_object(self):
        obj = super().get_object()
        if obj.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to view this payment.")
        return obj
    
    def get(self, request, *args, **kwargs):
        payment = self.get_object()
        
        if payment.payment_type != 'nomination' or not payment.nomination:
            messages.error(request, 'No nomination found for this payment.')
            return redirect('payments:payment_detail', pk=payment.pk)
        
        nomination = payment.nomination
        receipt_number = f'NOM-{nomination.id:06d}'
        
        try:
            # Import PDF generation function
            from authentication.pdf_utils import generate_nomination_receipt_pdf
            
            # Generate PDF
            pdf_content = generate_nomination_receipt_pdf(nomination)
            
            # Create response with clean filename
            nominee_name = getattr(nomination, 'nominee_full_name', nomination.nominee.get_full_name()) or nomination.nominee.get_full_name()
            clean_name = "".join(c for c in nominee_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
            filename = f"Nomination_{receipt_number}_{clean_name}.pdf"
            
            response = HttpResponse(pdf_content, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            
            return response
            
        except Exception as e:
            messages.error(request, f'Failed to generate PDF: {str(e)}')
            return redirect('payments:payment_detail', pk=payment.pk)


class DocumentUploadView(LoginRequiredMixin, TemplateView):
    """Upload supporting documents for nomination"""
    template_name = 'payments/document_upload.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment_id = self.kwargs.get('pk')
        
        try:
            payment = Payment.objects.get(pk=payment_id, user=self.request.user)
            if payment.payment_type == 'nomination' and payment.nomination:
                context['payment'] = payment
                context['nomination'] = payment.nomination
                context['existing_documents'] = payment.nomination.documents.all()
            else:
                messages.error(self.request, 'No nomination found for this payment.')
                return redirect('payments:payment_detail', pk=payment_id)
        except Payment.DoesNotExist:
            messages.error(self.request, 'Payment not found.')
            return redirect('payments:my_payments')
        
        return context
    
    def post(self, request, *args, **kwargs):
        payment_id = self.kwargs.get('pk')
        
        try:
            payment = Payment.objects.get(pk=payment_id, user=request.user)
            nomination = payment.nomination
            
            if not nomination:
                messages.error(request, 'No nomination found for this payment.')
                return redirect('payments:payment_detail', pk=payment_id)
            
            # Handle file upload
            uploaded_file = request.FILES.get('document')
            if not uploaded_file:
                messages.error(request, 'Please select a file to upload.')
                return self.get(request, *args, **kwargs)
            
            # Validate file size (5MB limit)
            if uploaded_file.size > 5 * 1024 * 1024:
                messages.error(request, 'File size must be less than 5MB.')
                return self.get(request, *args, **kwargs)
            
            # Validate file type
            allowed_types = ['.pdf', '.doc', '.docx', '.jpg', '.jpeg', '.png']
            file_extension = os.path.splitext(uploaded_file.name)[1].lower()
            if file_extension not in allowed_types:
                messages.error(request, f'File type not allowed. Allowed types: {", ".join(allowed_types)}')
                return self.get(request, *args, **kwargs)
            
            # Create document record
            from nominations.models import NominationDocument
            document = NominationDocument.objects.create(
                nomination=nomination,
                file=uploaded_file,
                original_name=uploaded_file.name,
                file_size=uploaded_file.size
            )
            
            messages.success(request, f'Document "{uploaded_file.name}" uploaded successfully.')
            return redirect('payments:payment_detail', pk=payment_id)
            
        except Payment.DoesNotExist:
            messages.error(request, 'Payment not found.')
            return redirect('payments:my_payments')
        except Exception as e:
            messages.error(request, f'Failed to upload document: {str(e)}')
            return self.get(request, *args, **kwargs)


class ContactSupportView(LoginRequiredMixin, TemplateView):
    """Enhanced contact support form with file uploads and comprehensive features"""
    template_name = 'payments/contact_support.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment_id = self.kwargs.get('pk')
        
        try:
            payment = Payment.objects.get(pk=payment_id, user=self.request.user)
            context['payment'] = payment
            if payment.payment_type == 'nomination' and payment.nomination:
                context['nomination'] = payment.nomination
            
            # Initialize form with user and payment context
            from .forms import SupportTicketForm
            context['form'] = SupportTicketForm(user=self.request.user, payment=payment)
            
            # Get user's previous support tickets
            from authentication.models import SupportTicket
            context['previous_tickets'] = SupportTicket.objects.filter(
                user=self.request.user
            ).order_by('-created_at')[:5]
            
        except Payment.DoesNotExist:
            messages.error(self.request, 'Payment not found.')
            return redirect('payments:my_payments')
        
        return context
    
    def post(self, request, *args, **kwargs):
        payment_id = self.kwargs.get('pk')
        
        try:
            payment = Payment.objects.get(pk=payment_id, user=request.user)
            
            # Initialize form with data and files
            from .forms import SupportTicketForm
            form = SupportTicketForm(
                request.POST, 
                request.FILES, 
                user=request.user, 
                payment=payment
            )
            
            if form.is_valid():
                try:
                    # Create support ticket
                    from authentication.models import SupportTicket, SupportTicketAttachment
                    
                    # Get client IP and user agent
                    ip_address = self.get_client_ip(request)
                    user_agent = request.META.get('HTTP_USER_AGENT', '')
                    
                    # Create the ticket
                    ticket = form.save(commit=False)
                    ticket.user = request.user
                    ticket.payment = payment
                    ticket.full_name = request.user.get_full_name()
                    ticket.email = request.user.email
                    ticket.ip_address = ip_address
                    ticket.user_agent = user_agent
                    
                    # Set nomination if available
                    if payment.payment_type == 'nomination' and payment.nomination:
                        ticket.nomination = payment.nomination
                    
                    ticket.save()
                    
                    logger.info(f"Support ticket created: {ticket.ticket_id} by user {request.user.username}")
                except Exception as e:
                    logger.error(f"Failed to create support ticket: {e}")
                    messages.error(request, f'Failed to create support ticket: {str(e)}')
                    context = self.get_context_data(**kwargs)
                    context['form'] = form
                    return self.render_to_response(context)
                
                # Handle file attachments
                evidence_files = []
                for i in range(1, 6):
                    field_name = f'evidence_file_{i}'
                    if field_name in request.FILES:
                        evidence_files.append(request.FILES[field_name])
                
                for file in evidence_files:
                    if file.size <= 5 * 1024 * 1024:  # 5MB limit per file
                        import os
                        file_extension = os.path.splitext(file.name)[1][1:].lower()
                        
                        attachment = SupportTicketAttachment.objects.create(
                            ticket=ticket,
                            file=file,
                            original_filename=file.name,
                            file_size=file.size,
                            file_type=file_extension
                        )
                
                # Send email notifications
                try:
                    self.send_support_notifications(ticket, payment)
                    logger.info(f"Support notification email sent for ticket {ticket.ticket_id}")
                except Exception as e:
                    logger.error(f"Failed to send support notification email: {e}")
                    # Don't fail the entire request if email fails
                
                # Send auto-reply to user
                try:
                    self.send_auto_reply(ticket)
                    logger.info(f"Auto-reply email sent for ticket {ticket.ticket_id}")
                except Exception as e:
                    logger.error(f"Failed to send auto-reply email: {e}")
                    # Don't fail the entire request if email fails
                
                messages.success(
                    request, 
                    f'Support ticket {ticket.ticket_id} submitted successfully! '
                    'We will respond within the timeframe based on your priority level.'
                )
                logger.info(f"Support ticket {ticket.ticket_id} submitted successfully by user {request.user.username}")
                return redirect('payments:payment_detail', pk=payment_id)
            else:
                # Form validation failed
                logger.warning(f"Support ticket form validation failed for user {request.user.username}: {form.errors}")
                context = self.get_context_data(**kwargs)
                context['form'] = form
                return self.render_to_response(context)
            
        except Payment.DoesNotExist:
            messages.error(request, 'Payment not found.')
            return redirect('payments:my_payments')
        except Exception as e:
            logger.error(f"Failed to submit support request: {e}")
            messages.error(request, f'Failed to submit support request: {str(e)}')
            return self.get(request, *args, **kwargs)
    
    def get_client_ip(self, request):
        """Get client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def send_support_notifications(self, ticket, payment):
        """Send email notifications to support team."""
        try:
            from authentication.utils import send_email_with_template
            from django.core.mail import EmailMessage
            from django.template.loader import render_to_string
            
            # Prepare email context
            context = {
                'ticket': ticket,
                'payment': payment,
                'user': ticket.user,
                'attachments': ticket.attachments.all(),
                'server_time': timezone.now(),
            }
            
            # Email subject with priority indicator
            priority_emoji = {
                'urgent': '🚨',
                'high': '⚠️',
                'normal': '📧',
                'low': '📝'
            }
            subject = f"{priority_emoji.get(ticket.priority, '📧')} Support Ticket {ticket.ticket_id}: {ticket.subject}"
            
            # Render email template
            html_content = render_to_string('authentication/email/support_ticket_notification.html', context)
            text_content = render_to_string('authentication/email/support_ticket_notification.txt', context)
            
            # Create email message
            email = EmailMessage(
                subject=subject,
                body=html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=['awards@cscindia.org.in'],
                reply_to=[ticket.email]
            )
            email.content_subtype = "html"
            
            # Attach files
            for attachment in ticket.attachments.all():
                email.attach_file(attachment.file.path)
            
            email.send()
            
        except Exception as e:
            logger.error(f"Failed to send support notification email: {e}")
    
    def send_auto_reply(self, ticket):
        """Send auto-reply email to user."""
        try:
            from django.core.mail import EmailMessage
            from django.template.loader import render_to_string
            
            context = {
                'ticket': ticket,
                'user': ticket.user,
                'response_time': {
                    'urgent': '1-2 hours',
                    'high': '2-6 hours', 
                    'normal': '12-24 hours',
                    'low': '24-48 hours'
                }
            }
            
            html_content = render_to_string('authentication/email/support_auto_reply.html', context)
            text_content = render_to_string('authentication/email/support_auto_reply.txt', context)
            
            email = EmailMessage(
                subject=f"Support Ticket {ticket.ticket_id} Received - CSC India Awards",
                body=html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[ticket.email]
            )
            email.content_subtype = "html"
            email.send()
            
        except Exception as e:
            logger.error(f"Failed to send auto-reply email: {e}")


class MySupportTicketsView(LoginRequiredMixin, ListView):
    """View for users to see their support ticket history."""
    template_name = 'payments/my_support_tickets.html'
    context_object_name = 'tickets'
    paginate_by = 10
    
    def get_queryset(self):
        from authentication.models import SupportTicket
        return SupportTicket.objects.filter(user=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_tickets'] = self.get_queryset().count()
        context['open_tickets'] = self.get_queryset().filter(status__in=['new', 'open', 'in_progress']).count()
        context['resolved_tickets'] = self.get_queryset().filter(status='resolved').count()
        return context


class SupportTicketDetailView(LoginRequiredMixin, DetailView):
    """View for users to see details of their support ticket."""
    template_name = 'payments/support_ticket_detail.html'
    context_object_name = 'ticket'
    
    def get_queryset(self):
        from authentication.models import SupportTicket
        # Allow admin users to view any ticket, regular users only their own
        if self.request.user.is_staff:
            return SupportTicket.objects.all()
        return SupportTicket.objects.filter(user=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['attachments'] = self.object.attachments.all()
        # Show all responses to admin users, only non-internal to regular users
        if self.request.user.is_staff:
            context['responses'] = self.object.responses.all()
        else:
            context['responses'] = self.object.responses.filter(is_internal=False)
        context['is_admin_view'] = self.request.user.is_staff
        return context


class SupportTicketPDFView(LoginRequiredMixin, DetailView):
    """Generate PDF of support ticket for download."""
    template_name = 'payments/support_ticket_pdf.html'
    
    def get_queryset(self):
        from authentication.models import SupportTicket
        # Allow admin users to view any ticket, regular users only their own
        if self.request.user.is_staff:
            return SupportTicket.objects.all()
        return SupportTicket.objects.filter(user=self.request.user)
    
    def get(self, request, *args, **kwargs):
        ticket = self.get_object()
        
        try:
            from authentication.pdf_utils import generate_support_ticket_pdf
            pdf_content = generate_support_ticket_pdf(ticket)
            
            response = HttpResponse(pdf_content, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="support_ticket_{ticket.ticket_id}.pdf"'
            return response
            
        except Exception as e:
            logger.error(f"Failed to generate support ticket PDF: {e}")
            messages.error(request, 'Failed to generate PDF. Please try again.')
            return redirect('payments:support_ticket_detail', pk=ticket.pk)


class PaymentSuccessView(LoginRequiredMixin, DetailView):
    model = Payment
    template_name = 'payments/payment_success.html'
    context_object_name = 'payment'
    
    def get_object(self):
        obj = super().get_object()
        if obj.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to view this payment.")
        return obj


class PaymentFailureView(LoginRequiredMixin, DetailView):
    model = Payment
    template_name = 'payments/payment_failure.html'
    context_object_name = 'payment'
    
    def get_object(self):
        obj = super().get_object()
        if obj.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to view this payment.")
        return obj


@method_decorator(csrf_exempt, name='dispatch')
class StripeWebhookView(TemplateView):
    def post(self, request, *args, **kwargs):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
        endpoint_secret = settings.STRIPE_WEBHOOK_SECRET if hasattr(settings, 'STRIPE_WEBHOOK_SECRET') else None
        
        try:
            if endpoint_secret:
                event = stripe.Webhook.construct_event(
                    payload, sig_header, endpoint_secret
                )
            else:
                event = json.loads(payload)
            
            # Handle the event
            if event['type'] == 'payment_intent.succeeded':
                payment_intent = event['data']['object']
                self.handle_payment_success(payment_intent)
            elif event['type'] == 'payment_intent.payment_failed':
                payment_intent = event['data']['object']
                self.handle_payment_failure(payment_intent)
            
            return HttpResponse(status=200)
            
        except ValueError:
            logger.error("Invalid payload")
            return HttpResponse(status=400)
        except stripe.error.SignatureVerificationError:
            logger.error("Invalid signature")
            return HttpResponse(status=400)
        except Exception as e:
            logger.error(f"Webhook error: {e}")
            return HttpResponse(status=500)
    
    def handle_payment_success(self, payment_intent):
        try:
            payment_id = payment_intent['metadata'].get('payment_id')
            if payment_id:
                payment = Payment.objects.get(id=payment_id)
                payment.mark_completed()
                logger.info(f"Payment {payment_id} marked as completed")
                
                # Auto-assign judges if this is a nomination payment
                if payment.payment_type == 'nomination' and payment.nomination:
                    from nominations.services import auto_assign_judges_to_nomination
                    success = auto_assign_judges_to_nomination(payment.nomination)
                    if success:
                        logger.info(f"Auto-assigned judges to nomination {payment.nomination.id}")
                    else:
                        logger.warning(f"Failed to auto-assign judges to nomination {payment.nomination.id}")
                
                # Send payment confirmation email
                self.send_payment_confirmation_email(payment)
                
        except Payment.DoesNotExist:
            logger.error(f"Payment not found: {payment_id}")
    
    def send_payment_confirmation_email(self, payment):
        """Send payment confirmation email with invoice attachment."""
        try:
            # Prepare payment data
            payment_data = {
                'amount': f"₹{payment.amount:.2f}",
                'payment_method': payment.get_payment_method_display(),
                'transaction_id': payment.transaction_id or f"PAY-{payment.id}",
                'service_name': 'Awards Ceremony',
            }
            
            # Generate invoice PDF
            invoice_data = {
                'invoice_number': f"INV-{payment.id:06d}",
                'customer_name': payment.user.get_full_name() or payment.user.username,
                'customer_email': payment.user.email,
                'amount': payment.amount,
                'description': payment.description or f"Payment for {payment.get_payment_type_display()}",
                'due_date': payment.created_at.strftime('%Y-%m-%d'),
            }
            
            invoice_pdf = generate_invoice_pdf(invoice_data)
            
            # Send payment confirmation email
            send_payment_confirmation(
                user_email=payment.user.email,
                payment_data=payment_data,
                invoice_pdf=invoice_pdf
            )
            
            logger.info(f"Payment confirmation email sent for payment {payment.id}")
            
        except Exception as e:
            logger.error(f"Failed to send payment confirmation email for payment {payment.id}: {str(e)}")
    
    def handle_payment_failure(self, payment_intent):
        try:
            payment_id = payment_intent['metadata'].get('payment_id')
            if payment_id:
                payment = Payment.objects.get(id=payment_id)
                payment.mark_failed("Payment failed via Stripe webhook")
                logger.info(f"Payment {payment_id} marked as failed")
        except Payment.DoesNotExist:
            logger.error(f"Payment not found: {payment_id}")


@method_decorator(csrf_exempt, name='dispatch')
class PayPalWebhookView(TemplateView):
    def post(self, request, *args, **kwargs):
        # PayPal webhook handling would go here
        return HttpResponse(status=200)


class MyPaymentsView(LoginRequiredMixin, ListView):
    model = Payment
    template_name = 'payments/my_payments.html'
    context_object_name = 'payments'
    paginate_by = 10
    
    def dispatch(self, request, *args, **kwargs):
        # Redirect admin users away from my payments
        if request.user.is_superuser or (hasattr(request.user, 'profile') and request.user.profile.is_admin):
            messages.warning(request, 'My Payments is not available for admin accounts.')
            return redirect('authentication:dashboard')
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        return Payment.objects.filter(
            user=self.request.user
        ).order_by('-created_at')


class InvoiceDetailView(LoginRequiredMixin, DetailView):
    model = Invoice
    template_name = 'payments/invoice_detail.html'
    context_object_name = 'invoice'
    
    def get_object(self):
        obj = super().get_object()
        if obj.payment.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to view this invoice.")
        return obj


class InvoiceDownloadView(LoginRequiredMixin, DetailView):
    model = Invoice
    
    def get_object(self):
        obj = super().get_object()
        if obj.payment.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to download this invoice.")
        return obj
    
    def get(self, request, *args, **kwargs):
        invoice = self.get_object()
        
        # Generate PDF invoice (implementation would go here)
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="invoice_{invoice.invoice_number}.pdf"'
        
        # For now, return a simple response
        response.write(f"Invoice {invoice.invoice_number} - PDF generation not implemented yet")
        
        return response


class RefundRequestView(LoginRequiredMixin, CreateView):
    model = Refund
    form_class = RefundRequestForm
    template_name = 'payments/refund_request.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment_id = self.kwargs.get('pk')
        payment = get_object_or_404(Payment, pk=payment_id)
        
        # Check permissions
        if payment.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to request a refund for this payment.")
        
        # Check if payment can be refunded
        if not payment.can_be_refunded():
            messages.error(self.request, 'This payment cannot be refunded.')
            return redirect('payments:payment_detail', pk=payment_id)
        
        context['payment'] = payment
        return context
    
    def form_valid(self, form):
        payment_id = self.kwargs.get('pk')
        payment = get_object_or_404(Payment, pk=payment_id)
        
        form.instance.payment = payment
        form.instance.amount = payment.amount  # Full refund by default
        form.instance.requested_by = self.request.user
        
        response = super().form_valid(form)
        
        messages.success(self.request, 'Refund request submitted successfully.')
        return response
    
    def get_success_url(self):
        return reverse('payments:payment_detail', kwargs={'pk': self.kwargs.get('pk')})


class RefundListView(UserPassesTestMixin, ListView):
    model = Refund
    template_name = 'payments/refund_list.html'
    context_object_name = 'refunds'
    paginate_by = 20
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_queryset(self):
        return Refund.objects.all().order_by('-requested_at')


class RefundDetailView(UserPassesTestMixin, DetailView):
    model = Refund
    template_name = 'payments/refund_detail.html'
    context_object_name = 'refund'
    
    def test_func(self):
        return self.request.user.is_staff


class PaymentAnalyticsView(UserPassesTestMixin, TemplateView):
    template_name = 'payments/analytics.html'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Date ranges
        now = timezone.now()
        last_30_days = now - timedelta(days=30)
        last_7_days = now - timedelta(days=7)
        
        # Payment statistics
        stats = {
            'total_payments': Payment.objects.count(),
            'completed_payments': Payment.objects.filter(status='completed').count(),
            'pending_payments': Payment.objects.filter(status='pending').count(),
            'failed_payments': Payment.objects.filter(status='failed').count(),
            'total_revenue': Payment.objects.filter(
                status='completed'
            ).aggregate(Sum('amount'))['amount__sum'] or 0,
            'revenue_last_30_days': Payment.objects.filter(
                status='completed',
                completed_at__gte=last_30_days
            ).aggregate(Sum('amount'))['amount__sum'] or 0,
            'revenue_last_7_days': Payment.objects.filter(
                status='completed',
                completed_at__gte=last_7_days
            ).aggregate(Sum('amount'))['amount__sum'] or 0,
        }
        
        # UPI Payment statistics
        upi_stats = {
            'total_upi_payments': Payment.objects.filter(payment_method='upi').count(),
            'pending_upi_payments': Payment.objects.filter(payment_method='upi', status='pending').count(),
            'approved_upi_payments': Payment.objects.filter(payment_method='upi', status='approved').count(),
            'rejected_upi_payments': Payment.objects.filter(payment_method='upi', status='rejected').count(),
            'upi_revenue': Payment.objects.filter(
                payment_method='upi',
                status__in=['completed', 'approved']
            ).aggregate(Sum('amount'))['amount__sum'] or 0,
        }
        
        # Payment methods breakdown
        payment_methods = dict(
            Payment.objects.values('payment_method').annotate(
                count=Count('id')
            ).values_list('payment_method', 'count')
        )
        
        # Payment types breakdown
        payment_types = dict(
            Payment.objects.values('payment_type').annotate(
                count=Count('id')
            ).values_list('payment_type', 'count')
        )
        
        # Category-wise UPI payments
        category_payments = {}
        if Payment.objects.filter(payment_method='upi').exists():
            category_payments = dict(
                Payment.objects.filter(
                    payment_method='upi',
                    nomination__isnull=False
                ).values('nomination__category__name').annotate(
                    count=Count('id'),
                    total_amount=Sum('amount')
                ).values_list('nomination__category__name', 'count', 'total_amount')
            )
        
        # Recent payments
        recent_payments = Payment.objects.order_by('-created_at')[:10]
        
        # Recent UPI payments
        recent_upi_payments = Payment.objects.filter(
            payment_method='upi'
        ).order_by('-created_at')[:10]
        
        context.update({
            'stats': stats,
            'upi_stats': upi_stats,
            'payment_methods': payment_methods,
            'payment_types': payment_types,
            'category_payments': category_payments,
            'recent_payments': recent_payments,
            'recent_upi_payments': recent_upi_payments,
        })
        
        return context


class UPIPaymentManagementView(UserPassesTestMixin, ListView):
    """Admin view for managing UPI payments"""
    model = Payment
    template_name = 'payments/upi_payment_management.html'
    context_object_name = 'payments'
    paginate_by = 20
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_queryset(self):
        queryset = Payment.objects.filter(payment_method='upi').order_by('-created_at')
        
        # Apply filters
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        payment_type = self.request.GET.get('payment_type')
        if payment_type:
            queryset = queryset.filter(payment_type=payment_type)
        
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(transaction_id__icontains=search) |
                Q(upi_transaction_id__icontains=search) |
                Q(user__username__icontains=search) |
                Q(user__first_name__icontains=search) |
                Q(user__last_name__icontains=search) |
                Q(user__email__icontains=search)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add filter form
        from .forms import UPIPaymentFilterForm
        context['filter_form'] = UPIPaymentFilterForm(self.request.GET)
        
        # Add statistics
        context['pending_count'] = Payment.objects.filter(
            payment_method='upi', 
            status='pending'
        ).count()
        context['approved_count'] = Payment.objects.filter(
            payment_method='upi', 
            status='approved'
        ).count()
        context['rejected_count'] = Payment.objects.filter(
            payment_method='upi', 
            status='rejected'
        ).count()
        
        return context


class UPIPaymentDetailView(UserPassesTestMixin, DetailView):
    """Admin view for detailed UPI payment review"""
    model = Payment
    template_name = 'payments/upi_payment_detail.html'
    context_object_name = 'payment'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_queryset(self):
        return Payment.objects.filter(payment_method='upi')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = self.get_object()
        
        # Add nomination details if available
        if payment.payment_type == 'nomination' and payment.nomination:
            context['nomination'] = payment.nomination
            context['category'] = payment.nomination.category
        
        return context


class UPIPaymentActionView(UserPassesTestMixin, TemplateView):
    """Admin view for approving/rejecting UPI payments"""
    template_name = 'payments/upi_payment_action.html'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs) 
        payment_id = self.kwargs.get('pk')
        action = self.kwargs.get('action')
        
        payment = get_object_or_404(Payment, pk=payment_id, payment_method='upi')
        context['payment'] = payment
        context['action'] = action
        
        if payment.payment_type == 'nomination' and payment.nomination:
            context['nomination'] = payment.nomination
            context['category'] = payment.nomination.category
        
        return context
    
    def post(self, request, *args, **kwargs):
        payment_id = self.kwargs.get('pk')
        action = self.kwargs.get('action')
        notes = request.POST.get('notes', '').strip()
        
        payment = get_object_or_404(Payment, pk=payment_id, payment_method='upi')
        
        try:
            if action == 'approve':
                payment.mark_approved(admin_user=request.user, notes=notes)
                messages.success(request, f'Payment {payment.transaction_id} has been approved.')
                
                # Send approval email
                self.send_approval_email(payment)
                
            elif action == 'reject':
                payment.mark_rejected(admin_user=request.user, notes=notes)
                messages.warning(request, f'Payment {payment.transaction_id} has been rejected.')
                
                # Send rejection email
                self.send_rejection_email(payment, notes)
            
            else:
                messages.error(request, 'Invalid action.')
                return redirect('payments:upi_payment_detail', pk=payment_id)
            
            return redirect('payments:upi_payment_management')
            
        except Exception as e:
            logger.error(f"Failed to {action} payment {payment_id}: {e}")
            messages.error(request, f'Failed to {action} payment. Please try again.')
            return redirect('payments:upi_payment_detail', pk=payment_id)
    
    def send_approval_email(self, payment):
        """Send approval email to user"""
        try:
            from django.core.mail import EmailMessage
            from django.template.loader import render_to_string
            
            context = {
                'payment': payment,
                'user': payment.user,
                'category_name': payment.get_category_name(),
            }
            
            html_content = render_to_string('authentication/email/upi_payment_approved.html', context)
            text_content = render_to_string('authentication/email/upi_payment_approved.txt', context)
            
            email = EmailMessage(
                subject=f'Payment Approved - {payment.transaction_id}',
                body=html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[payment.user.email]
            )
            email.content_subtype = "html"
            email.send()
            
            logger.info(f"UPI payment approval email sent for payment {payment.id}")
            
        except Exception as e:
            logger.error(f"Failed to send UPI payment approval email: {e}")
    
    def send_rejection_email(self, payment, notes):
        """Send rejection email to user"""
        try:
            from django.core.mail import EmailMessage
            from django.template.loader import render_to_string
            
            context = {
                'payment': payment,
                'user': payment.user,
                'category_name': payment.get_category_name(),
                'notes': notes,
            }
            
            html_content = render_to_string('authentication/email/upi_payment_rejected.html', context)
            text_content = render_to_string('authentication/email/upi_payment_rejected.txt', context)
            
            email = EmailMessage(
                subject=f'Payment Rejected - {payment.transaction_id}',
                body=html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[payment.user.email]
            )
            email.content_subtype = "html"
            email.send()
            
            logger.info(f"UPI payment rejection email sent for payment {payment.id}")
            
        except Exception as e:
            logger.error(f"Failed to send UPI payment rejection email: {e}")


class CheckTransactionIDView(LoginRequiredMixin, TemplateView):
    """AJAX view to check if UPI transaction ID already exists with enhanced duplicate detection"""
    
    def get(self, request, *args, **kwargs):
        transaction_id = request.GET.get('transaction_id', '').strip()
        
        if not transaction_id:
            return JsonResponse({
                'exists': False, 
                'error': 'Transaction ID is required',
                'status': 'error'
            })
        
        # Basic format validation
        import re
        if not re.match(r'^[A-Za-z0-9]{8,50}$', transaction_id):
            return JsonResponse({
                'exists': False,
                'error': 'Invalid transaction ID format. Should be 8-50 characters long and contain only letters and numbers.',
                'status': 'error'
            })
        
        # Check if transaction ID already exists
        existing_payment = Payment.objects.filter(upi_transaction_id=transaction_id).first()
        
        if existing_payment:
            # Log the duplicate attempt for security monitoring
            self.log_duplicate_attempt(request, transaction_id, existing_payment)
            
            # Send immediate email notification to user about duplicate attempt
            self.send_duplicate_notification_email(request.user, transaction_id, existing_payment)
            
            return JsonResponse({
                'exists': True,
                'transaction_id': transaction_id,
                'status': 'duplicate',
                'message': '🚫 Duplicate Transaction ID Detected',
                'details': {
                    'existing_payment_id': existing_payment.id,
                    'existing_user': existing_payment.user.get_full_name() or existing_payment.user.username,
                    'existing_status': existing_payment.get_status_display(),
                    'existing_date': existing_payment.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    'warning': 'To prevent fraudulent activities or accidental errors, the system strictly prohibits submission of duplicate transaction IDs. If a user attempts to use a Transaction ID that has already been submitted, the payment will be automatically rejected, and the user will receive an immediate email notification with guidance for corrective action.'
                }
            })
        
        return JsonResponse({
            'exists': False,
            'transaction_id': transaction_id,
            'status': 'available',
            'message': '✅ Transaction ID is available'
        })
    
    def log_duplicate_attempt(self, request, transaction_id, existing_payment):
        """Log duplicate transaction ID attempt for security monitoring"""
        try:
            from django.utils import timezone
            
            # Log to audit trail if this is for an existing payment
            if hasattr(request, 'payment') and request.payment:
                PaymentAuditTrail.log_action(
                    payment=request.payment,
                    action='duplicate_transaction_attempt',
                    performed_by=request.user,
                    ip_address=self.get_client_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', ''),
                    notes=f'Duplicate transaction ID attempt: {transaction_id} (existing payment: {existing_payment.id})'
                )
            
            # Log to system log
            logger.warning(
                f"Duplicate transaction ID attempt detected - "
                f"User: {request.user.username} ({request.user.email}), "
                f"IP: {self.get_client_ip(request)}, "
                f"Transaction ID: {transaction_id}, "
                f"Existing Payment: {existing_payment.id} by {existing_payment.user.username}"
            )
            
        except Exception as e:
            logger.error(f"Failed to log duplicate attempt: {e}")
    
    def send_duplicate_notification_email(self, user, transaction_id, existing_payment):
        """Send immediate email notification about duplicate transaction ID attempt"""
        try:
            from django.core.mail import EmailMessage
            from django.template.loader import render_to_string
            
            context = {
                'user': user,
                'transaction_id': transaction_id,
                'existing_payment': existing_payment,
                'attempt_time': timezone.now(),
                'ip_address': self.get_client_ip(self.request) if hasattr(self, 'request') else 'Unknown',
            }
            
            html_content = render_to_string('authentication/email/duplicate_transaction_notification.html', context)
            text_content = render_to_string('authentication/email/duplicate_transaction_notification.txt', context)
            
            email = EmailMessage(
                subject=f'Acknowledgment of Award Application – {existing_payment.get_category_name() or "Award Category"} - Duplicate Transaction ID Detected',
                body=html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[user.email]
            )
            email.content_subtype = "html"
            email.send()
            
            logger.info(f"Duplicate transaction notification email sent to {user.email} for transaction ID {transaction_id}")
            
        except Exception as e:
            logger.error(f"Failed to send duplicate transaction notification email: {e}")
    
    def get_client_ip(self, request):
        """Get client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class ExportPaymentsView(UserPassesTestMixin, ListView):
    model = Payment
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get(self, request, *args, **kwargs):
        # Get query parameters for filtering
        status = request.GET.get('status')
        payment_method = request.GET.get('payment_method')
        payment_type = request.GET.get('payment_type')
        format_type = request.GET.get('format', 'csv')
        
        # Build queryset
        queryset = Payment.objects.all().order_by('-created_at')
        
        if status:
            queryset = queryset.filter(status=status)
        if payment_method:
            queryset = queryset.filter(payment_method=payment_method)
        if payment_type:
            queryset = queryset.filter(payment_type=payment_type)
        
        if format_type == 'csv':
            return self.export_csv(queryset)
        elif format_type == 'json':
            return self.export_json(queryset)
        else:
            return JsonResponse({'error': 'Invalid format'}, status=400)
    
    def export_csv(self, queryset):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="payments.csv"'
        
        writer = csv.writer(response)
        writer.writerow([
            'Transaction ID', 'User', 'Payment Type', 'Amount', 'Currency',
            'Payment Method', 'Status', 'Created At', 'Completed At'
        ])
        
        for payment in queryset:
            writer.writerow([
                payment.transaction_id,
                payment.user.get_full_name() or payment.user.username,
                payment.get_payment_type_display(),
                payment.amount,
                payment.currency,
                payment.get_payment_method_display(),
                payment.get_status_display(),
                payment.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                payment.completed_at.strftime('%Y-%m-%d %H:%M:%S') if payment.completed_at else '',
            ])
        
        return response
    
    def export_json(self, queryset):
        data = []
        for payment in queryset:
            data.append({
                'transaction_id': payment.transaction_id,
                'user': payment.user.get_full_name() or payment.user.username,
                'payment_type': payment.payment_type,
                'amount': float(payment.amount),
                'currency': payment.currency,
                'payment_method': payment.payment_method,
                'status': payment.status,
                'created_at': payment.created_at.isoformat(),
                'completed_at': payment.completed_at.isoformat() if payment.completed_at else None,
            })
        
        response = JsonResponse(data, safe=False)
        response['Content-Disposition'] = 'attachment; filename="payments.json"'
        return response


@require_http_methods(["POST"])
@login_required
def add_admin_note(request, pk):
    """Add admin note to payment"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    try:
        payment = Payment.objects.get(pk=pk)
        note = request.POST.get('note', '').strip()
        
        if not note:
            return JsonResponse({'error': 'Note cannot be empty'}, status=400)
        
        payment.admin_notes = note
        payment.save()
        
        # Log the action
        PaymentAuditTrail.log_action(
            payment=payment,
            action='admin_notes_added',
            performed_by=request.user,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            notes=f'Admin note added: {note}'
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Admin note added successfully',
            'note': note,
            'timestamp': timezone.now().isoformat()
        })
        
    except Payment.DoesNotExist:
        return JsonResponse({'error': 'Payment not found'}, status=404)
    except Exception as e:
        logger.error(f"Failed to add admin note to payment {pk}: {e}")
        return JsonResponse({'error': 'Failed to add note'}, status=500)


def get_client_ip(request):
    """Get client IP address."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


class PaymentAuditTrailView(LoginRequiredMixin, DetailView):
    """View for displaying payment audit trail"""
    model = Payment
    template_name = 'payments/payment_audit_trail.html'
    context_object_name = 'payment'
    
    def get_object(self):
        obj = super().get_object()
        if obj.user != self.request.user and not self.request.user.is_staff:
            raise PermissionDenied("You don't have permission to view this audit trail.")
        return obj
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = self.get_object()
        
        # Get audit trail entries
        audit_trail = payment.audit_trail.all()
        
        context.update({
            'audit_trail': audit_trail,
            'audit_summary': self.get_audit_summary(payment),
        })
        
        return context
    
    def get_audit_summary(self, payment):
        """Get summary of audit trail"""
        audit_trail = payment.audit_trail.all()
        
        return {
            'total_actions': audit_trail.count(),
            'submissions': audit_trail.filter(action='submitted').count(),
            'edits': audit_trail.filter(action='edited').count(),
            'reminders': audit_trail.filter(action='reminder_sent').count(),
            'duplicate_attempts': audit_trail.filter(action='duplicate_transaction_attempt').count(),
            'first_action': audit_trail.last() if audit_trail.exists() else None,
            'last_action': audit_trail.first() if audit_trail.exists() else None,
        }


@require_http_methods(["POST"])
@csrf_exempt
def payment_reminder_view(request, pk):
    """Send payment deadline reminder"""
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Authentication required'})
    
    try:
        payment = get_object_or_404(Payment, pk=pk)
        
        # Check if user can send reminder
        if payment.user != request.user and not request.user.is_staff:
            return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        # Check if reminder already sent
        if payment.reminder_sent:
            return JsonResponse({'success': False, 'error': 'Reminder already sent'})
        
        # Send reminder email
        try:
            context = {
                'payment': payment,
                'user': payment.user,
                'deadline': payment.payment_deadline,
                'category_name': payment.get_category_name(),
            }
            
            html_content = render_to_string('authentication/email/payment_reminder.html', context)
            text_content = render_to_string('authentication/email/payment_reminder.txt', context)
            
            send_mail(
                subject=f'Payment Reminder - {payment.transaction_id}',
                message=text_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[payment.user.email],
                html_message=html_content,
                fail_silently=False,
            )
            
            # Update payment
            payment.reminder_sent = True
            payment.reminder_sent_at = timezone.now()
            payment.save()
            
            # Log reminder
            PaymentAuditTrail.log_action(
                payment=payment,
                action='reminder_sent',
                performed_by=request.user,
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                notes='Payment deadline reminder sent'
            )
            
            return JsonResponse({'success': True, 'message': 'Reminder sent successfully'})
            
        except Exception as e:
            logger.error(f"Failed to send payment reminder: {e}")
            return JsonResponse({'success': False, 'error': 'Failed to send reminder'})
            
    except Payment.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Payment not found'})


@require_http_methods(["GET"])
def file_preview_view(request, pk):
    """Preview uploaded payment screenshot"""
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Authentication required'})
    
    try:
        payment = get_object_or_404(Payment, pk=pk)
        
        # Check permissions
        if payment.user != request.user and not request.user.is_staff:
            return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        if not payment.payment_screenshot:
            return JsonResponse({'success': False, 'error': 'No screenshot available'})
        
        # Return file info for preview
        file_info = {
            'url': payment.payment_screenshot.url,
            'name': payment.payment_screenshot.name,
            'size': payment.payment_screenshot.size,
            'type': payment.payment_screenshot.content_type if hasattr(payment.payment_screenshot, 'content_type') else 'image/jpeg',
        }
        
        return JsonResponse({'success': True, 'file': file_info})
        
    except Payment.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Payment not found'})


class PaymentApprovalView(UserPassesTestMixin, ListView):
    """Comprehensive Payment Approval interface for administrators"""
    model = Payment
    template_name = 'payments/payment_approval.html'
    context_object_name = 'payments'
    paginate_by = 20
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_queryset(self):
        queryset = Payment.objects.all().order_by('-created_at')
        
        # Apply filters
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        payment_method = self.request.GET.get('payment_method')
        if payment_method:
            queryset = queryset.filter(payment_method=payment_method)
        
        payment_type = self.request.GET.get('payment_type')
        if payment_type:
            queryset = queryset.filter(payment_type=payment_type)
        
        date_from = self.request.GET.get('date_from')
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)
        
        date_to = self.request.GET.get('date_to')
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)
        
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(transaction_id__icontains=search) |
                Q(upi_transaction_id__icontains=search) |
                Q(user__username__icontains=search) |
                Q(user__first_name__icontains=search) |
                Q(user__last_name__icontains=search) |
                Q(user__email__icontains=search) |
                Q(admin_notes__icontains=search)
            )
        
        return queryset.select_related(
            'user', 'nomination', 'ticket_purchase', 'admin_decision_by'
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add filter form
        from .forms import PaymentApprovalFilterForm
        context['filter_form'] = PaymentApprovalFilterForm(self.request.GET)
        
        # Add comprehensive statistics
        context.update(self.get_approval_statistics())
        
        # Add recent activity
        context['recent_activity'] = self.get_recent_activity()
        
        # Add approval queue (pending payments)
        context['approval_queue'] = Payment.objects.filter(
            status='pending'
        ).order_by('created_at')[:10]
        
        return context
    
    def get_approval_statistics(self):
        """Get comprehensive payment approval statistics"""
        from django.db.models import Sum, Count
        from django.utils import timezone
        from datetime import timedelta
        
        now = timezone.now()
        last_7_days = now - timedelta(days=7)
        last_30_days = now - timedelta(days=30)
        
        # Overall statistics
        total_payments = Payment.objects.count()
        pending_payments = Payment.objects.filter(status='pending').count()
        approved_payments = Payment.objects.filter(status='approved').count()
        rejected_payments = Payment.objects.filter(status='rejected').count()
        completed_payments = Payment.objects.filter(status='completed').count()
        
        # Revenue statistics
        total_revenue = Payment.objects.filter(
            status__in=['completed', 'approved']
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        
        pending_revenue = Payment.objects.filter(
            status='pending'
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        
        # Recent activity
        recent_7_days = Payment.objects.filter(
            created_at__gte=last_7_days
        ).count()
        
        recent_30_days = Payment.objects.filter(
            created_at__gte=last_30_days
        ).count()
        
        # Payment method breakdown
        payment_methods = Payment.objects.values('payment_method').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Payment type breakdown
        payment_types = Payment.objects.values('payment_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Category breakdown for nominations
        category_payments = Payment.objects.filter(
            payment_type='nomination',
            nomination__isnull=False
        ).values('nomination__category__name').annotate(
            count=Count('id'),
            total_amount=Sum('amount')
        ).order_by('-count')
        
        return {
            'total_payments': total_payments,
            'pending_payments': pending_payments,
            'approved_payments': approved_payments,
            'rejected_payments': rejected_payments,
            'completed_payments': completed_payments,
            'total_revenue': total_revenue,
            'pending_revenue': pending_revenue,
            'recent_7_days': recent_7_days,
            'recent_30_days': recent_30_days,
            'payment_methods': payment_methods,
            'payment_types': payment_types,
            'category_payments': category_payments,
        }
    
    def get_recent_activity(self):
        """Get recent payment activity for dashboard"""
        return Payment.objects.filter(
            admin_decision_date__isnull=False
        ).select_related(
            'user', 'admin_decision_by'
        ).order_by('-admin_decision_date')[:10]


class PaymentApprovalDetailView(UserPassesTestMixin, DetailView):
    """Detailed view for payment approval with enhanced features"""
    model = Payment
    template_name = 'payments/payment_approval_detail.html'
    context_object_name = 'payment'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        payment = self.get_object()
        
        # Add nomination details if available
        if payment.payment_type == 'nomination' and payment.nomination:
            context['nomination'] = payment.nomination
            context['category'] = payment.nomination.category
            context['nomination_documents'] = payment.nomination.documents.all()
        
        # Add ticket details if available
        if payment.payment_type == 'ticket' and payment.ticket_purchase:
            context['ticket_purchase'] = payment.ticket_purchase
        
        # Add audit trail
        context['audit_trail'] = payment.audit_trail.all()[:20]
        
        # Add related payments for the same user
        context['user_payments'] = Payment.objects.filter(
            user=payment.user
        ).exclude(pk=payment.pk).order_by('-created_at')[:5]
        
        # Add approval history for similar payments
        context['similar_payments'] = Payment.objects.filter(
            payment_type=payment.payment_type,
            payment_method=payment.payment_method,
            status__in=['approved', 'rejected']
        ).exclude(pk=payment.pk).order_by('-admin_decision_date')[:5]
        
        return context


class PaymentApprovalActionView(UserPassesTestMixin, TemplateView):
    """Enhanced action view for payment approval/rejection"""
    template_name = 'payments/payment_approval_action.html'
    
    def test_func(self):
        return self.request.user.is_staff
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs) 
        payment_id = self.kwargs.get('pk')
        action = self.kwargs.get('action')
        
        payment = get_object_or_404(Payment, pk=payment_id)
        context['payment'] = payment
        context['action'] = action
        
        # Add related information
        if payment.payment_type == 'nomination' and payment.nomination:
            context['nomination'] = payment.nomination
            context['category'] = payment.nomination.category
        
        if payment.payment_type == 'ticket' and payment.ticket_purchase:
            context['ticket_purchase'] = payment.ticket_purchase
        
        # Add approval guidelines
        context['approval_guidelines'] = self.get_approval_guidelines(payment)
        
        return context
    
    def get_approval_guidelines(self, payment):
        """Get approval guidelines based on payment type and method"""
        guidelines = {
            'upi': {
                'approve': [
                    'Verify UPI transaction ID format and uniqueness',
                    'Check payment screenshot for authenticity',
                    'Confirm amount matches expected payment',
                    'Verify payment date is within acceptable range',
                    'Check for any suspicious patterns'
                ],
                'reject': [
                    'Duplicate transaction ID detected',
                    'Screenshot appears to be fake or edited',
                    'Amount mismatch with expected payment',
                    'Payment date is outside acceptable range',
                    'Suspicious payment patterns detected'
                ]
            },
            'stripe': {
                'approve': [
                    'Payment processed successfully via Stripe',
                    'No chargeback or dispute filed',
                    'Payment amount matches expected amount',
                    'Payment completed within expected timeframe'
                ],
                'reject': [
                    'Payment failed or was declined',
                    'Chargeback or dispute filed',
                    'Amount mismatch with expected payment',
                    'Suspicious payment activity detected'
                ]
            },
            'paypal': {
                'approve': [
                    'Payment processed successfully via PayPal',
                    'No dispute or claim filed',
                    'Payment amount matches expected amount',
                    'Payment completed within expected timeframe'
                ],
                'reject': [
                    'Payment failed or was declined',
                    'Dispute or claim filed',
                    'Amount mismatch with expected payment',
                    'Suspicious payment activity detected'
                ]
            }
        }
        
        return guidelines.get(payment.payment_method, {})
    
    def post(self, request, *args, **kwargs):
        payment_id = self.kwargs.get('pk')
        action = self.kwargs.get('action')
        notes = request.POST.get('notes', '').strip()
        
        payment = get_object_or_404(Payment, pk=payment_id)
        
        try:
            if action == 'approve':
                payment.mark_approved(admin_user=request.user, notes=notes)
                messages.success(request, f'Payment {payment.transaction_id} has been approved successfully. The correct amount is now displayed in the user\'s dashboard under the "My Payments" section.')
                
            elif action == 'reject':
                if not notes:
                    messages.error(request, 'Please provide a reason for rejection.')
                    return redirect('payments:payment_approval_action', pk=payment_id, action=action)
                
                payment.mark_rejected(admin_user=request.user, notes=notes)
                messages.warning(request, f'Payment {payment.transaction_id} has been rejected.')
            
            else:
                messages.error(request, 'Invalid action.')
                return redirect('payments:payment_approval_detail', pk=payment_id)
            
            return redirect('payments:payment_approval')
            
        except Exception as e:
            logger.error(f"Failed to {action} payment {payment_id}: {e}")
            messages.error(request, f'Failed to {action} payment. Please try again.')
            return redirect('payments:payment_approval_detail', pk=payment_id)
    



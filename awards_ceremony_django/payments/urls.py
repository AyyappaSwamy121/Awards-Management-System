from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    # Payment creation and processing
    path('create/<str:payment_type>/<int:object_id>/', views.CreatePaymentView.as_view(), name='create_payment'),
    path('<int:pk>/', views.PaymentDetailView.as_view(), name='payment_detail'),
    path('<int:pk>/process/', views.ProcessPaymentView.as_view(), name='process_payment'),
    
    # UPI Payment routes
    path('<int:pk>/upi-submission/', views.UPIPaymentSubmissionView.as_view(), name='upi_payment_submission'),
    path('check-transaction-id/', views.CheckTransactionIDView.as_view(), name='check_transaction_id'),
    
    # Smart Features - Payment Editing
    path('<int:pk>/edit/', views.PaymentEditView.as_view(), name='payment_edit'),
    
    # Smart Features - Receipt Management
    path('<int:pk>/receipt/', views.PaymentReceiptView.as_view(), name='payment_receipt'),
    path('<int:pk>/receipt/download/', views.PaymentReceiptDownloadView.as_view(), name='receipt_download'),
    
    # Smart Features - Audit Trail
    path('<int:pk>/audit-trail/', views.PaymentAuditTrailView.as_view(), name='payment_audit_trail'),
    
    # Smart Features - Payment Reminders
    path('<int:pk>/reminder/', views.payment_reminder_view, name='payment_reminder'),
    
    # Smart Features - File Preview
    path('<int:pk>/file-preview/', views.file_preview_view, name='file_preview'),
    path('<int:pk>/admin-note/', views.add_admin_note, name='add_admin_note'),
    
    # UPI Payment management (admin only)
    path('upi-management/', views.UPIPaymentManagementView.as_view(), name='upi_payment_management'),
    path('upi-payment/<int:pk>/', views.UPIPaymentDetailView.as_view(), name='upi_payment_detail'),
    path('upi-payment/<int:pk>/<str:action>/', views.UPIPaymentActionView.as_view(), name='upi_payment_action'),
    
    # Comprehensive Payment Approval System (admin only)
    path('approval/', views.PaymentApprovalView.as_view(), name='payment_approval'),
    path('approval/<int:pk>/', views.PaymentApprovalDetailView.as_view(), name='payment_approval_detail'),
    path('approval/<int:pk>/<str:action>/', views.PaymentApprovalActionView.as_view(), name='payment_approval_action'),
    
    # Payment success and failure
    path('success/<int:pk>/', views.PaymentSuccessView.as_view(), name='payment_success'),
    path('failure/<int:pk>/', views.PaymentFailureView.as_view(), name='payment_failure'),
    
    # Payment gateway webhooks
    path('webhook/stripe/', views.StripeWebhookView.as_view(), name='stripe_webhook'),
    path('webhook/paypal/', views.PayPalWebhookView.as_view(), name='paypal_webhook'),
    
    # User payment history
    path('my-payments/', views.MyPaymentsView.as_view(), name='my_payments'),
    
    # Invoice management
    path('invoice/<int:pk>/', views.InvoiceDetailView.as_view(), name='invoice_detail'),
    path('invoice/<int:pk>/download/', views.InvoiceDownloadView.as_view(), name='invoice_download'),
    
    # Refund management (admin only)
    path('<int:pk>/refund/', views.RefundRequestView.as_view(), name='refund_request'),
    path('refunds/', views.RefundListView.as_view(), name='refund_list'),
    path('refund/<int:pk>/', views.RefundDetailView.as_view(), name='refund_detail'),
    
    # Payment analytics (admin only)
    path('analytics/', views.PaymentAnalyticsView.as_view(), name='analytics'),
    
    # Export payments (admin only)
    path('export/', views.ExportPaymentsView.as_view(), name='export'),
    
    # User actions for payment detail page
    path('<int:pk>/download-pdf/', views.NominationPDFDownloadView.as_view(), name='download_nomination_pdf'),
    path('<int:pk>/upload-document/', views.DocumentUploadView.as_view(), name='upload_document'),
    path('<int:pk>/contact-support/', views.ContactSupportView.as_view(), name='contact_support'),
    
    # Support ticket management
    path('support-tickets/', views.MySupportTicketsView.as_view(), name='my_support_tickets'),
    path('support-ticket/<int:pk>/', views.SupportTicketDetailView.as_view(), name='support_ticket_detail'),
    path('support-ticket/<int:pk>/pdf/', views.SupportTicketPDFView.as_view(), name='support_ticket_pdf'),
]


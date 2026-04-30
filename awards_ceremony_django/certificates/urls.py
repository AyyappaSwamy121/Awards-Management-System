from django.urls import path
from . import views

app_name = 'certificates'

urlpatterns = [
    # Certificate verification
    path('verify/', views.CertificateVerifyView.as_view(), name='verify'),
    path('verify/<str:certificate_id>/', views.CertificateVerifyDetailView.as_view(), name='verify_detail'),
    
    # Certificate download
    path('<int:pk>/download/', views.CertificateDownloadView.as_view(), name='download'),
    path('<int:pk>/thumbnail/', views.CertificateThumbnailView.as_view(), name='thumbnail'),
    
    # Certificate generation (admin only)
    path('generate/', views.CertificateGenerateView.as_view(), name='generate'),
    path('generate/<int:ceremony_id>/', views.CertificateGenerateByCeremonyView.as_view(), name='generate_ceremony'),
    path('generation/<int:pk>/', views.CertificateGenerationDetailView.as_view(), name='generation_detail'),
    
    # Template management (admin only)
    path('templates/', views.CertificateTemplateListView.as_view(), name='template_list'),
    path('templates/<int:pk>/', views.CertificateTemplateDetailView.as_view(), name='template_detail'),
    path('templates/<int:pk>/preview/', views.CertificateTemplatePreviewView.as_view(), name='template_preview'),
    
    # Email templates (admin only)
    path('email-templates/', views.EmailTemplateListView.as_view(), name='email_template_list'),
    path('email-templates/<int:pk>/', views.EmailTemplateDetailView.as_view(), name='email_template_detail'),
    
    # Export certificates (admin only)
    path('export/', views.ExportCertificatesView.as_view(), name='export'),
]


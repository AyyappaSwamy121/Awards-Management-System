from django.urls import path
from . import views

app_name = 'ceremonies'

urlpatterns = [
    # Homepage
    path('', views.HomeView.as_view(), name='home'), # This is the homepage 
    
    # Ceremony pages
    path('ceremonies/', views.CeremonyListView.as_view(), name='ceremony_list'),
    path('ceremonies/<int:pk>/', views.CeremonyDetailView.as_view(), name='ceremony_detail'),
    
    # Category pages
    path('categories/', views.CategoryListView.as_view(), name='category_list'),
    path('categories/<int:pk>/', views.CategoryDetailView.as_view(), name='category_detail'),
    
    # Archive pages
    path('archives/', views.ArchiveListView.as_view(), name='archive_list'),
    path('archives/<int:pk>/', views.ArchiveDetailView.as_view(), name='archive_detail'),
    path('archives/<int:pk>/edit/', views.ArchiveUpdateView.as_view(), name='archive_edit'),
    path('archives/<int:pk>/update-image/', views.archive_update_image, name='archive_update_image'),
    path('ceremonies/<int:pk>/update-image/', views.ceremony_update_image, name='ceremony_update_image'),
    
    # Ticket pages
    path('tickets/', views.TicketListView.as_view(), name='ticket_list'),
    path('tickets/purchase/<int:pk>/', views.TicketPurchaseView.as_view(), name='ticket_purchase'),
    
    # Analytics/Stats (admin only)
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    
    # Statistics API endpoints
    path('ceremonies/<int:pk>/statistics/', views.CeremonyStatisticsAPIView.as_view(), name='ceremony_statistics_api'),
    path('ceremonies/<int:pk>/statistics/csv/', views.CeremonyStatisticsCSVView.as_view(), name='ceremony_statistics_csv'),
    path('ceremonies/<int:pk>/statistics/debug/', views.CeremonyStatisticsDebugView.as_view(), name='ceremony_statistics_debug'),
    
    # About and contact pages
    path('about/', views.AboutView.as_view(), name='about'),
    path('contact/', views.ContactView.as_view(), name='contact'),
    
    # Media gallery
    path('media/', views.MediaGalleryView.as_view(), name='media_gallery'),
    path('media/delete/<int:pk>/', views.delete_gallery_image, name='delete_gallery_image'),
    
    # Help and legal pages
    path('help/', views.HelpCenterView.as_view(), name='help_center'),
    path('privacy-policy/', views.PrivacyPolicyView.as_view(), name='privacy_policy'),
]


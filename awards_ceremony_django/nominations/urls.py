from django.urls import path
from . import views

app_name = 'nominations'

urlpatterns = [
    # Nomination pages
    path('', views.NominationListView.as_view(), name='nomination_list'),
    path('create/', views.NominationCreateView.as_view(), name='nomination_create'),
    path('my-nominations/', views.MyNominationsView.as_view(), name='my_nominations'),
    path('export/', views.ExportNominationsView.as_view(), name='export_nominations'),
    path('export-my-nominations/', views.ExportUserNominationsView.as_view(), name='export_user_nominations'),
    
    # AJAX endpoints for modal functionality (must come before detail view)
    path('<int:nomination_id>/details/', views.get_nomination_details, name='nomination_details_ajax'),
    path('<int:nomination_id>/status/', views.update_nomination_status, name='update_nomination_status'),
    
    # Document upload
    path('<int:pk>/upload-document/', views.DocumentUploadView.as_view(), name='document_upload'),
    path('document/<int:pk>/delete/', views.DocumentDeleteView.as_view(), name='document_delete'),
    
    # Jury scoring (for jury members)
    path('<int:pk>/score/', views.JuryScoreView.as_view(), name='jury_score'),
    
    # Nomination detail pages (must come after AJAX endpoints)
    path('<int:pk>/', views.NominationDetailView.as_view(), name='nomination_detail'),
    path('<int:pk>/edit/', views.NominationUpdateView.as_view(), name='nomination_edit'),
    path('<int:pk>/update/', views.NominationUpdateView.as_view(), name='nomination_update'),
    path('<int:pk>/delete/', views.NominationDeleteView.as_view(), name='nomination_delete'),
]


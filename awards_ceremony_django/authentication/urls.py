from django.urls import path
from django.contrib.auth.views import LogoutView
from . import views

app_name = 'authentication'

urlpatterns = [
    # Authentication URLs
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('activate/<str:uidb64>/<str:token>/', views.activate_account, name='activate_account'),
    
    # Password Reset URLs
    path('password-reset/', views.CustomPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', views.CustomPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('password-reset-confirm/<str:uidb64>/<str:token>/', views.CustomPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password-reset-complete/', views.CustomPasswordResetCompleteView.as_view(), name='password_reset_complete'),
    
    # Profile and Dashboard URLs
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('profile/edit/', views.ProfileEditView.as_view(), name='profile_edit'),
    path('profile/edit/<int:user_id>/', views.ProfileEditView.as_view(), name='profile_edit_admin'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('admin-dashboard/', views.admin_dashboard_view, name='admin_dashboard'),
    path('moderator-dashboard/', views.moderator_dashboard_view, name='moderator_dashboard'),
    path('task-status/', views.task_status_view, name='task_status'),
    path('user-history/', views.user_history_view, name='user_history'),
    path('download-receipt/<int:nomination_id>/', views.download_receipt, name='download_receipt'),
    path('mark-notification-read/<int:notification_id>/', views.mark_notification_read, name='mark_notification_read'),
    
    # Enhanced Admin Panel URLs
    path('admin/analytics/', views.admin_analytics_view, name='admin_analytics'),
    path('admin/analytics/api/', views.admin_analytics_api, name='admin_analytics_api'),
    path('admin/user-management/', views.admin_user_management_view, name='admin_user_management'),
    path('admin/bulk-operations/', views.admin_bulk_operations_view, name='admin_bulk_operations'),
    path('admin/audit-logs/', views.admin_audit_logs_view, name='admin_audit_logs'),
    path('admin/system-settings/', views.admin_system_settings_view, name='admin_system_settings'),
    path('admin/backup-management/', views.admin_backup_management_view, name='admin_backup_management'),
    path('admin/notification-management/', views.admin_notification_management_view, name='admin_notification_management'),
    
    # New Admin Management URLs
    path('admin/award-management/', views.admin_award_management_view, name='admin_award_management'),
    path('admin/judge-management/', views.admin_judge_management_view, name='admin_judge_management'),
    path('admin/workflow-automation/', views.admin_workflow_automation_view, name='admin_workflow_automation'),
    path('admin/content-management/', views.admin_content_management_view, name='admin_content_management'),
    path('admin/feedback-management/', views.admin_feedback_management_view, name='admin_feedback_management'),
    
    # Utility URLs
    path('admin/export-users-csv/', views.export_users_csv, name='export_users_csv'),
    path('admin/log-audit-event/', views.log_audit_event, name='log_audit_event'),
    path('admin/reset-test-password/', views.reset_test_password, name='reset_test_password'),
    
    # User Management API URLs
    path('admin/toggle-user-status/<int:user_id>/', views.toggle_user_status, name='toggle_user_status'),
    path('admin/delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
    
    # Nomination Management URLs
    path('admin/nomination-management/', views.admin_nomination_management_view, name='admin_nomination_management'),
    path('admin/approve-nomination/<int:nomination_id>/', views.approve_nomination, name='approve_nomination'),
    path('admin/reject-nomination/<int:nomination_id>/', views.reject_nomination, name='reject_nomination'),
    path('admin/assign-judge/<int:nomination_id>/', views.assign_judge, name='assign_judge'),
    path('admin/score-nomination/<int:nomination_id>/', views.admin_score_nomination_view, name='admin_score_nomination'),
    path('admin/get-available-judges/', views.get_available_judges, name='get_available_judges'),
    path('admin/auto-assign-judges/', views.auto_assign_judges_to_paid_nominations, name='auto_assign_judges'),
    path('admin/download-nomination-pdf/<int:nomination_id>/', views.download_nomination_pdf, name='download_nomination_pdf'),
    
    # Ceremony Management URLs
    path('admin/ceremony-management/', views.admin_ceremony_management_view, name='admin_ceremony_management'),
    path('admin/toggle-ceremony-status/<int:ceremony_id>/', views.toggle_ceremony_status, name='toggle_ceremony_status'),
    path('admin/delete-ceremony/<int:ceremony_id>/', views.delete_ceremony, name='delete_ceremony'),
    
    # Judge URLs
    path('judge/home/', views.judge_home_view, name='judge_home'),
    path('judge/dashboard/', views.judge_dashboard_view, name='judge_dashboard'),
    path('judge/nomination/<int:nomination_id>/', views.judge_nomination_detail_view, name='judge_nomination_detail'),
    path('judge/enhanced-nomination/<int:nomination_id>/', views.judge_enhanced_nomination_view, name='judge_enhanced_nomination'),
    path('judge/score-nomination/<int:nomination_id>/', views.judge_score_nomination_view, name='judge_score_nomination'),
    path('judge/submit-score/<int:nomination_id>/', views.judge_submit_score_view, name='judge_submit_score'),
    path('judge/finalize-score/<int:nomination_id>/', views.judge_finalize_score_view, name='judge_finalize_score'),
    path('judge/score/<int:score_id>/details/', views.judge_score_details_view, name='judge_score_details'),
    path('judge/my-scores/', views.judge_my_scores_view, name='judge_my_scores'),
    path('judge/scores/export/', views.judge_scores_export_view, name='judge_scores_export'),
    path('judge/analytics/', views.judge_analytics_view, name='judge_analytics'),
    path('judge/profile/', views.judge_profile_view, name='judge_profile'),
    path('judge/account/', views.judge_account_view, name='judge_account'),
    path('judge/auto-assignment/', views.judge_auto_assignment_view, name='judge_auto_assignment'),
    path('judge/bias-detection/', views.judge_bias_detection_view, name='judge_bias_detection'),
    path('judge/evaluation-report/', views.judge_evaluation_report_view, name='judge_evaluation_report'),
    path('judge/review-nominations/', views.judge_review_nominations_view, name='judge_review_nominations'),
    path('judge/review-nomination/<int:nomination_id>/', views.judge_review_nomination_view, name='judge_review_nomination'),
    
    # Admin auto-assignment management
    path('admin/auto-assignment/', views.admin_auto_assignment_view, name='admin_auto_assignment'),
    
    # Debug endpoint for admin dashboard
    path('admin/dashboard-debug/', views.admin_dashboard_debug, name='admin_dashboard_debug'),
    
    # Judge export data
    path('judge/export-data/', views.judge_export_data_view, name='judge_export_data'),
    
    # Import and Export URLs
    path('admin/import-data/', views.import_data_view, name='import_data'),
    path('admin/export-data/', views.export_data_view, name='export_data'),
] 
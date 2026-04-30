from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'api'

router = DefaultRouter()
router.register(r'ceremonies', views.CeremonyViewSet)
router.register(r'categories', views.CategoryViewSet)
router.register(r'nominations', views.NominationViewSet)
router.register(r'certificates', views.CertificateViewSet)
router.register(r'payments', views.PaymentViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('auth/', include('rest_framework.urls')),
    path('stats/', views.StatsView.as_view(), name='stats'),
    path('user-dashboard-stats/', views.UserDashboardStatsView.as_view(), name='user_dashboard_stats'),
    path('judge-stats/', views.JudgeStatsView.as_view(), name='judge_stats'),
]


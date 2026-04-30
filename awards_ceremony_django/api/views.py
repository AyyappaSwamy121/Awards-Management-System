from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db.models import Count, Sum
from django.utils import timezone
from datetime import timedelta

from ceremonies.models import Ceremony, Category, Ticket, TicketPurchase
from nominations.models import Nomination, Archive
from certificates.models import Certificate
from payments.models import Payment
from .serializers import (
    CeremonySerializer, CategorySerializer, NominationSerializer,
    CertificateSerializer, PaymentSerializer
)


class CeremonyViewSet(viewsets.ModelViewSet):
    queryset = Ceremony.objects.all()
    serializer_class = CeremonySerializer
    permission_classes = [AllowAny]  # Allow public access to ceremony info
    
    def get_queryset(self):
        queryset = Ceremony.objects.all()
        is_active = self.request.query_params.get('is_active', None)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        return queryset.order_by('-event_date')
    
    @action(detail=True, methods=['get'])
    def nominations(self, request, pk=None):
        ceremony = self.get_object()
        nominations = ceremony.nominations.all()
        serializer = NominationSerializer(nominations, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        ceremony = self.get_object()
        stats = {
            'total_nominations': ceremony.nominations.count(),
            'approved_nominations': ceremony.nominations.filter(status='approved').count(),
            'pending_nominations': ceremony.nominations.filter(status='pending').count(),
            'total_categories': ceremony.categories.count(),
            'total_payments': Payment.objects.filter(nomination__ceremony=ceremony).count(),
            'total_revenue': Payment.objects.filter(
                nomination__ceremony=ceremony, 
                status='completed'
            ).aggregate(Sum('amount'))['amount__sum'] or 0,
        }
        return Response(stats)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        queryset = Category.objects.all()
        is_active = self.request.query_params.get('is_active', None)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        return queryset.order_by('name')


class NominationViewSet(viewsets.ModelViewSet):
    queryset = Nomination.objects.all()
    serializer_class = NominationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Nomination.objects.all()
        return Nomination.objects.filter(nominee=user)
    
    def perform_create(self, serializer):
        serializer.save(nominee=self.request.user)
    
    @action(detail=True, methods=['post'])
    def submit_payment(self, request, pk=None):
        nomination = self.get_object()
        # Payment processing logic here
        return Response({'status': 'payment_initiated'})


class CertificateViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Certificate.objects.all()
    serializer_class = CertificateSerializer
    permission_classes = [AllowAny]
    
    @action(detail=False, methods=['get'])
    def verify(self, request):
        certificate_id = request.query_params.get('id')
        if not certificate_id:
            return Response({'error': 'Certificate ID required'}, status=400)
        
        try:
            certificate = Certificate.objects.get(certificate_id=certificate_id)
            serializer = self.get_serializer(certificate)
            return Response({
                'valid': True,
                'certificate': serializer.data
            })
        except Certificate.DoesNotExist:
            return Response({
                'valid': False,
                'error': 'Certificate not found'
            }, status=404)


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Payment.objects.all()
        return Payment.objects.filter(user=user)


class StatsView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Overall statistics
        now = timezone.now()
        last_30_days = now - timedelta(days=30)
        
        stats = {
            'total_ceremonies': Ceremony.objects.count(),
            'active_ceremonies': Ceremony.objects.filter(is_active=True).count(),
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
            'nominations_by_status': dict(
                Nomination.objects.values('status').annotate(
                    count=Count('id')
                ).values_list('status', 'count')
            ),
            'payments_by_status': dict(
                Payment.objects.values('status').annotate(
                    count=Count('id')
                ).values_list('status', 'count')
            ),
        }
        
        return Response(stats)


class UserDashboardStatsView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        stats = {}
        
        if user.profile.is_admin or user.is_superuser:
            # Admin stats
            stats = {
                'total_nominations': Nomination.objects.count(),
                'pending_nominations': Nomination.objects.filter(status='pending').count(),
                'approved_nominations': Nomination.objects.filter(status='approved').count(),
                'total_ceremonies': Ceremony.objects.count(),
                'active_ceremonies': Ceremony.objects.filter(is_active=True).count(),
                'total_payments': Payment.objects.count(),
                'total_revenue': Payment.objects.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0,
            }
        else:
            # Regular user stats
            stats = {
                'my_nominations': Nomination.objects.filter(nominee=user).count(),
                'pending_nominations': Nomination.objects.filter(nominee=user, status='pending').count(),
                'approved_nominations': Nomination.objects.filter(nominee=user, status='approved').count(),
                'my_payments': Payment.objects.filter(nomination__nominee=user).count(),
                'total_spent': Payment.objects.filter(nomination__nominee=user, status='completed').aggregate(Sum('amount'))['amount__sum'] or 0,
            }
        
        return Response(stats)


class JudgeStatsView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get judge-specific statistics for the header banner"""
        from authentication.decorators import judge_required
        from nominations.models import JuryScore
        
        # Check if user is a judge
        if not hasattr(request.user, 'profile') or not request.user.profile.is_judge:
            return Response({'error': 'Access denied. Judge role required.'}, status=403)
        
        # Get judge statistics
        judge = request.user
        
        # Get assigned nominations
        assigned_nominations = Nomination.objects.filter(assigned_judge=judge)
        total_assigned = assigned_nominations.count()
        
        # Get completed nominations (with final scores)
        completed_nominations = JuryScore.objects.filter(
            jury_member=judge,
            is_final=True
        ).values_list('nomination', flat=True).distinct().count()
        
        # Get pending nominations (assigned but not scored)
        pending_nominations = assigned_nominations.exclude(
            id__in=JuryScore.objects.filter(jury_member=judge).values_list('nomination', flat=True)
        ).count()
        
        # Get draft scores (scored but not finalized)
        draft_scores = JuryScore.objects.filter(
            jury_member=judge,
            is_final=False
        ).count()
        
        # Calculate completion rate
        completion_rate = 0
        if total_assigned > 0:
            completion_rate = round((completed_nominations / total_assigned) * 100)
        
        # Get recent activity (last 5 scored nominations)
        recent_scores = JuryScore.objects.filter(
            jury_member=judge
        ).select_related('nomination', 'nomination__category').order_by('-scored_at')[:5]
        
        recent_activity = []
        for score in recent_scores:
            recent_activity.append({
                'nomination_id': score.nomination.id,
                'nomination_title': score.nomination.award_name,
                'category': score.nomination.category.name,
                'score': score.total_score,
                'is_final': score.is_final,
                'scored_at': score.scored_at.isoformat(),
            })
        
        stats = {
            'total_assigned': total_assigned,
            'total_completed': completed_nominations,
            'total_pending': pending_nominations,
            'total_draft': draft_scores,
            'completion_rate': completion_rate,
            'recent_activity': recent_activity,
            'has_pending': pending_nominations > 0,
            'pending_count': pending_nominations,
        }
        
        return Response(stats)


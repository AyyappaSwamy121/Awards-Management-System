from rest_framework import serializers
from ceremonies.models import Ceremony, Category, Ticket, TicketPurchase
from nominations.models import Nomination, Archive, NominationDocument
from certificates.models import Certificate, CertificateTemplate
from payments.models import Payment, PaymentIntent
from django.contrib.auth.models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class CategorySerializer(serializers.ModelSerializer):
    nomination_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'sector', 'nomination_fee', 
                 'is_active', 'created_at', 'nomination_count']
    
    def get_nomination_count(self, obj):
        return obj.nominations.count()


class CeremonySerializer(serializers.ModelSerializer):
    categories = CategorySerializer(many=True, read_only=True)
    nomination_status = serializers.SerializerMethodField()
    nomination_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Ceremony
        fields = ['id', 'name', 'description', 'venue', 'event_date', 
                 'nomination_start_date', 'nomination_end_date',
                 'jury_start_date', 'jury_end_date', 'is_active',
                 'created_at', 'categories', 'nomination_status', 'nomination_count']
    
    def get_nomination_status(self, obj):
        return obj.get_nomination_status()
    
    def get_nomination_count(self, obj):
        return obj.nominations.count()


class NominationDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = NominationDocument
        fields = ['id', 'file', 'original_name', 'file_size', 'uploaded_at']


class NominationSerializer(serializers.ModelSerializer):
    nominee = UserSerializer(read_only=True)
    nominator = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    ceremony = CeremonySerializer(read_only=True)
    documents = NominationDocumentSerializer(many=True, read_only=True)
    
    class Meta:
        model = Nomination
        fields = ['id', 'ceremony', 'category', 'nominee', 'nominator',
                 'company_name', 'award_name', 'description', 'achievements',
                 'status', 'payment_status', 'submitted_at', 'reviewed_at',
                 'documents']
        read_only_fields = ['nominee', 'submitted_at', 'reviewed_at']


class CertificateTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificateTemplate
        fields = ['id', 'name', 'description', 'template_html', 'template_css',
                 'is_active', 'created_at']


class CertificateSerializer(serializers.ModelSerializer):
    nomination = NominationSerializer(read_only=True)
    template = CertificateTemplateSerializer(read_only=True)
    
    class Meta:
        model = Certificate
        fields = ['id', 'certificate_id', 'nomination', 'template',
                 'recipient_name', 'award_title', 'ceremony_name', 'ceremony_date',
                 'pdf_file', 'thumbnail', 'verification_url', 'is_verified',
                 'created_at']


class PaymentSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    nomination = NominationSerializer(read_only=True)
    
    class Meta:
        model = Payment
        fields = ['id', 'user', 'payment_type', 'nomination', 'amount', 'currency',
                 'payment_method', 'transaction_id', 'status', 'created_at',
                 'completed_at', 'invoice_number']


class TicketSerializer(serializers.ModelSerializer):
    ceremony = CeremonySerializer(read_only=True)
    remaining_quantity = serializers.SerializerMethodField()
    
    class Meta:
        model = Ticket
        fields = ['id', 'ceremony', 'ticket_type', 'price', 'quantity_available',
                 'quantity_sold', 'remaining_quantity', 'sale_start_date',
                 'sale_end_date', 'is_active']
    
    def get_remaining_quantity(self, obj):
        return obj.remaining_quantity()


class ArchiveSerializer(serializers.ModelSerializer):
    ceremony = CeremonySerializer(read_only=True)
    
    class Meta:
        model = Archive
        fields = ['id', 'ceremony', 'title', 'description', 'photos', 'videos',
                 'winners_data', 'is_published', 'created_at']


from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from ceremonies.models import Ceremony, Category
from .models import Nomination


class NominationDuplicateTest(TestCase):
    def setUp(self):
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create test ceremony
        now = timezone.now()
        self.ceremony = Ceremony.objects.create(
            name='Test Ceremony',
            description='Test ceremony description',
            event_date=now + timezone.timedelta(days=60),
            venue='Test Venue',
            nomination_start_date=now - timezone.timedelta(days=1),
            nomination_end_date=now + timezone.timedelta(days=30),
            jury_start_date=now + timezone.timedelta(days=31),
            jury_end_date=now + timezone.timedelta(days=45),
            is_active=True
        )
        
        # Create test category
        self.category = Category.objects.create(
            name='Test Category',
            description='Test category description',
            is_active=True
        )
        
        # Create client
        self.client = Client()
        
    def test_duplicate_nomination_prevention(self):
        """Test that users cannot create duplicate nominations for the same ceremony and category"""
        
        # Login the user
        self.client.login(username='testuser', password='testpass123')
        
        # Create first nomination directly to avoid form validation issues
        nomination = Nomination.objects.create(
            ceremony=self.ceremony,
            category=self.category,
            nominee=self.user,
            nominator=self.user,
            description='Test description for the nomination',
            justification_statement='This is a test justification statement that contains more than five hundred words to meet the minimum requirement for the nomination form. The statement should be comprehensive and detailed enough to provide a thorough explanation of why the nominee deserves the award. It should highlight their achievements, contributions, and impact in their field. This additional text ensures we meet the word count requirement while providing meaningful content for the nomination.',
        )
        
        # Check that first nomination was created successfully
        self.assertEqual(Nomination.objects.count(), 1)
        
        # Try to submit a duplicate nomination via form
        nomination_data = {
            'ceremony': self.ceremony.id,
            'category': self.category.id,
            'description': 'Test description for the nomination',
            'industry': 'academic',
            'proposer_type': 'institutional',
            'proposer_prefix': 'dr',
            'proposer_full_name': 'Test Proposer',
            'proposer_position': 'Test Position',
            'proposer_institution': 'Test Institution',
            'proposer_whatsapp': '9876543210',
            'proposer_email': 'proposer@example.com',
            'nominee_prefix': 'dr',
            'nominee_full_name': 'Test Nominee',
            'nominee_gender': 'male',
            'nominee_position': 'Test Position',
            'nominee_designation': 'Test Designation',
            'nominee_institution': 'Test Institution',
            'nominee_mobile': '8765432109',
            'nominee_email': 'nominee@example.com',
            'nominee_experience_year': '5',
            'nominee_experience_month': '6',
            'nominee_address': 'Test Address',
            'nominee_city': 'Test City',
            'nominee_district': 'Test District',
            'nominee_state': 'andhra_pradesh',
            'nominee_pincode': '123456',
            'justification_statement': 'This is a test justification statement that contains more than five hundred words to meet the minimum requirement for the nomination form. The statement should be comprehensive and detailed enough to provide a thorough explanation of why the nominee deserves the award. It should highlight their achievements, contributions, and impact in their field. This additional text ensures we meet the word count requirement while providing meaningful content for the nomination.',
            'other_awards': 'Test awards',
            'other_achievements': 'Test achievements',
        }
        
        response = self.client.post(reverse('nominations:nomination_create'), nomination_data)
        
        # Check that no additional nomination was created
        self.assertEqual(Nomination.objects.count(), 1)
        
        # Check that the response indicates a duplicate nomination error
        self.assertContains(response, 'already have a nomination', status_code=200)
        
    def test_form_validation_duplicate_nomination(self):
        """Test that form validation prevents duplicate nominations"""
        
        # Create a nomination directly
        nomination = Nomination.objects.create(
            ceremony=self.ceremony,
            category=self.category,
            nominee=self.user,
            nominator=self.user,
            description='Test description for the nomination',
            justification_statement='This is a test justification statement that contains more than five hundred words to meet the minimum requirement for the nomination form. The statement should be comprehensive and detailed enough to provide a thorough explanation of why the nominee deserves the award. It should highlight their achievements, contributions, and impact in their field. This additional text ensures we meet the word count requirement while providing meaningful content for the nomination.',
        )
        
        # Create form data for duplicate nomination
        from .forms import NominationForm
        
        form_data = {
            'ceremony': self.ceremony.id,
            'category': self.category.id,
            'description': 'Test description for the nomination',
            'industry': 'academic',
            'proposer_type': 'institutional',
            'proposer_prefix': 'dr',
            'proposer_full_name': 'Test Proposer',
            'proposer_position': 'Test Position',
            'proposer_institution': 'Test Institution',
            'proposer_whatsapp': '9876543210',
            'proposer_email': 'proposer@example.com',
            'nominee_prefix': 'dr',
            'nominee_full_name': 'Test Nominee',
            'nominee_gender': 'male',
            'nominee_position': 'Test Position',
            'nominee_designation': 'Test Designation',
            'nominee_institution': 'Test Institution',
            'nominee_mobile': '8765432109',
            'nominee_email': 'nominee@example.com',
            'nominee_experience_year': '5',
            'nominee_experience_month': '6',
            'nominee_address': 'Test Address',
            'nominee_city': 'Test City',
            'nominee_district': 'Test District',
            'nominee_state': 'andhra_pradesh',
            'nominee_pincode': '123456',
            'justification_statement': 'This is a test justification statement that contains more than five hundred words to meet the minimum requirement for the nomination form. The statement should be comprehensive and detailed enough to provide a thorough explanation of why the nominee deserves the award. It should highlight their achievements, contributions, and impact in their field. This additional text ensures we meet the word count requirement while providing meaningful content for the nomination.',
            'other_awards': 'Test awards',
            'other_achievements': 'Test achievements',
        }
        
        # Create form with user
        form = NominationForm(data=form_data, user=self.user)
        
        # Form should not be valid due to duplicate nomination
        self.assertFalse(form.is_valid())
        self.assertIn('already have a nomination', str(form.errors))

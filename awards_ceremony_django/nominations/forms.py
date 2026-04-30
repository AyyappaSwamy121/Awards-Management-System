from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Nomination, NominationDocument, JuryScore
from ceremonies.models import Ceremony, Category


class NominationForm(forms.ModelForm):
    class Meta:
        model = Nomination
        fields = [
            'ceremony', 'category', 'industry', 'proposer_type',
            # Award Proposer Details
            'proposer_prefix', 'proposer_full_name', 'proposer_position', 'proposer_institution', 'proposer_whatsapp', 'proposer_email',
            # Nominee
            'nominee_prefix', 'nominee_full_name', 'nominee_gender', 'nominee_position', 'nominee_designation', 'nominee_institution', 'nominee_mobile', 'nominee_email', 'nominee_experience_year', 'nominee_experience_month', 'nominee_address', 'nominee_city', 'nominee_district', 'nominee_state', 'nominee_pincode',
            # Documents
            'nominee_photo', 'nominee_resume',
            # Justification
            'justification_video_link', 'justification_statement',
            # Other
            'other_awards', 'other_achievements',
        ]
        widgets = {
            'ceremony': forms.Select(attrs={'class': 'form-control', 'required': True}),
            'category': forms.Select(attrs={'class': 'form-control', 'required': True}),
            'industry': forms.Select(attrs={'class': 'form-control', 'required': True}),
            'proposer_type': forms.Select(attrs={'class': 'form-control', 'required': True}),
            'proposer_prefix': forms.Select(attrs={'class': 'form-control', 'required': True}),
            'proposer_full_name': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'proposer_position': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'proposer_institution': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'proposer_whatsapp': forms.TextInput(attrs={'class': 'form-control', 'required': True, 'placeholder': 'Enter 10-digit WhatsApp number'}),
            'proposer_email': forms.EmailInput(attrs={'class': 'form-control', 'required': True}),
            'nominee_prefix': forms.Select(attrs={'class': 'form-control', 'required': True}),
            'nominee_full_name': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'nominee_gender': forms.Select(attrs={'class': 'form-control', 'required': True}),
            'nominee_position': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'nominee_designation': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'nominee_institution': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'nominee_mobile': forms.TextInput(attrs={'class': 'form-control', 'required': True, 'placeholder': 'Enter 10-digit WhatsApp number'}),
            'nominee_email': forms.EmailInput(attrs={'class': 'form-control', 'required': True}),
            'nominee_experience_year': forms.NumberInput(attrs={'class': 'form-control', 'required': True, 'min': 0, 'max': 100}),
            'nominee_experience_month': forms.NumberInput(attrs={'class': 'form-control', 'required': True, 'min': 1, 'max': 12, 'placeholder': '1-12'}),
            'nominee_address': forms.Textarea(attrs={'class': 'form-control', 'required': True, 'rows': 2}),
            'nominee_city': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'nominee_district': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'nominee_state': forms.Select(attrs={'class': 'form-control', 'required': True}),
            'nominee_pincode': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'nominee_photo': forms.ClearableFileInput(attrs={'class': 'form-control', 'required': True, 'accept': '.jpg,.jpeg,.png'}),
            'nominee_resume': forms.ClearableFileInput(attrs={'class': 'form-control', 'required': True, 'accept': '.pdf'}),
            'justification_video_link': forms.URLInput(attrs={
                'class': 'form-control', 
                'placeholder': 'https://youtube.com/watch?v=... or https://drive.google.com/file/d/...',
                'pattern': 'https?://.*',
                'title': 'Please enter a valid YouTube or Google Drive link'
            }),
            'justification_statement': forms.Textarea(attrs={'class': 'form-control', 'required': True, 'rows': 8, 'placeholder': 'Please describe why the nominee deserves the award. Highlight achievements, contributions, and impact. Minimum 500 words required.'}),
            'other_awards': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'List any received awards.'}),
            'other_achievements': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Highlight additional accomplishments.'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.user = user
        # Filter ceremonies to only active ones with open nominations
        self.fields['ceremony'].queryset = Ceremony.objects.filter(
            is_active=True,
            nomination_start_date__lte=timezone.now(),
            nomination_end_date__gte=timezone.now()
        )
        self.fields['ceremony'].empty_label = 'Please select an option'
        self.fields['nominee_experience_year'].empty_label = 'Enter No of years of Experience'
        # self.fields['nominee_experience_month'].empty_label = 'Enter No of years of Experience in months'
        
        # Filter categories to only active ones
        self.fields['category'].queryset = Category.objects.filter(is_active=True)
        self.fields['category'].empty_label = 'Please select an option'
        
        # Handle initial data for pre-selection
        if 'initial' in kwargs:
            initial_data = kwargs['initial']
            
            # If initial ceremony is provided, filter categories to those available in this ceremony
            if 'ceremony' in initial_data and initial_data['ceremony']:
                ceremony = initial_data['ceremony']
                # Filter categories to only those that are available in this ceremony
                categories_in_ceremony = Category.objects.filter(
                    is_active=True,
                    nominations__ceremony=ceremony
                ).distinct()
                
                if categories_in_ceremony.exists():
                    self.fields['category'].queryset = categories_in_ceremony
            
            # If initial category is provided, filter ceremonies to those that include this category
            elif 'category' in initial_data and initial_data['category']:
                category = initial_data['category']
                # Filter ceremonies to only those that have this category
                from nominations.models import Nomination
                ceremonies_with_category = Ceremony.objects.filter(
                    is_active=True,
                    nomination_start_date__lte=timezone.now(),
                    nomination_end_date__gte=timezone.now(),
                    nominations__category=category
                ).distinct()
                
                if ceremonies_with_category.exists():
                    self.fields['ceremony'].queryset = ceremonies_with_category
        
        # For CharField choices, force ('', 'Please select an option') as the first choice
        for fname in ['industry', 'proposer_type', 'proposer_prefix', 'nominee_prefix', 'nominee_gender', 'nominee_state']:
            field = self.fields.get(fname)
            if field and hasattr(field, 'choices'):
                choices = list(field.choices)
                # Remove any existing empty choice
                choices = [c for c in choices if c[0] != '']
                field.choices = [('', 'Please select an option')] + choices
        
        # Make some fields required
        self.fields['ceremony'].required = True
        self.fields['industry'].required = True
        self.fields['proposer_type'].required = True
        self.fields['proposer_prefix'].required = True
        self.fields['proposer_full_name'].required = True
        self.fields['proposer_position'].required = True
        self.fields['proposer_institution'].required = True
        self.fields['proposer_whatsapp'].required = True
        self.fields['proposer_email'].required = True
        self.fields['nominee_prefix'].required = True
        self.fields['nominee_full_name'].required = True
        self.fields['nominee_gender'].required = True
        self.fields['nominee_position'].required = True
        self.fields['nominee_designation'].required = True
        self.fields['nominee_institution'].required = True
        self.fields['nominee_mobile'].required = True
        self.fields['nominee_email'].required = True
        self.fields['nominee_experience_year'].required = True
        self.fields['nominee_experience_month'].required = True
        self.fields['nominee_address'].required = True
        self.fields['nominee_city'].required = True
        self.fields['nominee_district'].required = True
        self.fields['nominee_state'].required = True
        self.fields['nominee_pincode'].required = True
        self.fields['nominee_photo'].required = True
        self.fields['nominee_resume'].required = True
        self.fields['justification_statement'].required = True
        self.fields['other_awards'].required = False
        self.fields['other_achievements'].required = False
        
        # Update field labels with proper capitalization
        self.fields['category'].label = 'Award Category'
        self.fields['proposer_type'].label = 'Proposer of the Award'

        self.fields['proposer_prefix'].label = 'Prefix'
        self.fields['nominee_prefix'].label = 'Nominee Prefix'
        self.fields['nominee_photo'].label = 'Nominee Photo'
        self.fields['nominee_resume'].label = 'Nominee Resume'
        self.fields['justification_video_link'].label = 'Justification Video Link'
        self.fields['justification_statement'].label = 'Statement of Purpose'
        self.fields['other_awards'].label = 'Other Awards'
        self.fields['other_achievements'].label = 'Other Achievements'
        
        # Streamline Nominee Details labels
        self.fields['nominee_full_name'].label = 'Full Name'
        self.fields['nominee_gender'].label = 'Gender'
        self.fields['nominee_position'].label = 'Position & Department'
        self.fields['nominee_designation'].label = 'Designation'
        self.fields['nominee_institution'].label = 'Institution / Organization Name'
        self.fields['nominee_mobile'].label = 'WhatsApp Number'
        self.fields['nominee_email'].label = 'Contact Email'
        self.fields['nominee_experience_year'].label = 'years of experience'
        self.fields['nominee_experience_month'].label = 'Month'
        self.fields['nominee_address'].label = 'Address of Institution / Organization'
        self.fields['nominee_city'].label = 'City'
        self.fields['nominee_district'].label = 'District'
        self.fields['nominee_state'].label = 'State'
        self.fields['nominee_pincode'].label = 'Pincode'
        
        # Streamline Award Proposer Details labels
        self.fields['proposer_full_name'].label = 'Full Name'
        self.fields['proposer_position'].label = 'Position & Department'
        self.fields['proposer_institution'].label = 'Institution / Organization Name'
        self.fields['proposer_whatsapp'].label = 'WhatsApp Number'
        self.fields['proposer_email'].label = 'Contact Email'
        self.fields['nominee_experience_year'].help_text = 'No of years of Experience'
        
        # Add help text for proposer_type
        self.fields['proposer_type'].help_text = 'Please select the appropriate proposer type before proceeding with the nomination form.'
        
        # Add custom help text for justification video link
        self.fields['justification_video_link'].help_text = '🎥 Only YouTube and Google Drive links are accepted. For YouTube: Use public video links (under 3 minutes recommended). For Google Drive: Ensure the file is set to "Anyone with the link can view".'

    def clean(self):
        """Custom validation for the entire form"""
        cleaned_data = super().clean()
        
        # Check for empty required fields and provide specific error messages
        required_fields = {
            'ceremony': 'Ceremony',
            'category': 'Category',
            'industry': 'Industry',
            'proposer_type': 'Proposer of the Award',
            'proposer_prefix': 'Proposer Prefix',
            'proposer_full_name': 'Proposer Full Name',
            'proposer_position': 'Proposer Position & Department',
            'proposer_institution': 'Proposer Institution / Organization Name',
            'proposer_whatsapp': 'Proposer WhatsApp Number',
            'proposer_email': 'Proposer Contact Email',
            'nominee_prefix': 'Nominee Prefix',
            'nominee_full_name': 'Nominee Full Name',
            'nominee_gender': 'Nominee Gender',
            'nominee_position': 'Nominee Position & Department',
            'nominee_designation': 'Nominee Designation',
            'nominee_institution': 'Nominee Institution / Organization Name',
            'nominee_mobile': 'Nominee WhatsApp Number',
            'nominee_email': 'Nominee Contact Email',
            'nominee_experience_year': 'Nominee Experience Year',
            'nominee_experience_month': 'Nominee Experience Month',
            'nominee_address': 'Nominee Address of Institution / Organization',
            'nominee_city': 'Nominee City',
            'nominee_district': 'Nominee District',
            'nominee_state': 'Nominee State',
            'nominee_pincode': 'Nominee Pincode',
            'nominee_photo': 'Nominee Photo',
            'nominee_resume': 'Nominee Resume',
            'justification_statement': 'Statement of Purpose',
        }
        
        # Check each required field
        for field_name, field_label in required_fields.items():
            field_value = cleaned_data.get(field_name)
            if not field_value or (isinstance(field_value, str) and field_value.strip() == ''):
                self.add_error(field_name, f'{field_label} is required.')
        
        # Check for existing nomination if ceremony and category are provided
        ceremony = cleaned_data.get('ceremony')
        category = cleaned_data.get('category')
        user = getattr(self, 'user', None)
        
        if ceremony and category and user:
            from .models import Nomination
            existing_nomination = Nomination.objects.filter(
                ceremony=ceremony,
                category=category,
                nominee=user
            ).first()
            
            if existing_nomination:
                raise ValidationError(
                    f'You already have a nomination for {category.name} in {ceremony.name}. '
                    f'You can view or edit your existing nomination instead of creating a new one.'
                )
        
        return cleaned_data

    def clean_justification_statement(self):
        statement = self.cleaned_data.get('justification_statement', '')
        if not statement or statement.strip() == '':
            raise ValidationError('Statement of Purpose is required.')
        
        word_count = len(statement.split())
        if word_count < 500:
            raise ValidationError(f'Statement of Purpose must contain at least 500 words. Current word count: {word_count}.')
        return statement
    
    def clean_proposer_whatsapp(self):
        whatsapp = self.cleaned_data.get('proposer_whatsapp', '')
        if not whatsapp or whatsapp.strip() == '':
            raise ValidationError('Proposer WhatsApp Number is required.')
        
        # Remove any non-digit characters
        whatsapp = ''.join(filter(str.isdigit, whatsapp))
        
        # Validate length and format
        if len(whatsapp) != 10:
            raise ValidationError('Proposer WhatsApp Number must be exactly 10 digits.')
        
        # Check if it's a valid Indian mobile number
        if not whatsapp.startswith(('6', '7', '8', '9')):
            raise ValidationError('Please enter a valid Indian mobile number starting with 6, 7, 8, or 9.')
        
        return whatsapp
    
    def clean_nominee_mobile(self):
        mobile = self.cleaned_data.get('nominee_mobile', '')
        if not mobile or mobile.strip() == '':
            raise ValidationError('Nominee WhatsApp Number is required.')
        
        # Remove any non-digit characters
        mobile = ''.join(filter(str.isdigit, mobile))
        
        # Validate length and format
        if len(mobile) != 10:
            raise ValidationError('Nominee WhatsApp Number must be exactly 10 digits.')
        
        # Check if it's a valid Indian mobile number
        if not mobile.startswith(('6', '7', '8', '9')):
            raise ValidationError('Please enter a valid Indian mobile number starting with 6, 7, 8, or 9.')
        
        return mobile
    
    def clean_proposer_email(self):
        email = self.cleaned_data.get('proposer_email', '')
        if not email or email.strip() == '':
            raise ValidationError('Proposer Contact Email is required.')
        
        # Enhanced email validation
        import re
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            raise ValidationError('Please enter a valid email address.')
        
        # Check for common disposable email domains
        disposable_domains = ['tempmail.org', '10minutemail.com', 'guerrillamail.com', 'mailinator.com']
        domain = email.split('@')[1].lower()
        if domain in disposable_domains:
            raise ValidationError('Please use a valid email address, not a temporary one.')
        
        return email
    
    def clean_nominee_email(self):
        email = self.cleaned_data.get('nominee_email', '')
        if not email or email.strip() == '':
            raise ValidationError('Nominee Contact Email is required.')
        
        # Enhanced email validation
        import re
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            raise ValidationError('Please enter a valid email address.')
        
        # Check for common disposable email domains
        disposable_domains = ['tempmail.org', '10minutemail.com', 'guerrillamail.com', 'mailinator.com']
        domain = email.split('@')[1].lower()
        if domain in disposable_domains:
            raise ValidationError('Please use a valid email address, not a temporary one.')
        
        return email
    
    def clean_nominee_pincode(self):
        pincode = self.cleaned_data.get('nominee_pincode', '')
        if not pincode or pincode.strip() == '':
            raise ValidationError('Nominee Pincode is required.')
        
        # Remove any non-digit characters
        pincode = ''.join(filter(str.isdigit, pincode))
        
        # Validate length
        if len(pincode) != 6:
            raise ValidationError('Pincode must be exactly 6 digits.')
        
        # Check if it's a valid Indian pincode (should not start with 0)
        if pincode.startswith('0'):
            raise ValidationError('Please enter a valid Indian pincode.')
        
        return pincode
    
    def clean_justification_video_link(self):
        """Validate that the video link is from YouTube or Google Drive."""
        video_link = self.cleaned_data.get('justification_video_link', '')
        
        # If the field is empty, it's optional so return empty string
        if not video_link or video_link.strip() == '':
            return video_link
        
        # Convert to lowercase for easier validation
        link_lower = video_link.lower().strip()
        
        # YouTube link patterns
        youtube_patterns = [
            'youtube.com/watch',
            'youtu.be/',
            'youtube.com/embed/',
            'youtube.com/v/',
            'youtube.com/shorts/'
        ]
        
        # Google Drive link patterns
        drive_patterns = [
            'drive.google.com/file/d/',
            'drive.google.com/open?id=',
            'drive.google.com/uc?export=download&id=',
            'drive.google.com/uc?id='
        ]
        
        # Check if link matches any YouTube pattern
        is_youtube = any(pattern in link_lower for pattern in youtube_patterns)
        
        # Check if link matches any Google Drive pattern
        is_drive = any(pattern in link_lower for pattern in drive_patterns)
        
        if not (is_youtube or is_drive):
            raise ValidationError(
                'Only YouTube and Google Drive links are accepted. '
                'Please provide a valid YouTube video link or Google Drive file link.'
            )
        
        # Additional validation for YouTube links
        if is_youtube:
            # Check for valid YouTube video ID format
            import re
            youtube_id_pattern = r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/|youtube\.com\/shorts\/)([a-zA-Z0-9_-]{11})'
            match = re.search(youtube_id_pattern, link_lower)
            if not match:
                raise ValidationError(
                    'Invalid YouTube link format. Please provide a valid YouTube video URL.'
                )
        
        # Additional validation for Google Drive links
        if is_drive:
            # Check for valid Google Drive file ID format
            import re
            drive_id_pattern = r'(?:drive\.google\.com\/file\/d\/|drive\.google\.com\/open\?id=|drive\.google\.com\/uc\?export=download&id=|drive\.google\.com\/uc\?id=)([a-zA-Z0-9_-]{25,})'
            match = re.search(drive_id_pattern, link_lower)
            if not match:
                raise ValidationError(
                    'Invalid Google Drive link format. Please provide a valid Google Drive file URL.'
                )
        
        return video_link
    

class DocumentUploadForm(forms.ModelForm):
    class Meta:
        model = NominationDocument
        fields = ['file']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.doc,.docx,.jpg,.jpeg,.png'
            })
        }

    def clean_file(self):
        file = self.cleaned_data['file']

        # Check file size (max 10MB)
        if file.size > 10 * 1024 * 1024:
            raise ValidationError('File size cannot exceed 10MB.')

        # Check file extension
        allowed_extensions = ['.pdf', '.doc', '.docx', '.jpg', '.jpeg', '.png']
        file_extension = file.name.lower().split('.')[-1]
        if f'.{file_extension}' not in allowed_extensions:
            raise ValidationError(
                'Only PDF, DOC, DOCX, JPG, JPEG, and PNG files are allowed.'
            )

        return file


class JuryScoreForm(forms.ModelForm):
    # Individual scoring fields for better UX
    impact_score = forms.IntegerField(
        min_value=0, max_value=10,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0-10',
            'min': '0',
            'max': '10'
        }),
        help_text='Impact and Results (0-10)'
    )
    innovation_score = forms.IntegerField(
        min_value=0, max_value=10,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0-10',
            'min': '0',
            'max': '10'
        }),
        help_text='Innovation and Creativity (0-10)'
    )
    feasibility_score = forms.IntegerField(
        min_value=0, max_value=10,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0-10',
            'min': '0',
            'max': '10'
        }),
        help_text='Feasibility and Sustainability (0-10)'
    )
    documentation_score = forms.IntegerField(
        min_value=0, max_value=10,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0-10',
            'min': '0',
            'max': '10'
        }),
        help_text='Documentation and Presentation (0-10)'
    )
    
    class Meta:
        model = JuryScore
        fields = ['comments']
        widgets = {
            'comments': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Provide detailed feedback and comments about the nomination...'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Pre-populate scores if editing existing score
        if self.instance and self.instance.pk:
            criteria_scores = self.instance.criteria_scores or {}
            self.fields['impact_score'].initial = criteria_scores.get('impact', 0)
            self.fields['innovation_score'].initial = criteria_scores.get('innovation', 0)
            self.fields['feasibility_score'].initial = criteria_scores.get('feasibility', 0)
            self.fields['documentation_score'].initial = criteria_scores.get('documentation', 0)

    def clean(self):
        cleaned_data = super().clean()
        
        # Collect scores from individual fields
        criteria_scores = {
            'impact': cleaned_data.get('impact_score', 0),
            'innovation': cleaned_data.get('innovation_score', 0),
            'feasibility': cleaned_data.get('feasibility_score', 0),
            'documentation': cleaned_data.get('documentation_score', 0),
        }
        
        # Validate that at least one criterion has a score
        if all(score == 0 for score in criteria_scores.values()):
            raise ValidationError('Please provide scores for at least one criterion.')
        
        # Store the criteria scores in the cleaned data
        cleaned_data['criteria_scores'] = criteria_scores
        
        return cleaned_data


class NominationFilterForm(forms.Form):
    ceremony = forms.ModelChoiceField(
        queryset=Ceremony.objects.filter(is_active=True),
        required=False,
        empty_label="All Ceremonies",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.filter(is_active=True),
        required=False,
        empty_label="All Categories",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    status = forms.ChoiceField(
        choices=[('', 'All Statuses')] + Nomination.STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search nominations...'
        })
    )


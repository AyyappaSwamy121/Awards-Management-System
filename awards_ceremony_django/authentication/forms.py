from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm, PasswordResetForm, SetPasswordForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import authenticate
from .models import UserProfile, UserTask, AuditLog, SystemNotification, EmailTemplate, SystemSetting, BackupRecord, UserSession, FileUpload, NominationNotification
from nominations.models import JuryScore


class CustomUserCreationForm(UserCreationForm):
    """Custom user registration form with additional fields and validation."""
    
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email address'
        })
    )
    first_name = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your first name'
        })
    )
    last_name = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your last name'
        })
    )
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'password1', 'password2')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Customize field widgets and labels
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Choose a username'
        })
        self.fields['username'].help_text = 'Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.'
        
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Enter your password'
        })
        self.fields['password1'].help_text = 'Your password must contain at least 8 characters.'
        
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm your password'
        })
        self.fields['password2'].help_text = 'Enter the same password as before, for verification.'
        
        # Update labels
        self.fields['username'].label = 'Username'
        self.fields['email'].label = 'Email Address'
        self.fields['first_name'].label = 'First Name'
        self.fields['last_name'].label = 'Last Name'
        self.fields['password1'].label = 'Password'
        self.fields['password2'].label = 'Confirm Password'
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError('A user with this email address already exists.')
        return email
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
        return user


class CustomAuthenticationForm(AuthenticationForm):
    """Custom login form with improved styling and email/username support."""
    
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your username or email'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your password'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Username or Email'
        self.fields['password'].label = 'Password'
    
    def clean(self):
        username = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')
        
        if username and password:
            # Normalize username/email to lowercase for case-insensitive lookup
            username_lower = username.strip().lower()
            
            # Find user by email or username
            user = None
            if '@' in username_lower:
                # Try email first
                user = User.objects.filter(email__iexact=username_lower).first()
                if user:
                    username = user.username
                else:
                    raise ValidationError(
                        'No account found with this email address. '
                        'Please check your email or try using your username instead.'
                    )
            else:
                # Try username
                user = User.objects.filter(username__iexact=username_lower).first()
                if user:
                    username = user.username
                else:
                    raise ValidationError(
                        'No account found with this username. '
                        'Please check your username or try using your email address instead.'
                    )
            
            # Check if user is active
            if user and not user.is_active:
                raise ValidationError(
                    'Your account is not active. '
                    'Please check your email for an activation link or contact support.'
                )
            
            # Authenticate with the correct username
            self.user_cache = authenticate(self.request, username=username, password=password)
            
            if self.user_cache is None:
                raise ValidationError(
                    'The password you entered is incorrect. '
                    'Please check your password and try again. '
                    'If you recently reset your password, make sure you\'re using the new password.'
                )
            else:
                self.confirm_login_allowed(self.user_cache)
        
        return self.cleaned_data


class CustomPasswordResetForm(PasswordResetForm):
    """Custom password reset form."""
    
    email = forms.EmailField(
        max_length=254,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your email address'
        })
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].label = 'Email Address'


class CustomSetPasswordForm(SetPasswordForm):
    """Custom password set form for password reset confirmation."""
    
    new_password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter your new password'
        }),
        strip=False,
    )
    new_password2 = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm your new password'
        }),
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['new_password1'].label = 'New Password'
        self.fields['new_password2'].label = 'Confirm New Password'
        self.fields['new_password1'].help_text = 'Your password must contain at least 8 characters.'
        self.fields['new_password2'].help_text = 'Enter the same password as before, for verification.'


class UserProfileEditForm(forms.ModelForm):
    """Form for editing user profile information."""
    
    # User model fields
    first_name = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter first name'
        })
    )
    last_name = forms.CharField(
        max_length=30,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter last name'
        })
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email address'
        })
    )
    
    # Profile model fields
    organization = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter organization name'
        })
    )
    phone_number = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter phone number'
        })
    )
    bio = forms.CharField(
        max_length=500,
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Enter your bio'
        })
    )
    address = forms.CharField(
        max_length=300,
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Enter your address'
        })
    )
    role = forms.ChoiceField(
        choices=UserProfile.USER_ROLES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    profile_picture = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*'
        })
    )
    
    class Meta:
        model = UserProfile
        fields = ['organization', 'phone_number', 'bio', 'address', 'role', 'profile_picture']
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Store user instance
        self.user = user
        
        # Set initial values from user model
        if user:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name
            self.fields['email'].initial = user.email
            
            # Set profile instance if it exists
            if hasattr(user, 'profile'):
                self.instance = user.profile
        
        # Update labels
        self.fields['first_name'].label = 'First Name'
        self.fields['last_name'].label = 'Last Name'
        self.fields['email'].label = 'Email Address'
        self.fields['organization'].label = 'Organization'
        self.fields['phone_number'].label = 'Phone Number'
        self.fields['bio'].label = 'Bio'
        self.fields['address'].label = 'Address'
        self.fields['role'].label = 'Role'
        self.fields['profile_picture'].label = 'Profile Picture'
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        user = getattr(self, 'instance', None)
        
        # Check if email is already taken by another user
        if User.objects.filter(email=email).exclude(id=user.user.id if user else None).exists():
            raise ValidationError('A user with this email address already exists.')
        
        return email
    
    def save(self, commit=True):
        profile = super().save(commit=False)
        
        # Get or create profile
        user = getattr(self, 'user', None)
        if not user:
            # This should not happen, but handle it gracefully
            return None
            
        if not hasattr(user, 'profile'):
            # Create profile if it doesn't exist
            profile = UserProfile.objects.create(user=user)
        
        # Update profile fields
        profile.organization = self.cleaned_data.get('organization', '')
        profile.phone_number = self.cleaned_data.get('phone_number', '')
        profile.bio = self.cleaned_data.get('bio', '')
        profile.address = self.cleaned_data.get('address', '')
        profile.role = self.cleaned_data.get('role', 'regular_user')
        
        # Update user model fields
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        
        if commit:
            user.save()
            profile.save()
        
        return user 


class JuryScoreForm(forms.ModelForm):
    """Form for judges to submit scores for nominations"""
    
    # Scoring criteria with 0-10 scale
    impact_score = forms.FloatField(
        label="Impact & Achievements",
        min_value=0,
        max_value=10,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.5',
            'placeholder': 'Score from 0-10'
        }),
        help_text="Evaluate the nominee's impact and achievements in their field"
    )
    
    innovation_score = forms.FloatField(
        label="Innovation & Creativity",
        min_value=0,
        max_value=10,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.5',
            'placeholder': 'Score from 0-10'
        }),
        help_text="Assess the nominee's innovative approaches and creative solutions"
    )
    
    leadership_score = forms.FloatField(
        label="Leadership & Influence",
        min_value=0,
        max_value=10,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.5',
            'placeholder': 'Score from 0-10'
        }),
        help_text="Evaluate leadership qualities and influence on others"
    )
    
    sustainability_score = forms.FloatField(
        label="Sustainability & Future Impact",
        min_value=0,
        max_value=10,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.5',
            'placeholder': 'Score from 0-10'
        }),
        help_text="Assess long-term impact and sustainability of achievements"
    )
    
    comments = forms.CharField(
        label="Comments & Feedback",
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Provide constructive feedback and detailed comments...'
        }),
        help_text="Please provide detailed feedback explaining your scoring decisions"
    )
    
    conflict_of_interest = forms.BooleanField(
        label="Declare Conflict of Interest",
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        help_text="Check if you have any personal or professional relationship with the nominee"
    )
    
    conflict_details = forms.CharField(
        label="Conflict of Interest Details",
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Please describe any conflict of interest...'
        }),
        required=False,
        help_text="If you declared a conflict of interest, please provide details"
    )
    
    class Meta:
        model = JuryScore
        fields = ['comments', 'conflict_of_interest_declared', 'conflict_of_interest_details']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Set initial values from existing score if available
        if self.instance and self.instance.pk:
            criteria_scores = self.instance.get_criteria_scores()
            self.fields['impact_score'].initial = criteria_scores.get('impact', 5)
            self.fields['innovation_score'].initial = criteria_scores.get('innovation', 5)
            self.fields['leadership_score'].initial = criteria_scores.get('leadership', 5)
            self.fields['sustainability_score'].initial = criteria_scores.get('sustainability', 5)
            
            # Disable fields if score is finalized
            if self.instance.is_final:
                for field_name in ['impact_score', 'innovation_score', 'leadership_score', 'sustainability_score', 'comments']:
                    if field_name in self.fields:
                        self.fields[field_name].widget.attrs['disabled'] = 'disabled'
    
    def clean(self):
        cleaned_data = super().clean()
        
        # Validate that comments are provided
        comments = cleaned_data.get('comments')
        if not comments or len(comments.strip()) < 50:
            raise forms.ValidationError("Please provide detailed comments (minimum 50 characters)")
        
        # Validate conflict of interest details if declared
        conflict_declared = cleaned_data.get('conflict_of_interest')
        conflict_details = cleaned_data.get('conflict_details')
        if conflict_declared and not conflict_details:
            raise forms.ValidationError("Please provide details about the conflict of interest")
        
        return cleaned_data
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # Set criteria scores
        criteria_scores = {
            'impact': self.cleaned_data['impact_score'],
            'innovation': self.cleaned_data['innovation_score'],
            'leadership': self.cleaned_data['leadership_score'],
            'sustainability': self.cleaned_data['sustainability_score']
        }
        
        instance.set_criteria_scores(criteria_scores)
        instance.comments = self.cleaned_data['comments']
        instance.conflict_of_interest_declared = self.cleaned_data['conflict_of_interest']
        instance.conflict_of_interest_details = self.cleaned_data['conflict_details']
        
        if commit:
            instance.save()
        
        return instance 
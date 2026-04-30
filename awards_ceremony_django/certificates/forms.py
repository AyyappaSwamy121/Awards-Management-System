from django import forms
from django.core.exceptions import ValidationError
from .models import CertificateGeneration, CertificateTemplate
from ceremonies.models import Ceremony


class CertificateVerifyForm(forms.Form):
    VERIFICATION_METHODS = [
        ('certificate_id', 'Certificate ID'),
        ('email', 'Registered Email ID'),
        ('phone', 'Phone Number'),
        ('nominee_name', 'Nominee Name'),
    ]
    
    verification_method = forms.ChoiceField(
        choices=VERIFICATION_METHODS,
        initial='certificate_id',
        widget=forms.Select(attrs={
            'class': 'form-control form-select',
            'id': 'verification_method'
        })
    )
    
    certificate_id = forms.CharField(
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter Certificate ID (e.g., CERT-2024-001)',
            'id': 'certificate_id_field'
        })
    )
    
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter registered email address',
            'id': 'email_field'
        })
    )
    
    phone = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter phone number',
            'id': 'phone_field'
        })
    )
    
    nominee_name = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter nominee name',
            'id': 'nominee_name_field'
        })
    )
    
    def clean(self):
        cleaned_data = super().clean()
        verification_method = cleaned_data.get('verification_method')
        
        # Check if the selected field has a value
        if verification_method == 'certificate_id':
            if not cleaned_data.get('certificate_id'):
                raise ValidationError('Please enter a Certificate ID.')
            cleaned_data['certificate_id'] = cleaned_data['certificate_id'].strip().upper()
            if len(cleaned_data['certificate_id']) < 5:
                raise ValidationError('Certificate ID must be at least 5 characters long.')
        
        elif verification_method == 'email':
            if not cleaned_data.get('email'):
                raise ValidationError('Please enter a valid email address.')
        
        elif verification_method == 'phone':
            if not cleaned_data.get('phone'):
                raise ValidationError('Please enter a valid phone number.')
            # Basic phone number validation
            phone = cleaned_data['phone'].replace(' ', '').replace('-', '').replace('+', '')
            if not phone.isdigit() or len(phone) < 10:
                raise ValidationError('Please enter a valid phone number.')
        
        elif verification_method == 'nominee_name':
            if not cleaned_data.get('nominee_name'):
                raise ValidationError('Please enter a nominee name.')
            if len(cleaned_data['nominee_name'].strip()) < 2:
                raise ValidationError('Nominee name must be at least 2 characters long.')
        
        return cleaned_data


class CertificateGenerationForm(forms.ModelForm):
    class Meta:
        model = CertificateGeneration
        fields = ['ceremony', 'template']
        widgets = {
            'ceremony': forms.Select(attrs={'class': 'form-control'}),
            'template': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filter ceremonies to only those with winner nominations
        self.fields['ceremony'].queryset = Ceremony.objects.filter(
            nominations__status='winner'
        ).distinct()
        
        # Filter templates to only active ones
        self.fields['template'].queryset = CertificateTemplate.objects.filter(
            is_active=True
        )
        
        # Add help text
        self.fields['ceremony'].help_text = 'Only ceremonies with winner nominations are shown.'
        self.fields['template'].help_text = 'Select the certificate template to use.'
    
    def clean(self):
        cleaned_data = super().clean()
        ceremony = cleaned_data.get('ceremony')
        template = cleaned_data.get('template')
        
        if ceremony and template:
            # Check if there are any winner nominations for this ceremony
            winner_count = ceremony.nominations.filter(status='winner').count()
            if winner_count == 0:
                raise ValidationError('Selected ceremony has no winner nominations.')
            
            # Check if certificates have already been generated for this ceremony
            existing_generation = CertificateGeneration.objects.filter(
                ceremony=ceremony,
                status__in=['completed', 'in_progress']
            ).exists()
            
            if existing_generation:
                raise ValidationError(
                    'Certificates have already been generated or are being generated for this ceremony.'
                )
        
        return cleaned_data


class CertificateTemplateForm(forms.ModelForm):
    class Meta:
        model = CertificateTemplate
        fields = ['name', 'description', 'template_html', 'template_css', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Template Name'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Template Description'
            }),
            'template_html': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 15,
                'placeholder': 'HTML template content...'
            }),
            'template_css': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 10,
                'placeholder': 'CSS styles...'
            }),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean_template_html(self):
        html = self.cleaned_data['template_html']
        
        # Basic validation for required template variables
        required_vars = [
            '{{ recipient_name }}',
            '{{ award_title }}',
            '{{ ceremony_name }}',
            '{{ certificate_id }}'
        ]
        
        missing_vars = []
        for var in required_vars:
            if var not in html:
                missing_vars.append(var)
        
        if missing_vars:
            raise ValidationError(
                f'Template must include the following variables: {", ".join(missing_vars)}'
            )
        
        return html


class CertificateFilterForm(forms.Form):
    ceremony = forms.ModelChoiceField(
        queryset=Ceremony.objects.all(),
        required=False,
        empty_label="All Ceremonies",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    template = forms.ModelChoiceField(
        queryset=CertificateTemplate.objects.filter(is_active=True),
        required=False,
        empty_label="All Templates",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    verified = forms.ChoiceField(
        choices=[
            ('', 'All Certificates'),
            ('true', 'Verified Only'),
            ('false', 'Unverified Only')
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by certificate ID, recipient name...'
        })
    )


from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from ceremonies.models import Ceremony, Category
import json
import re


class Nomination(models.Model):
    """Model for award nominations"""
    
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('winner', 'Winner'),
    ]
    
    PAYMENT_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]
    
    # Basic information
    ceremony = models.ForeignKey(Ceremony, on_delete=models.CASCADE, related_name='nominations')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='nominations')
    nominee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='nominations_as_nominee')
    nominator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='nominations_as_nominator')
    
    # Nomination details
    company_name = models.CharField(max_length=200, blank=True)
    description = models.TextField()
    achievements = models.TextField(blank=True)
    
    # Supporting documents (stored as JSON)
    supporting_documents = models.JSONField(default=list, blank=True)
    
    # Status and review
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    
    # Timestamps and review info
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewer = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='reviewed_nominations'
    ) 
    
    # Judge assignment (supporting multiple judges)
    assigned_judges = models.ManyToManyField(
        User,
        related_name='assigned_nominations',
        blank=True,
        help_text="Judges assigned to review this nomination"
    )
    # Keep single judge field for backward compatibility
    assigned_judge = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='legacy_assigned_nominations',
        help_text="Primary judge assigned (legacy field)"
    )
    
    # New fields for enhanced nomination form
    INDUSTRY_CHOICES = [
        ('academic', 'Academic'),
        ('research', 'Research'),
        ('nonprofit', 'Non-Profit Entity / Social Service Sector'),
    ]
    PROPOSER_TYPE_CHOICES = [
        ('institutional', 'Institutional Nomination'),
        ('self_nomination', 'Self-Nomination'),
        ('external', 'External Nomination'),
    ]
    
    AWARD_NAME_CHOICES = [
        ('outstanding_leadership', 'Outstanding Leadership Legacy Award'),
        ('lifetime_achievement', 'Lifetime Achievement Award for Academic Leadership'),
        ('best_principal', 'Best Principal / Director / Leadership Award'),
        ('best_teacher', 'Best Teacher of the Year – Excellence in Teaching'),
        ('best_mentor', 'Best Mentor Award for Outstanding Contribution to Student Success'),
        ('excellence_leadership', 'Excellence in Leadership and Professional Development'),
        ('outstanding_liaison', 'Outstanding Liaison in Community Engagement'),
        ('excellence_research', 'Excellence in Research Contribution'),
        ('innovative_curriculum', 'Innovative Curriculum Developer Award'),
        ('excellence_engagement', 'Excellence in Student Engagement'),
        ('best_teacher_technical', 'Best Teacher in Technical Training / Vocational Training'),
        ('excellence_placement', 'Excellence in Student Placement and Career Development'),
        ('best_innovative_pedagogy', 'Best Innovative Pedagogy'),
    ]
    PREFIX_CHOICES = [
        ('dr', 'Dr'),
        ('shri', 'Shri'),
        ('smt', 'Smt'),
        ('other', 'Other'),
    ]
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other / Prefer not to say'),
    ]
    STATE_CHOICES = [
        ('andhra_pradesh', 'Andhra Pradesh'),
        ('arunachal_pradesh', 'Arunachal Pradesh'),
        ('assam', 'Assam'),
        ('bihar', 'Bihar'),
        ('chhattisgarh', 'Chhattisgarh'),
        ('goa', 'Goa'),
        ('gujarat', 'Gujarat'),
        ('haryana', 'Haryana'),
        ('himachal_pradesh', 'Himachal Pradesh'),
        ('jharkhand', 'Jharkhand'),
        ('karnataka', 'Karnataka'),
        ('kerala', 'Kerala'),
        ('madhya_pradesh', 'Madhya Pradesh'),
        ('maharashtra', 'Maharashtra'),
        ('manipur', 'Manipur'),
        ('meghalaya', 'Meghalaya'),
        ('mizoram', 'Mizoram'),
        ('nagaland', 'Nagaland'),
        ('odisha', 'Odisha'),
        ('punjab', 'Punjab'),
        ('rajasthan', 'Rajasthan'),
        ('sikkim', 'Sikkim'),
        ('tamil_nadu', 'Tamil Nadu'),
        ('telangana', 'Telangana'),
        ('tripura', 'Tripura'),
        ('uttar_pradesh', 'Uttar Pradesh'),
        ('uttarakhand', 'Uttarakhand'),
        ('west_bengal', 'West Bengal'),
        ('delhi', 'Delhi'),
        ('jammu_kashmir', 'Jammu and Kashmir'),
        ('ladakh', 'Ladakh'),
        ('puducherry', 'Puducherry'),
        ('chandigarh', 'Chandigarh'),
        ('dadra_nagar_haveli', 'Dadra and Nagar Haveli'),
        ('daman_diu', 'Daman and Diu'),
        ('lakshadweep', 'Lakshadweep'),
        ('andaman_nicobar', 'Andaman and Nicobar Islands'),
        ('other', 'Other'),
    ]

    industry = models.CharField(max_length=50, choices=INDUSTRY_CHOICES, blank=True)
    proposer_type = models.CharField(max_length=50, choices=PROPOSER_TYPE_CHOICES, blank=True, verbose_name="Proposer of the Award")
    award_name = models.CharField(max_length=100, choices=AWARD_NAME_CHOICES, blank=True, verbose_name="Award Name")

    # Award Proposer details (renamed from Nominator details)
    proposer_prefix = models.CharField(max_length=10, choices=PREFIX_CHOICES, blank=True, verbose_name="Prefix")
    proposer_full_name = models.CharField(max_length=200, blank=True, verbose_name="Full Name")
    proposer_position = models.CharField(max_length=200, blank=True, verbose_name="Position & Department")
    proposer_institution = models.CharField(max_length=200, blank=True, verbose_name="Institution / Organization Name")
    proposer_whatsapp = models.CharField(max_length=15, blank=True, verbose_name="WhatsApp Number")
    proposer_email = models.EmailField(blank=True, verbose_name="Contact Email")

    # Nominee details
    nominee_prefix = models.CharField(max_length=10, choices=PREFIX_CHOICES, blank=True)
    nominee_full_name = models.CharField(max_length=200, blank=True)
    nominee_gender = models.CharField(max_length=20, choices=GENDER_CHOICES, blank=True)
    nominee_position = models.CharField(max_length=200, blank=True)
    nominee_designation = models.CharField(max_length=200, blank=True)
    nominee_institution = models.CharField(max_length=200, blank=True)
    nominee_mobile = models.CharField(max_length=15, blank=True, verbose_name="WhatsApp Number")
    nominee_email = models.EmailField(blank=True)
    nominee_address = models.TextField(blank=True)
    nominee_city = models.CharField(max_length=100, blank=True)
    nominee_district = models.CharField(max_length=100, blank=True)
    nominee_state = models.CharField(max_length=50, choices=STATE_CHOICES, blank=True)
    nominee_pincode = models.CharField(max_length=10, blank=True)
    
    # Date fields (separate year and month)
    nominee_experience_year = models.PositiveIntegerField(blank=True, null=True, help_text="Year")
    nominee_experience_month = models.PositiveIntegerField(blank=True, null=True, help_text="Month", choices=[
        (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
        (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
        (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')
    ])

    # Documents (renamed from Uploads)
    nominee_photo = models.ImageField(upload_to='nominations/photos/', blank=True, null=True, help_text="Accepted formats: .jpg, .png. Max size: 1MB")
    nominee_resume = models.FileField(upload_to='nominations/resumes/', blank=True, null=True, help_text="Accepted format: .pdf. Max size: 5MB")

    # Justification
    justification_video_link = models.URLField(blank=True, help_text="Paste a public YouTube / Drive link if available.")
    justification_statement = models.TextField(blank=True, help_text="Please describe why the nominee deserves the award. Highlight achievements, contributions, and impact. Minimum: 500 words.")

    # Other Information
    other_awards = models.TextField(blank=True, help_text="List any received awards.")
    other_achievements = models.TextField(blank=True, help_text="Highlight additional accomplishments.")

    def clean(self):
        from django.core.exceptions import ValidationError
        
        # Validate mobile numbers (exactly 10 digits)
        if self.proposer_whatsapp:
            if not re.match(r'^\d{10}$', self.proposer_whatsapp):
                raise ValidationError({'proposer_whatsapp': 'WhatsApp number must be exactly 10 digits.'})
        
        if self.nominee_mobile:
            if not re.match(r'^\d{10}$', self.nominee_mobile):
                raise ValidationError({'nominee_mobile': 'WhatsApp number must be exactly 10 digits.'})
        
        # Validate justification statement (minimum 500 words)
        if self.justification_statement:
            word_count = len(self.justification_statement.split())
            if word_count < 500:
                raise ValidationError({'justification_statement': f'Statement of Purpose must contain at least 500 words. Current word count: {word_count}.'})
        
        # Validate nominee_photo
        if self.nominee_photo:
            if self.nominee_photo.size > 1024 * 1024:
                raise ValidationError({'nominee_photo': 'Photo must be below 1MB.'})
            if not self.nominee_photo.name.lower().endswith(('.jpg', '.jpeg', '.png')):
                raise ValidationError({'nominee_photo': 'Photo must be a JPG or PNG file.'})
        
        # Validate nominee_resume
        if self.nominee_resume:
            if self.nominee_resume.size > 5 * 1024 * 1024:
                raise ValidationError({'nominee_resume': 'Resume must be below 5MB.'})
            if not self.nominee_resume.name.lower().endswith('.pdf'):
                raise ValidationError({'nominee_resume': 'Resume must be a PDF file.'})
    
    class Meta:
        ordering = ['-submitted_at']
        unique_together = ['ceremony', 'category', 'nominee']
    
    def __str__(self):
        return f"{self.award_name} - {self.category.name}"
    
    def get_supporting_documents(self):
        """Get supporting documents as a list"""
        return self.supporting_documents if self.supporting_documents else []
    
    def add_supporting_document(self, file_url, original_name):
        """Add a supporting document"""
        if not self.supporting_documents:
            self.supporting_documents = []
        
        self.supporting_documents.append({
            'url': file_url,
            'original_name': original_name,
            'uploaded_at': timezone.now().isoformat()
        })
        self.save()
    
    def can_be_edited(self):
        """Check if nomination can be edited"""
        # Can only edit if pending and ceremony nominations are still open
        return (
            self.status == 'pending' and 
            self.ceremony.is_nomination_open()
        )
    
    def get_average_jury_score(self):
        """Get average jury score"""
        scores = self.jury_scores.all()
        if scores:
            total_score = sum(score.total_score for score in scores)
            return total_score / len(scores)
        return 0
    
    def get_jury_scores_summary(self):
        """Get summary of jury scores"""
        scores = self.jury_scores.all()
        return {
            'count': scores.count(),
            'average': self.get_average_jury_score(),
            'scores': [
                {
                    'jury_member': score.jury_member.get_full_name(),
                    'total_score': score.total_score,
                    'criteria_scores': score.get_criteria_scores(),
                    'comments': score.comments,
                    'scored_at': score.scored_at
                }
                for score in scores
            ]
        }
    
    def get_actual_payment_status(self):
        """Get the actual payment status from the related payment"""
        if hasattr(self, 'payment') and self.payment:
            if self.payment.status in ['completed', 'approved']:
                return 'paid'
            elif self.payment.status == 'failed':
                return 'failed'
            elif self.payment.status == 'pending':
                return 'pending'
            else:
                return self.payment_status
        return self.payment_status
    
    def get_payment_status_display(self):
        """Get payment status display with fallback to actual payment status"""
        actual_status = self.get_actual_payment_status()
        if actual_status == 'paid':
            return 'Paid'
        elif actual_status == 'pending':
            return 'Pending'
        elif actual_status == 'failed':
            return 'Failed'
        elif actual_status == 'refunded':
            return 'Refunded'
        else:
            return 'Pending'
    
    def is_ready_for_judging(self):
        """Check if nomination is ready for judge assignment"""
        return (
            self.status == 'approved' and 
            self.get_actual_payment_status() == 'paid'
        )
    
    def get_assigned_judges(self):
        """Get all assigned judges for this nomination"""
        return self.assigned_judges.all()
    
    def assign_judge(self, judge):
        """Assign a judge to this nomination"""
        if judge not in self.assigned_judges.all():
            self.assigned_judges.add(judge)
            # Update legacy field for backward compatibility
            if not self.assigned_judge:
                self.assigned_judge = judge
                self.save(update_fields=['assigned_judge'])
    
    def remove_judge(self, judge):
        """Remove a judge from this nomination"""
        self.assigned_judges.remove(judge)
        # Update legacy field if this was the primary judge
        if self.assigned_judge == judge:
            remaining_judges = self.assigned_judges.all()
            self.assigned_judge = remaining_judges.first() if remaining_judges.exists() else None
            self.save(update_fields=['assigned_judge'])
    
    def assign_to_all_judges(self):
        """Automatically assign nomination to all available judges"""
        from .models import JudgeProfile
        
        # Get all available judges
        available_judges = User.objects.filter(
            is_staff=True,
            is_active=True,
            judge_profile__is_available=True,
            judge_profile__auto_assign_enabled=True
        ).exclude(
            assigned_nominations=self
        )
        
        # Assign to all available judges
        for judge in available_judges:
            self.assign_judge(judge)
        
        return len(available_judges)
    
    def get_judge_scores(self):
        """Get all jury scores for this nomination"""
        return self.jury_scores.all()
    
    def get_average_final_score(self):
        """Get average final score from all judges"""
        scores = self.jury_scores.filter(final_score__isnull=False).values_list('final_score', flat=True)
        if scores:
            return sum(scores) / len(scores)
        return None
    
    def get_score_statistics(self):
        """Get comprehensive score statistics"""
        scores = self.jury_scores.filter(final_score__isnull=False)
        
        if not scores.exists():
            return {
                'total_judges': 0,
                'scored_judges': 0,
                'average_score': None,
                'highest_score': None,
                'lowest_score': None,
                'score_range': None
            }
        
        final_scores = [float(score.final_score) for score in scores]
        
        return {
            'total_judges': self.assigned_judges.count(),
            'scored_judges': len(final_scores),
            'average_score': sum(final_scores) / len(final_scores),
            'highest_score': max(final_scores),
            'lowest_score': min(final_scores),
            'score_range': max(final_scores) - min(final_scores)
        }


class JuryScore(models.Model):
    """Model for jury scoring of nominations with 4-parameter scoring system"""
    
    nomination = models.ForeignKey(Nomination, on_delete=models.CASCADE, related_name='jury_scores')
    jury_member = models.ForeignKey(User, on_delete=models.CASCADE, related_name='jury_scores')
    
    # 4 predefined scoring parameters (each max 10 points)
    parameter_1_score = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True, help_text="Parameter 1 Score (0-10)")
    parameter_2_score = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True, help_text="Parameter 2 Score (0-10)")
    parameter_3_score = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True, help_text="Parameter 3 Score (0-10)")
    parameter_4_score = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True, help_text="Parameter 4 Score (0-10)")
    
    # Automatically calculated final score (normalized to 0-10)
    final_score = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True, help_text="Final normalized score (0-10)")
    
    # Comments and feedback
    comments = models.TextField(blank=True, help_text="Judge's comments and feedback")
    text_feedback = models.TextField(blank=True, help_text="Additional detailed feedback")
    
    # Timestamps
    scored_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Conflict of interest declaration
    conflict_of_interest_declared = models.BooleanField(default=False, help_text="Judge declares personal knowledge of nominee")
    conflict_of_interest_details = models.TextField(blank=True, help_text="Details about conflict of interest if declared")
    
    # Review mode tracking
    reviewed_in_blind_mode = models.BooleanField(default=False, help_text="Whether review was done in blind mode")
    
    # Bias detection tracking
    score_deviation_from_average = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text="Deviation from average score")
    bias_flag = models.BooleanField(default=False, help_text="Flagged for potential bias")
    
    class Meta:
        unique_together = ['nomination', 'jury_member']
        ordering = ['-scored_at']
        verbose_name = "Jury Score"
        verbose_name_plural = "Jury Scores"
    
    def __str__(self):
        return f"{self.jury_member.get_full_name()} - {self.nomination.award_name} - {self.final_score or 'Not Scored'}"
    
    def save(self, *args, **kwargs):
        """Override save to automatically calculate final score"""
        self.calculate_final_score()
        super().save(*args, **kwargs)
    
    def calculate_final_score(self):
        """Calculate final normalized score from the 4 parameters"""
        scores = []
        
        # Collect valid scores (not None)
        if self.parameter_1_score is not None:
            scores.append(float(self.parameter_1_score))
        if self.parameter_2_score is not None:
            scores.append(float(self.parameter_2_score))
        if self.parameter_3_score is not None:
            scores.append(float(self.parameter_3_score))
        if self.parameter_4_score is not None:
            scores.append(float(self.parameter_4_score))
        
        # Calculate final score as average of all parameters
        if scores:
            total_score = sum(scores)
            self.final_score = total_score / len(scores)
        else:
            self.final_score = None
    
    def get_parameter_scores(self):
        """Get all parameter scores as a dictionary"""
        return {
            'parameter_1': self.parameter_1_score,
            'parameter_2': self.parameter_2_score,
            'parameter_3': self.parameter_3_score,
            'parameter_4': self.parameter_4_score,
            'final_score': self.final_score
        }
    
    def set_parameter_scores(self, scores_dict):
        """Set parameter scores from dictionary"""
        self.parameter_1_score = scores_dict.get('parameter_1')
        self.parameter_2_score = scores_dict.get('parameter_2')
        self.parameter_3_score = scores_dict.get('parameter_3')
        self.parameter_4_score = scores_dict.get('parameter_4')
        self.calculate_final_score()
        self.save()
    
    def is_complete(self):
        """Check if all 4 parameters have been scored"""
        return all([
            self.parameter_1_score is not None,
            self.parameter_2_score is not None,
            self.parameter_3_score is not None,
            self.parameter_4_score is not None
        ])
    
    def get_score_summary(self):
        """Get a summary of the scoring"""
        if not self.is_complete():
            return "Incomplete - Not all parameters scored"
        
        return f"Final Score: {self.final_score}/10"
    
    def calculate_bias_deviation(self):
        """Calculate deviation from average score for bias detection"""
        if not self.final_score:
            return None
        
        # Get average score for this nomination
        other_scores = JuryScore.objects.filter(
            nomination=self.nomination
        ).exclude(id=self.id).values_list('final_score', flat=True)
        
        if not other_scores:
            return None
        
        avg_score = sum(other_scores) / len(other_scores)
        deviation = abs(float(self.final_score) - avg_score)
        
        # Flag for bias if deviation is significant (>2 points)
        self.score_deviation_from_average = deviation
        self.bias_flag = deviation > 2.0
        self.save()
        
        return deviation
    
    def get_criteria_breakdown(self):
        """Get detailed breakdown of parameter scores"""
        return {
            'parameter_1': self.parameter_1_score or 0,
            'parameter_2': self.parameter_2_score or 0,
            'parameter_3': self.parameter_3_score or 0,
            'parameter_4': self.parameter_4_score or 0,
            'final_score': self.final_score or 0,
            'is_complete': self.is_complete()
        }


class JudgeProfile(models.Model):
    """Model for judge profiles with expertise mapping"""
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='judge_profile')
    
    # Expertise areas
    EXPERTISE_LEVEL_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('expert', 'Expert'),
        ('master', 'Master'),
    ]
    
    expertise_level = models.CharField(max_length=20, choices=EXPERTISE_LEVEL_CHOICES, default='intermediate')
    expertise_areas = models.JSONField(default=list, help_text="List of category IDs where judge has expertise")
    
    # Performance metrics
    total_reviews_completed = models.PositiveIntegerField(default=0)
    average_score_given = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    consistency_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Preferences
    prefers_blind_review = models.BooleanField(default=False, help_text="Prefer to review without nominee names")
    max_nominations_per_day = models.PositiveIntegerField(default=10, help_text="Maximum nominations to review per day")
    
    # Availability
    is_available = models.BooleanField(default=True, help_text="Whether judge is currently available for assignments")
    available_from = models.DateTimeField(null=True, blank=True)
    available_until = models.DateTimeField(null=True, blank=True)
    
    # Auto-assignment preferences
    auto_assign_enabled = models.BooleanField(default=True, help_text="Allow automatic nomination assignment")
    preferred_categories = models.JSONField(default=list, help_text="Preferred category IDs for assignments")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-total_reviews_completed']
    
    def __str__(self):
        return f"Judge Profile: {self.user.get_full_name()}"
    
    def get_expertise_categories(self):
        """Get category objects for expertise areas"""
        from ceremonies.models import Category
        return Category.objects.filter(id__in=self.expertise_areas)
    
    def can_review_category(self, category_id):
        """Check if judge can review a specific category"""
        return category_id in self.expertise_areas
    
    def update_performance_metrics(self):
        """Update performance metrics based on completed reviews"""
        scores = JuryScore.objects.filter(
            jury_member=self.user,
            is_final=True
        ).values_list('total_score', flat=True)
        
        if scores:
            self.total_reviews_completed = len(scores)
            self.average_score_given = sum(scores) / len(scores)
            
            # Calculate consistency (standard deviation)
            import statistics
            if len(scores) > 1:
                self.consistency_score = statistics.stdev(scores)
            else:
                self.consistency_score = 0
            
            self.save()
    
    def get_workload(self):
        """Get current workload (pending reviews)"""
        return Nomination.objects.filter(
            assigned_judge=self.user,
            status='approved'
        ).exclude(
            jury_scores__jury_member=self.user
        ).count()
    
    def is_available_for_assignment(self):
        """Check if judge is available for new assignments"""
        if not self.is_available:
            return False
        
        if self.available_from and timezone.now() < self.available_from:
            return False
        
        if self.available_until and timezone.now() > self.available_until:
            return False
        
        # Check daily limit
        today_reviews = JuryScore.objects.filter(
            jury_member=self.user,
            scored_at__date=timezone.now().date()
        ).count()
        
        return today_reviews < self.max_nominations_per_day


class NominationDocument(models.Model):
    """Model for nomination supporting documents"""
    
    nomination = models.ForeignKey(Nomination, on_delete=models.CASCADE, related_name='documents')
    file = models.FileField(upload_to='nominations/documents/')
    original_name = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField()
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.nomination.award_name} - {self.original_name}"
    
    def get_file_size_display(self):
        """Get human-readable file size"""
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"


class Archive(models.Model):
    """Model for ceremony archives"""
    
    ceremony = models.ForeignKey(Ceremony, on_delete=models.CASCADE, related_name='archives')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # Featured image for the archive
    featured_image = models.ImageField(upload_to='archives/featured/', blank=True, null=True)
    
    # Media content (stored as JSON)
    photos = models.JSONField(default=list, blank=True)  # List of photo URLs
    videos = models.JSONField(default=list, blank=True)  # List of video URLs
    
    # Winner information (stored as JSON)
    winners_data = models.JSONField(default=dict, blank=True)
    
    # Publishing
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-ceremony__event_date']
    
    def __str__(self):
        return f"{self.ceremony.name} Archive"
    
    def get_photos(self):
        """Get photos as list"""
        return self.photos if self.photos else []
    
    def get_videos(self):
        """Get videos as list"""
        return self.videos if self.videos else []
    
    def add_photo(self, photo_url, caption=""):
        """Add a photo to the archive"""
        if not self.photos:
            self.photos = []
        
        self.photos.append({
            'url': photo_url,
            'caption': caption,
            'uploaded_at': timezone.now().isoformat()
        })
        self.save()
    
    def add_video(self, video_url, title="", description=""):
        """Add a video to the archive"""
        if not self.videos:
            self.videos = []
        
        self.videos.append({
            'url': video_url,
            'title': title,
            'description': description,
            'uploaded_at': timezone.now().isoformat()
        })
        self.save()
    
    def get_winners_by_category(self):
        """Get winners organized by category"""
        winners = Nomination.objects.filter(
            ceremony=self.ceremony,
            status='winner'
        ).select_related('category', 'nominee')
        
        winners_by_category = {}
        for winner in winners:
            category_name = winner.category.name
            if category_name not in winners_by_category:
                winners_by_category[category_name] = []
            
            winners_by_category[category_name].append({
                'award_name': winner.award_name,
                'nominee_name': winner.nominee.get_full_name(),
                'company_name': winner.company_name,
                'description': winner.description,
            })
        
        return winners_by_category


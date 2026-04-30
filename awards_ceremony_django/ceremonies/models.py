from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta


class Ceremony(models.Model):
    """Model for award ceremonies"""
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    event_date = models.DateTimeField()
    venue = models.CharField(max_length=300, blank=True)
    
    # Nomination periods
    nomination_start_date = models.DateTimeField()
    nomination_end_date = models.DateTimeField()
    
    # Jury evaluation period
    jury_start_date = models.DateTimeField()
    jury_end_date = models.DateTimeField()
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Image
    image = models.ImageField(upload_to='ceremonies/images/', blank=True, null=True, help_text="Ceremony banner image")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Ceremonies"
        ordering = ['-event_date']
    
    def __str__(self):
        return self.name
    
    def is_nomination_open(self):
        """Check if nominations are currently open"""
        now = timezone.now()
        return self.nomination_start_date <= now <= self.nomination_end_date
    
    def is_jury_evaluation_open(self):
        """Check if jury evaluation is currently open"""
        now = timezone.now()
        return self.jury_start_date <= now <= self.jury_end_date
    
    def get_nomination_status(self):
        """Get current nomination status"""
        now = timezone.now()
        if now < self.nomination_start_date:
            return 'upcoming'
        elif now <= self.nomination_end_date:
            return 'open'
        else:
            return 'closed'
    
    def days_until_event(self):
        """Get days until the ceremony event"""
        if self.event_date:
            delta = self.event_date - timezone.now()
            return max(0, delta.days)
        return 0
    
    def get_statistics(self):
        """Get ceremony statistics"""
        from nominations.models import Nomination
        
        nominations = Nomination.objects.filter(ceremony=self)
        return {
            'total_nominations': nominations.count(),
            'pending_nominations': nominations.filter(status='pending').count(),
            'approved_nominations': nominations.filter(status='approved').count(),
            'winners': nominations.filter(status='winner').count(),
        }
    
    def get_categories(self):
        """Get unique categories for this ceremony"""
        from nominations.models import Nomination
        return Category.objects.filter(
            nominations__ceremony=self
        ).distinct()
    
    @property
    def categories_count(self):
        """Get count of unique categories for this ceremony"""
        return self.get_categories().count()


class Category(models.Model):
    """Model for award categories"""
    
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    sector = models.CharField(max_length=100, blank=True, verbose_name='Subcategory')  # Technology, Healthcare, Finance, etc.
    nomination_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_active = models.BooleanField(default=True)
    
    # Image field for category
    image = models.ImageField(upload_to='ceremonies/categories/', blank=True, null=True, help_text="Category image or icon")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def get_nomination_count(self, ceremony_id=None):
        """Get total nominations for this category"""
        from nominations.models import Nomination
        
        nominations = Nomination.objects.filter(category=self)
        if ceremony_id:
            nominations = nominations.filter(ceremony_id=ceremony_id)
        return nominations.count()
    
    def get_statistics(self, ceremony_id=None):
        """Get category statistics"""
        from nominations.models import Nomination
        
        nominations = Nomination.objects.filter(category=self)
        if ceremony_id:
            nominations = nominations.filter(ceremony_id=ceremony_id)
        
        return {
            'total_nominations': nominations.count(),
            'pending_nominations': nominations.filter(status='pending').count(),
            'approved_nominations': nominations.filter(status='approved').count(),
            'winners': nominations.filter(status='winner').count(),
        }


class Ticket(models.Model):
    """Model for ceremony tickets"""
    
    ceremony = models.ForeignKey(Ceremony, on_delete=models.CASCADE, related_name='tickets')
    ticket_type = models.CharField(max_length=100)  # Early Bird, VIP, Regular, etc.
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity_available = models.PositiveIntegerField(default=0)
    quantity_sold = models.PositiveIntegerField(default=0)
    sale_start_date = models.DateTimeField()
    sale_end_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['price']
    
    def __str__(self):
        return f"{self.ceremony.name} - {self.ticket_type}"
    
    def is_available(self):
        """Check if tickets are available for purchase"""
        now = timezone.now()
        return (
            self.is_active and
            self.sale_start_date <= now <= self.sale_end_date and
            self.quantity_available is not None and
            self.quantity_sold < self.quantity_available
        )
    
    def remaining_quantity(self):
        """Get remaining ticket quantity"""
        if self.quantity_available is None:
            return 0
        return max(0, self.quantity_available - self.quantity_sold)
    
    def is_sale_period_active(self):
        """Check if we're in the sale period"""
        now = timezone.now()
        return self.sale_start_date <= now <= self.sale_end_date


class TicketPurchase(models.Model):
    """Model for ticket purchases"""
    
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='purchases')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ticket_purchases')
    quantity = models.PositiveIntegerField()
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    qr_code = models.CharField(max_length=255, blank=True)  # QR code for ticket validation
    status = models.CharField(
        max_length=20, 
        choices=[
            ('active', 'Active'),
            ('used', 'Used'),
            ('cancelled', 'Cancelled'),
        ],
        default='active'
    )
    purchased_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-purchased_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.ticket.ticket_type} x{self.quantity}"
    
    def save(self, *args, **kwargs):
        if not self.qr_code:
            self.qr_code = self.generate_qr_code()
        super().save(*args, **kwargs)
    
    def generate_qr_code(self):
        """Generate QR code for ticket"""
        import uuid
        return str(uuid.uuid4())
    
    def get_qr_code_data(self):
        """Get QR code data for verification"""
        return {
            'purchase_id': self.id,
            'ticket_type': self.ticket.ticket_type,
            'ceremony': self.ticket.ceremony.name,
            'user': self.user.username,
            'quantity': self.quantity,
            'qr_code': self.qr_code
        }


class GalleryImage(models.Model):
    """Model for gallery images that only admins can manage"""
    
    title = models.CharField(max_length=255, help_text="Title for the image")
    image = models.ImageField(upload_to='gallery/', help_text="Upload an image for the gallery")
    description = models.TextField(blank=True, help_text="Optional description for the image")
    is_active = models.BooleanField(default=True, help_text="Whether this image should be displayed")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = "Gallery Image"
        verbose_name_plural = "Gallery Images"
    
    def __str__(self):
        return self.title
    
    def get_image_url(self):
        """Get the URL of the image"""
        if self.image:
            return self.image.url
        return None


from django.db import models
from django.contrib.auth.models import User


class VendorProfile(models.Model):
    CATEGORY_CHOICES = [
        ('catering', 'Catering'),
        ('decoration', 'Decoration'),
        ('photography', 'Photography'),
        ('dj_sound', 'DJ & Sound'),
        ('other', 'Other'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='vendor_profile')
    business_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    is_verified = models.BooleanField(default=False)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    review_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.business_name


class ServicePackage(models.Model):
    PRICING_UNIT_CHOICES = [
        ('per_event', 'Per Event'),
        ('per_plate', 'Per Plate'),
        ('per_hour', 'Per Hour'),
        ('per_day', 'Per Day'),
    ]

    vendor = models.ForeignKey(VendorProfile, on_delete=models.CASCADE, related_name='packages')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    pricing_unit = models.CharField(max_length=20, choices=PRICING_UNIT_CHOICES, default='per_event')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.vendor.business_name} - {self.title}"


class VendorEnquiry(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('quoted', 'Quoted'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
        ('booked', 'Booked'),
    ]

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vendor_enquiries')
    vendor = models.ForeignKey(VendorProfile, on_delete=models.CASCADE, related_name='enquiries')
    package = models.ForeignKey(ServicePackage, on_delete=models.SET_NULL, null=True, blank=True, related_name='enquiries')
    hall = models.ForeignKey('halls.Hall', on_delete=models.SET_NULL, null=True, blank=True, related_name='vendor_enquiries')
    event_date = models.DateField()
    requirements = models.TextField()
    quoted_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    quotation_note = models.TextField(blank=True)
    quoted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Enquiry from {self.customer.username} to {self.vendor.business_name}"


class Cart(models.Model):
    customer = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')
    booking = models.ForeignKey(
        'bookings.Booking',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='carts'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart for {self.customer.username}"


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    enquiry = models.ForeignKey(VendorEnquiry, on_delete=models.CASCADE, related_name='cart_items')
    added_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"CartItem: {self.enquiry}"

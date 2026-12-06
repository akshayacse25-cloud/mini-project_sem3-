from django.db import models
from django.contrib.auth.models import User


class Organisation(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('suspended', 'Suspended'),
        ('inactive', 'Inactive'),
    ]
    PLAN_CHOICES = [
        ('starter', 'Starter'),
        ('professional', 'Professional'),
        ('enterprise', 'Enterprise'),
    ]

    name = models.CharField(max_length=255)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='organisations')
    description = models.TextField(blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    website = models.URLField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    suspension_reason = models.TextField(blank=True)
    suspended_at = models.DateTimeField(null=True, blank=True)
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default='starter')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Location(models.Model):
    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name='locations')
    name = models.CharField(max_length=255)
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=10)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} - {self.city}"


class Amenity(models.Model):
    name = models.CharField(max_length=100, unique=True)
    icon = models.CharField(max_length=100, blank=True, help_text="CSS class for icon")

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = 'Amenities'


class Hall(models.Model):
    HALL_TYPE_CHOICES = [
        ('indoor', 'Indoor'),
        ('outdoor', 'Outdoor'),
        ('combined', 'Combined'),
    ]
    STATUS_CHOICES = [
        ('published', 'Published'),
        ('unpublished', 'Unpublished'),
        ('deactivated', 'Deactivated'),
    ]

    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE, related_name='halls')
    location = models.ForeignKey(Location, on_delete=models.SET_NULL, null=True, blank=True, related_name='halls')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    hall_type = models.CharField(max_length=20, choices=HALL_TYPE_CHOICES, default='indoor')
    capacity_min = models.IntegerField(default=0)
    capacity_max = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='unpublished')
    amenities = models.ManyToManyField(Amenity, blank=True, related_name='halls')
    base_price_weekday = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    base_price_weekend = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    hourly_rate = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cleaning_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    security_deposit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gst_rate = models.DecimalField(max_digits=5, decimal_places=2, default=18.00)
    parking_charge = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    generator_charge = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cancellation_policy = models.TextField(blank=True)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    review_count = models.IntegerField(default=0)
    event_types = models.CharField(max_length=255, blank=True, help_text="Comma-separated e.g. wedding,reception,conference")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def starting_price(self):
        return min(self.base_price_weekday, self.base_price_weekend)

    @property
    def primary_photo_url(self):
        photo = self.photos.filter(is_primary=True).first() or self.photos.first()
        if photo and photo.image:
            try:
                return photo.image.url
            except Exception:
                pass
        # Distinct high-quality stock photo mapping based on hall id
        idx = ((self.id - 1) % 11) + 1 if self.id else 1
        return f"/static/images/halls/hall_{idx}.webp"

    @property
    def photo_gallery_urls(self):
        # Returns 3-4 distinct photos for detail page galleries
        base_idx = ((self.id - 1) % 11) + 1 if self.id else 1
        indices = [
            base_idx,
            ((base_idx) % 11) + 1,
            ((base_idx + 1) % 11) + 1,
            ((base_idx + 2) % 11) + 1
        ]
        return [f"/static/images/halls/hall_{i}.webp" for i in indices]

    def __str__(self):
        return self.name


class HallPhoto(models.Model):
    hall = models.ForeignKey(Hall, on_delete=models.CASCADE, related_name='photos')
    image = models.ImageField(upload_to='hall_photos/')
    caption = models.CharField(max_length=255, blank=True)
    is_primary = models.BooleanField(default=False)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"Photo for {self.hall.name}"


class SeatingArrangement(models.Model):
    hall = models.ForeignKey(Hall, on_delete=models.CASCADE, related_name='seating_arrangements')
    name = models.CharField(max_length=100)
    capacity = models.IntegerField()

    def __str__(self):
        return f"{self.hall.name} - {self.name} ({self.capacity})"


class SavedHall(models.Model):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_halls')
    hall = models.ForeignKey(Hall, on_delete=models.CASCADE, related_name='saved_by')
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('customer', 'hall')

    def __str__(self):
        return f"{self.customer.username} saved {self.hall.name}"


class HallReview(models.Model):
    RATING_CHOICES = [(i, f"{i} Stars") for i in range(1, 6)]

    hall = models.ForeignKey(Hall, on_delete=models.CASCADE, related_name='reviews')
    booking = models.OneToOneField('bookings.Booking', on_delete=models.CASCADE, related_name='review')
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hall_reviews')
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES)
    title = models.CharField(max_length=150, blank=True)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Review #{self.id} on {self.hall.name} by {self.customer.username} ({self.rating}★)"

    @property
    def display_author_name(self):
        first = self.customer.first_name.strip()
        last = self.customer.last_name.strip()
        if first and last:
            return f"{first} {last[0].upper()}."
        elif first:
            return first
        return "Verified Customer"


from django.db import models
from django.contrib.auth.models import User


class Profile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('tenant_owner', 'Tenant Owner'),
        ('tenant_manager', 'Tenant Manager'),
        ('customer', 'Customer'),
        ('vendor', 'Vendor'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    phone = models.CharField(max_length=20, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    notification_email = models.BooleanField(default=True)
    notification_sms = models.BooleanField(default=False)
    managed_organisation = models.ForeignKey(
        'halls.Organisation',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managers'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.role}"


class CustomerPreference(models.Model):
    HALL_TYPE_CHOICES = [
        ('indoor', 'Indoor'),
        ('outdoor', 'Outdoor'),
        ('combined', 'Combined'),
    ]

    customer = models.OneToOneField(User, on_delete=models.CASCADE, related_name='preferences')
    preferred_city = models.CharField(max_length=100, blank=True)
    preferred_state = models.CharField(max_length=100, blank=True)
    min_budget = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    max_budget = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    min_guests = models.IntegerField(null=True, blank=True)
    max_guests = models.IntegerField(null=True, blank=True)
    preferred_hall_type = models.CharField(max_length=20, choices=HALL_TYPE_CHOICES, blank=True)
    weight_budget = models.IntegerField(default=20)
    weight_capacity = models.IntegerField(default=20)
    weight_proximity = models.IntegerField(default=20)
    weight_amenities = models.IntegerField(default=20)
    weight_ratings = models.IntegerField(default=20)

    def __str__(self):
        return f"Preferences for {self.customer.username}"

from django.db import models
from django.contrib.auth.models import User


class Booking(models.Model):
    EVENT_TYPE_CHOICES = [
        ('wedding', 'Wedding'),
        ('reception', 'Reception'),
        ('conference', 'Conference'),
        ('birthday', 'Birthday'),
        ('anniversary', 'Anniversary'),
        ('exhibition', 'Exhibition'),
        ('other', 'Other'),
    ]
    SLOT_CHOICES = [
        ('full_day', 'Full Day'),
        ('morning', 'Morning'),
        ('evening', 'Evening'),
        ('hourly', 'Hourly'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]

    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    hall = models.ForeignKey('halls.Hall', on_delete=models.CASCADE, related_name='bookings')
    event_date = models.DateField()
    event_type = models.CharField(max_length=20, choices=EVENT_TYPE_CHOICES)
    slot = models.CharField(max_length=20, choices=SLOT_CHOICES, default='full_day')
    guest_count = models.IntegerField()
    hours = models.IntegerField(null=True, blank=True, help_text="Number of hours for hourly bookings")
    start_time = models.TimeField(null=True, blank=True, help_text="Start time of event")
    end_time = models.TimeField(null=True, blank=True, help_text="End time of event")
    hall_charge = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cleaning_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    parking_charge = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    security_deposit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    rejection_reason = models.TextField(blank=True)
    special_requirements = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Booking #{self.pk} - {self.customer.username} - {self.hall.name}"


class Invoice(models.Model):
    PAYMENT_STATUS_CHOICES = [
        ('unpaid', 'Unpaid'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
    ]

    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name='invoice')
    invoice_number = models.CharField(max_length=50, unique=True)
    invoice_date = models.DateField(auto_now_add=True)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    vendor_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='unpaid')
    payment_date = models.DateTimeField(null=True, blank=True)
    vendor_enquiries = models.ManyToManyField('vendors.VendorEnquiry', blank=True, related_name='invoices')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Invoice {self.invoice_number}"

import datetime
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User

from accounts.models import Profile
from halls.models import Organisation, Location, Hall
from bookings.models import Booking, Invoice
from bookings.forms import BookingRequestForm
from vendors.models import VendorProfile, VendorEnquiry, Cart, CartItem


class BookingBusinessRulesTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.future_date = datetime.date.today() + datetime.timedelta(days=10)

        # Users & Profiles
        self.customer1 = User.objects.create_user(username='cust1', password='pw')
        Profile.objects.filter(user=self.customer1).update(role='customer')
        if not hasattr(self.customer1, 'profile'):
            Profile.objects.create(user=self.customer1, role='customer')

        self.customer2 = User.objects.create_user(username='cust2', password='pw')
        Profile.objects.filter(user=self.customer2).update(role='customer')
        if not hasattr(self.customer2, 'profile'):
            Profile.objects.create(user=self.customer2, role='customer')

        self.owner1 = User.objects.create_user(username='owner1', password='pw')
        Profile.objects.filter(user=self.owner1).update(role='tenant_owner')
        if not hasattr(self.owner1, 'profile'):
            Profile.objects.create(user=self.owner1, role='tenant_owner')

        self.owner2 = User.objects.create_user(username='owner2', password='pw')
        Profile.objects.filter(user=self.owner2).update(role='tenant_owner')
        if not hasattr(self.owner2, 'profile'):
            Profile.objects.create(user=self.owner2, role='tenant_owner')

        # Orgs, Locations, Halls
        self.org1 = Organisation.objects.create(name='Org 1', owner=self.owner1, status='active')
        self.org2 = Organisation.objects.create(name='Org 2', owner=self.owner2, status='active')
        self.org_suspended = Organisation.objects.create(name='Org Susp', owner=self.owner2, status='suspended')

        self.loc1 = Location.objects.create(
            organisation=self.org1, name='Loc 1', address='123 St', city='CityA', state='StateA', pincode='111111', is_active=True
        )
        self.hall1 = Hall.objects.create(
            organisation=self.org1, location=self.loc1, name='Hall 1', hall_type='banquet',
            capacity_min=50, capacity_max=200, base_price_weekday=Decimal('10000.00'),
            base_price_weekend=Decimal('15000.00'), hourly_rate=Decimal('0.00'),
            cleaning_fee=Decimal('1000.00'), security_deposit=Decimal('2000.00'),
            parking_charge=Decimal('500.00'), gst_rate=Decimal('18.00'), status='published'
        )
        self.hall_hourly = Hall.objects.create(
            organisation=self.org1, location=self.loc1, name='Hall Hourly', hall_type='conference',
            capacity_min=10, capacity_max=100, base_price_weekday=Decimal('5000.00'),
            base_price_weekend=Decimal('7000.00'), hourly_rate=Decimal('1000.00'),
            cleaning_fee=Decimal('500.00'), security_deposit=Decimal('1000.00'),
            parking_charge=Decimal('0.00'), gst_rate=Decimal('18.00'), status='published'
        )
        self.hall_suspended = Hall.objects.create(
            organisation=self.org_suspended, name='Hall Susp', hall_type='banquet',
            capacity_min=10, capacity_max=100, base_price_weekday=Decimal('5000.00'),
            base_price_weekend=Decimal('7000.00'), status='published'
        )

    def test_non_customer_cannot_create_booking(self):
        self.client.login(username='owner1', password='pw')
        resp = self.client.post(reverse('bookings:book', args=[self.hall1.pk]), {
            'event_date': self.future_date.isoformat(),
            'event_type': 'wedding',
            'slot': 'full_day',
            'guest_count': 100,
        })
        self.assertEqual(Booking.objects.count(), 0)
        self.assertRedirects(resp, reverse('halls:detail', args=[self.hall1.pk]))

    def test_guest_count_exceeding_capacity_rejected(self):
        form = BookingRequestForm(data={
            'event_date': self.future_date.isoformat(),
            'event_type': 'wedding',
            'slot': 'full_day',
            'guest_count': 250,
        }, hall=self.hall1)
        self.assertFalse(form.is_valid())
        self.assertIn('guest_count', form.errors)

    def test_hourly_booking_without_hourly_rate_rejected(self):
        form = BookingRequestForm(data={
            'event_date': self.future_date.isoformat(),
            'event_type': 'conference',
            'slot': 'hourly',
            'guest_count': 60,
            'start_time': '10:00',
            'hours': 3,
        }, hall=self.hall1)
        self.assertFalse(form.is_valid())

    def test_hourly_booking_past_midnight_rejected(self):
        form = BookingRequestForm(data={
            'event_date': self.future_date.isoformat(),
            'event_type': 'conference',
            'slot': 'hourly',
            'guest_count': 50,
            'start_time': '22:00',
            'hours': 4,
        }, hall=self.hall_hourly)
        self.assertFalse(form.is_valid())
        self.assertIn('hours', form.errors)

    def test_pending_booking_cannot_checkout_or_pay(self):
        booking = Booking.objects.create(
            customer=self.customer1, hall=self.hall1, event_date=self.future_date,
            event_type='wedding', slot='full_day', guest_count=100, status='pending'
        )
        cart, _ = Cart.objects.get_or_create(customer=self.customer1)
        cart.booking = booking
        cart.save()

        self.client.login(username='cust1', password='pw')
        resp_checkout = self.client.get(reverse('bookings:checkout'))
        self.assertRedirects(resp_checkout, reverse('bookings:cart'))

        resp_pay = self.client.post(reverse('bookings:payment_success'))
        self.assertRedirects(resp_pay, reverse('bookings:cart'))
        self.assertEqual(Invoice.objects.count(), 0)

    def test_approved_booking_completes_simulated_payment_and_idempotency(self):
        booking = Booking.objects.create(
            customer=self.customer1, hall=self.hall1, event_date=self.future_date,
            event_type='wedding', slot='full_day', guest_count=100, status='approved'
        )
        cart, _ = Cart.objects.get_or_create(customer=self.customer1)
        cart.booking = booking
        cart.save()

        vendor_user = User.objects.create_user(username='vend1', password='pw')
        vendor = VendorProfile.objects.create(
            user=vendor_user, business_name='Decor Co', category='decoration', city='CityA', state='StateA'
        )
        enq_in_cart = VendorEnquiry.objects.create(
            customer=self.customer1, vendor=vendor, hall=self.hall1,
            event_date=self.future_date, requirements='Flowers', status='accepted', quoted_price=Decimal('5000.00')
        )
        # Unrelated accepted enquiry on same date not in cart
        enq_not_in_cart = VendorEnquiry.objects.create(
            customer=self.customer1, vendor=vendor, hall=self.hall1,
            event_date=self.future_date, requirements='Lights', status='accepted', quoted_price=Decimal('3000.00')
        )
        CartItem.objects.create(cart=cart, enquiry=enq_in_cart)

        self.client.login(username='cust1', password='pw')
        resp1 = self.client.post(reverse('bookings:payment_success'))
        self.assertEqual(Invoice.objects.count(), 1)
        inv = Invoice.objects.first()
        self.assertRedirects(resp1, reverse('bookings:invoice', args=[inv.pk]))
        self.assertEqual(list(inv.vendor_enquiries.all()), [enq_in_cart])
        self.assertNotIn(enq_not_in_cart, inv.vendor_enquiries.all())

        # Repeated payment does not alter invoice or create a second one
        orig_grand_total = inv.grand_total
        orig_inv_num = inv.invoice_number
        resp2 = self.client.post(reverse('bookings:payment_success'))
        self.assertEqual(Invoice.objects.count(), 1)
        inv.refresh_from_db()
        self.assertEqual(inv.grand_total, orig_grand_total)
        self.assertEqual(inv.invoice_number, orig_inv_num)
        self.assertRedirects(resp2, reverse('bookings:invoice', args=[inv.pk]))

    def test_customer_cannot_access_other_customer_booking_or_invoice(self):
        booking = Booking.objects.create(
            customer=self.customer1, hall=self.hall1, event_date=self.future_date,
            event_type='wedding', slot='full_day', guest_count=100, status='approved'
        )
        inv = Invoice.objects.create(booking=booking, invoice_number='INV-TEST-1', grand_total=Decimal('100.00'), payment_status='paid')

        self.client.login(username='cust2', password='pw')
        resp_b = self.client.get(reverse('bookings:detail', args=[booking.pk]))
        self.assertRedirects(resp_b, reverse('bookings:my_bookings'))

        resp_i = self.client.get(reverse('bookings:invoice', args=[inv.pk]))
        self.assertEqual(resp_i.status_code, 302)

    def test_tenant_cannot_approve_or_reject_other_tenant_booking(self):
        booking = Booking.objects.create(
            customer=self.customer1, hall=self.hall1, event_date=self.future_date,
            event_type='wedding', slot='full_day', guest_count=100, status='pending'
        )
        self.client.login(username='owner2', password='pw')
        self.client.get(reverse('bookings:approve_booking', args=[booking.pk]))
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'pending')

        self.client.post(reverse('bookings:reject_booking', args=[booking.pk]), {'rejection_reason': 'No'})
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'pending')

    def test_non_pending_booking_cannot_be_approved_or_rejected(self):
        booking = Booking.objects.create(
            customer=self.customer1, hall=self.hall1, event_date=self.future_date,
            event_type='wedding', slot='full_day', guest_count=100, status='cancelled'
        )
        self.client.login(username='owner1', password='pw')
        self.client.get(reverse('bookings:approve_booking', args=[booking.pk]))
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'cancelled')

        self.client.post(reverse('bookings:reject_booking', args=[booking.pk]), {'rejection_reason': 'No'})
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'cancelled')

    def test_suspended_organisation_cannot_receive_bookings(self):
        self.client.login(username='cust1', password='pw')
        resp = self.client.get(reverse('bookings:book', args=[self.hall_suspended.pk]))
        self.assertEqual(resp.status_code, 404)

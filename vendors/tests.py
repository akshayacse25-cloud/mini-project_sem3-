import datetime
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User

from accounts.models import Profile
from halls.models import Organisation, Hall
from vendors.models import VendorProfile, ServicePackage, VendorEnquiry


class VendorBusinessRulesTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.future_date = datetime.date.today() + datetime.timedelta(days=12)

        self.customer = User.objects.create_user(username='vcust', password='pw')
        Profile.objects.filter(user=self.customer).update(role='customer')
        if not hasattr(self.customer, 'profile'):
            Profile.objects.create(user=self.customer, role='customer')

        self.vuser1 = User.objects.create_user(username='vuser1', password='pw')
        self.vuser2 = User.objects.create_user(username='vuser2', password='pw')
        self.vendor1 = VendorProfile.objects.create(
            user=self.vuser1, business_name='Vendor 1', category='catering', city='CityA', state='StateA'
        )
        self.vendor2 = VendorProfile.objects.create(
            user=self.vuser2, business_name='Vendor 2', category='catering', city='CityA', state='StateA'
        )
        self.pkg_vendor2 = ServicePackage.objects.create(
            vendor=self.vendor2, title='V2 Pkg', price=Decimal('1000.00'), is_active=True
        )

    def test_unquoted_enquiry_cannot_be_accepted(self):
        enq = VendorEnquiry.objects.create(
            customer=self.customer, vendor=self.vendor1, event_date=self.future_date,
            requirements='Catering', status='pending'
        )
        self.client.login(username='vcust', password='pw')
        self.client.post(reverse('vendors:respond_quotation', args=[enq.pk]), {'action': 'accept'})
        enq.refresh_from_db()
        self.assertEqual(enq.status, 'pending')

    def test_enquiry_with_wrong_package_ownership_rejected(self):
        self.client.login(username='vcust', password='pw')
        self.client.post(reverse('vendors:submit_enquiry'), {
            'vendor_id': self.vendor1.pk,
            'package_id': self.pkg_vendor2.pk,
            'event_date': self.future_date.isoformat(),
            'requirements': 'Need food',
        })
        self.assertEqual(VendorEnquiry.objects.count(), 0)

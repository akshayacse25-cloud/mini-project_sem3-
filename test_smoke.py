import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hallbooking.settings')
django.setup()

from django.test import Client
from django.contrib.auth.models import User
from halls.models import Hall
from bookings.models import Booking, Invoice

def run_tests():
    client = Client()
    print("=" * 60)
    print("STARTING COMPREHENSIVE SMOKE TESTS...")
    print("=" * 60)

    first_hall = Hall.objects.first()
    h1_id = first_hall.id if first_hall else 1
    h2_id = Hall.objects.all()[1].id if Hall.objects.count() > 1 else h1_id

    first_booking = Booking.objects.first()
    b_id = first_booking.id if first_booking else 1

    first_invoice = Invoice.objects.first()
    inv_id = first_invoice.id if first_invoice else 1

    # 1. Public Unauthenticated Routes
    print("\n--- 1. Testing Public Routes ---")
    urls_public = [
        ('/', "Homepage"),
        ('/halls/', "Halls Discovery"),
        (f'/halls/{h1_id}/', f"Hall Detail (Hall #{h1_id})"),
        (f'/halls/compare/?h1={h1_id}&h2={h2_id}', f"Hall Comparison (Hall #{h1_id} vs #{h2_id})"),
        ('/accounts/login/', "Login Page"),
        ('/accounts/register/', "Registration Choice"),
        ('/accounts/register/customer/', "Customer Registration"),
        ('/accounts/register/vendor/', "Vendor Registration"),
        ('/accounts/register/tenant/', "Tenant Owner Registration"),
    ]
    for url, desc in urls_public:
        res = client.get(url)
        assert res.status_code == 200, f"FAILED {desc}: {res.status_code} on {url}"
        print(f"  [PASS] {desc} -> {res.status_code}")

    # Check unauthenticated booking redirect
    res_book = client.get(f'/bookings/book/{h1_id}/')
    assert res_book.status_code == 302 and '/accounts/login/' in res_book.url, f"FAILED unauthenticated book redirect: {res_book.status_code}"
    print("  [PASS] Unauthenticated Booking Request -> Redirects to Login with ?next=")

    # Test Customer Registration Post & Auto-Login
    print("\n--- Testing Public Customer Registration & Auto-Login ---")
    reg_email = f"test_reg_customer_{h1_id}@example.com"
    User.objects.filter(email=reg_email).delete()
    res_reg = client.post('/accounts/register/customer/', {
        'first_name': 'Testy',
        'last_name': 'Host',
        'email': reg_email,
        'phone': '+91 99999 88888',
        'password1': 'CustomerSecurePass123!',
        'password2': 'CustomerSecurePass123!',
    }, follow=False)
    assert res_reg.status_code == 302, f"Expected 302 redirect on registration, got {res_reg.status_code}"
    assert res_reg.url == '/dashboard/customer/', f"Expected redirect to /dashboard/customer/, got {res_reg.url}"
    created_user = User.objects.filter(email=reg_email).first()
    assert created_user is not None, "Registered user was not created in database!"
    assert hasattr(created_user, 'profile') and created_user.profile.role == 'customer', f"Incorrect profile role: {getattr(created_user.profile, 'role', None)}"
    assert created_user.profile.phone == '+91 99999 88888', "Phone number was not saved to profile!"
    print(f"  [PASS] Successfully registered customer {reg_email} with role 'customer' and redirected to {res_reg.url}")
    client.logout()

    # Test next= redirect preservation on customer registration
    reg_email_next = f"test_reg_customer_next_{h1_id}@example.com"
    User.objects.filter(email=reg_email_next).delete()
    target_book_url = f'/bookings/book/{h1_id}/'
    res_reg_next = client.post(f'/accounts/register/customer/?next={target_book_url}', {
        'first_name': 'Booking',
        'last_name': 'Guest',
        'email': reg_email_next,
        'phone': '+91 88888 77777',
        'password1': 'CustomerSecurePass123!',
        'password2': 'CustomerSecurePass123!',
    }, follow=False)
    assert res_reg_next.status_code == 302 and res_reg_next.url == target_book_url, f"Expected redirect to {target_book_url}, got {res_reg_next.url}"
    print(f"  [PASS] Customer registration with ?next= preserved redirect to {target_book_url}")
    client.logout()

    # 2. Customer Workflow
    print("\n--- 2. Testing Customer Role (customer@example.com) ---")
    login_ok = client.login(username='customer@example.com', password='CustomerPass123!')
    assert login_ok, "Customer login failed!"
    print("  [PASS] Logged in as customer@example.com")

    customer_urls = [
        ('/accounts/dashboard/', 302, "Dashboard Redirection to Customer"),
        ('/dashboard/customer/', 200, "Customer Dashboard"),
        ('/bookings/my-bookings/', 200, "My Bookings"),
        (f'/bookings/{b_id}/', 200, f"Booking Detail (#{b_id})"),
        ('/bookings/cart/', 200, "Unified Event Cart"),
        ('/bookings/checkout/', 200, "Demo Checkout Page"),
        (f'/bookings/invoice/{inv_id}/', 200, f"GST Tax Invoice (#{inv_id})"),
        ('/vendors/my-enquiries/', 200, "Customer Vendor Quotes"),
        ('/halls/saved/', 200, "Shortlisted Venues"),
        ('/accounts/preferences/', 200, "Match Preferences Scoring"),
        ('/accounts/profile/', 200, "Profile Settings"),
    ]
    for url, exp_code, desc in customer_urls:
        res = client.get(url)
        assert res.status_code == exp_code, f"FAILED {desc}: Expected {exp_code}, got {res.status_code}"
        print(f"  [PASS] {desc} -> {res.status_code}")
    client.logout()

    # 3. Vendor Workflow
    print("\n--- 3. Testing Vendor Role (vendor@royaldecor.com) ---")
    login_ok = client.login(username='vendor@royaldecor.com', password='VendorPass123!')
    assert login_ok, "Vendor login failed!"
    print("  [PASS] Logged in as vendor@royaldecor.com")

    vendor_urls = [
        ('/accounts/dashboard/', 302, "Dashboard Redirection to Vendor"),
        ('/vendors/dashboard/', 200, "Vendor Portal Dashboard"),
        ('/vendors/services/', 200, "My Service Packages"),
        ('/vendors/services/new/', 200, "Add Package Form"),
        ('/vendors/enquiries/', 200, "Client Enquiries & Quotes"),
        ('/vendors/profile/', 200, "Vendor Business Profile"),
    ]
    for url, exp_code, desc in vendor_urls:
        res = client.get(url)
        assert res.status_code == exp_code, f"FAILED {desc}: Expected {exp_code}, got {res.status_code}"
        print(f"  [PASS] {desc} -> {res.status_code}")
    client.logout()

    # 4. Tenant Owner & Manager Workflow
    print("\n--- 4. Testing Tenant Owner (owner@grandpalace.com) ---")
    login_ok = client.login(username='owner@grandpalace.com', password='OwnerPass123!')
    assert login_ok, "Tenant Owner login failed!"
    print("  [PASS] Logged in as owner@grandpalace.com")

    tenant_urls = [
        ('/accounts/dashboard/', 302, "Dashboard Redirection to Tenant"),
        ('/dashboard/tenant/', 200, "Tenant Overview Dashboard"),
        ('/dashboard/tenant/halls/', 200, "Manage Halls Catalog"),
        ('/dashboard/tenant/halls/new/', 200, "Create New Hall Form"),
        ('/dashboard/tenant/locations/', 200, "Business Locations"),
        ('/bookings/manage/', 200, "Customer Booking Requests"),
    ]
    for url, exp_code, desc in tenant_urls:
        res = client.get(url)
        assert res.status_code == exp_code, f"FAILED {desc}: Expected {exp_code}, got {res.status_code}"
        print(f"  [PASS] {desc} -> {res.status_code}")
    client.logout()

    # 5. Platform Administrator Workflow
    print("\n--- 5. Testing Platform Administrator (admin@hallbooking.com) ---")
    login_ok = client.login(username='admin@hallbooking.com', password='AdminPass123!')
    assert login_ok, "Admin login failed!"
    print("  [PASS] Logged in as admin@hallbooking.com")

    admin_urls = [
        ('/accounts/dashboard/', 302, "Dashboard Redirection to Admin"),
        ('/dashboard/admin/', 200, "Platform Admin Console (MRR & Tenants)"),
    ]
    for url, exp_code, desc in admin_urls:
        res = client.get(url)
        assert res.status_code == exp_code, f"FAILED {desc}: Expected {exp_code}, got {res.status_code}"
        print(f"  [PASS] {desc} -> {res.status_code}")
    client.logout()

    print("\n" + "=" * 60)
    print("ALL SMOKE TESTS COMPLETED SUCCESSFULLY (30+ CHECKS PASSED)!")
    print("=" * 60)

if __name__ == '__main__':
    run_tests()

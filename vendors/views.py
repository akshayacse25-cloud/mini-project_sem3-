import datetime
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Sum, Q

from .models import VendorProfile, ServicePackage, VendorEnquiry, Cart, CartItem
from .forms import VendorProfileForm, ServicePackageForm, QuotationResponseForm
from halls.models import Hall


def get_vendor_or_redirect(user):
    if not hasattr(user, 'vendor_profile'):
        return None
    return user.vendor_profile


@login_required
def dashboard(request):
    vendor = get_vendor_or_redirect(request.user)
    if not vendor:
        messages.error(request, "Access restricted to vendor accounts.")
        return redirect('accounts:dashboard')

    enquiries = vendor.enquiries.select_related('customer', 'package', 'hall').order_by('-created_at')
    
    total_packages = vendor.packages.count()
    pending_enquiries = enquiries.filter(status='pending').count()
    quoted_enquiries = enquiries.filter(status='quoted').count()
    accepted_bookings = enquiries.filter(status__in=['accepted', 'booked']).count()

    return render(request, 'vendors/vendor_dashboard.html', {
        'vendor': vendor,
        'total_packages': total_packages,
        'pending_enquiries': pending_enquiries,
        'quoted_enquiries': quoted_enquiries,
        'accepted_bookings': accepted_bookings,
        'recent_enquiries': enquiries[:6],
    })


@login_required
def profile_view(request):
    vendor = get_vendor_or_redirect(request.user)
    if not vendor:
        return redirect('accounts:dashboard')

    form = VendorProfileForm(request.POST or None, instance=vendor)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Business profile details updated successfully.")
        return redirect('vendors:profile')

    return render(request, 'vendors/vendor_profile.html', {
        'vendor': vendor,
        'form': form,
    })


@login_required
def my_services(request):
    vendor = get_vendor_or_redirect(request.user)
    if not vendor:
        return redirect('accounts:dashboard')

    packages = vendor.packages.all().order_by('-created_at')
    return render(request, 'vendors/my_services.html', {
        'vendor': vendor,
        'packages': packages,
    })


@login_required
def package_create(request):
    vendor = get_vendor_or_redirect(request.user)
    if not vendor:
        return redirect('accounts:dashboard')

    form = ServicePackageForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        pkg = form.save(commit=False)
        pkg.vendor = vendor
        pkg.save()
        messages.success(request, f"Service package '{pkg.title}' published!")
        return redirect('vendors:my_services')

    return render(request, 'vendors/package_form.html', {
        'vendor': vendor,
        'form': form,
        'title': 'Add New Service Package',
    })


@login_required
def package_edit(request, pk):
    vendor = get_vendor_or_redirect(request.user)
    if not vendor:
        return redirect('accounts:dashboard')

    pkg = get_object_or_404(ServicePackage, pk=pk, vendor=vendor)
    form = ServicePackageForm(request.POST or None, instance=pkg)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"Service package '{pkg.title}' updated.")
        return redirect('vendors:my_services')

    return render(request, 'vendors/package_form.html', {
        'vendor': vendor,
        'form': form,
        'pkg': pkg,
        'title': f'Edit Package: {pkg.title}',
    })


@login_required
def package_toggle(request, pk):
    vendor = get_vendor_or_redirect(request.user)
    if not vendor:
        return redirect('accounts:dashboard')

    pkg = get_object_or_404(ServicePackage, pk=pk, vendor=vendor)
    pkg.is_active = not pkg.is_active
    pkg.save()
    status_str = "activated" if pkg.is_active else "deactivated"
    messages.info(request, f"Package '{pkg.title}' {status_str}.")
    return redirect('vendors:my_services')


@login_required
def enquiries(request):
    vendor = get_vendor_or_redirect(request.user)
    if not vendor:
        return redirect('accounts:dashboard')

    status_filter = request.GET.get('status', '').strip()
    enquiries_qs = vendor.enquiries.select_related('customer', 'package', 'hall').order_by('-created_at')
    if status_filter:
        enquiries_qs = enquiries_qs.filter(status=status_filter)

    return render(request, 'vendors/enquiries.html', {
        'vendor': vendor,
        'enquiries': enquiries_qs,
        'status_filter': status_filter,
    })


@login_required
def enquiry_detail(request, pk):
    vendor = get_vendor_or_redirect(request.user)
    if not vendor:
        return redirect('accounts:dashboard')

    enquiry = get_object_or_404(VendorEnquiry.objects.select_related('customer', 'package', 'hall'), pk=pk, vendor=vendor)
    form = QuotationResponseForm(request.POST or None, instance=enquiry)

    if request.method == 'POST':
        if enquiry.status != 'pending':
            messages.error(request, f"Cannot submit or overwrite quotation when enquiry status is '{enquiry.status}'.")
            return redirect('vendors:enquiry_detail', pk=enquiry.pk)
        if form.is_valid():
            enq = form.save(commit=False)
            enq.quoted_at = timezone.now()
            enq.status = 'quoted'
            enq.save()
            messages.success(request, f"Quotation of ₹{enq.quoted_price} submitted to client!")
            return redirect('vendors:enquiries')

    return render(request, 'vendors/enquiry_detail.html', {
        'vendor': vendor,
        'enquiry': enquiry,
        'form': form,
    })


# CUSTOMER FACING ENQUIRY & QUOTATION WORKFLOW

@login_required
def submit_enquiry(request):
    if request.method != 'POST':
        return redirect('halls:list')

    profile = getattr(request.user, 'profile', None)
    if not profile or profile.role != 'customer':
        messages.error(request, "Only customer accounts can submit vendor enquiries.")
        return redirect('halls:list')

    vendor_id = request.POST.get('vendor_id')
    hall_id = request.POST.get('hall_id')
    package_id = request.POST.get('package_id')
    event_date_raw = request.POST.get('event_date', '').strip()
    requirements = request.POST.get('requirements', '').strip()

    try:
        vendor = VendorProfile.objects.get(pk=int(vendor_id))
    except (TypeError, ValueError, VendorProfile.DoesNotExist):
        messages.error(request, "Invalid vendor selected.")
        return redirect('halls:list')

    try:
        event_date = datetime.date.fromisoformat(event_date_raw)
    except (TypeError, ValueError):
        messages.error(request, "Please provide a valid event date.")
        return redirect('halls:list')

    if event_date < datetime.date.today():
        messages.error(request, "Enquiry event date cannot be in the past.")
        return redirect('halls:list')

    hall = None
    if hall_id:
        try:
            hall = Hall.objects.filter(
                pk=int(hall_id),
                status='published',
                organisation__status='active',
            ).filter(Q(location__isnull=True) | Q(location__is_active=True)).first()
        except (TypeError, ValueError):
            hall = None
        if not hall:
            messages.error(request, "Selected hall is not eligible for enquiries.")
            return redirect('halls:list')

    package = None
    if package_id:
        try:
            package = ServicePackage.objects.filter(
                pk=int(package_id),
                vendor=vendor,
                is_active=True,
            ).first()
        except (TypeError, ValueError):
            package = None
        if not package:
            messages.error(request, "Selected service package is invalid or inactive.")
            return redirect('halls:list')

    VendorEnquiry.objects.create(
        customer=request.user,
        vendor=vendor,
        hall=hall,
        package=package,
        event_date=event_date,
        requirements=requirements,
        status='pending',
    )

    messages.success(request, f"Your enquiry has been sent to {vendor.business_name}! They will provide a quotation shortly.")
    return redirect('vendors:customer_enquiries')


@login_required
def customer_enquiries(request):
    user_enquiries = VendorEnquiry.objects.filter(
        customer=request.user
    ).select_related('vendor', 'package', 'hall').order_by('-created_at')

    return render(request, 'vendors/customer_enquiries.html', {
        'enquiries': user_enquiries,
    })


@login_required
def respond_quotation(request, pk):
    enquiry = get_object_or_404(VendorEnquiry, pk=pk, customer=request.user)
    if request.method != 'POST':
        return redirect('vendors:customer_enquiries')

    if enquiry.status != 'quoted':
        messages.error(request, f"Only quoted enquiries can be accepted or declined (current status: {enquiry.status}).")
        return redirect('vendors:customer_enquiries')

    action = request.POST.get('action')

    if action == 'accept':
        enquiry.status = 'accepted'
        enquiry.save()
        messages.success(request, f"You accepted the quotation from {enquiry.vendor.business_name} for ₹{enquiry.quoted_price}! You can now add it to your event cart.")
    elif action == 'decline':
        enquiry.status = 'declined'
        enquiry.save()
        messages.info(request, f"You declined the quotation from {enquiry.vendor.business_name}.")

    return redirect('vendors:customer_enquiries')

from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Q, Sum

from halls.models import Hall, Organisation, Location, SavedHall
from bookings.models import Booking
from vendors.models import VendorProfile, VendorEnquiry
from .forms import HallForm, LocationForm


def homepage(request):
    featured_halls = Hall.objects.filter(
        status='published',
        organisation__status='active',
    ).filter(
        Q(location__isnull=True) | Q(location__is_active=True)
    ).select_related('location', 'organisation').order_by('-rating')[:3]
    cities = Location.objects.filter(is_active=True).values_list('city', flat=True).distinct()

    total_halls = Hall.objects.count()
    total_vendors = VendorProfile.objects.count()
    total_cities = Location.objects.values('city').distinct().count()

    return render(request, 'core/homepage.html', {
        'featured_halls': featured_halls,
        'cities': sorted(list(set(cities))),
        'stats': {
            'halls': total_halls or 24,
            'vendors': total_vendors or 18,
            'cities': total_cities or 8,
            'events': 1250,
        }
    })


@login_required
def customer_dashboard(request):
    user = request.user
    bookings = Booking.objects.filter(customer=user).select_related('hall', 'hall__location').order_by('-created_at')
    saved_count = SavedHall.objects.filter(customer=user).count()
    enquiries = VendorEnquiry.objects.filter(customer=user).select_related('vendor', 'package').order_by('-created_at')

    pending_quotes = enquiries.filter(status='quoted').count()
    upcoming_bookings = bookings.filter(status='approved', event_date__gte=timezone.now().date()).count()

    return render(request, 'core/customer_dashboard.html', {
        'user': user,
        'recent_bookings': bookings[:5],
        'total_bookings': bookings.count(),
        'saved_count': saved_count,
        'pending_quotes': pending_quotes,
        'upcoming_bookings': upcoming_bookings,
        'recent_enquiries': enquiries[:4],
    })


def get_tenant_org(user):
    role = getattr(user.profile, 'role', '')
    if role == 'tenant_owner':
        return Organisation.objects.filter(owner=user).first()
    elif role == 'tenant_manager':
        return user.profile.managed_organisation
    return None


@login_required
def tenant_dashboard(request):
    org = get_tenant_org(request.user)
    if not org:
        messages.error(request, "Access restricted to venue organisation managers.")
        return redirect('accounts:dashboard')

    halls = Hall.objects.filter(organisation=org)
    locations = Location.objects.filter(organisation=org)
    bookings = Booking.objects.filter(hall__organisation=org).select_related('customer', 'hall').order_by('-created_at')

    total_halls = halls.count()
    published_halls = halls.filter(status='published').count()
    pending_bookings = bookings.filter(status='pending').count()
    confirmed_bookings = bookings.filter(status='approved').count()

    total_revenue = bookings.filter(status__in=['approved', 'completed']).aggregate(Sum('total_amount'))['total_amount__sum'] or Decimal("0")

    return render(request, 'core/tenant_dashboard.html', {
        'org': org,
        'total_halls': total_halls,
        'published_halls': published_halls,
        'total_locations': locations.count(),
        'pending_bookings': pending_bookings,
        'confirmed_bookings': confirmed_bookings,
        'total_revenue': total_revenue,
        'recent_bookings': bookings[:6],
    })


@login_required
def tenant_halls(request):
    org = get_tenant_org(request.user)
    if not org:
        return redirect('accounts:dashboard')

    halls = Hall.objects.filter(organisation=org).select_related('location').annotate(bookings_count=Count('bookings')).order_by('-created_at')
    return render(request, 'core/tenant_halls.html', {
        'org': org,
        'halls': halls,
    })


@login_required
def tenant_hall_create(request):
    org = get_tenant_org(request.user)
    if not org:
        return redirect('accounts:dashboard')

    form = HallForm(request.POST or None)
    # Scope location dropdown to current organisation only
    form.fields['location'].queryset = Location.objects.filter(organisation=org)

    if request.method == 'POST' and form.is_valid():
        hall = form.save(commit=False)
        hall.organisation = org
        hall.save()
        form.save_m2m()
        messages.success(request, f"Venue hall '{hall.name}' created successfully!")
        return redirect('core:tenant_halls')

    return render(request, 'core/tenant_hall_form.html', {
        'org': org,
        'form': form,
        'title': 'Add New Venue Hall',
    })


@login_required
def tenant_hall_edit(request, pk):
    org = get_tenant_org(request.user)
    if not org:
        return redirect('accounts:dashboard')

    hall = get_object_or_404(Hall, pk=pk, organisation=org)
    form = HallForm(request.POST or None, instance=hall)
    form.fields['location'].queryset = Location.objects.filter(organisation=org)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"Venue hall '{hall.name}' updated successfully.")
        return redirect('core:tenant_halls')

    return render(request, 'core/tenant_hall_form.html', {
        'org': org,
        'form': form,
        'hall': hall,
        'title': f'Edit Hall: {hall.name}',
    })


@login_required
def tenant_hall_toggle_status(request, pk):
    org = get_tenant_org(request.user)
    if not org:
        return redirect('accounts:dashboard')

    hall = get_object_or_404(Hall, pk=pk, organisation=org)
    if hall.status == 'published':
        hall.status = 'unpublished'
    else:
        hall.status = 'published'
    hall.save()
    messages.info(request, f"Hall '{hall.name}' status set to {hall.get_status_display()}.")
    return redirect('core:tenant_halls')


@login_required
def tenant_locations(request):
    org = get_tenant_org(request.user)
    if not org:
        return redirect('accounts:dashboard')

    locations = Location.objects.filter(organisation=org).annotate(halls_count=Count('halls')).order_by('-id')

    form = LocationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        loc = form.save(commit=False)
        loc.organisation = org
        loc.save()
        messages.success(request, f"Branch location '{loc.name}' created!")
        return redirect('core:tenant_locations')

    return render(request, 'core/tenant_locations.html', {
        'org': org,
        'locations': locations,
        'form': form,
    })


# PLATFORM ADMINISTRATOR VIEWS

@login_required
def admin_dashboard(request):
    if request.user.profile.role != 'admin':
        messages.error(request, "Access restricted to Platform Administrators.")
        return redirect('accounts:dashboard')

    organisations = Organisation.objects.annotate(
        halls_count=Count('halls'),
        bookings_count=Count('halls__bookings')
    ).order_by('-created_at')

    active_tenants = organisations.filter(status='active').count()
    suspended_tenants = organisations.filter(status='suspended').count()
    published_halls = Hall.objects.filter(status='published').count()

    # Demonstration Monthly Recurring Revenue (MRR)
    # Plan pricing: Starter: 4999, Professional: 12999, Enterprise: 29999
    mrr = (organisations.filter(status='active', plan='starter').count() * 4999 +
           organisations.filter(status='active', plan='professional').count() * 12999 +
           organisations.filter(status='active', plan='enterprise').count() * 29999)
    if mrr == 0:
        mrr = 245000

    return render(request, 'core/admin_dashboard.html', {
        'organisations': organisations,
        'active_tenants': active_tenants,
        'suspended_tenants': suspended_tenants,
        'published_halls': published_halls,
        'mrr': mrr,
    })


@login_required
def admin_toggle_tenant(request, pk):
    if request.user.profile.role != 'admin':
        messages.error(request, "Permission denied.")
        return redirect('accounts:dashboard')

    org = get_object_or_404(Organisation, pk=pk)
    action = request.POST.get('action')

    if action == 'suspend':
        reason = request.POST.get('reason', 'Policy violation or compliance audit.')
        org.status = 'suspended'
        org.suspension_reason = reason
        org.suspended_at = timezone.now()
        org.save()
        messages.warning(request, f"Tenant organisation '{org.name}' has been SUSPENDED.")
    elif action == 'reactivate':
        org.status = 'active'
        org.suspension_reason = ''
        org.suspended_at = None
        org.save()
        messages.success(request, f"Tenant organisation '{org.name}' has been REACTIVATED.")

    return redirect('core:admin_dashboard')
